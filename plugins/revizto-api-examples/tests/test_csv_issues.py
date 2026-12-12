"""Tests for Issue Creator from CSV. Standard library only. Nothing here talks to Revizto: the project's stamps, types, statuses and sheets are
made up, and the calls to Revizto are replaced by stand-ins.

Run from the tool's folder:   python -m unittest discover tests
"""
import sys
sys.dont_write_bytecode = True

import datetime
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["REVIZTO_API_EXAMPLES_DATA"] = tempfile.mkdtemp(prefix="revizto-api-examples-test-")   # always a fresh temporary folder, never saved data

import tools  # noqa: E402
from core import config, csv_issues as ci, csv_progress, issues, server  # noqa: E402
config.SAVING_SUPPORTED = True   # saving is offered on Windows only; the tests exercise it on every system
if not config.USER_DATA.is_relative_to(Path(tempfile.gettempdir()).resolve()):   # a test run deletes saved settings and client data: never the real ones
    raise SystemExit("The tests must run on a temporary data folder, not on %s" % config.USER_DATA)
from core.revizto_api import ApiError, AuthRequired, region_ids  # noqa: E402
from core.session import SESSION  # noqa: E402

tools.load_all()
from core import revizto_api  # noqa: E402
from tools import issue_creator_from_csv as tool  # noqa: E402

PROJECT = "11111111-2222-3333-4444-555555555555"
NOW = datetime.datetime(2026, 12, 1, 12, 0, tzinfo=datetime.timezone.utc)
STAMPS = [
    {"uuid": "s1", "title": "Quality", "role": 1, "parent": "", "abbr": "QA", "color": 3, "priority": "major", "tags": ["site"], "assigned": "a@example.com",
     "watchers": ["w@example.com", "not-an-email"], "type": "Clash", "deadline_offset": {"units": 0, "value": 3}},
    {"uuid": "s2", "title": "Safety", "role": 1, "parent": "", "abbr": "SF", "color": None, "priority": None, "tags": None, "assigned": None, "watchers": None, "type": None, "deadline_offset": None},
    {"uuid": "f1", "title": "A folder", "role": 2, "parent": "", "abbr": "", "color": None},
    {"uuid": "s3", "title": "Safety 2", "role": 1, "parent": "", "abbr": "sf", "color": 1, "priority": None, "tags": None, "assigned": None, "watchers": None, "type": None, "deadline_offset": None},
    {"uuid": "s4", "title": "Plain", "role": 1, "parent": "", "abbr": "PL", "color": 2, "priority": None, "tags": None, "assigned": None, "watchers": None, "type": None, "deadline_offset": None},
]
TYPES = [{"uuid": "t1", "name": "Clash", "workflow": "w1", "default": False}, {"uuid": "t2", "name": "Defect", "workflow": "w2", "default": True},
         {"uuid": "t3", "name": "Standard issue", "workflow": "w2", "default": False}]
SHEETS = [{"uuid": "U1", "path": ["Level 1"], "number": "A101", "title": "Plan"}, {"uuid": "U2", "path": ["Level 2"], "number": "A102", "title": "Plan"},
          {"uuid": "U3", "path": ["Level 2"], "number": "A102", "title": "Plan"}]
LOOKUPS = {"stamps": STAMPS, "types": TYPES, "statuses": {"st1": "Open", "st2": "Done", "st3": "In review"}, "workflows": {"w1": ["st1", "st2"], "w2": ["st1", "st3"]}, "sheets": SHEETS}


def csv_file(origin, rows, unit="feet", project=PROJECT, delimiter=",", drop=(), add=()):
    """The bytes of a filled-in template. `rows` are dicts of column name to text; the template code is added to every row."""
    head = [h for h in ci.headers(origin, unit) if h not in drop] + list(add)
    code = ci.template_code(project, origin)
    body = [[(code if h == ci.TEMPLATE_COLUMN else r.get(h, "")) for h in head] for r in rows]
    return ci.write_csv([head] + body, delimiter).encode("utf-8")


def plan(origin, rows, unit="feet", camera=3.0, folder=None, **kw):
    return ci.build_plan(csv_file(origin, rows, unit, **kw), PROJECT, origin, unit, camera, LOOKUPS, folder, NOW)


def entry(origin, row, **kw):
    return plan(origin, [row], **kw)["rows"][0]


class Reading(unittest.TestCase):
    def test_delimiters_encodings_and_quoted_line_breaks(self):
        for d in (",", ";", "\t"):
            p = plan("none", [{"Issue Title": "A, B; C"}, {"Issue Title": "Line one\nline two"}], delimiter=d)
            self.assertEqual(p["delimiter"], d)
            self.assertEqual([e["title"] for e in p["rows"]], ["A, B; C", "Line one\nline two"])
        head = ci.headers("none", "feet")
        cells = [""] * len(head)
        cells[head.index("Issue Title")], cells[head.index(ci.TEMPLATE_COLUMN)] = "Caf\xe9", ci.template_code(PROJECT, "none")
        raw = ("\r\n".join([";".join(head), ";".join(cells)]) + "\r\n").encode("cp1252")
        self.assertEqual(ci.build_plan(raw, PROJECT, "none", "feet", 3, LOOKUPS, None, NOW)["rows"][0]["title"], "Caf\xe9")

    def test_limits_and_bad_files(self):
        with self.assertRaises(ApiError):
            ci.read_csv(b"a" * (ci.MAX_CSV_BYTES + 1))
        with self.assertRaises(ApiError):
            ci.read_csv(b"Title\x00\r\n")
        with self.assertRaises(ApiError):
            ci.read_csv(b"\r\n\r\n")

    def test_the_issue_limit_counts_rows_with_a_title_only(self):
        old = ci.MAX_ISSUES
        ci.MAX_ISSUES = 2
        try:
            plan("none", [{"Issue Title": "a"}, {"Issue Title": "b"}, {}, {}])   # empty rows do not count
            with self.assertRaises(ApiError):
                plan("none", [{"Issue Title": "a"}, {"Issue Title": "b"}, {"Issue Title": "c"}])
        finally:
            ci.MAX_ISSUES = old

    def test_the_template_must_match_the_project_and_origin(self):
        with self.assertRaises(ApiError) as cm:
            plan("none", [{"Issue Title": "a"}], project="99999999-2222-3333-4444-555555555555")
        self.assertIn("another project", str(cm.exception))
        raw = csv_file("3d", [{"Issue Title": "a"}])
        with self.assertRaises(ApiError) as cm:
            ci.build_plan(raw, PROJECT, "none", "feet", 3, LOOKUPS, None, NOW)   # a 3D file given to the None choice
        self.assertIn("another issue origin (3D)", str(cm.exception))
        with self.assertRaises(ApiError):
            ci.build_plan(csv_file("none", [{"Issue Title": "a"}], drop=(ci.TEMPLATE_COLUMN,)), PROJECT, "none", "feet", 3, LOOKUPS, None, NOW)

    def test_missing_duplicate_and_extra_columns(self):
        with self.assertRaises(ApiError) as cm:
            plan("none", [{"Issue Title": "a"}], drop=("Priority", "Status"))
        self.assertIn("Priority", str(cm.exception))
        with self.assertRaises(ApiError):
            plan("none", [{"Issue Title": "a"}], add=("issue title",))   # the same name twice once capitals are ignored
        p = plan("none", [{"Issue Title": "a"}], add=("Colour",))
        self.assertEqual(p["extra"], ["Colour"])

    def test_headers_ignore_capitals_and_spaces(self):
        raw = csv_file("none", [{"Issue Title": "a"}]).replace(b"Issue type", b"  ISSUE   TYPE ")
        self.assertEqual(ci.build_plan(raw, PROJECT, "none", "feet", 3, LOOKUPS, None, NOW)["rows"][0]["state"], "ok")

    def test_a_coordinate_unit_that_differs_from_the_page_is_named(self):
        with self.assertRaises(ApiError) as cm:
            ci.build_plan(csv_file("3d", [{"Issue Title": "a", "X (m)": "1"}], unit="meters"), PROJECT, "3d", "feet", 3, LOOKUPS, None, NOW)
        self.assertIn("meters", str(cm.exception))


