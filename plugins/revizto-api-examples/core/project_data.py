"""A project's scenes and models, Search Sets and property definitions, Revizto's processing status for them, and reading objects."""
from concurrent.futures import ThreadPoolExecutor

from .revizto_api import Cancelled, call

PAGE_LIMIT = 10000          # objects per API page (the API allows up to 50000)


def prop_map(item):
    out = {}
    for p in item.get("properties") or []:
        out[(p.get("categoryDisplayName"), p.get("displayName"))] = p.get("value")
    return out


def name_of(item):
    return str(prop_map(item).get(("Item", "Name")) or "")


def scenes_and_models(conn, project):
    d = call(conn, "POST", "/v5/project/%s/object-properties/get-scenes-and-models" % project,
             body={"propertyFilters": [{"category": "Item", "name": "Name"}], "options": {"reviztoIdFormat": "string"}}) or []
    scenes = []
    for s in d:
        models = [{"id": str(m.get("modelReviztoId")), "name": name_of(m) or "(model)", "synced": (m.get("lastSynced") or "")[:10]} for m in (s.get("models") or [])]
        scenes.append({"id": str(s.get("sceneReviztoId")), "name": name_of(s) or "(scene)", "synced": (s.get("lastSynced") or "")[:10], "models": models})
    return scenes


def search_sets(conn, project):
    out, cursor, seen = [], None, set()
    while True:
        params = {"limit": 200}
        if cursor:
            params["cursor"] = cursor
        d = call(conn, "GET", "/v5/project/%s/search-sets" % project, params) or {}
        out += d.get("entities") or []
        cursor = d.get("cursor")
        if not cursor or cursor in seen:
            break
        seen.add(cursor)
    res = []
    for e in out:
        if e.get("uuid") and e.get("nodeRole") in (1, 2):
            p = e.get("parentUuid")
            p = (p.get("uuid") if isinstance(p, dict) else p) or ""
            res.append({"uuid": e["uuid"], "title": e.get("title") or "(unnamed)", "role": e["nodeRole"], "parent": p})
    return res


def property_definitions(conn, project):
    d = call(conn, "GET", "/v5/project/%s/object-properties/get-all-properties" % project)
    seen, out = set(), []
    for p in (d if isinstance(d, list) else []):
        c, n = str(p.get("categoryDisplayName") or ""), str(p.get("displayName") or "")
        if c.strip() and n.strip() and (c, n) not in seen:   # trimming only tests for blank: the names stay as Revizto spells them, so lookups find them
            seen.add((c, n))
            out.append({"c": c, "n": n, "custom": 1 if p.get("isCustom") else 0, "t": p.get("valueType")})
    return out


def properties_status(conn, project):
    """How far Revizto is with processing the project's model and object properties after a sync (Get model and object properties status).
    Revizto may still be updating them for a while after the project looks synced, so reads made too early return old data.
    state: "ready" (both updates completed successfully), "updating", "error", or "none" (no completed update for the object properties).
    revision_ui is the revision number as the Revizto application shows it: the API counts from 0, the application from 1."""
    d = call(conn, "GET", "/v5/project/%s/object-properties/import-status" % project) or {}
    s, t = str(d.get("scenesAndModelsStatus") or ""), str(d.get("objectTreeStatus") or "")
    rev = d.get("revision")
    busy = ("UPDATING", "INTERRUPTED_NEW_REVISION")
    if s in busy or t in busy or (s == "SUCCESS" and t == "SUCCESS" and not d.get("completedAt")):
        state = "updating"
    elif "ERROR" in (s, t):
        state = "error"
    elif s == "SUCCESS" and t == "SUCCESS":
        state = "ready"
    else:
        state = "none"

    def pct(v):
        return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 100 else None

    return {"state": state, "revision_ui": rev + 1 if isinstance(rev, int) and not isinstance(rev, bool) and rev >= 0 else None,
            "scenes_status": s, "tree_status": t, "scenes_progress": pct(d.get("scenesAndModelsProgress")), "tree_progress": pct(d.get("objectTreeProgress")),
            "started_at": d.get("startedAt"), "completed_at": d.get("completedAt"), "interrupted": "INTERRUPTED_NEW_REVISION" in (s, t)}


def project_bundle(conn, project):
    with ThreadPoolExecutor(max_workers=3) as ex:
        a, b, c = ex.submit(scenes_and_models, conn, project), ex.submit(search_sets, conn, project), ex.submit(property_definitions, conn, project)
        return {"scenes": a.result(), "sets": b.result(), "props": c.result()}


def have(v):
    return v is not None and str(v).strip() != ""


def split_type(t):
    t = str(t or "")
    x = t.find(": ")
    y = -1 if x < 0 else t.find(": ", x + 2)
    cat = t if x < 0 else t[:x]
    fam = "" if x < 0 else (t[x + 2:] if y < 0 else t[x + 2:y])
    typ = "" if y < 0 else t[y + 2:]
    return cat, fam, typ


def read_pages(conn, project, scene, model, prop_filters, node_filters, cancel, on_page=None, limit=PAGE_LIMIT):
    """Yield the items of every page of get-tree for one model (elements only)."""
    body = {"limit": limit, "propertyFilters": prop_filters, "elementsOnly": True, "options": {"reviztoIdFormat": "string"}}
    if scene:
        body["sceneReviztoId"] = int(scene)
    if model:
        body["modelReviztoId"] = int(model)
    if node_filters:
        body["nodeFilters"] = node_filters
    cursor, seen = None, set()
    while True:
        if cancel and cancel.is_set():
            raise Cancelled()
        page = call(conn, "POST", "/v5/project/%s/object-properties/get-tree" % project, body=dict(body, cursor=cursor) if cursor else body) or {}
        items = page.get("items") or []
        if on_page:
            on_page(len(items))
        yield items
        cursor = page.get("cursor")
        if not cursor or cursor in seen:
            return
        seen.add(cursor)
