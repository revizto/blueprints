"""Issue Creator from CSV: reading a CSV file, checking every row and turning it into Revizto issues.

Everything here is plain functions on plain data: no network and no web server. The tool (tools/issue_creator_from_csv.py) gets the project's
stamps, issue types, statuses and sheets from Revizto and passes them in as `lookups`, so all of this can be tested without Revizto.

One import creates one origin of issue: "none" (no position), "2d" (a position on a sheet) or "3d" (coordinates in the model).
"""
import csv
import datetime
import io
import math
import os
import re
import stat
from pathlib import Path

from . import config
from .issues import PRIORITIES
from .revizto_api import ApiError

MAX_ISSUES = 1000              # rows with anything filled in, in one file
STANDARD_TYPE = "Standard issue"   # the type used when a row has a status but no issue type
MAX_PARSED_ROWS = 10000        # all rows read from the file, including the pre-filled rows of a 2D template that stay empty
MAX_CSV_BYTES = 5 * 1024 * 1024
MAX_FILE = 38 * 1024 * 1024    # Revizto accepts files up to 38 MB
MAX_ROW_FILES = 100 * 1024 * 1024
MAX_FOLDER_FILES = 200000
COMMENT_MAX = 20000
FEET_PER_METER = 3.28084
csv.field_size_limit(MAX_CSV_BYTES)

ORIGINS = ("none", "2d", "3d")
# "origin" is the internal name for the issue origin; "none" (origin None) is kept as its id in the template code
ORIGIN_NAMES = {"none": "None", "2d": "2D", "3d": "3D"}
SEPARATORS = {"comma": ",", "semicolon": ";", "tab": "\t"}

COMMON = ["Issue Title", "Stamp", "Issue type", "Status", "Priority", "Assignee", "Reporter", "Deadline", "Tags", "Watchers", "Public", "Comment", "Image file", "Attachment files"]
SHEET_COLUMNS = ["Sheet path", "Sheet number", "Sheet title"]
SHEET_UUID = "Sheet UUID (do not edit)"
TEMPLATE_COLUMN = "Template (do not edit)"
X2D, Y2D = "X (0 to 1 from left)", "Y (0 to 1 from bottom)"
IMAGE_EXT = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
BLOCKED_EXT = {".exe", ".dmg"}
NONE = "[none]"
_BEFORE_TEMPLATE = "RACSV1"


def norm(s):
    """Capitals and spaces do not matter when names are compared."""
    return re.sub(r"\s+", "", str(s or "")).lower()


# ------------------------------------------------------------------ the columns of each template
def coord_headers(origin, unit):
    if origin == "3d":
        u = "ft" if unit == "feet" else "m"
        return ["X (%s)" % u, "Y (%s)" % u, "Z (%s)" % u]
    if origin == "2d":
        return [X2D, Y2D]
    return []


def headers(origin, unit):
    h = [TEMPLATE_COLUMN]   # the "do not edit" columns come first so they are not forgotten when rows are copied or added
    if origin == "2d":
        h += [SHEET_UUID] + SHEET_COLUMNS
    return h + COMMON + coord_headers(origin, unit)


def template_code(project, origin):
    return "%s|%s|%s" % (_BEFORE_TEMPLATE, project, origin)


# ------------------------------------------------------------------ writing CSV (templates and reports)
_NUMBER_CELL = re.compile(r"[+-]?(\d+([.,]\d*)?|[.,]\d+)")


def protect(cell):
    """A text cell that starts with = + - @ would be run as a formula by Excel: a leading apostrophe stops that. Numbers are left alone."""
    s = str(cell)
    if s and s[0] in "=+-@\t\r" and not _NUMBER_CELL.fullmatch(s.strip()):
        return "'" + s
    return s


def unprotect(cell):
    """Undo protect() on a file that was written by this tool and is being read back."""
    return cell[1:] if len(cell) > 1 and cell[0] == "'" and cell[1] in "=+-@\t\r" else cell


def write_csv(rows, delimiter):
    """The text of a CSV file for Excel: UTF-8 with a BOM, CRLF line ends, minimal quoting."""
    out = io.StringIO(newline="")
    w = csv.writer(out, delimiter=delimiter, lineterminator="\r\n")
    for r in rows:
        w.writerow([protect(c) for c in r])
    return "\ufeff" + out.getvalue()


