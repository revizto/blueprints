"""Creating Revizto issues: stamp templates, issue types, the issue fields, and the comment and file attached to it."""
import datetime
import json
import re
import uuid

from .revizto_api import ApiError, AuthRequired, call, current_user_email, is_email


def parse_template_fields(raw):
    """The `fields` of a stamp template arrive as a JSON string. Returns a dict (empty when unreadable)."""
    for _ in range(2):  # tolerate a string that was encoded twice
        if isinstance(raw, str):
            try:
                raw = json.loads(raw or "{}")
            except ValueError:
                return {}
    return raw if isinstance(raw, dict) else {}


def stamp_color(v):
    """A template's stamp colour as a whole number, whether Revizto sent 3, 3.0 or "3". None when it is missing or not a number."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, str) and v.strip().lstrip("-").isdigit():
        return int(v.strip())
    return v if isinstance(v, int) else None


def stamp_templates(conn, project):
    """The project's stamp templates and their folders (nodeRole 2 = folder), every page."""
    out, page = [], 0
    while True:
        d = call(conn, "GET", "/v5/project/%s/issue-preset/list" % project, {"page": page} if page else None) or {}
        ents = d.get("entities") or []
        out += ents
        page += 1
        if not ents or len(out) >= int(d.get("count") or 0):
            break
    nodes = {}
    for e in out:
        if e.get("uuid"):
            p = e.get("parentUuid")
            nodes[e["uuid"]] = {"e": e, "f": parse_template_fields(e.get("fields")), "parent": (p.get("uuid") if isinstance(p, dict) else p) or ""}
    res = []
    for uid, n in nodes.items():
        e, f = n["e"], dict(n["f"])
        if e.get("nodeRole") != 2:   # a stamp: the defaults of its categories override its own (the nearest category wins), except the stamp's abbreviation
            chain, seen, up = [], {uid}, n["parent"]
            while up in nodes and up not in seen:
                seen.add(up)
                chain.append(nodes[up])
                up = nodes[up]["parent"]
            for cat in reversed(chain):   # outermost category first, so the nearest one has the last word
                for k, v in cat["f"].items():
                    if k != "stampAbbr" and v not in (None, "", [], {}):
                        f[k] = v
        res.append({"uuid": uid, "title": e.get("title") or "(unnamed)", "role": e.get("nodeRole"), "parent": n["parent"],
                    "abbr": str(f.get("stampAbbr") or ""), "color": stamp_color(f.get("stampColor")), "color_raw": f.get("stampColor"),
                    "priority": f.get("priority"), "tags": f.get("tags"), "assigned": f.get("assigned"), "watchers": f.get("watchers"),
                    "type": f.get("customType"), "deadline_offset": f.get("deadline_offset")})
    return res


def issue_types(conn, project):
    """The project's active issue types (name and UUID), from the workflow settings."""
    d = call(conn, "GET", "/v5/project/%s/issue-workflow/settings" % project) or {}
    return [{"uuid": t["uuid"], "name": str(t.get("name") or "")} for t in (d.get("types") or []) if t.get("uuid") and t.get("isActive") is not False and not t.get("deletedAt")]


def workflow_settings(conn, project):
    """The project's active issue types with their workflow, and each workflow's statuses, from the workflow settings.
    Returns {"types": [{uuid, name, workflow, default}], "statuses": {uuid: name}, "workflows": {uuid: [status uuid, ...]}}; deleted entries are left out."""
    d = call(conn, "GET", "/v5/project/%s/issue-workflow/settings" % project) or {}
    types = [{"uuid": t["uuid"], "name": str(t.get("name") or ""), "workflow": t.get("workflowUuid") or "", "default": bool(t.get("isDefault"))}
             for t in (d.get("types") or []) if t.get("uuid") and t.get("isActive") is not False and not t.get("deletedAt")]
    statuses = {s["uuid"]: str(s.get("name") or "") for s in (d.get("statuses") or []) if s.get("uuid") and not s.get("deletedAt")}
    workflows = {w["uuid"]: [s["uuid"] for s in (w.get("statuses") or []) if s.get("uuid") in statuses and not s.get("deletedAt")]
                 for w in (d.get("workflows") or []) if w.get("uuid") and not w.get("deletedAt")}
    return {"types": types, "statuses": statuses, "workflows": workflows}


