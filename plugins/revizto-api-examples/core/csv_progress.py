"""What Issue Creator from CSV remembers about earlier runs, so an interrupted import can be continued without creating anything twice.

For each CSV file (identified by a fingerprint of its bytes, the project and the origin of issue) it keeps, for every row, how far it got:
"sending" (the request was about to go out or was sent, the answer is not known), "created", "created_warn" (the issue exists but a comment or file
is missing), or "failed" (Revizto refused it). It keeps the row number, the issue UUID and the issue number, never titles, comments or files.
The file is written in one step, so a crash cannot leave half of it behind.
"""
import hashlib
import json
import threading
import time

from . import config

NAME = "csv-issue-runs.json"
KEEP_DAYS = 90
KEEP_FILES = 50
_LOCK = threading.Lock()


def _path():
    return config.USER_DATA / NAME


def fingerprint(raw, project, origin):
    h = hashlib.sha256()
    h.update(raw)
    h.update(b"|" + str(project).encode() + b"|" + str(origin).encode())
    return h.hexdigest()


def _load():
    try:
        with open(_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {"version": 1, "files": {}}
    return data if isinstance(data, dict) and isinstance(data.get("files"), dict) else {"version": 1, "files": {}}


def _save(data):
    cutoff = time.time() - KEEP_DAYS * 86400
    files = {k: v for k, v in data["files"].items() if isinstance(v, dict) and v.get("updated", 0) >= cutoff}
    if len(files) > KEEP_FILES:
        files = dict(sorted(files.items(), key=lambda kv: kv[1].get("updated", 0), reverse=True)[:KEEP_FILES])
    data["files"] = files
    config.write_json(_path(), data)


def rows(fp):
    """{row number (int): {"state", "uuid", "number"}} remembered for this file."""
    with _LOCK:
        entry = _load()["files"].get(fp) or {}
    return {int(k): v for k, v in (entry.get("rows") or {}).items() if str(k).isdigit() and isinstance(v, dict)}


def mark(fp, project, origin, row, state, issue_uuid=None, number=None):
    with _LOCK:
        data = _load()
        entry = data["files"].setdefault(fp, {"project": project, "origin": origin, "rows": {}})
        entry["updated"] = time.time()
        entry["rows"][str(row)] = {"state": state, "uuid": issue_uuid, "number": number}
        _save(data)


def clear_row(fp, row):
    """Forget a row that was never sent (for example the run was refused before the request went out)."""
    with _LOCK:
        data = _load()
        entry = data["files"].get(fp)
        if entry and str(row) in (entry.get("rows") or {}):
            del entry["rows"][str(row)]
            _save(data)


def forget(fp):
    with _LOCK:
        data = _load()
        if data["files"].pop(fp, None) is not None:
            _save(data)