def make_template(origin, unit, separator, project, sheets=None):
    """The template CSV for one project and origin: the header and, for 2D, one row for every sheet. None and 3D get one empty row that carries
    the template code, so a file of new rows still shows which project it was made for."""
    h = headers(origin, unit)
    code, rows = template_code(project, origin), []
    if origin == "2d":
        for s in sheets or []:
            row = [""] * len(h)
            row[h.index(SHEET_COLUMNS[0])], row[h.index(SHEET_COLUMNS[1])], row[h.index(SHEET_COLUMNS[2])] = " / ".join(s["path"]), s["number"], s["title"]
            row[h.index(SHEET_UUID)], row[h.index(TEMPLATE_COLUMN)] = s["uuid"], code
            rows.append(row)
    else:
        row = [""] * len(h)
        row[h.index(TEMPLATE_COLUMN)] = code
        rows.append(row)
    return write_csv([h] + rows, SEPARATORS[separator])


# ------------------------------------------------------------------ reading CSV
def _delimiter(text):
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    for d in (",", ";", "\t"):   # the delimiter that makes the header row contain the Issue Title column
        try:
            cells = next(csv.reader([first], delimiter=d), [])
        except csv.Error:
            continue
        if "issuetitle" in {norm(c) for c in cells}:
            return d
    return max((",", ";", "\t"), key=lambda d: first.count(d)) if first else ","


def read_csv(raw):
    """(delimiter, header cells, data rows) from the bytes of a CSV file."""
    if len(raw) > MAX_CSV_BYTES:
        raise ApiError("That file is larger than %d MB, which is the limit for one CSV." % (MAX_CSV_BYTES // 1048576))
    if b"\x00" in raw:
        raise ApiError("That does not look like a CSV text file.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")   # a file saved by Excel without the UTF-8 option
    delim = _delimiter(text)
    rows = []
    try:
        for r in csv.reader(io.StringIO(text, newline=""), delimiter=delim):
            rows.append(r)
            if len(rows) > MAX_PARSED_ROWS + 1:
                raise ApiError("That file has more than %d rows. Split it into smaller files." % MAX_PARSED_ROWS)
    except csv.Error as e:
        raise ApiError("That file could not be read as a CSV (%s)." % e)
    if not rows or not any(c.strip() for c in rows[0]):
        raise ApiError("The first row of the file must be the column names. Start from the downloaded template.")
    return delim, [c.strip() for c in rows[0]], rows[1:]


# ------------------------------------------------------------------ cell values
def parse_number(s):
    """A number from a cell. A dot is the decimal mark; a single comma is accepted as one (12,5). Raises ValueError with a reason."""
    s = str(s).strip()
    if not s:
        raise ValueError("is empty")
    if "," in s and "." in s:
        raise ValueError("has both a comma and a dot: remove the thousands separators")
    if s.count(",") > 1:
        raise ValueError("has several commas: remove the thousands separators")
    if "," in s:
        whole, frac = s.split(",")
        if len(frac) == 3 and whole.lstrip("+-") not in ("", "0"):
            raise ValueError("(%s) could mean %s or %s: write it with a dot as the decimal mark and no thousands separators" % (s, whole + "." + frac, whole + frac))
        s = whole + "." + frac
    if not re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)", s):
        raise ValueError("is not a number")
    v = float(s)
    if not math.isfinite(v) or abs(v) > 1e9:
        raise ValueError("is out of range")
    return v


def parse_deadline(s):
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})(?:[ T](\d{1,2}:\d{2}))?", s.strip())
    if not m:
        raise ValueError("must look like 2026-12-31 or 2026-12-31 17:30")
    try:
        d = datetime.datetime.strptime(m.group(1) + " " + (m.group(2) or "00:00"), "%Y-%m-%d %H:%M")
    except ValueError:
        raise ValueError("is not a real date and time")
    return d.strftime("%Y-%m-%d %H:%M:%S")


def parse_bool(s):
    v = s.strip().lower()
    if v in ("yes", "y", "true", "1"):
        return True
    if v in ("no", "n", "false", "0"):
        return False
    raise ValueError("must be Yes or No")


_EMAIL = re.compile(r"[^@\s,;|]+@[^@\s,;|]+\.[^@\s,;|]+")


