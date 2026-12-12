"""Object Data Checker: how complete are the properties you check?

Counts, for the models (and optionally Search Sets) you choose in one or more projects, how many objects have a value for every property you
check, lists the objects behind any number, exports them to CSV (one per project), and can create a Revizto issue per project (with the CSV
attached) from the list. Every call here is about one project; the page combines the projects.
"""
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor

from core import config, issues
from core.project_data import have, prop_map, read_pages, split_type
from core.revizto_api import ApiError, AuthRequired, Cancelled
from core.server import connection_of, page, route
from core.session import SESSION
from tools import register_tool

page("/object-data-checker", "object_data_checker")
register_tool("object_data_checker", "Object Data Checker", "/object-data-checker",
              "See how complete the object properties you choose are across your models, find the gaps, list the objects behind them, export them to CSV, and create a Revizto issue from the list.")

MAX_PROPS = 8               # properties checked at once
MAX_SETS = 8                # Search Sets used at once
WORKERS = 4                 # parallel API calls
EXPORT_MAX = 100000         # most objects one CSV download will contain
LINK_MAX = issues.LINK_MAX  # most objects one new Revizto issue will be linked to
MAX_PROJECTS = 10           # projects checked together


SESSION_FILE = "object-data-checker-last-session.json"   # client data: see core/config.py


PROGRESS_LOCK = threading.Lock()


def add_progress(job, n):
    """Add to the 'objects read' counter. Several workers report at once, so the update is locked."""
    with PROGRESS_LOCK:
        job["progress"]["objects"] += n


def new_group(kind, set_uuid, model, scene, cat, fam, typ):
    g = {"kind": kind, "set_uuid": set_uuid, "model_id": model, "scene_id": scene, "category": cat, "family": fam, "type": typ, "n": 0, "full": 0}
    for i in range(1, MAX_PROPS + 1):
        g["c%d" % i] = 0
    return g


def prop_filters_for(props):
    return [{"category": p["c"], "name": p["n"]} for p in props] + [{"category": "Item", "name": "Type"}]


def flags_of(pm, props):
    return [have(pm.get((p["c"], p["n"]))) for p in props]


def job_objects(job, p):
    """Every object of each chosen model, counted into groups of model > category > family > type."""
    conn, project, props = p["conn"], p["project"], p["props"]
    models = p["models"]
    groups, lock = {}, threading.Lock()
    total = {"objects": 0, "done": 0}

    def work(m):
        local = {}
        for items in read_pages(conn, project, m["scene"], m["model"], prop_filters_for(props), None, job["cancel"],
                                lambda n: add_progress(job, n)):
            for it in items:
                pm = prop_map(it)
                cat, fam, typ = split_type(pm.get(("Item", "Type")))
                key = (cat, fam, typ)
                g = local.get(key)
                if g is None:
                    g = local[key] = new_group("grp", "", m["model"], m["scene"], cat, fam, typ)
                fl = flags_of(pm, props)
                g["n"] += 1
                g["full"] += 1 if (fl and all(fl)) else 0
                for i, f in enumerate(fl):
                    g["c%d" % (i + 1)] += 1 if f else 0
        with lock:
            for k, g in local.items():
                groups[(m["model"],) + k] = g
            job["progress"]["done"] += 1

    run_parallel(job, [m for m in models], work)
    return {"groups": list(groups.values())}