def project_sheets(conn, project):
    """The project's 2D sheets (GET /v5/project/{uuid}/sheet/list): [{uuid (the external UUID), path (folder names), number, title}], each sheet once."""
    d = call(conn, "GET", "/v5/project/%s/sheet/list" % project) or {}
    out, seen = [], set()
    for e in (d.get("entities") or []) if isinstance(d, dict) else []:
        uid = e.get("externalUuid") or e.get("uuid")
        if not uid or uid in seen:
            continue
        seen.add(uid)
        path = [str((p.get("title") or p.get("name") or "") if isinstance(p, dict) else p) for p in (e.get("path") or [])]
        out.append({"uuid": str(uid), "path": path, "number": str(e.get("sheetNumber") or ""), "title": str(e.get("title") or e.get("description") or "")})
    return out


PRIORITIES = ("blocker", "critical", "major", "minor", "trivial", "none")


def issue_fields(title, tpl, object_ids, type_uuid=None, now=None):
    """The `fields` JSON of a new issue: title, the stamp, the linked objects, and the stamp template's defaults
    (assignee, priority, tags, watchers, issue type and deadline) where the template sets them."""
    f = {"title": {"value": title}, "stampAbbr": {"value": tpl["abbr"]},
         "selectionObjects": {"value": [{"name": "", "cad_id": 0, "entity_id": int(i)} for i in object_ids]}}
    if isinstance(tpl.get("color"), int) and not isinstance(tpl.get("color"), bool):
        f["stampColor"] = {"value": tpl["color"]}
    if tpl.get("priority") in PRIORITIES:
        f["priority"] = {"value": tpl["priority"]}
    if isinstance(tpl.get("tags"), list) and tpl["tags"]:
        f["tags"] = {"value": [str(t) for t in tpl["tags"]]}
    if is_email(tpl.get("assigned")):
        f["assignee"] = {"value": tpl["assigned"]}
    if isinstance(tpl.get("watchers"), list):
        w = [x for x in tpl["watchers"] if is_email(x)]
        if w:
            f["watchers"] = {"value": w}
    if type_uuid:
        f["customType"] = {"value": type_uuid}
    off = tpl.get("deadline_offset")
    if isinstance(off, dict) and off.get("units") == 0 and isinstance(off.get("value"), int) and off["value"] > 0:  # units 0 is taken to be days
        f["deadline"] = {"value": ((now or datetime.datetime.now(datetime.timezone.utc)) + datetime.timedelta(days=off["value"])).strftime("%Y-%m-%d %H:%M:%S")}
    return f


LINK_MAX = 5000             # most objects one new Revizto issue will be linked to
CSV_NAME = "revizto-objects.csv"   # the same file name the Download CSV button uses
CSV_MAX = 20 * 1024 * 1024         # Revizto accepts attachments up to 38 MB; this is a safety limit on what the page may send


COMMENT_MAX = 20000  # characters allowed in the text comment the page may send