def is_email(s):
    return bool(_EMAIL.fullmatch(s)) and len(s) <= 255


def split_list(s):
    seen, out = set(), []
    for part in str(s).split("|"):
        p = part.strip()
        if p and p.lower() not in seen:
            seen.add(p.lower())
            out.append(p)
    return out


def bcf_position(x, y, z, camera):
    """The positionPropertiesBcf of a 3D issue, in Revizto's own X, Y, Z (feet): the camera sits `camera` feet above the point and looks straight down."""
    return {"absoluteTargetPosition": {"x": x, "y": y, "z": z},
            "absoluteCameraPosition": {"x": x, "y": y, "z": z + camera},
            "absoluteCameraForward": {"x": 0, "y": 0, "z": -1}}


def sheet_fields(sheet_uuid, x, y):
    """The fields of a 2D issue: the sheet, with the marker and the view centred on (x, y) as a share of the sheet, and the stamp shown on the sheet."""
    return {"sheet": {"value": {"uuid": sheet_uuid, "viewCenter": {"x": x, "y": y}, "viewMarker": {"x": x, "y": y}, "viewScale": 1.0, "aspect": 1.0}},
            "stampScale": {"value": 0.75},
            "pin": {"value": {"index": 0, "scale": 0.75, "visibility": True}}}


# ------------------------------------------------------------------ files named in the CSV
def _is_link(p):
    try:
        if os.path.islink(p):
            return True
        attrs = getattr(os.stat(p, follow_symlinks=False), "st_file_attributes", 0)
        return bool(attrs & 0x400)   # FILE_ATTRIBUTE_REPARSE_POINT: a Windows junction or another reparse point
    except OSError:
        return True


class FileIndex:
    """The files under the Pictures and Attachments Folder that a CSV may name. Built by walking the folder once, so a path from the CSV is only ever compared with
    files that really exist there; shortcuts, junctions and the program's own folder are left out."""

    def __init__(self, folder):
        raw = str(folder or "").strip().strip('"').strip()
        if not raw:
            raise ApiError("Enter the Pictures and Attachments Folder first.")
        try:
            root = Path(raw).expanduser()
            if not root.is_absolute():
                raise ApiError("The Pictures and Attachments Folder must be a full path, for example C:\\Migration\\Files.")
            root = root.resolve(strict=True)
        except (OSError, RuntimeError):
            raise ApiError("The Pictures and Attachments Folder was not found.")
        if not root.is_dir():
            raise ApiError("The Pictures and Attachments Folder is not a folder.")
        blocked = {os.path.normcase(os.path.realpath(p)) for p in (config.ROOT, config.USER_DATA, config.client_dir()) if p}
        if any(os.path.normcase(str(root)) == b or os.path.normcase(str(root)).startswith(b + os.sep) for b in blocked):
            raise ApiError("The Pictures and Attachments Folder cannot be inside this program's own folder or the folder where it saves its data.")
        self.root = root
        self.entries = {}
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            dirnames[:] = [d for d in dirnames if not _is_link(os.path.join(dirpath, d)) and os.path.normcase(os.path.realpath(os.path.join(dirpath, d))) not in blocked]
            for name in filenames:
                p = os.path.join(dirpath, name)
                if _is_link(p):
                    continue
                self.entries[os.path.normcase(os.path.relpath(p, root))] = p
                if len(self.entries) > MAX_FOLDER_FILES:
                    raise ApiError("The Pictures and Attachments Folder holds more than %d files. Choose a smaller folder." % MAX_FOLDER_FILES)

    def find(self, raw):
        """(path, size) of the file a CSV cell names, or raises ValueError saying why it cannot be used."""
        raw = raw.strip().strip('"').strip()
        if raw.startswith(("\\\\", "//")) or re.match(r"[A-Za-z][A-Za-z0-9+.-]+://", raw):
            raise ValueError("network paths and web addresses are not allowed")
        norm_path = os.path.normpath(raw.replace("\\", os.sep).replace("/", os.sep))
        if os.path.isabs(norm_path) or re.match(r"[A-Za-z]:", raw):
            try:
                rel = os.path.relpath(norm_path, self.root)
            except ValueError:
                raise ValueError("is not inside the Pictures and Attachments Folder")
        else:
            rel = norm_path
        if rel == "." or rel == ".." or rel.startswith(".." + os.sep) or os.path.isabs(rel):
            raise ValueError("is not inside the Pictures and Attachments Folder")
        path = self.entries.get(os.path.normcase(rel))
        if not path:
            raise ValueError("was not found in the Pictures and Attachments Folder")
        try:
            return path, os.stat(path).st_size
        except OSError:
            raise ValueError("cannot be read")


