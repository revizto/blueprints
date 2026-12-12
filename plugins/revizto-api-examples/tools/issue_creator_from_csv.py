"""Issue Creator from CSV: create many Revizto issues from a CSV file (origin None, placed on a 2D sheet, or placed in 3D).

The page downloads a CSV template made for the chosen project and origin of issue, then uploads the filled-in file. The program checks every row and keeps the
result as an import plan in memory (the preview). Creating then works from that plan only: the page sends an import ID and a row number, never an
issue or a file path of its own. The page drives the run one row at a time, so closing the page stops it; nothing keeps running in the background.
Creating issues is a change in Revizto, so it needs Read-only to be unticked.
"""
import json
import os
import threading
import time
import uuid

from core import config, csv_issues as ci, csv_progress, issues
from core.revizto_api import ApiError, AuthRequired, call, current_user_email
from core.server import connection_of, page, route
from core.session import SESSION
from tools import register_tool

page("/issue-creator-from-csv", "issue_creator_from_csv")
register_tool("issue_creator_from_csv", "Issue Creator from CSV", "/issue-creator-from-csv",
              "Create many Revizto issues from a CSV file: with no position (issue origin None), placed on a 2D sheet, or placed in 3D. Download a CSV template made for your project, fill it in, check the preview, then create the issues.")

BASE = "/api/issue-creator-from-csv"
_LOCK = threading.RLock()
PLANS = {}              # import id -> plan (kept in memory only)
MAX_PLANS = 3
RUN = {"id": None, "last": 0.0}   # the one import that is running, and when it last did anything
RUN_IDLE = 180          # a run whose page went quiet for this many seconds no longer blocks a new one


def _project(req):
    p = str(req.query.get("project") or req.body.get("project") or "")
    if len(p) != 36:
        raise ApiError("Choose a project first.")
    return p


def _origin(v):
    if v not in ci.ORIGINS:
        raise ApiError("Choose the issue origin: None, 2D or 3D.")
    return v


def _unit(v):
    if v not in ("feet", "meters"):
        raise ApiError("Choose feet or meters.")
    return v


