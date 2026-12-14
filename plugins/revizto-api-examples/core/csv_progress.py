"""What Issue Creator from CSV remembers about earlier runs, so an interrupted import can be continued without creating anything twice.

For each CSV file (identified by a fingerprint of its bytes, the project and the origin of issue) it keeps, for every row, how far it got:
"sending" (the request was about to go out or was sent, the answer is not known), "created", "created_warn" (the issue exists but a comment or file
is missing), or "failed" (Revizto refused it). It keeps the row number, the issue UUID and the issue number, never titles, comments or files.
The file is written in one step, so a crash cannot leave half of it behind.
"""
import hashlib
import time

from . import config

NAME = "csv-issue-runs.json"
KEEP_DAYS = 90
STATES = ("sending", "created", "created_warn", "failed", "unknown")
_LOCK = config._LOCK   # the storage lock: a journal update (read, change, write) must not interleave with a change of storage location


def fingerprint(raw, project, origin):
    h = hashlib.sha256()
    h.update(raw)
    h.update(b"|" + str(project).encode() + b"|" + str(origin).encode())
    return h.hexdigest()


def _load():
    # A missing journal means nothing was imported yet. One that exists but cannot be read must stop the import: treating it as empty would let rows that
    # were already created be created again.
    try:
        data = config.client_read(NAME, {"version": 1, "files": {}})   # only a file that is missing gives this: a file holding null fails the check below
    except config.ConfigError as e:
        raise config.ConfigError("The saved import progress cannot be read, so no import can run: %s Fix or delete that file (%s), then try again." % (e, NAME))
    if not (isinstance(data, dict) and isinstance(data.get("files"), dict)):
        raise config.ConfigError("The saved import progress (%s) is not in the expected format, so no import can run. Fix or delete that file, then try again." % NAME)
    for entry in data["files"].values():   # every file record and row record is checked: one that is silently dropped would let its row be created again
        if (not isinstance(entry, dict) or not isinstance(entry.get("rows"), dict) or not isinstance(entry.get("updated"), (int, float))
                or isinstance(entry.get("updated"), bool) or not 0 <= entry["updated"] < float("inf")):
            raise config.ConfigError("The saved import progress (%s) contains an invalid file record, so no import can run. Fix or delete that file, then try again." % NAME)
        for row, record in entry["rows"].items():
            if not str(row).isdigit() or not isinstance(record, dict) or record.get("state") not in STATES:
                raise config.ConfigError("The saved import progress (%s) contains an invalid row record, so no import can run. Fix or delete that file, then try again." % NAME)
    return data


def _save(data):
    cutoff = time.time() - KEEP_DAYS * 86400
    files = {k: v for k, v in data["files"].items() if isinstance(v, dict) and v.get("updated", 0) >= cutoff}
    data["files"] = files
    config.client_write(NAME, data)   # in memory only when the user chose not to save client data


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