def _signature_ok(path, ext):
    try:
        with open(path, "rb") as f:
            head = f.read(8)
    except OSError:
        return False
    return head.startswith(b"\x89PNG\r\n\x1a\n") if ext == ".png" else head.startswith(b"\xff\xd8\xff")


def check_file(index, raw, image):
    """{"path", "size", "name", "type"} for a file named in the CSV, or raises ValueError. Images must be png or jpg with a matching start."""
    path, size = index.find(raw)
    ext = os.path.splitext(path)[1].lower()
    if image and ext not in IMAGE_EXT:
        raise ValueError("must be a .png, .jpg or .jpeg picture")
    if not image and ext in BLOCKED_EXT:
        raise ValueError("%s files are not allowed" % ext)
    if size > MAX_FILE:
        raise ValueError("is larger than 38 MB")
    if size == 0:
        raise ValueError("is empty")
    if image and not _signature_ok(path, ext):
        raise ValueError("is not really a %s picture" % ext.lstrip(".").upper())
    try:
        st = os.stat(path)
        mtime = st.st_mtime_ns
    except OSError:
        raise ValueError("cannot be read")
    return {"path": path, "size": size, "name": os.path.basename(path), "type": IMAGE_EXT.get(ext, "application/octet-stream"),
            "root": str(index.root), "mtime": mtime, "ident": [st.st_dev, st.st_ino]}


def verify_file(a):
    """Raises OSError unless the file is still exactly what the preview approved: a regular file at the same place inside the approved folder,
    reached without passing a link or junction, with the same size and modification time."""
    root, path = os.path.normcase(os.path.normpath(a["root"])), os.path.normcase(os.path.normpath(a["path"]))
    try:
        inside = path != root and os.path.commonpath([root, path]) == root   # also right for a drive root such as D:\
    except ValueError:   # another drive
        inside = False
    if not inside or os.path.normcase(os.path.realpath(a["path"])) != path:
        raise OSError("moved")
    d = os.path.dirname(a["path"])
    while os.path.normcase(d) != root:   # every folder between the approved folder and the file
        if _is_link(d):
            raise OSError("redirected")
        parent = os.path.dirname(d)
        if parent == d:
            raise OSError("outside")
        d = parent
    st = os.stat(a["path"], follow_symlinks=False)
    if _is_link(a["path"]) or not stat.S_ISREG(st.st_mode) or st.st_size != a["size"] or st.st_mtime_ns != a["mtime"]:
        raise OSError("changed")


# ------------------------------------------------------------------ checking the rows
def _find_one(items, key, value):
    hits = [i for i in items if norm(key(i)) == norm(value)]
    return hits


def _sheet_path(s):
    return " / ".join(s["path"])


def _resolve_sheet(cells, sheets):
    """(sheet, warning) for a 2D row, or raises ValueError. The UUID wins; the path, number and title are used when it is blank."""
    uid = cells.get(SHEET_UUID, "").strip().lower()
    names = (cells.get("Sheet path", ""), cells.get("Sheet number", ""), cells.get("Sheet title", ""))
    if uid:
        sheet = next((s for s in sheets if s["uuid"].lower() == uid), None)
        if not sheet:
            raise ValueError("The sheet was not found in this project (it may have been deleted). Download a new template.")
        if any(names) and (norm(_sheet_path(sheet)), norm(sheet["number"]), norm(sheet["title"])) != tuple(norm(n) for n in names):
            return sheet, "The sheet was renamed or moved since the template was downloaded; it is now \"%s\"." % sheet["title"]
        return sheet, None
    if not any(names):
        raise ValueError("Sheet path, number and title are missing.")
    hits = [s for s in sheets if (norm(_sheet_path(s)), norm(s["number"]), norm(s["title"])) == tuple(norm(n) for n in names)]
    if not hits:
        raise ValueError("No sheet in this project has that path, number and title.")
    if len(hits) > 1:
        raise ValueError("More than one sheet has that path, number and title.")
    return hits[0], None