def post_comment(conn, project_id, issue_uuid, reporter, kind, text=None, file_bytes=None, filename=None, content_type=None):
    """Add one comment to the issue (POST /v5/comment/add): kind "text" with `text`, kind "file" with `file_bytes` as revizto-objects.csv
    (or `filename`), or kind "markup" with `file_bytes` as a picture (the image shown in the issue's comments).
    Returns None when it worked, otherwise a short reason."""
    cid, now = str(uuid.uuid4()), datetime.datetime.now(datetime.timezone.utc)
    comment = {"type": kind, "uuid": cid, "reporter": reporter, "created": now.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (now.microsecond // 1000), "internalProperties": ""}
    files = None
    if kind == "text":
        comment["text"] = text
    elif kind == "markup":
        comment["markup"] = {}
        files = {"file_" + cid: (filename or "photo.jpg", file_bytes, content_type or "image/jpeg")}
    else:
        comment["rawFile"] = {}
        files = {"file_" + cid: (filename or CSV_NAME, file_bytes, content_type or "text/csv")}
    data = call(conn, "POST", "/v5/comment/add", form={"project_id": str(project_id), "issue_uuid": issue_uuid, "comments": json.dumps({cid: comment})}, files=files, ok=(0, 30))
    for item in (data if isinstance(data, list) else []):  # a 30 reply carries one result per comment
        if isinstance(item, dict) and item.get("result") not in (0, None):
            return "Revizto answered result %s." % item.get("result")
    return None


def post_comments(conn, project_id, issue_uuid, reporter, items):
    """Add several comments to an issue in one request. `items` is a list of dicts: {"kind": "text", "text": ...},
    {"kind": "markup", "bytes": ..., "filename": ..., "content_type": ...} or {"kind": "file", "bytes": ..., "filename": ..., "content_type": ...}.
    Returns a list of short reasons, one for each comment that Revizto did not accept (empty when everything worked). Raises ApiError when the request itself fails."""
    now = datetime.datetime.now(datetime.timezone.utc)
    created = now.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (now.microsecond // 1000)
    comments, files, labels = {}, {}, []
    for it in items:
        cid = str(uuid.uuid4())
        c = {"type": it["kind"], "uuid": cid, "reporter": reporter, "created": created, "internalProperties": ""}
        if it["kind"] == "text":
            c["text"] = it["text"]
            labels.append("the text comment")
        else:
            name = str(it.get("filename") or "file").replace("\r", "").replace("\n", "")
            c["markup" if it["kind"] == "markup" else "rawFile"] = {}
            files["file_" + cid] = (name, it["bytes"], it.get("content_type") or "application/octet-stream")
            labels.append(("the markup image " if it["kind"] == "markup" else "the file ") + name)
        comments[cid] = c
    if not comments:
        return []
    data = call(conn, "POST", "/v5/comment/add", form={"project_id": str(project_id), "issue_uuid": issue_uuid, "comments": json.dumps(comments)}, files=files or None, ok=(0, 30))
    problems = []
    replies = data if isinstance(data, list) else []
    for i, item in enumerate(replies):
        if isinstance(item, dict) and item.get("result") not in (0, None):
            problems.append("%s was not added (Revizto answered result %s)" % (labels[i] if len(replies) == len(labels) else "a comment", item.get("result")))
    return problems


def attach_csv(conn, project_id, issue_uuid, reporter, csv_text):
    """Add the object list to the issue as a file attachment. The bytes are exactly those of the Download CSV file."""
    return post_comment(conn, project_id, issue_uuid, reporter, "file", file_bytes=csv_text.encode("utf-8"))


def reporter_email(created, fields):
    """Fallback for the attachment's reporter: the issue's reporter or assignee as Revizto returned it, else the assignee we sent."""
    for source in (created if isinstance(created, dict) else {}, fields):
        for key in ("reporter", "assignee"):
            v = (source.get(key) or {}).get("value") if isinstance(source.get(key), dict) else None
            if is_email(v):
                return v
    return None


def create_issue(p):
    """Create one Revizto issue with the chosen stamp and link the given objects (entity_id = the object's Revizto ID)."""
    conn, project, title = p["conn"], p["project"], p["title"]
    tpl = next((t for t in stamp_templates(conn, project) if t["uuid"] == p["stamp"] and t["role"] != 2), None)
    if not tpl:
        raise ApiError("That stamp template was not found in this project.")
    if not tpl["abbr"]:
        raise ApiError("That stamp template has no stamp abbreviation, so an issue cannot be created from it.")
    warnings, type_uuid = [], None
    if tpl.get("type"):  # the template names its issue type; the new issue needs that type's UUID
        try:
            type_uuid = next((t["uuid"] for t in issue_types(conn, project) if t["name"].strip().lower() == str(tpl["type"]).strip().lower()), None)
        except ApiError as e:
            warnings.append("Could not look up the issue type (%s)." % e)
        else:
            if not type_uuid:
                warnings.append('The template\'s issue type "%s" was not found in this project, so the default type was used.' % tpl["type"])
    fields = issue_fields(title, tpl, p["object_ids"], type_uuid)
    issue_uuid = str(uuid.uuid4())
    created = call(conn, "POST", "/v5/issue/add", form={"project_id": str(p["project_id"]), "uuid": issue_uuid, "fields": json.dumps(fields)})
    issue_id = created.get("id") if isinstance(created, dict) else None  # the issue ID Revizto assigned on the server
    applied = {"type": tpl["type"] if type_uuid else None, "priority": (fields.get("priority") or {}).get("value"), "assignee": (fields.get("assignee") or {}).get("value"),
               "tags": (fields.get("tags") or {}).get("value"), "watchers": (fields.get("watchers") or {}).get("value"), "deadline": (fields.get("deadline") or {}).get("value")}
    attached = commented = False
    if p.get("csv") or p.get("comment_text"):  # the issue exists now; a problem with a comment must not hide that, so it is reported as a warning
        try:  # comments are added on behalf of the user who is signed in
            who = current_user_email(conn)
        except (ApiError, AuthRequired):  # the issue exists: a lost sign-in must not turn this into a failure (a retry would create a second issue)
            who = None
        who = who or reporter_email(created, fields)
        if not who:
            warnings.append("The comment and the CSV attachment could not be added because the email address of the signed-in user could not be read from Revizto.")
        else:
            def attempt(label, fn):
                try:
                    why = fn()
                except ApiError as e:
                    why = str(e)
                except AuthRequired:
                    why = "your Revizto sign-in ended"
                if why:
                    warnings.append("The issue was created, but the %s could not be added: %s" % (label, why))
                return not why
            if p.get("comment_text"):  # the text comes first, then the file
                commented = attempt("text comment", lambda: post_comment(conn, p["project_id"], issue_uuid, who, "text", text=p["comment_text"]))
            if p.get("csv"):
                attached = attempt("CSV attachment", lambda: attach_csv(conn, p["project_id"], issue_uuid, who, p["csv"]))
    return {"ok": True, "uuid": issue_uuid, "id": issue_id, "linked": len(p["object_ids"]), "stamp": tpl["abbr"], "applied": applied, "warnings": warnings, "attached": attached, "commented": commented}


def clean_issue_params(b, conn):
    """Check what the page sent for a new issue and turn it into what create_issue needs."""
    project, stamp = str(b.get("project", "")), str(b.get("stamp", ""))
    if len(project) != 36 or len(stamp) != 36:
        raise ApiError("Choose a project and a stamp first.")
    try:
        project_id = int(b.get("project_id"))
    except (TypeError, ValueError):
        project_id = 0
    if project_id <= 0:
        raise ApiError("This project's numeric ID is missing. Reload the project list and try again.")
    title = str(b.get("title", "")).strip()
    if not title or len(title) > 255:
        raise ApiError("Enter an issue title of 1 to 255 characters.")
    ids = []
    for x in (b.get("object_ids") or []):
        s = str(x).strip()
        if not re.fullmatch(r"-?[0-9]+", s):
            raise ApiError("Invalid object ID: %r (expected a whole number)." % s[:40])
        if not -2 ** 63 <= int(s) < 2 ** 63:  # Revizto's entity_id is a signed 64-bit integer
            raise ApiError("Object ID %s does not fit the signed 64-bit integer that Revizto's entity_id accepts." % s)
        if s not in ids:
            ids.append(s)
    if not ids:
        raise ApiError("There are no objects to link.")
    if len(ids) > LINK_MAX:
        raise ApiError("An issue can be linked to at most %d objects here (%d chosen). Narrow the selection." % (LINK_MAX, len(ids)))
    csv_text = b.get("csv")
    if csv_text is not None and (not isinstance(csv_text, str) or len(csv_text.encode("utf-8")) > CSV_MAX):
        raise ApiError("The CSV to attach is missing or too large.")
    note = b.get("comment_text")
    if note is not None and (not isinstance(note, str) or len(note) > COMMENT_MAX):
        raise ApiError("The comment text is missing or too long.")
    return {"conn": conn, "project": project, "project_id": project_id, "stamp": stamp, "title": title, "object_ids": ids, "csv": csv_text or None,
            "comment_text": (note or "").strip() or None}