def job_scope(job, p):
    """Objects of the chosen models that are inside the chosen Search Sets (each object counted once)."""
    conn, project, props, sets, models = p["conn"], p["project"], p["props"], p["sets"], p["models"]
    seen, per_set, lock = {}, {}, threading.Lock()
    pairs = [(s, m) for s in sets for m in models]
    job["progress"]["total"] = len(pairs)

    def work(pair):
        s, m = pair
        nf = {"node": "search_set", "uuid": s}
        for items in read_pages(conn, project, m["scene"], m["model"], prop_filters_for(props), nf, job["cancel"],
                                lambda n: add_progress(job, n)):
            with lock:
                for it in items:
                    pm = prop_map(it)
                    fl = flags_of(pm, props)
                    full = bool(fl) and all(fl)
                    k = (m["model"], str(it.get("objectReviztoId")))
                    if k not in seen:
                        cat, fam, typ = split_type(pm.get(("Item", "Type")))
                        seen[k] = (m["model"], m["scene"], cat, fam, typ, fl, full)
                    sk = (s, m["model"])
                    t = per_set.get(sk)
                    if t is None:
                        t = per_set[sk] = new_group("set", s, m["model"], "", "", "", "")
                    t["n"] += 1
                    t["full"] += 1 if full else 0
        with lock:
            job["progress"]["done"] += 1

    run_parallel(job, pairs, work)
    groups = {}
    for (mid, sid, cat, fam, typ, fl, full) in seen.values():
        k = (mid, cat, fam, typ)
        g = groups.get(k)
        if g is None:
            g = groups[k] = new_group("grp", "", mid, sid, cat, fam, typ)
        g["n"] += 1
        g["full"] += 1 if full else 0
        for i, f in enumerate(fl):
            g["c%d" % (i + 1)] += 1 if f else 0
    return {"groups": list(groups.values()), "sets": list(per_set.values())}


def run_parallel(job, tasks, fn):
    job["progress"]["total"] = len(tasks)
    errors = []

    def guarded(t):
        try:
            fn(t)
        except Cancelled:
            pass
        except Exception as e:  # noqa
            errors.append(e)
            job["cancel"].set()

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(guarded, tasks))
    if errors:
        raise errors[0]
    if job["cancel"].is_set():
        raise Cancelled()


# ------------------------------------------------------------------------------------------ drill-down
def drill_filters(p):
    props, miss, mask, scope, sets = p["props"], p.get("miss", "none"), p.get("mask", "*"), p.get("scope", "all"), p.get("sets") or []

    def missing(pr):
        return {"node": "collection", "type": "or", "nodes": [
            {"node": "filter", "operator": "propertyNotExists", "category": pr["c"], "property": pr["n"]},
            {"node": "filter", "operator": "empty", "category": pr["c"], "property": pr["n"]}]}

    must = []
    if mask and mask != "*":
        # "Cat: *" and "Cat: Fam: *" must also match the shorter names "Cat" and "Cat: Fam" (an object whose type has fewer parts), or those objects
        # are counted in the table but missing from the list and the CSV
        masks = [mask] + ([mask[:-3]] if mask.endswith(": *") and len(mask) > 3 else [])
        nodes = [{"node": "filter", "operator": "wildcard", "category": "Item", "property": "Type", "value": m} for m in masks]
        must.append(nodes[0] if len(nodes) == 1 else {"node": "collection", "type": "or", "nodes": nodes})
    if miss == "any":
        must.append({"node": "collection", "type": "or", "nodes": [missing(x) for x in props]})
    elif miss == "complete":
        for x in props:
            must.append({"node": "filter", "operator": "notEmpty", "category": x["c"], "property": x["n"]})
    elif miss.startswith("c") and miss[1:].isdigit() and 0 < int(miss[1:]) <= len(props):
        must.append(missing(props[int(miss[1:]) - 1]))
    if scope in ("in", "out"):
        if not sets:
            return "none"
        anyset = {"node": "collection", "type": "or", "nodes": [{"node": "search_set", "uuid": u} for u in sets]}
        must.append(anyset if scope == "in" else {"node": "collection", "type": "not", "nodes": [anyset]})
    if not must:
        return None
    return must[0] if len(must) == 1 else {"node": "collection", "type": "and", "nodes": must}