def _default_deadline(tpl, now):
    off = tpl.get("deadline_offset")
    if isinstance(off, dict) and off.get("units") == 0 and isinstance(off.get("value"), int) and off["value"] > 0:   # units 0 is taken to be days
        return (now + datetime.timedelta(days=off["value"])).strftime("%Y-%m-%d %H:%M:%S")
    return None


def _check_row(n, cells, ctx):
    """One entry of the import plan for a data row (`cells` maps column name to text)."""
    origin, lk = ctx["origin"], ctx["lookups"]
    e = {"row": n, "state": "ok", "title": cells.get("Issue Title", "").strip(), "errors": [], "warnings": [], "fields": {}, "comment": None,
         "image": None, "attachments": [], "reporter": None, "resolved": {}}
    err, warn, f = e["errors"].append, e["warnings"].append, e["fields"]
    title = e["title"]
    if len(title) > 255:
        err("The title is longer than 255 characters (%d)." % len(title))
    elif title:   # a blank title is allowed: nothing is sent and Revizto decides
        f["title"] = {"value": title}

    # stamp, then the stamp's defaults
    tpl = None
    stamp = cells.get("Stamp", "").strip()
    if stamp:
        hits = [t for t in lk["stamps"] if t.get("role") != 2 and t.get("abbr") and norm(t["abbr"]) == norm(stamp)]
        if not hits:
            err("The stamp \"%s\" was not found in this project." % stamp)
        elif len(hits) > 1:
            err("More than one stamp template has the abbreviation \"%s\"." % stamp)
        else:
            tpl = hits[0]
            f["stampAbbr"] = {"value": tpl["abbr"]}
            e["resolved"]["Stamp"] = tpl["abbr"]
            if isinstance(tpl.get("color"), int) and not isinstance(tpl.get("color"), bool):
                f["stampColor"] = {"value": tpl["color"]}
            else:
                warn("The stamp template has no colour Revizto's API could read, so the stamp has no colour.")

    def raw(col):
        return cells.get(col, "").strip()

    def explicit(col):
        """(use the cell?, value): a value to use, NONE to send nothing, or blank to use the stamp default."""
        v = raw(col)
        return (None, None) if not v else ("none", None) if v.lower() == NONE else ("value", v)

    # issue type
    type_obj, v = None, raw("Issue type")
    if v:
        hits = _find_one(lk["types"], lambda t: t["name"], v)
        if not hits:
            err("The issue type \"%s\" was not found in this project." % v)
        elif len(hits) > 1:
            err("More than one issue type is called \"%s\"." % v)
        else:
            type_obj = hits[0]
    elif tpl and tpl.get("type"):
        hits = _find_one(lk["types"], lambda t: t["name"], tpl["type"])
        if len(hits) == 1:
            type_obj = hits[0]
        else:
            warn("The stamp template's issue type \"%s\" was not found in this project, so the default type was used." % tpl["type"])
    if type_obj:
        f["customType"] = {"value": type_obj["uuid"]}
        e["resolved"]["Issue type"] = type_obj["name"]

    # status: it must belong to the workflow of the issue's type. Revizto flags an issue that has a status but no type, so with no type
    # (from the cell or the stamp) the project's "Standard issue" type is used.
    v = raw("Status")
    if v:
        if not type_obj:
            std = _find_one(lk["types"], lambda t: t["name"], STANDARD_TYPE)
            if len(std) == 1:
                type_obj = std[0]
                f["customType"] = {"value": type_obj["uuid"]}
                e["resolved"]["Issue type"] = type_obj["name"]
            else:
                err("A status needs an issue type, and no issue type is given. Fill in the Issue type, or add a type called \"%s\" to the project." % STANDARD_TYPE)
        owner = type_obj
        statuses = [(u, lk["statuses"][u]) for u in lk["workflows"].get(owner["workflow"], []) if u in lk["statuses"]] if owner else []
        if not owner:
            pass   # already reported above
        elif not statuses:
            err("The workflow for the status \"%s\" could not be found in this project." % v)
        else:
            hits = [(u, nm) for u, nm in statuses if norm(nm) == norm(v)]
            if not hits:
                err("The status \"%s\" is not in the workflow of the issue type \"%s\"." % (v, owner["name"]))
            elif len(hits) > 1:
                err("More than one status in the workflow is called \"%s\"." % v)
            else:
                f["customStatus"] = {"value": hits[0][0]}
                e["resolved"]["Status"] = hits[0][1]

    # priority, assignee, tags, watchers, deadline: the cell, [none], or the stamp's default
    use, v = explicit("Priority")
    if use == "value":
        if v.lower() not in PRIORITIES:
            err("The priority must be one of: %s." % ", ".join(PRIORITIES))
        else:
            f["priority"] = {"value": v.lower()}
    elif use is None and tpl and tpl.get("priority") in PRIORITIES:
        f["priority"] = {"value": tpl["priority"]}
    use, v = explicit("Assignee")
    if use == "value":
        if not is_email(v):
            err("The assignee must be an email address.")
        else:
            f["assignee"] = {"value": v}
    elif use is None and tpl and is_email(tpl.get("assigned") or ""):
        f["assignee"] = {"value": tpl["assigned"]}
    v = raw("Reporter")
    if v:
        if not is_email(v):
            err("The reporter must be an email address.")
        else:
            f["reporter"] = {"value": v}
            e["reporter"] = v
    use, v = explicit("Tags")
    if use == "value":
        f["tags"] = {"value": split_list(v)}
    elif use is None and tpl and isinstance(tpl.get("tags"), list) and tpl["tags"]:
        f["tags"] = {"value": [str(t) for t in tpl["tags"]]}
    use, v = explicit("Watchers")
    if use == "value":
        w = split_list(v)
        bad = [x for x in w if not is_email(x)]
        if bad:
            err("A watcher is not an email address: %s." % bad[0])
        elif w:
            f["watchers"] = {"value": w}
    elif use is None and tpl and isinstance(tpl.get("watchers"), list):
        w = [x for x in tpl["watchers"] if is_email(x)]
        if w:
            f["watchers"] = {"value": w}
    use, v = explicit("Deadline")
    if use == "value":
        try:
            f["deadline"] = {"value": parse_deadline(v)}
        except ValueError as ex:
            err("The deadline %s." % ex)
    elif use is None and tpl:
        d = _default_deadline(tpl, ctx["now"])
        if d:
            f["deadline"] = {"value": d}
    v = raw("Public")
    if v:
        try:
            f["visibility"] = {"value": 1 if parse_bool(v) else 0}
        except ValueError as ex:
            err("Public %s." % ex)
    for key, label in (("priority", "Priority"), ("assignee", "Assignee"), ("deadline", "Deadline")):
        if key in f:
            e["resolved"][label] = f[key]["value"]
    if "tags" in f:
        e["resolved"]["Tags"] = " | ".join(f["tags"]["value"])
    if "watchers" in f:
        e["resolved"]["Watchers"] = " | ".join(f["watchers"]["value"])
    if "visibility" in f:
        e["resolved"]["Public"] = "Yes" if f["visibility"]["value"] == 1 else "No"

    # position
    if origin == "3d":
        vals, unit = [], ctx["unit"]
        names = coord_headers("3d", unit)
        for col in names:
            try:
                vals.append(parse_number(cells.get(col, "")))
            except ValueError as ex:
                err("%s %s." % (col.split(" ")[0], ex))
        if len(vals) == 3:
            k = FEET_PER_METER if unit == "meters" else 1.0
            x, y, z = (a * k for a in vals)
            f["positionPropertiesBcf"] = bcf_position(x, y, z, ctx["camera_ft"])
            e["resolved"]["Position"] = "%g, %g, %g %s" % (vals[0], vals[1], vals[2], "m" if unit == "meters" else "ft")
    elif origin == "2d":
        try:
            sheet, note = _resolve_sheet(cells, lk["sheets"])
        except ValueError as ex:
            err(str(ex))
            sheet = None
        else:
            if note:
                warn(note)
        xy = []
        for col, nm in ((X2D, "X"), (Y2D, "Y")):
            v = raw(col)
            if not v:
                xy.append(None)
                continue
            try:
                val = parse_number(v)
            except ValueError as ex:
                err("%s %s." % (nm, ex))
                xy.append(None)
                continue
            if not 0 <= val <= 1:
                err("%s must be between 0 and 1." % nm)
            xy.append(val)
        defaulted = [nm for nm, v in zip("XY", xy) if v is None and not raw(X2D if nm == "X" else Y2D)]
        if defaulted:
            warn("%s not given: the sheet centre (0.5) is used." % (" and ".join(defaulted) + (" was" if len(defaulted) == 1 else " were")))
        if sheet and not e["errors"]:
            x, y = (0.5 if v is None else v for v in xy)
            f.update(sheet_fields(sheet["uuid"], x, y))
            e["resolved"]["Position"] = "%s (%g, %g)" % (sheet["number"] or sheet["title"], x, y)

    # comment, image and files
    c = cells.get("Comment", "").strip()
    if len(c) > COMMENT_MAX:
        err("The comment is longer than %d characters." % COMMENT_MAX)
    elif c:
        e["comment"] = c
    img, att = raw("Image file"), [p.strip() for p in raw("Attachment files").split("|") if p.strip()]
    if img or att:
        index = ctx["index"]()
        if index is None:
            err("This row names a file, so set the Pictures and Attachments Folder first.")
        else:
            total = 0
            if img:
                if "|" in img:
                    err("Image file: only one picture can be named.")
                else:
                    try:
                        e["image"] = check_file(index, img, True)
                        total += e["image"]["size"]
                    except ValueError as ex:
                        err("Image file \"%s\" %s." % (img, ex))
            for p in att:
                try:
                    a = check_file(index, p, False)
                    e["attachments"].append(a)
                    total += a["size"]
                except ValueError as ex:
                    err("Attachment \"%s\" %s." % (p, ex))
            if total > MAX_ROW_FILES:
                err("The files of this row add up to more than 100 MB.")
    if e["image"]:
        e["resolved"]["Image"] = e["image"]["name"]
    if e["attachments"]:
        e["resolved"]["Files"] = ", ".join(a["name"] for a in e["attachments"])
    if c:
        e["resolved"]["Comment"] = c if len(c) <= 60 else c[:57] + "..."
    e["state"] = "error" if e["errors"] else "warning" if e["warnings"] else "ok"
    return e