@route("GET", BASE + "/status")
def api_status(req):
    return {"maxIssues": ci.MAX_ISSUES, "maxCsvMb": ci.MAX_CSV_BYTES // 1048576}


@route("GET", BASE + "/template")
def api_template(req):
    conn, project, origin = connection_of(req), _project(req), _origin(req.query.get("origin"))
    unit = _unit(req.query.get("unit") or "meters")
    sep = str(req.query.get("separator") or "comma")
    if sep not in ci.SEPARATORS:
        raise ApiError("Choose comma, semicolon or tab.")
    sheets = None
    if origin == "2d":
        sheets = issues.project_sheets(conn, project)
        if not sheets:
            raise ApiError("This project has no 2D sheets, so there is nothing to place issues on.")
    text = ci.make_template(origin, unit, sep, project, sheets)
    return {"filename": "issue-creator-csv-template-%s.csv" % origin, "text": text, "rows": len(sheets) if sheets is not None else 0}


def _lookups(conn, project, origin):
    ws = issues.workflow_settings(conn, project)
    return {"stamps": issues.stamp_templates(conn, project), "types": ws["types"], "statuses": ws["statuses"], "workflows": ws["workflows"],
            "sheets": issues.project_sheets(conn, project) if origin == "2d" else []}


def _public(plan):
    p = plan["plan"]
    return {"import": plan["id"], "delimiter": p["delimiter"], "counts": p["counts"], "extra": p["extra"], "name": plan["name"],
            "rows": [{"row": e["row"], "state": e["state"], "title": e["title"], "errors": e["errors"], "warnings": e["warnings"], "resolved": e["resolved"],
                      "previous": e.get("previous")} for e in p["rows"]],
            "files": [{"name": a["name"], "path": a["path"], "size": a["size"]} for a in p["files"]],
            "previous": plan["previous"]}


@route("POST", BASE + "/preview")
def api_preview(req):
    """Check an uploaded CSV (the raw file as the request body) without changing anything in Revizto, and keep the result as the import plan."""
    if not req.raw:
        raise ApiError("No file was received.")
    conn, project, origin = connection_of(req), _project(req), _origin(req.query.get("origin"))
    unit = _unit(req.query.get("unit") or "meters")
    try:
        project_id = int(req.query.get("project_id"))
    except (TypeError, ValueError):
        project_id = 0
    if project_id <= 0:
        raise ApiError("This project's numeric ID is missing. Reload the project list and try again.")
    camera_ft = 0.0
    if origin == "3d":
        try:
            cam = float(str(req.query.get("camera") or "").strip())
        except ValueError:
            cam = -1
        if not 0 <= cam <= 100000:   # 0 is allowed: it is a value Settings accepts, with the camera right at the issue
            raise ApiError("The camera height must be a number from 0 to 100000.")
        camera_ft = cam * (ci.FEET_PER_METER if unit == "meters" else 1.0)
    built = ci.build_plan(req.raw, project, origin, unit, camera_ft, _lookups(conn, project, origin), req.query.get("folder"))
    fp = csv_progress.fingerprint(req.raw, project, origin)
    plan = {"id": uuid.uuid4().hex, "conn": conn.id, "project": project, "project_id": project_id, "origin": origin, "unit": unit, "fp": fp, "plan": built,
            "results": {}, "busy": False, "skip": True, "previous": {"created": 0, "unknown": 0}, "name": os.path.basename(str(req.query.get("name") or "file.csv"))[:120], "made": time.time()}
    _apply_previous(plan)
    with _LOCK:
        PLANS[plan["id"]] = plan
        for old in sorted(PLANS.values(), key=lambda p: p["made"])[:-MAX_PLANS]:
            if RUN["id"] != old["id"]:
                PLANS.pop(old["id"], None)
    return _public(plan)


PREVIOUS_STATES = ("created", "created_warn", "sending", "unknown")   # saved states that mean "do not create this row again without asking"


def _apply_previous(plan):
    """Mark the rows an earlier run already handled, from the progress journal as it is right now (not as it was at preview, another page may
    have created rows since). A row left as "sending" or "unknown" counts as unknown: it may exist in Revizto."""
    before = csv_progress.rows(plan["fp"])
    previous = {"created": 0, "unknown": 0}
    for e in plan["plan"]["rows"]:
        e.pop("previous", None)
        e.pop("prev", None)
        p = before.get(e["row"])
        if p and p.get("state") in PREVIOUS_STATES and e["row"] not in plan["results"]:
            e["previous"] = "unknown" if p["state"] in ("sending", "unknown") else p["state"]
            e["prev"] = p
            previous["unknown" if e["previous"] == "unknown" else "created"] += 1
    plan["previous"] = previous


def _plan(req):
    pid = str(req.body.get("import") or req.query.get("import") or "")
    plan = PLANS.get(pid)
    if not plan:
        raise ApiError("This preview is out of date. Upload the file again.")
    config.get_connection(plan["conn"])   # the account must still be saved
    return plan


@route("POST", BASE + "/run/start")
def api_run_start(req):
    if config._STATE.get("shared"):
        raise ApiError("Another copy of the program is already using your saved data. Close the other copy and restart this one before importing CSV issues.")
    plan = _plan(req)
    if not SESSION["writes_allowed"]:
        raise ApiError("The program is in read-only mode. Untick \"Read-only\" in the page header before creating issues.")
    skip = bool(req.body.get("skip_created", True))
    _apply_previous(plan)   # reads the saved progress first: if that fails, nothing has been reserved
    with _LOCK:
        now = time.time()
        # a run whose page went quiet no longer blocks a new one, but never while one of its rows is still being sent: that request can take minutes
        if RUN["id"] and RUN["id"] != plan["id"] and (now - RUN["last"] < RUN_IDLE or any(p["busy"] for p in PLANS.values())):
            raise ApiError("Another import is still running. Wait for it to finish or stop it first.")
        RUN.update(id=plan["id"], last=now)
        plan["skip"] = skip
    todo = []
    for e in plan["plan"]["rows"]:
        if e["state"] == "error":
            continue
        res = plan["results"].get(e["row"])
        if res and res["state"] in ("created", "created_warn", "unknown"):
            continue
        if skip and e.get("previous"):
            continue
        todo.append(e["row"])
    return {"rows": todo, "total": len(todo)}


@route("POST", BASE + "/run/end")
def api_run_end(req):
    with _LOCK:
        plan = PLANS.get(str(req.body.get("import") or ""))
        if RUN["id"] == str(req.body.get("import") or "") and not (plan and plan["busy"]):   # not while a row is still being sent
            RUN.update(id=None, last=0.0)
    return {"ok": True}


def _read(a):
    """The bytes of a file the preview approved, after checking again that it is still the same file."""
    try:
        ci.verify_file(a)   # the same file, in the same place inside the approved folder, with no link on the way to it
        with open(a["path"], "rb") as f:
            st = os.fstat(f.fileno())   # the file that is really open, not the name it was reached by
            if (st.st_size, st.st_mtime_ns) != (a["size"], a["mtime"]) or (a.get("ident") and any(a["ident"]) and [st.st_dev, st.st_ino] != list(a["ident"])):
                raise OSError("replaced")
            data = f.read()
    except OSError:
        raise ApiError("The file %s changed or disappeared after the preview. Preview the file again." % a["name"])
    if len(data) != a["size"]:
        raise ApiError("The file %s changed after the preview. Preview the file again." % a["name"])
    return data


def _record(plan, row, state, number=None, issue_uuid=None, message=""):
    res = {"row": row, "state": state, "number": number, "uuid": issue_uuid, "message": message}
    plan["results"][row] = res
    csv_progress.mark(plan["fp"], plan["project"], plan["origin"], row, state, issue_uuid, number)
    return res


@route("POST", BASE + "/create-row")
def api_create_row(req):
    if config._STATE.get("shared"):
        raise ApiError("Another copy of the program is already using your saved data. Close the other copy and restart this one before importing CSV issues.")
    plan = _plan(req)
    try:
        row = int(req.body.get("row"))
    except (TypeError, ValueError):
        raise ApiError("No row was given.")
    with _LOCK:
        if RUN["id"] != plan["id"]:
            raise ApiError("Start the import first.")
        if plan["busy"]:
            raise ApiError("A row is already being created.")
        plan["busy"] = True
        RUN["last"] = time.time()
    try:
        return _create_row(plan, row)
    finally:
        with _LOCK:
            plan["busy"] = False
            RUN["last"] = time.time()


def _create_row(plan, row):
    entry = next((e for e in plan["plan"]["rows"] if e["row"] == row), None)
    if not entry or entry["state"] == "error":
        raise ApiError("That row cannot be created.")
    done = plan["results"].get(row)
    if done and done["state"] in ("created", "created_warn", "unknown"):
        return done
    if not SESSION["writes_allowed"]:
        raise ApiError("The program is in read-only mode. Untick \"Read-only\" in the page header before creating issues.")
    if plan.get("skip", True):   # the journal is read again here: another page may have handled this row since the preview
        p = csv_progress.rows(plan["fp"]).get(row)
        if p and p.get("state") in PREVIOUS_STATES:
            unknown = p["state"] in ("sending", "unknown")
            res = {"row": row, "state": "unknown" if unknown else p["state"], "number": p.get("number"), "uuid": p.get("uuid"),
                   "message": "Not sent again: an earlier run may already have created this issue. Check Revizto." if unknown else "Not sent again: already created in an earlier run."}
            plan["results"][row] = res
            return res
    conn = config.get_connection(plan["conn"])
    try:
        image = _read(entry["image"]) if entry["image"] else None
        files = [(a, _read(a)) for a in entry["attachments"]]
    except ApiError as e:
        return _record(plan, row, "failed", message=str(e) + " Nothing was sent for this row.")
    issue_uuid = str(uuid.uuid4())
    csv_progress.mark(plan["fp"], plan["project"], plan["origin"], row, "sending", issue_uuid)   # written before the request, so a crash leaves a trace
    try:
        created = call(conn, "POST", "/v5/issue/add", form={"project_id": str(plan["project_id"]), "uuid": issue_uuid, "fields": json.dumps(entry["fields"])},
                       files={"preview": (entry["image"]["name"], image, entry["image"]["type"])} if image else None)
    except AuthRequired:
        csv_progress.clear_row(plan["fp"], row)
        raise
    except ApiError as e:
        return _record(plan, row, "unknown" if e.unknown else "failed", issue_uuid=issue_uuid, message=str(e))
    number = created.get("id") if isinstance(created, dict) else None
    warnings, items = [], []
    if entry["comment"]:
        items.append({"kind": "text", "text": entry["comment"]})
    if image:
        items.append({"kind": "markup", "bytes": image, "filename": entry["image"]["name"], "content_type": entry["image"]["type"]})
    for a, data in files:
        items.append({"kind": "file", "bytes": data, "filename": a["name"], "content_type": a["type"]})
    if items:   # the issue exists now: a problem here is a warning, so the row is never created twice
        who = entry["reporter"]
        if not who:
            try:
                who = current_user_email(conn)
            except (ApiError, AuthRequired):
                who = None
        if not who:
            warnings.append("The comment, picture and files could not be added because the email address of the signed-in user could not be read.")
        else:
            try:
                warnings += issues.post_comments(conn, plan["project_id"], issue_uuid, who, items)
            except ApiError as e:
                warnings.append("The comments and files could not be added: %s" % e)
            except AuthRequired:
                warnings.append("The comments and files could not be added because your Revizto sign-in ended.")
    return _record(plan, row, "created_warn" if warnings else "created", number, issue_uuid, "; ".join(warnings))


@route("GET", BASE + "/report")
def api_report(req):
    plan = _plan(req)
    which = str(req.query.get("which") or "full")
    if which not in ("full", "failed", "attention"):
        raise ApiError("Choose a report.")
    results = {}
    for e in plan["plan"]["rows"]:   # rows handled in an earlier run keep their issue number and UUID in the reports
        if e.get("prev"):
            unknown = e["previous"] == "unknown"
            results[e["row"]] = {"state": e["previous"], "number": e["prev"].get("number"), "uuid": e["prev"].get("uuid"),
                                 "message": "Earlier run: it may exist in Revizto, check it." if unknown else "Created in an earlier run."}
    results.update(plan["results"])
    head, rows = ci.report_rows(plan["plan"], results, which)
    names = {"full": "import-report", "failed": "failed-rows", "attention": "needs-attention"}
    return {"filename": "issue-creator-%s.csv" % names[which], "text": ci.write_csv([head] + rows, plan["plan"]["delimiter"]), "rows": len(rows)}


def run_if_idle(action):
    """Run `action` only while no import is running or sending a row, and keep new imports out until it is done (used by Settings before it
    forgets saved data, which would delete the record of a row that is being sent)."""
    with _LOCK:
        if RUN["id"] and (time.time() - RUN["last"] < RUN_IDLE or any(p["busy"] for p in PLANS.values())):
            raise ApiError("An import in Issue Creator from CSV is running. Wait until it ends, then try again.")
        return action()


@route("POST", BASE + "/forget")
def api_forget(req):
    plan = _plan(req)
    with _LOCK:
        if any(p["fp"] == plan["fp"] and (RUN["id"] == p["id"] or p["busy"]) for p in PLANS.values()):   # another tab may be importing the same file
            raise ApiError("An import of this file is running. Forget the saved progress after it ends.")
        csv_progress.forget(plan["fp"])
    for e in plan["plan"]["rows"]:
        e.pop("previous", None)
        e.pop("prev", None)
    plan["previous"] = {"created": 0, "unknown": 0}
    return _public(plan)