def run_drill(p):
    conn, project, props = p["conn"], p["project"], p["props"]
    limit = EXPORT_MAX if p.get("full") else max(100, min(500, int(p.get("limit") or 100)))
    nf = drill_filters(p)
    if nf == "none":
        return {"rows": [], "truncated": False}
    pf = [{"category": x["c"], "name": x["n"]} for x in props] + [{"category": "Item", "name": "Type"}, {"category": "Item", "name": "Name"}]
    rows, more = [], False
    models = p["models"]
    for m in models:
        for items in read_pages(conn, project, m["scene"], m["model"], pf, nf, None, limit=min(limit + 1, 1000)):
            for it in items:
                if len(rows) >= limit:
                    more = True
                    break
                pm = prop_map(it)
                cat, fam, typ = split_type(pm.get(("Item", "Type")))
                row = {"object_id": str(it.get("objectReviztoId")), "model_id": m["model"], "category": cat, "family": fam, "type": typ, "item_type": str(pm.get(("Item", "Type")) or ""), "name": str(pm.get(("Item", "Name")) or "")}
                for i, x in enumerate(props):
                    v = pm.get((x["c"], x["n"]))
                    row["c%d" % (i + 1)] = "" if v is None else str(v)
                rows.append(row)
            if more:  # stop only once one object beyond the limit proves the list is cut; reading on (even to the next page or model) is what finds it
                break
        if more:
            break
    return {"rows": rows, "truncated": more}


# ------------------------------------------------------------------------------------------ background jobs
JOBS, JOBS_LOCK = {}, threading.Lock()


def purge_jobs(max_age=900):
    """Forget finished jobs (and their result data) older than max_age seconds. Call with JOBS_LOCK held."""
    now = time.time()
    for j in list(JOBS.values()):
        if j["state"] != "running" and now - j["t"] > max_age:
            JOBS.pop(j["id"], None)


def start_job(kind, params):
    jid = uuid.uuid4().hex
    job = {"id": jid, "kind": kind, "state": "running", "progress": {"objects": 0, "done": 0, "total": 0}, "cancel": threading.Event(), "result": None, "error": None, "t": time.time()}
    with JOBS_LOCK:
        purge_jobs()
        JOBS[jid] = job

    def run():
        try:
            job["result"] = job_objects(job, params) if kind == "objs" else job_scope(job, params)
            job["state"] = "done"
        except Cancelled:
            job["state"] = "cancelled"
        except AuthRequired:
            job["state"], job["error"] = "error", {"message": "Your Revizto session expired. Sign in again.", "auth": True}
        except ApiError as e:
            job["state"], job["error"] = "error", {"message": str(e), "code": e.code}
        except Exception as e:  # noqa
            traceback.print_exc()
            job["state"], job["error"] = "error", {"message": "Unexpected error: %s" % e}
        finally:
            job["t"] = time.time()  # age is counted from when the job finished, so a long job is not purged before it is read

    threading.Thread(target=run, daemon=True).start()
    return jid


def clean_params(b, conn):
    """Check the selections the page sent for a read and turn them into what the jobs need."""
    project = str(b.get("project", ""))
    if len(project) != 36:
        raise ApiError("Choose a project first.")
    props = [{"c": str(x["c"]), "n": str(x["n"])} for x in (b.get("props") or [])][:MAX_PROPS]
    models = [{"scene": str(m["scene"]), "model": str(m["model"])} for m in (b.get("models") or [])]
    for m in models:
        if not (m["scene"].isdigit() and m["model"].isdigit()):
            raise ApiError("Invalid model selection.")
    sets = [str(s) for s in (b.get("sets") or []) if len(str(s)) == 36][:MAX_SETS]
    return {"conn": conn, "project": project, "props": props, "models": models, "sets": sets}


# ------------------------------------------------------------------------------------------ API routes
@route("POST", "/api/object-data-checker/job/start")
def api_job_start(req):
    b = req.body
    kind = b.get("kind")
    if kind not in ("objs", "scope"):
        raise ApiError("unknown job kind")
    p = clean_params(b, connection_of(req))
    if not p["models"] or not p["props"] or (kind == "scope" and not p["sets"]):
        raise ApiError("Choose models, properties and Search Sets first.")
    return {"id": start_job(kind, p)}