def build_plan(raw, project, origin, unit, camera_ft, lookups, folder, now=None):
    """Read and check a whole CSV file. Returns the plan: the header and delimiter of the file, one entry per row that has anything in it, and the files to upload.
    Raises ApiError when the file as a whole cannot be used (wrong columns, wrong project, too many rows)."""
    if origin not in ORIGINS:
        raise ApiError("Choose the issue origin: None, 2D or 3D.")
    delim, header, body = read_csv(raw)
    want = headers(origin, unit)
    keyed = {}
    for i, h in enumerate(header):
        k = norm(h)
        if k in keyed:
            raise ApiError("The column \"%s\" appears more than once." % h)
        keyed[k] = i
    if origin == "3d":   # a coordinate column in the other unit is a mistake worth naming
        other = "feet" if unit == "meters" else "meters"
        if norm(coord_headers("3d", other)[0]) in keyed and norm(coord_headers("3d", unit)[0]) not in keyed:
            raise ApiError("This file has its coordinates in %s but %s is chosen on the page. Choose %s, or download the template again." % (other, unit, other))
    tcol = keyed.get(norm(TEMPLATE_COLUMN))
    if tcol is not None:   # whose template is it? Say so first: a file for another origin also lacks this origin's columns
        codes = {r[tcol].strip() for r in body if len(r) > tcol and r[tcol].strip()}
        expected = template_code(project, origin)
        if codes and codes != {expected}:
            other = next(iter(codes - {expected}))
            parts = other.split("|")
            why = "another issue origin (%s)" % ORIGIN_NAMES.get(parts[2], parts[2]) if len(parts) == 3 and parts[1] == project else "another project or a different template"
            raise ApiError("This file was made for %s. Download a new template for the project and issue origin chosen on the page." % why)
    names = {}
    missing = []
    for col in want:
        if norm(col) in keyed:
            names[col] = keyed[norm(col)]
        elif col not in (SHEET_UUID, TEMPLATE_COLUMN) and col not in SHEET_COLUMNS:
            missing.append(col)
    if missing:
        raise ApiError("The file is missing the column%s %s. Start from the downloaded template." % ("s" if len(missing) > 1 else "", ", ".join("\"%s\"" % m for m in missing)))
    if TEMPLATE_COLUMN not in names:
        raise ApiError("The column \"%s\" is missing. Use the template you downloaded here and keep that column." % TEMPLATE_COLUMN)
    if origin == "2d" and SHEET_UUID not in names and not all(c in names for c in SHEET_COLUMNS):
        raise ApiError("A 2D file needs the sheet columns of the template (path, number and title, or the Sheet UUID).")
    extra = [h for h in header if norm(h) not in {norm(c) for c in want} and h]
    if not codes:
        raise ApiError("The file has no template code. Fill in the downloaded template, and keep its first column.")

    holder = {}

    def index():
        if "i" not in holder:
            holder["i"] = FileIndex(folder) if str(folder or "").strip() else None
        return holder["i"]

    ctx = {"origin": origin, "unit": unit, "camera_ft": camera_ft, "lookups": lookups, "index": index, "now": now or datetime.datetime.now(datetime.timezone.utc)}
    fill_cols = [c for c in want if c not in SHEET_COLUMNS and c not in (SHEET_UUID, TEMPLATE_COLUMN)]
    rows, skipped, titled = [], 0, 0
    for i, r in enumerate(body):
        n = i + 2   # the row number in Excel: the header is row 1
        if len(r) > len(header) and any(x.strip() for x in r[len(header):]):   # blank cells at the end are harmless; a value pushed past the last column is not
            raise ApiError("Row %d has more cells than the header. A value that contains the separator (for example a decimal comma) must be put in quotes." % n)
        cells = {c: (unprotect(r[j]) if j < len(r) else "") for c, j in names.items()}
        if not any(cells.get(c, "").strip() for c in fill_cols):
            skipped += 1
            continue
        titled += 1
        if titled > MAX_ISSUES:
            raise ApiError("That file has more than %d issues. Split it into files of at most %d." % (MAX_ISSUES, MAX_ISSUES))
        entry = _check_row(n, cells, ctx)
        entry["cells"] = [unprotect(c) for c in r]
        rows.append(entry)
    files = {}
    for e in rows:
        if e["state"] != "error":
            for a in ([e["image"]] if e["image"] else []) + e["attachments"]:
                files[a["path"]] = a
    counts = {"ok": 0, "warning": 0, "error": 0, "skipped": skipped}
    for e in rows:
        counts[e["state"]] += 1
    return {"delimiter": delim, "header": header, "rows": rows, "counts": counts, "files": sorted(files.values(), key=lambda a: a["path"]), "extra": extra}