class Values(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(ci.parse_number("12.5"), 12.5)
        self.assertEqual(ci.parse_number("12,5"), 12.5)
        self.assertEqual(ci.parse_number(" -3 "), -3)
        self.assertEqual(ci.parse_number("0,125"), 0.125)
        for bad in ("", "abc", "nan", "inf", "1,234", "1.234,5", "1,2,3", "1e5", "--1"):
            with self.assertRaises(ValueError, msg=bad):
                ci.parse_number(bad)

    def test_deadlines_and_yes_no(self):
        self.assertEqual(ci.parse_deadline("2026-12-31"), "2026-12-31 00:00:00")
        self.assertEqual(ci.parse_deadline("2026-12-31 7:05"), "2026-12-31 07:05:00")
        for bad in ("31/12/2026", "2026-02-30", "2026-12-31 25:00", ""):
            with self.assertRaises(ValueError, msg=bad):
                ci.parse_deadline(bad)
        self.assertTrue(ci.parse_bool("Yes"))
        self.assertFalse(ci.parse_bool("0"))
        with self.assertRaises(ValueError):
            ci.parse_bool("maybe")

    def test_lists_drop_blanks_and_repeats(self):
        self.assertEqual(ci.split_list(" a | b ||A|c"), ["a", "b", "c"])

    def test_formula_protection_leaves_numbers_alone(self):
        self.assertEqual(ci.protect("=SUM(A1)"), "'=SUM(A1)")
        self.assertEqual(ci.protect("-5"), "-5")
        self.assertEqual(ci.protect("-x"), "'-x")
        self.assertEqual(ci.protect("plain"), "plain")
        self.assertEqual(ci.unprotect("'=SUM(A1)"), "=SUM(A1)")
        self.assertEqual(ci.unprotect("'quoted"), "'quoted")
        text = ci.write_csv([["a", "b"], ["=1+1", "-2.5"]], ",")
        self.assertTrue(text.startswith("﻿"))
        self.assertIn("\r\n", text)
        self.assertIn("'=1+1,-2.5", text)

    def test_a_protected_cell_comes_back_unchanged(self):
        head = ci.headers("none", "feet")
        cells = [""] * len(head)
        cells[head.index("Issue Title")], cells[head.index(ci.TEMPLATE_COLUMN)] = "=bold", ci.template_code(PROJECT, "none")
        raw = ci.write_csv([head, cells], ",").encode("utf-8")
        self.assertEqual(ci.build_plan(raw, PROJECT, "none", "feet", 3, LOOKUPS, None, NOW)["rows"][0]["title"], "=bold")


class NoOriginRows(unittest.TestCase):
    def test_a_plain_row_sends_only_what_was_given(self):
        e = entry("none", {"Issue Title": "Door"})
        self.assertEqual(e["state"], "ok")
        self.assertEqual(e["fields"], {"title": {"value": "Door"}})

    def test_a_stamp_fills_the_blank_cells_with_its_defaults(self):
        f = entry("none", {"Issue Title": "Door", "Stamp": " qa "})["fields"]
        self.assertEqual(f["stampAbbr"]["value"], "QA")
        self.assertEqual(f["stampColor"]["value"], 3)
        self.assertEqual(f["priority"]["value"], "major")
        self.assertEqual(f["assignee"]["value"], "a@example.com")
        self.assertEqual(f["tags"]["value"], ["site"])
        self.assertEqual(f["watchers"]["value"], ["w@example.com"])
        self.assertEqual(f["customType"]["value"], "t1")
        self.assertEqual(f["deadline"]["value"], "2026-12-04 12:00:00")

    def test_cells_override_the_stamp_and_none_clears_a_default(self):
        f = entry("none", {"Issue Title": "Door", "Stamp": "QA", "Priority": "Minor", "Assignee": "[none]", "Tags": "x|y", "Watchers": "[None]", "Deadline": "2027-01-02"})["fields"]
        self.assertEqual(f["priority"]["value"], "minor")
        self.assertNotIn("assignee", f)
        self.assertEqual(f["tags"]["value"], ["x", "y"])
        self.assertNotIn("watchers", f)
        self.assertEqual(f["deadline"]["value"], "2027-01-02 00:00:00")

    def test_stamp_errors(self):
        self.assertIn("not found", entry("none", {"Issue Title": "a", "Stamp": "ZZ"})["errors"][0])
        self.assertIn("More than one", entry("none", {"Issue Title": "a", "Stamp": "SF"})["errors"][0])   # SF and sf
        e = entry("none", {"Issue Title": "a", "Stamp": "PL"})
        self.assertEqual(e["state"], "ok")   # a stamp with no defaults is fine
        self.assertNotIn("customType", e["fields"])

    def test_issue_type_and_status(self):
        f = entry("none", {"Issue Title": "a", "Issue type": "defect", "Status": "In Review"})["fields"]
        self.assertEqual((f["customType"]["value"], f["customStatus"]["value"]), ("t2", "st3"))
        self.assertIn("not found", entry("none", {"Issue Title": "a", "Issue type": "Nope"})["errors"][0])
        self.assertIn("not in the workflow", entry("none", {"Issue Title": "a", "Issue type": "Defect", "Status": "Done"})["errors"][0])
        e = entry("none", {"Issue Title": "a", "Status": "in review"})   # no type: "Standard issue" is used and sent
        self.assertEqual((e["fields"]["customStatus"]["value"], e["fields"]["customType"]["value"]), ("st3", "t3"))
        e = entry("none", {"Issue Title": "a", "Status": "Open"})   # no type and no status: nothing about types is sent
        self.assertEqual(e["fields"]["customType"]["value"], "t3")
        self.assertNotIn("customType", entry("none", {"Issue Title": "a"})["fields"])
        lk = dict(LOOKUPS, types=[t for t in TYPES if t["uuid"] != "t3"])   # a project without a Standard issue type
        raw = csv_file("none", [{"Issue Title": "a", "Status": "Open"}])
        e = ci.build_plan(raw, PROJECT, "none", "feet", 3, lk, None, NOW)["rows"][0]
        self.assertEqual(e["state"], "error")
        self.assertIn("Standard issue", e["errors"][0])
        e = entry("none", {"Issue Title": "a", "Stamp": "QA", "Status": "Done"})   # the stamp's type (Clash) decides
        self.assertEqual(e["fields"]["customStatus"]["value"], "st2")

    def test_a_stamp_type_that_does_not_exist_is_a_warning(self):
        stamps = [dict(STAMPS[0], type="Vanished")]
        lk = dict(LOOKUPS, stamps=stamps)
        raw = csv_file("none", [{"Issue Title": "a", "Stamp": "QA"}])
        e = ci.build_plan(raw, PROJECT, "none", "feet", 3, lk, None, NOW)["rows"][0]
        self.assertEqual(e["state"], "warning")
        self.assertNotIn("customType", e["fields"])

    def test_other_cell_errors(self):
        for cell, text in (({"Priority": "urgent"}, "priority"), ({"Assignee": "nobody"}, "assignee"), ({"Reporter": "x"}, "reporter"), ({"Watchers": "a@b.co|zzz"}, "watcher"),
                           ({"Deadline": "soon"}, "deadline"), ({"Public": "maybe"}, "Public")):
            e = entry("none", dict({"Issue Title": "a"}, **cell))
            self.assertEqual(e["state"], "error", cell)
            self.assertIn(text, e["errors"][0], cell)
        self.assertEqual(entry("none", {"Issue Title": "a" * 256})["state"], "error")
        self.assertEqual(entry("none", {"Issue Title": "a" * 255})["state"], "ok")

    def test_public_and_reporter_are_sent(self):
        e = entry("none", {"Issue Title": "a", "Public": "No", "Reporter": "r@example.com"})
        self.assertEqual(e["fields"]["visibility"]["value"], 0)
        self.assertEqual(e["fields"]["reporter"]["value"], "r@example.com")
        self.assertEqual(entry("none", {"Issue Title": "a", "Public": "yes"})["fields"]["visibility"]["value"], 1)

    def test_empty_rows_are_skipped_and_a_row_without_a_title_is_allowed(self):
        p = plan("none", [{}, {"Comment": "hello"}, {"Issue Title": "a"}])
        self.assertEqual(p["counts"], {"ok": 2, "warning": 0, "error": 0, "skipped": 1})
        self.assertEqual([e["row"] for e in p["rows"]], [3, 4])   # row numbers as Excel shows them
        self.assertNotIn("title", p["rows"][0]["fields"])
        self.assertEqual(entry("3d", {"X (ft)": "1", "Y (ft)": "2", "Z (ft)": "3"})["state"], "ok")

    def test_the_do_not_edit_columns_come_first(self):
        self.assertEqual(ci.headers("none", "feet")[0], ci.TEMPLATE_COLUMN)
        self.assertEqual(ci.headers("2d", "feet")[:5], [ci.TEMPLATE_COLUMN, ci.SHEET_UUID] + ci.SHEET_COLUMNS)
        self.assertEqual(ci.headers("3d", "feet")[0], ci.TEMPLATE_COLUMN)

    def test_a_comment_is_kept(self):
        self.assertEqual(entry("none", {"Issue Title": "a", "Comment": "  hello  "})["comment"], "hello")
        self.assertEqual(entry("none", {"Issue Title": "a", "Comment": "x" * 20001})["state"], "error")


class Placed(unittest.TestCase):
    def test_3d_feet_and_meters(self):
        f = entry("3d", {"Issue Title": "a", "X (ft)": "10", "Y (ft)": "-20,5", "Z (ft)": "3"}, camera=2.0)["fields"]["positionPropertiesBcf"]
        self.assertEqual(f["absoluteTargetPosition"], {"x": 10.0, "y": -20.5, "z": 3.0})
        self.assertEqual(f["absoluteCameraPosition"], {"x": 10.0, "y": -20.5, "z": 5.0})
        self.assertEqual(f["absoluteCameraForward"], {"x": 0, "y": 0, "z": -1})
        m = entry("3d", {"Issue Title": "a", "X (m)": "1", "Y (m)": "2", "Z (m)": "3"}, unit="meters", camera=1.0)["fields"]["positionPropertiesBcf"]
        self.assertAlmostEqual(m["absoluteTargetPosition"]["x"], 3.28084)
        self.assertAlmostEqual(m["absoluteTargetPosition"]["z"], 3 * 3.28084)
        self.assertEqual(m["absoluteCameraPosition"]["z"], m["absoluteTargetPosition"]["z"] + 1.0)

    def test_3d_needs_all_three_numbers(self):
        e = entry("3d", {"Issue Title": "a", "X (ft)": "1", "Y (ft)": "abc"})
        self.assertEqual(e["state"], "error")
        self.assertEqual(len(e["errors"]), 2)   # Y is not a number, Z is empty
        self.assertNotIn("positionPropertiesBcf", e["fields"])

    def test_2d_by_name_and_by_uuid(self):
        f = entry("2d", {"Sheet path": "level 1", "Sheet number": "A101", "Sheet title": "plan", "Issue Title": "a", X2: "0.25", Y2: "0,75"})["fields"]
        self.assertEqual(f["sheet"]["value"], {"uuid": "U1", "viewCenter": {"x": 0.25, "y": 0.75}, "viewMarker": {"x": 0.25, "y": 0.75}, "viewScale": 1.0, "aspect": 1.0})
        self.assertEqual(f["stampScale"], {"value": 0.75})
        self.assertEqual(f["pin"], {"value": {"index": 0, "scale": 0.75, "visibility": True}})
        e = entry("2d", {ci.SHEET_UUID: "u1", "Issue Title": "a", X2: "1", Y2: "0"})
        self.assertEqual((e["state"], e["fields"]["sheet"]["value"]["uuid"]), ("ok", "U1"))

    def test_2d_sheet_problems(self):
        self.assertIn("More than one sheet", entry("2d", {"Sheet path": "Level 2", "Sheet number": "A102", "Sheet title": "Plan", "Issue Title": "a"})["errors"][0])
        self.assertIn("No sheet", entry("2d", {"Sheet path": "Level 9", "Sheet number": "A1", "Sheet title": "x", "Issue Title": "a"})["errors"][0])
        self.assertIn("not found", entry("2d", {ci.SHEET_UUID: "nope", "Issue Title": "a"})["errors"][0])
        e = entry("2d", {ci.SHEET_UUID: "U1", "Sheet number": "OLD", "Sheet path": "Level 1", "Sheet title": "Plan", "Issue Title": "a", X2: "0.5", Y2: "0.5"})
        self.assertEqual(e["state"], "warning")   # renamed since the template was made
        self.assertIn("renamed", e["warnings"][0])

    def test_2d_position_defaults_and_limits(self):
        e = entry("2d", {ci.SHEET_UUID: "U1", "Issue Title": "a", X2: "0.2"})
        self.assertEqual(e["state"], "warning")
        self.assertIn("Y was", e["warnings"][0])
        self.assertEqual(e["fields"]["sheet"]["value"]["viewMarker"], {"x": 0.2, "y": 0.5})
        e = entry("2d", {ci.SHEET_UUID: "U1", "Issue Title": "a"})
        self.assertIn("X and Y were", e["warnings"][0])
        self.assertEqual(entry("2d", {ci.SHEET_UUID: "U1", "Issue Title": "a", X2: "1.1", Y2: "0"})["state"], "error")
        self.assertEqual(entry("2d", {ci.SHEET_UUID: "U1", "Issue Title": "a", X2: "x", Y2: "0"})["state"], "error")

    def test_2d_template_lists_every_sheet_and_other_templates_carry_the_code(self):
        raw = ci.make_template("2d", "feet", "semicolon", PROJECT, SHEETS).encode("utf-8")
        delim, head, rows = ci.read_csv(raw)
        self.assertEqual((delim, len(rows)), (";", 3))
        self.assertEqual([rows[0][head.index(c)] for c in ci.SHEET_COLUMNS], ["Level 1", "A101", "Plan"])
        self.assertEqual(rows[0][head.index(ci.SHEET_UUID)], "U1")
        self.assertEqual(rows[0][head.index(ci.TEMPLATE_COLUMN)], ci.template_code(PROJECT, "2d"))
        self.assertEqual(ci.build_plan(raw, PROJECT, "2d", "feet", 3, LOOKUPS, None, NOW)["counts"]["skipped"], 3)   # the pre-filled rows stay empty
        for origin in ("none", "3d"):
            _, head, rows = ci.read_csv(ci.make_template(origin, "meters", "tab", PROJECT).encode("utf-8"))
            self.assertEqual(rows[0][head.index(ci.TEMPLATE_COLUMN)], ci.template_code(PROJECT, origin))
        self.assertIn("X (m)", ci.make_template("3d", "meters", "comma", PROJECT))


X2, Y2 = ci.X2D, ci.Y2D


class Files(unittest.TestCase):
    PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    JPG = b"\xff\xd8\xff\xe0" + b"0" * 20

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name).resolve()
        (self.dir / "photos").mkdir()
        (self.dir / "photos" / "a.png").write_bytes(self.PNG)
        (self.dir / "photos" / "b.jpg").write_bytes(self.JPG)
        (self.dir / "photos" / "fake.png").write_bytes(b"not a picture at all")
        (self.dir / "report.pdf").write_bytes(b"%PDF-1.4 data")
        (self.dir / "tool.exe").write_bytes(b"MZ data")
        (self.dir / "empty.txt").write_bytes(b"")
        self.outside = tempfile.TemporaryDirectory()
        (Path(self.outside.name) / "secret.txt").write_text("secret")

    def tearDown(self):
        self.tmp.cleanup()
        self.outside.cleanup()

    def row(self, **cells):
        return entry("none", dict({"Issue Title": "a"}, **cells), folder=str(self.dir))

    def test_files_inside_the_folder_are_accepted(self):
        e = self.row(**{"Image file": "photos\\a.png", "Attachment files": "report.pdf|photos/b.jpg"})
        self.assertEqual(e["errors"], [])
        self.assertEqual((e["image"]["name"], [a["name"] for a in e["attachments"]]), ("a.png", ["report.pdf", "b.jpg"]))
        e = self.row(**{"Image file": str(self.dir / "photos" / "a.png")})   # an absolute path inside the folder is fine
        self.assertEqual(e["errors"], [])
        self.assertEqual(self.row(**{"Image file": '"photos\\a.png"'})["errors"], [])   # "Copy as path" adds quotes

    def test_files_outside_the_folder_or_of_the_wrong_kind_are_refused(self):
        secret = str(Path(self.outside.name) / "secret.txt")
        for cell, text in (({"Attachment files": secret}, "not inside"), ({"Attachment files": "..\\x.txt"}, "not inside"), ({"Attachment files": "\\\\server\\share\\x.pdf"}, "network"),
                           ({"Attachment files": "https://example.com/x.pdf"}, "network"), ({"Attachment files": "nope.pdf"}, "not found"), ({"Attachment files": "tool.exe"}, "not allowed"),
                           ({"Attachment files": "empty.txt"}, "empty"), ({"Image file": "report.pdf"}, "picture"), ({"Image file": "photos/fake.png"}, "not really"),
                           ({"Image file": "photos/a.png|photos/b.jpg"}, "only one")):
            e = self.row(**cell)
            self.assertEqual(e["state"], "error", cell)
            self.assertIn(text, " ".join(e["errors"]), cell)

    def test_a_file_cell_without_a_folder_is_an_error(self):
        e = entry("none", {"Issue Title": "a", "Image file": "a.png"})
        self.assertIn("Pictures and Attachments Folder", e["errors"][0])

    def test_the_folder_itself(self):
        for bad in ("", "relative\\path", str(self.dir / "missing"), str(self.dir / "report.pdf")):
            with self.assertRaises(ApiError, msg=bad):
                ci.FileIndex(bad)
        with self.assertRaises(ApiError):
            ci.FileIndex(str(config.ROOT))
        with self.assertRaises(ApiError):
            ci.FileIndex(str(config.ROOT / "core"))

    def test_the_programs_own_folder_is_left_out_of_a_bigger_folder(self):
        index = ci.FileIndex(str(config.ROOT.parent))
        self.assertFalse(any(k.startswith(os.path.normcase(config.ROOT.name + os.sep)) for k in index.entries))

    def test_the_file_that_is_opened_must_be_the_one_that_was_approved(self):
        a = ci.check_file(ci.FileIndex(str(self.dir)), "report.pdf", False)
        self.assertEqual(tool._read(a), b"%PDF-1.4 data")
        target = self.dir / "report.pdf"
        mtime = target.stat().st_mtime_ns
        swap = self.dir / "swap.pdf"
        swap.write_bytes(b"%PDF-1.4 DATA")   # the same size, the same date, but another file
        os.utime(swap, ns=(mtime, mtime))
        os.replace(swap, target)
        with self.assertRaises(ApiError):
            tool._read(a)

    def test_a_file_is_checked_against_its_folder_however_the_folder_is_written(self):
        index = ci.FileIndex(str(self.dir))
        a = ci.check_file(index, "report.pdf", False)
        ci.verify_file(a)
        ci.verify_file(dict(a, root=str(self.dir) + os.sep))   # a trailing separator, as a drive root such as D:\ always has
        with self.assertRaises(OSError):
            ci.verify_file(dict(a, root=str(self.dir / "photos")))   # the file is not inside this folder
        with self.assertRaises(OSError):
            ci.verify_file(dict(a, path=str(Path(self.outside.name) / "secret.txt")))

    def test_a_file_that_is_too_big(self):
        old = ci.MAX_FILE
        ci.MAX_FILE = 10
        try:
            self.assertIn("38 MB", self.row(**{"Attachment files": "report.pdf"})["errors"][0])
        finally:
            ci.MAX_FILE = old

    def test_shortcuts_are_not_followed(self):
        link = self.dir / "link"
        try:
            os.symlink(self.outside.name, str(link), target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symbolic links cannot be created here")
        self.assertIn("not found", self.row(**{"Attachment files": "link/secret.txt"})["errors"][0])


class Reports(unittest.TestCase):
    def test_which_rows_go_in_which_report(self):
        p = plan("none", [{"Issue Title": "bad", "Priority": "urgent"}, {"Issue Title": "ok1"}, {"Issue Title": "ok2"}, {"Issue Title": "warn"}, {"Issue Title": "lost"}])
        results = {3: {"state": "created", "number": 7, "uuid": "u3", "message": ""}, 4: {"state": "failed", "number": None, "uuid": "u4", "message": "refused"},
                   5: {"state": "created_warn", "number": 9, "uuid": "u5", "message": "no file"}, 6: {"state": "unknown", "number": None, "uuid": "u6", "message": "lost"}}
        head, rows = ci.report_rows(p, results, "failed")
        self.assertEqual(head[-1], "Error")
        self.assertEqual([r[head.index("Issue Title")] for r in rows], ["bad", "ok2"])   # the row with an error and the confirmed failure, never the unknown outcome
        head, rows = ci.report_rows(p, results, "attention")
        self.assertEqual([r[1] for r in rows], ["warn", "lost"])
        head, rows = ci.report_rows(p, results, "full")
        self.assertEqual([r[2] for r in rows], ["Not sent: error in the file", "Created", "Failed", "Created with a warning", "Unknown outcome: check Revizto"])

    def test_the_failed_rows_file_can_be_uploaded_again(self):
        p = plan("none", [{"Issue Title": "=bad", "Priority": "urgent"}])
        head, rows = ci.report_rows(p, {}, "failed")
        text = ci.write_csv([head] + rows, p["delimiter"]).encode("utf-8")
        again = ci.build_plan(text, PROJECT, "none", "feet", 3, LOOKUPS, None, NOW)
        self.assertEqual(again["rows"][0]["title"], "=bad")
        self.assertEqual(again["extra"], ["Error"])   # the Error column is ignored


class ErrorKinds(unittest.TestCase):
    def test_a_lost_answer_to_a_write_is_marked_unknown(self):
        old_open, old_token = revizto_api.urllib.request.urlopen, revizto_api.AUTH.access_token
        writes = SESSION["writes_allowed"]
        SESSION["writes_allowed"] = True
        revizto_api.AUTH.access_token = lambda conn, bad=None: "t"

        def boom(*a, **k):
            raise revizto_api.urllib.error.URLError("gone")
        revizto_api.urllib.request.urlopen = boom
        try:
            conn = config.Connection("x", region_ids()[0], "id", "secret")
            with self.assertRaises(ApiError) as cm:
                revizto_api.call(conn, "POST", "/v5/issue/add", form={"a": "b"})
            self.assertTrue(cm.exception.unknown)
            with self.assertRaises(ApiError) as cm:
                revizto_api.call(conn, "GET", "/v5/user")
            self.assertFalse(cm.exception.unknown)
        finally:
            revizto_api.urllib.request.urlopen, revizto_api.AUTH.access_token = old_open, old_token
            SESSION["writes_allowed"] = writes


class ReplyWithoutAResult(unittest.TestCase):
    def test_a_write_reply_without_a_usable_result_is_unknown(self):
        import io
        old_open, old_token = revizto_api.urllib.request.urlopen, revizto_api.AUTH.access_token
        writes = SESSION["writes_allowed"]
        SESSION["writes_allowed"] = True
        revizto_api.AUTH.access_token = lambda conn, bad=None: "t"
        conn = config.Connection("x", region_ids()[0], "id", "secret")
        try:
            for body in (b'{"result": null}', b'{"result": "0"}', b'{"data": {}}', b'{"result": true}'):
                class Reply(io.BytesIO):
                    def __enter__(self): return self
                    def __exit__(self, *a): return False
                revizto_api.urllib.request.urlopen = lambda req, timeout=0, b=body: Reply(b)
                with self.assertRaises(ApiError) as cm:
                    revizto_api.call(conn, "POST", "/v5/issue/add", form={}, write=True)
                self.assertTrue(cm.exception.unknown, body)
        finally:
            revizto_api.urllib.request.urlopen, revizto_api.AUTH.access_token = old_open, old_token
            SESSION["writes_allowed"] = writes


class OverlongRows(unittest.TestCase):
    def raw(self, extra):
        lines = csv_file("none", [{"Issue Title": "a"}]).decode("utf-8").rstrip("\r\n").split("\r\n")
        lines[-1] += extra
        return ("\r\n".join(lines) + "\r\n").encode("utf-8")

    def test_a_value_pushed_past_the_last_column_is_refused(self):
        with self.assertRaises(ApiError) as cm:
            ci.build_plan(self.raw(",5"), PROJECT, "none", "feet", 3.0, LOOKUPS, None, NOW)
        self.assertIn("more cells", str(cm.exception))
        self.assertIn("quotes", str(cm.exception))

    def test_blank_cells_at_the_end_are_harmless(self):
        p = ci.build_plan(self.raw(",,"), PROJECT, "none", "feet", 3.0, LOOKUPS, None, NOW)
        self.assertEqual(len(p["rows"]), 1)


class Comments(unittest.TestCase):
    def test_one_request_carries_every_comment_and_file(self):
        seen = {}

        def fake(conn, method, path, params=None, body=None, form=None, files=None, ok=(0,), write=None):
            seen.update(path=path, form=form, files=files, ok=ok)
            return [{"result": 0}, {"result": 0}, {"result": -2}, {"result": 0}]
        real, issues.call = issues.call, fake
        try:
            problems = issues.post_comments(None, 5, "iss", "me@example.com", [{"kind": "text", "text": "hi"}, {"kind": "markup", "bytes": b"IMG", "filename": "a.png", "content_type": "image/png"},
                                                                               {"kind": "file", "bytes": b"PDF", "filename": "r.pdf", "content_type": "application/pdf"},
                                                                               {"kind": "file", "bytes": b"X", "filename": "b\r\n.txt", "content_type": "text/plain"}])
        finally:
            issues.call = real
        self.assertEqual(seen["path"], "/v5/comment/add")
        comments = json.loads(seen["form"]["comments"])
        self.assertEqual([c["type"] for c in comments.values()], ["text", "markup", "file", "file"])
        self.assertTrue(all(c["reporter"] == "me@example.com" for c in comments.values()))
        self.assertEqual(sorted(seen["files"]), sorted("file_" + cid for cid, c in comments.items() if c["type"] != "text"))
        self.assertEqual([v[0] for v in seen["files"].values()], ["a.png", "r.pdf", "b.txt"])
        self.assertEqual(len(problems), 1)
        self.assertIn("r.pdf", problems[0])
        self.assertIn("-2", problems[0])


class Run(unittest.TestCase):
    """The whole path through the tool's routes, with Revizto replaced by a stand-in."""

    def setUp(self):
        config.set_client_data("standard")
        for name in ("connections.json", "csv-issue-runs.json"):
            p = config.client_dir() / name
            if p.exists():
                p.unlink()
        self.conn = config.add_connection(region_ids()[0], "cid", "secret", region_ids())
        self.writes = SESSION["writes_allowed"]
        SESSION["writes_allowed"] = True
        tool.PLANS.clear()
        tool.RUN.update(id=None, last=0.0)
        self.real = (tool.call, tool.current_user_email, tool._lookups)
        self.sent = []
        self.behaviour = {}
        tool._lookups = lambda conn, project, origin: LOOKUPS
        tool.current_user_email = lambda conn: "me@example.com"
        self.comment_calls = []
        self.real_post = issues.post_comments
        issues.post_comments = lambda conn, pid, iss, who, items: self.comment_calls.append((iss, who, [i["kind"] for i in items])) or self.behaviour.get("comment_problems", [])

        def fake(conn, method, path, params=None, body=None, form=None, files=None, ok=(0,), write=None):
            self.sent.append((path, form, files))
            title = json.loads(form["fields"])["title"]["value"]
            what = self.behaviour.get(title)
            if what == "lost":
                raise ApiError("Lost the connection to Revizto. The change may or may not have been made", unknown=True)
            if what == "refused":
                raise ApiError("Bad stamp (result -2)", -2)
            if what == "signed_out":
                raise AuthRequired()
            return {"id": 100 + len(self.sent)}
        tool.call = fake
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        tool.call, tool.current_user_email, tool._lookups = self.real
        issues.post_comments = self.real_post
        SESSION["writes_allowed"] = self.writes
        self.tmp.cleanup()

    def req(self, body=None, query=None, raw=None):
        return server.Request("/x", query or {}, body or {}, raw)

    def preview(self, rows, origin="none", **q):
        query = {"connection": self.conn.id, "project": PROJECT, "project_id": "42", "origin": origin, "unit": "feet", "camera": "3", "name": "f.csv"}
        query.update(q)
        self._raw = csv_file(origin, rows, folder_less(q))
        return tool.api_preview(self.req(query=query, raw=self._raw))

    def run_all(self, p, skip=True):
        start = tool.api_run_start(self.req({"import": p["import"], "skip_created": skip}))
        out = {}
        for n in start["rows"]:
            out[n] = tool.api_create_row(self.req({"import": p["import"], "row": n}))
        tool.api_run_end(self.req({"import": p["import"]}))
        return start, out

    def test_rows_are_created_from_the_plan_and_reports_follow(self):
        p = self.preview([{"Issue Title": "a", "Stamp": "QA"}, {"Issue Title": "bad", "Priority": "urgent"}, {"Issue Title": "b", "Comment": "note"}])
        self.assertEqual((p["counts"]["ok"], p["counts"]["error"]), (2, 1))
        start, out = self.run_all(p)
        self.assertEqual(start["rows"], [2, 4])
        self.assertEqual([r["state"] for r in out.values()], ["created", "created"])
        path, form, files = self.sent[0]
        self.assertEqual((path, form["project_id"]), ("/v5/issue/add", "42"))
        self.assertEqual(len(form["uuid"]), 36)
        self.assertEqual(json.loads(form["fields"])["stampAbbr"]["value"], "QA")
        self.assertEqual(self.comment_calls, [(out[4]["uuid"], "me@example.com", ["text"])])   # only the row with a comment asks for one
        rep = tool.api_report(self.req(query={"import": p["import"], "which": "full"}))
        self.assertIn("Created", rep["text"])
        self.assertEqual(rep["rows"], 3)
        failed = tool.api_report(self.req(query={"import": p["import"], "which": "failed"}))
        self.assertEqual(failed["rows"], 1)   # the row that had an error in the file

    def test_nothing_runs_without_start_and_nothing_runs_in_read_only_mode(self):
        p = self.preview([{"Issue Title": "a"}])
        with self.assertRaises(ApiError):
            tool.api_create_row(self.req({"import": p["import"], "row": 2}))
        SESSION["writes_allowed"] = False
        with self.assertRaises(ApiError):
            tool.api_run_start(self.req({"import": p["import"]}))
        self.assertEqual(self.sent, [])
        with self.assertRaises(ApiError):
            tool.api_create_row(self.req({"import": "nope", "row": 2}))

    def test_forgetting_waits_until_the_run_has_ended(self):
        p = self.preview([{"Issue Title": "a"}])
        tool.api_run_start(self.req({"import": p["import"]}))
        with self.assertRaises(ApiError):
            tool.api_forget(self.req({"import": p["import"]}))
        tool.api_run_end(self.req({"import": p["import"]}))
        tool.api_forget(self.req({"import": p["import"]}))

    def test_forgetting_is_refused_while_another_preview_of_the_same_file_is_importing(self):
        rows = [{"Issue Title": "a"}]
        a, b = self.preview(rows), self.preview(rows)
        self.assertNotEqual(a["import"], b["import"])
        tool.api_run_start(self.req({"import": a["import"]}))
        with self.assertRaises(ApiError):
            tool.api_forget(self.req({"import": b["import"]}))   # another tab, same file, same saved progress
        tool.api_run_end(self.req({"import": a["import"]}))
        tool.api_forget(self.req({"import": b["import"]}))

    def test_the_save_location_cannot_change_during_an_import(self):
        from tools import settings as st
        p = self.preview([{"Issue Title": "a"}])
        tool.api_run_start(self.req({"import": p["import"]}))
        with self.assertRaises(ApiError):
            st.api_client_data_set(self.req({"mode": "none"}))
        tool.api_run_end(self.req({"import": p["import"]}))

    def test_saved_accounts_cannot_be_forgotten_during_an_import(self):
        from tools import settings as st
        p = self.preview([{"Issue Title": "a"}])
        tool.api_run_start(self.req({"import": p["import"]}))
        with self.assertRaises(ApiError):
            st.api_client_data_forget(self.req({}))
        self.assertEqual(config.get_connection(self.conn.id).id, self.conn.id)   # nothing was deleted
        tool.api_run_end(self.req({"import": p["import"]}))
        st.api_client_data_forget(self.req({}))

    def test_a_progress_file_with_a_bad_record_stops_the_import(self):
        now = 1.0e9 * 2
        bad = ({"version": 1, "files": {"f": {"rows": {"2": None}, "updated": now}}},          # a row record that is null
               {"version": 1, "files": {"f": {"rows": {"2": {"state": "maybe"}}, "updated": now}}},   # an unknown state
               {"version": 1, "files": {"f": {"rows": {"x": {"state": "created"}}, "updated": now}}},   # a row number that is not a number
               {"version": 1, "files": {"f": {"rows": [], "updated": now}}},                    # rows that is not a mapping
               {"version": 1, "files": {"f": {"rows": {}, "updated": True}}},                   # retention metadata that is not a time
               {"version": 1, "files": {"f": None}})
        try:
            for data in bad:
                config.client_write(csv_progress.NAME, data)
                with self.assertRaises(config.ConfigError, msg=str(data)):
                    csv_progress.rows("f")
            config.client_write(csv_progress.NAME, {"version": 1, "files": {"f": {"rows": {"2": {"state": "created", "uuid": "u", "number": 1}}, "updated": now}}})
            self.assertEqual(csv_progress.rows("f")[2]["state"], "created")   # a good one still reads
        finally:
            config.client_write(csv_progress.NAME, {"version": 1, "files": {}})

    def test_a_progress_file_holding_null_stops_the_import(self):
        p = self.preview([{"Issue Title": "a"}])
        config.client_write(csv_progress.NAME, None)   # an existing file whose content is the JSON value null
        try:
            with self.assertRaises(config.ConfigError):
                tool.api_run_start(self.req({"import": p["import"]}))
        finally:
            config.client_write(csv_progress.NAME, {"version": 1, "files": {}})
        self.assertEqual(self.sent, [])
        self.assertIsNone(tool.RUN["id"])   # and the import was not left reserved

    def test_the_progress_of_more_than_fifty_files_is_kept(self):
        for i in range(60):
            csv_progress.mark("fp%d" % i, "p", "o", 2, "created", "u%d" % i, i)
        self.assertEqual(csv_progress.rows("fp0")[2]["state"], "created")   # kept for the full 90 days, however many files there are

    def test_a_second_copy_of_the_program_cannot_import(self):
        p = self.preview([{"Issue Title": "a"}])
        config._STATE["shared"] = True   # another copy holds the data-folder lock, so this one has no saved progress to check against
        try:
            with self.assertRaises(ApiError):
                tool.api_run_start(self.req({"import": p["import"]}))
            with self.assertRaises(ApiError):
                tool.api_create_row(self.req({"import": p["import"], "row": 2}))
        finally:
            config._STATE.pop("shared", None)
        self.assertEqual(self.sent, [])

    def test_only_one_import_runs_at_a_time(self):
        a, b = self.preview([{"Issue Title": "a"}]), self.preview([{"Issue Title": "b"}])
        tool.api_run_start(self.req({"import": a["import"]}))
        with self.assertRaises(ApiError):
            tool.api_run_start(self.req({"import": b["import"]}))
        tool.api_run_end(self.req({"import": a["import"]}))
        tool.api_run_start(self.req({"import": b["import"]}))
        tool.api_run_end(self.req({"import": b["import"]}))

    def test_a_row_cannot_be_created_twice_and_a_row_with_an_error_never(self):
        p = self.preview([{"Issue Title": "a"}, {"Issue Title": "bad", "Priority": "urgent"}])
        tool.api_run_start(self.req({"import": p["import"]}))
        first = tool.api_create_row(self.req({"import": p["import"], "row": 2}))
        again = tool.api_create_row(self.req({"import": p["import"], "row": 2}))
        self.assertEqual((first["uuid"], len(self.sent)), (again["uuid"], 1))
        with self.assertRaises(ApiError):
            tool.api_create_row(self.req({"import": p["import"], "row": 3}))

    def test_confirmed_failures_and_unknown_outcomes_are_kept_apart(self):
        self.behaviour.update(lost="lost", refused="refused")
        p = self.preview([{"Issue Title": "lost"}, {"Issue Title": "refused"}, {"Issue Title": "fine"}])
        start, out = self.run_all(p)
        self.assertEqual([out[n]["state"] for n in (2, 3, 4)], ["unknown", "failed", "created"])
        self.assertEqual(csv_progress.rows(tool.PLANS[p["import"]]["fp"])[2]["state"], "unknown")
        failed = tool.api_report(self.req(query={"import": p["import"], "which": "failed"}))
        self.assertIn("refused", failed["text"])
        self.assertNotIn("lost", failed["text"])   # an unknown outcome is not offered for a retry
        self.assertEqual(tool.api_report(self.req(query={"import": p["import"], "which": "attention"}))["rows"], 1)
        _, again = self.run_all(p)   # a second press of Create: only the confirmed failure is tried again
        self.assertEqual(list(again), [3])

    def test_a_signed_out_row_stops_the_run_and_leaves_no_trace(self):
        self.behaviour["a"] = "signed_out"
        p = self.preview([{"Issue Title": "a"}])
        tool.api_run_start(self.req({"import": p["import"]}))
        with self.assertRaises(AuthRequired):
            tool.api_create_row(self.req({"import": p["import"], "row": 2}))
        self.assertEqual(csv_progress.rows(tool.PLANS[p["import"]]["fp"]), {})

    def test_the_same_file_again_skips_what_was_created(self):
        rows = [{"Issue Title": "a"}, {"Issue Title": "b"}]
        p = self.preview(rows)
        tool.api_run_start(self.req({"import": p["import"]}))
        tool.api_create_row(self.req({"import": p["import"], "row": 2}))   # the run is interrupted after the first row
        tool.api_run_end(self.req({"import": p["import"]}))
        again = self.preview(rows)
        self.assertEqual(again["previous"]["created"], 1)
        self.assertEqual([r["previous"] for r in again["rows"]], ["created", None])
        start, out = self.run_all(again)
        self.assertEqual(start["rows"], [3])
        forgotten = tool.api_forget(self.req({"import": again["import"]}))
        self.assertEqual(forgotten["previous"], {"created": 0, "unknown": 0})

    def test_a_row_left_sending_shows_as_unknown(self):
        p = self.preview([{"Issue Title": "a"}])
        csv_progress.mark(tool.PLANS[p["import"]]["fp"], PROJECT, "none", 2, "sending", "u")
        again = self.preview([{"Issue Title": "a"}])
        self.assertEqual((again["previous"], again["rows"][0]["previous"]), ({"created": 0, "unknown": 1}, "unknown"))
        self.assertEqual(self.run_all(again)[0]["rows"], [])

    def test_a_lost_response_is_not_sent_again_when_the_same_file_is_uploaded_again(self):
        self.behaviour["lost"] = "lost"
        rows = [{"Issue Title": "lost"}, {"Issue Title": "fine"}]
        p = self.preview(rows)
        self.run_all(p)
        tool.PLANS.clear()   # the program was restarted, or the page was closed
        n = len(self.sent)
        again = self.preview(rows)
        self.assertEqual((again["previous"], again["rows"][0]["previous"]), ({"created": 1, "unknown": 1}, "unknown"))
        self.assertEqual(self.run_all(again)[0]["rows"], [])
        self.assertEqual(len(self.sent), n)

    def test_a_second_preview_made_before_the_first_import_finished_cannot_create_duplicates(self):
        rows = [{"Issue Title": "a"}, {"Issue Title": "b"}]
        a, b = self.preview(rows), self.preview(rows)   # two browser tabs, both previewed before anything was created
        self.run_all(a)
        self.assertEqual(len(self.sent), 2)
        start = tool.api_run_start(self.req({"import": b["import"]}))
        self.assertEqual(start["rows"], [])   # the journal is read again when the run starts
        tool.api_create_row(self.req({"import": b["import"], "row": 2}))   # and again before every row, even if a page asks for it anyway
        self.assertEqual(len(self.sent), 2)
        res = tool.api_create_row(self.req({"import": b["import"], "row": 3}))
        self.assertEqual((res["state"], len(self.sent)), ("created", 2))
        tool.api_run_end(self.req({"import": b["import"]}))

    def test_a_deliberate_second_run_is_still_possible(self):
        p = self.preview([{"Issue Title": "a"}])
        self.run_all(p)
        again = self.preview([{"Issue Title": "a"}])
        self.run_all(again, skip=False)
        self.assertEqual(len(self.sent), 2)

    def test_the_lock_is_kept_while_a_row_is_still_being_sent(self):
        a, b = self.preview([{"Issue Title": "a"}]), self.preview([{"Issue Title": "b"}])
        tool.api_run_start(self.req({"import": a["import"]}))
        tool.RUN["last"] = 0.0                       # the page has been quiet for longer than the idle limit ...
        tool.PLANS[a["import"]]["busy"] = True       # ... but a request is still running
        with self.assertRaises(ApiError):
            tool.api_run_start(self.req({"import": b["import"]}))
        tool.api_run_end(self.req({"import": a["import"]}))
        self.assertEqual(tool.RUN["id"], a["import"])   # not released while busy
        tool.PLANS[a["import"]]["busy"] = False
        tool.api_run_start(self.req({"import": b["import"]}))
        tool.api_run_end(self.req({"import": b["import"]}))

    def test_reports_after_a_resumed_import_include_what_earlier_runs_did(self):
        self.behaviour["lost"] = "lost"
        rows = [{"Issue Title": "a"}, {"Issue Title": "lost"}, {"Issue Title": "b"}]
        p = self.preview(rows)
        tool.api_run_start(self.req({"import": p["import"]}))
        done = tool.api_create_row(self.req({"import": p["import"], "row": 2}))
        tool.api_create_row(self.req({"import": p["import"], "row": 3}))   # unknown outcome
        tool.api_run_end(self.req({"import": p["import"]}))
        again = self.preview(rows)
        self.run_all(again)   # only row 4 is new
        full = tool.api_report(self.req(query={"import": again["import"], "which": "full"}))["text"]
        self.assertNotIn("Not created", full)
        self.assertIn(done["uuid"], full)
        self.assertEqual(tool.api_report(self.req(query={"import": again["import"], "which": "attention"}))["rows"], 1)

    def test_files_are_sent_as_the_preview_and_as_comments(self):
        d = Path(self.tmp.name)
        (d / "p.png").write_bytes(Files.PNG)
        (d / "r.pdf").write_bytes(b"%PDF data")
        p = self.preview([{"Issue Title": "a", "Image file": "p.png", "Attachment files": "r.pdf", "Comment": "hi"}], folder=str(d))
        self.assertEqual(p["files"][0]["name"], "p.png")
        _, out = self.run_all(p)
        self.assertEqual(out[2]["state"], "created")
        self.assertEqual(self.sent[0][2]["preview"][0:2], ("p.png", Files.PNG))
        self.assertEqual(self.comment_calls[0][2], ["text", "markup", "file"])

    def test_a_file_that_changes_after_the_preview_is_not_sent(self):
        d = Path(self.tmp.name)
        f = d / "r.pdf"
        f.write_bytes(b"%PDF data")
        p = self.preview([{"Issue Title": "a", "Attachment files": "r.pdf"}], folder=str(d))
        f.write_bytes(b"%PDF data and more")
        _, out = self.run_all(p)
        self.assertEqual(out[2]["state"], "failed")
        self.assertIn("Nothing was sent", out[2]["message"])
        self.assertEqual(self.sent, [])

    def test_a_file_replaced_by_another_of_the_same_size_or_moved_behind_a_link_is_not_sent(self):
        d = Path(self.tmp.name)
        f = d / "r.pdf"
        f.write_bytes(b"%PDF data")
        p = self.preview([{"Issue Title": "a", "Attachment files": "r.pdf"}], folder=str(d))
        f.write_bytes(b"%PDF DATA")   # the same size, other content
        os.utime(f, ns=(1, 1))
        _, out = self.run_all(p)
        self.assertEqual((out[2]["state"], self.sent), ("failed", []))
        # a folder swapped for a link to somewhere else after the preview (a symbolic link needs a privilege on Windows, so the test skips there if it is refused)
        outside = Path(tempfile.mkdtemp(prefix="outside-"))
        self.addCleanup(shutil.rmtree, outside, True)
        (d / "sub").mkdir()
        (d / "sub" / "x.pdf").write_bytes(b"%PDF one")
        (outside / "x.pdf").write_bytes(b"%PDF two")
        p2 = self.preview([{"Issue Title": "b", "Attachment files": "sub/x.pdf"}], folder=str(d))
        shutil.rmtree(d / "sub")
        try:
            if os.name == "nt":   # a junction needs no privilege
                import subprocess
                if subprocess.run(["cmd", "/c", "mklink", "/J", str(d / "sub"), str(outside)], capture_output=True).returncode:
                    raise OSError("no junction")
            else:
                os.symlink(outside, d / "sub", target_is_directory=True)
        except OSError:
            self.skipTest("this account may not create links")
        _, out2 = self.run_all(p2)
        self.assertEqual((out2[2]["state"], self.sent), ("failed", []))

    def test_an_unreadable_progress_file_stops_the_import_instead_of_looking_empty(self):
        (config.client_dir() / "csv-issue-runs.json").write_text("{ not json", encoding="utf-8")
        with self.assertRaises(config.ConfigError):
            self.preview([{"Issue Title": "a"}])
        (config.client_dir() / "csv-issue-runs.json").write_text('["wrong shape"]', encoding="utf-8")
        with self.assertRaises(config.ConfigError):
            self.preview([{"Issue Title": "a"}])
        self.assertEqual(self.sent, [])

    def test_the_failed_rows_file_can_be_uploaded_again_and_fail_again_without_a_second_error_column(self):
        self.behaviour["refused"] = "refused"
        p = self.preview([{"Issue Title": "refused"}, {"Issue Title": "ok"}])
        self.run_all(p)
        failed = tool.api_report(self.req(query={"import": p["import"], "which": "failed"}))["text"]
        head = failed.splitlines()[0]
        self.assertEqual(head.count("Error"), 1)
        again = tool.api_preview(self.req(query={"connection": self.conn.id, "project": PROJECT, "project_id": "42", "origin": "none", "unit": "feet", "camera": "3", "name": "f.csv"}, raw=failed.encode("utf-8")))
        self.run_all(again)
        failed2 = tool.api_report(self.req(query={"import": again["import"], "which": "failed"}))["text"]
        self.assertEqual(failed2.splitlines()[0].count("Error"), 1)

    def test_a_comment_problem_is_a_warning_and_the_row_is_still_created(self):
        self.behaviour["comment_problems"] = ["the text comment was not added"]
        p = self.preview([{"Issue Title": "a", "Comment": "hi"}])
        _, out = self.run_all(p)
        self.assertEqual((out[2]["state"], out[2]["number"]), ("created_warn", 101))
        self.assertIn("not added", out[2]["message"])

    def test_the_preview_checks_its_inputs(self):
        q = {"connection": self.conn.id, "project": PROJECT, "project_id": "42", "origin": "3d", "unit": "feet", "camera": "0"}
        raw = csv_file("3d", [{"Issue Title": "a", "X (ft)": "1", "Y (ft)": "1", "Z (ft)": "1"}])
        for bad in ("-1", "abc", ""):
            with self.assertRaises(ApiError, msg=bad):
                tool.api_preview(self.req(query=dict(q, camera=bad), raw=raw))
        tool.api_preview(self.req(query=q, raw=raw))   # a camera height of 0 is what Settings allows, so it works
        with self.assertRaises(ApiError):
            tool.api_preview(self.req(query=dict(q, camera="3", origin="9d"), raw=raw))
        with self.assertRaises(ApiError):
            tool.api_preview(self.req(query=dict(q, camera="3", project_id="0"), raw=raw))
        with self.assertRaises(ApiError):
            tool.api_preview(self.req(query=dict(q, camera="3"), raw=b""))
        ok = tool.api_preview(self.req(query=dict(q, camera="3"), raw=raw))
        self.assertEqual(ok["counts"]["ok"], 1)

    def test_the_template_route(self):
        real, tool.issues.project_sheets = tool.issues.project_sheets, lambda conn, project: SHEETS
        try:
            r = tool.api_template(self.req(query={"connection": self.conn.id, "project": PROJECT, "origin": "2d", "separator": "semicolon"}))
            tool.issues.project_sheets = lambda conn, project: []
            with self.assertRaises(ApiError):
                tool.api_template(self.req(query={"connection": self.conn.id, "project": PROJECT, "origin": "2d"}))
        finally:
            tool.issues.project_sheets = real
        self.assertEqual((r["rows"], r["filename"]), (3, "issue-creator-csv-template-2d.csv"))
        self.assertTrue(r["text"].startswith("﻿" + ci.TEMPLATE_COLUMN + ";"))
        with self.assertRaises(ApiError):
            tool.api_template(self.req(query={"connection": self.conn.id, "project": PROJECT, "origin": "3d", "separator": "pipe"}))


def folder_less(q):
    return "feet"


if __name__ == "__main__":
    unittest.main()