@route("GET", "/api/object-data-checker/job")
def api_job(req):
    with JOBS_LOCK:
        purge_jobs()
        j = JOBS.get(req.query.get("id"))
    if not j:
        return 404, {"error": "unknown job"}
    out = {"state": j["state"], "progress": j["progress"]}
    if j["state"] == "done":
        out["result"] = j["result"]
    if j["state"] == "error":
        out["error"] = j["error"]
    return out


@route("POST", "/api/object-data-checker/job/cancel")
def api_job_cancel(req):
    with JOBS_LOCK:
        j = JOBS.get(req.body.get("id"))
    if j:
        j["cancel"].set()
    return {"ok": True}


@route("POST", "/api/object-data-checker/drill")
def api_drill(req):
    b = req.body
    p = clean_params(b, connection_of(req))
    return run_drill(dict(p, miss=str(b.get("miss", "none")), mask=str(b.get("mask", "*")), scope=str(b.get("scope", "all")), limit=b.get("limit", 100), full=bool(b.get("full"))))


@route("POST", "/api/object-data-checker/issue/create")
def api_issue_create(req):
    if not SESSION["writes_allowed"]:
        raise ApiError("The program is in read-only mode. Untick \"Read-only\" in the page header before creating an issue.")
    return issues.create_issue(issues.clean_issue_params(req.body, connection_of(req)))


@route("GET", "/api/object-data-checker/limits")
def api_limits(req):
    return {"linkMax": LINK_MAX, "exportMax": EXPORT_MAX, "maxProps": MAX_PROPS, "maxSets": MAX_SETS, "maxProjects": MAX_PROJECTS}


# ------------------------------------------------------------------------------------------ the project list of the last run
def clean_session_projects(raw):
    """What a saved project entry may hold: identifiers and names only (no secrets, no data). Anything else is dropped."""
    out = []
    for x in (raw if isinstance(raw, list) else [])[:MAX_PROJECTS]:
        if not isinstance(x, dict):
            continue
        ids = lambda v, n: [str(i)[:64] for i in (v if isinstance(v, list) else [])][:n]  # noqa: E731
        stamp = x.get("stampInfo") if isinstance(x.get("stampInfo"), dict) else None
        out.append({"conn": str(x.get("conn", ""))[:64], "project": str(x.get("project", ""))[:36], "projectId": x.get("projectId") if isinstance(x.get("projectId"), int) else None,
                    "title": str(x.get("title", ""))[:255], "license": str(x.get("license", ""))[:255], "models": ids(x.get("models"), 2000), "ssel": ids(x.get("ssel"), MAX_SETS),
                    "stamp": str(x.get("stamp", ""))[:36],
                    "stampInfo": {"uuid": str(stamp.get("uuid", ""))[:36], "abbr": str(stamp.get("abbr", ""))[:8], "title": str(stamp.get("title", ""))[:255], "color": stamp.get("color") if isinstance(stamp.get("color"), int) else None} if stamp else None})
    seen, keep = set(), []
    for p in out:  # one entry per project, whatever was saved
        if len(p["project"]) == 36 and p["conn"] and p["models"] and (p["conn"], p["project"]) not in seen:
            seen.add((p["conn"], p["project"]))
            keep.append(p)
    return keep


@route("GET", "/api/object-data-checker/session")
def api_session_get(req):
    return {"projects": clean_session_projects((config.client_read(SESSION_FILE, {}) or {}).get("projects"))}


@route("POST", "/api/object-data-checker/session")
def api_session_set(req):
    config.client_write(SESSION_FILE, {"projects": clean_session_projects(req.body.get("projects"))})
    return {"ok": True}