# ------------------------------------------------------------------ the downloads after a run
RESULT_TEXT = {"created": "Created", "created_warn": "Created with a warning", "failed": "Failed", "unknown": "Unknown outcome: check Revizto"}


def report_rows(plan, results, which):
    """(header, rows) of the report CSV. `results` maps a row number to {"state", "number", "uuid", "message"}."""
    if which == "failed":
        out = []
        header = list(plan["header"])
        # a file made from an earlier failed-rows download already has an Error column: fill that one in rather than adding a second
        col = next((i for i, h in enumerate(header) if norm(h) == "error"), None)
        if col is None:
            header.append("Error")
            col = len(header) - 1
        for e in plan["rows"]:
            res = results.get(e["row"])
            if res and res["state"] in ("created", "created_warn", "unknown"):
                continue   # handled in an earlier run: never offered for a retry, whatever the file says now
            if e["state"] == "error":
                message = "; ".join(e["errors"])
            elif res and res["state"] == "failed":
                message = res.get("message") or "Failed"
            else:
                continue
            cells = list(e["cells"]) + [""] * (len(header) - len(e["cells"]))
            cells[col] = message
            out.append(cells)
        return header, out
    head = ["Row", "Issue Title", "Result", "Revizto issue number", "Issue UUID", "Message"]
    out = []
    for e in plan["rows"]:
        res = results.get(e["row"])
        if e["state"] == "error" and not (res and res["state"] in ("created", "created_warn", "unknown")):
            line = [e["row"], e["title"], "Not sent: error in the file", "", "", "; ".join(e["errors"])]
        elif res:
            line = [e["row"], e["title"], RESULT_TEXT.get(res["state"], res["state"]), res.get("number") or "", res.get("uuid") or "", res.get("message") or ""]
        else:
            line = [e["row"], e["title"], "Not created", "", "", ""]
        if which == "attention" and not (res and res["state"] in ("unknown", "created_warn")):
            continue
        out.append(line)
    return head, out
