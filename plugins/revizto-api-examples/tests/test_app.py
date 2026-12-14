"""Tests for Revizto API Examples. Standard library only, except the photo tests, which need Pillow and pyproj and are skipped
without them. Nothing here talks to Revizto.

Run from the tool's folder:   python -m unittest discover tests
"""
import sys
sys.dont_write_bytecode = True

import http.client
import json
import os
import shutil
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DATA = tempfile.mkdtemp(prefix="revizto-api-examples-test-")
os.environ["REVIZTO_API_EXAMPLES_DATA"] = DATA   # before the program is imported: tests never touch real user data

import tools  # noqa: E402
from core import config, issues, server, terms  # noqa: E402
config.SAVING_SUPPORTED = True   # saving is offered on Windows only; the tests exercise it on every system
if not config.USER_DATA.is_relative_to(Path(tempfile.gettempdir()).resolve()):   # a test run deletes saved settings and client data: never the real ones
    raise SystemExit("The tests must run on a temporary data folder, not on %s" % config.USER_DATA)
from core.revizto_api import ApiError, AuthRequired, encode_multipart, region_ids, region_name  # noqa: E402
from core.session import SESSION  # noqa: E402
from tools import object_data_checker  # noqa: E402

tools.load_all()
from core import revizto_api  # noqa: E402
revizto_api._REGIONS["list"] = [{"id": i, "name": n, "base": "https://api.%s.revizto.com" % i} for i, n in revizto_api.FALLBACK_REGIONS]  # the tests never contact regions.revizto.com
REGION = region_ids()[0]


def fresh_data():
    for name in ("terms-accepted.json", "settings.json"):
        p = Path(DATA) / name
        if p.exists():
            p.unlink()
    shutil.rmtree(Path(DATA) / "Client data", ignore_errors=True)
    config._MEM.clear()
    config.set_client_data("standard")   # the tests save client data in the standard folder unless a test says otherwise


class Connections(unittest.TestCase):
    def setUp(self):
        fresh_data()

    def add(self, **kw):
        a = dict(region=REGION, client_id="id1", client_secret="secret1")
        a.update(kw)
        return config.add_connection(a["region"], a["client_id"], a["client_secret"], region_ids())

    def test_add_list_update_secret_delete(self):
        c = self.add()
        self.assertEqual([x.id for x in config.load_connections()], [c.id])
        config.update_secret(c.id, "renewed")
        self.assertEqual(config.get_connection(c.id).client_secret, "renewed")
        config.delete_connection(c.id)
        self.assertEqual(config.load_connections(), [])

    def test_account_names_are_remembered(self):
        c = self.add()
        config.set_accounts(c.id, ["Acme Ltd"])
        self.assertEqual(config.get_connection(c.id).accounts, ["Acme Ltd"])
        config.update_secret(c.id, "renewed")   # the account stays the same
        self.assertEqual(config.get_connection(c.id).accounts, ["Acme Ltd"])

    def test_public_form_hides_the_secret(self):
        pub = self.add().public()
        self.assertNotIn("client_secret", pub)
        self.assertNotIn("secret1", json.dumps(pub))

    def test_validation(self):
        for bad in (dict(region="nowhere"), dict(client_id=""), dict(client_id="a b"), dict(client_secret=""), dict(client_secret="x y")):
            with self.assertRaises(config.ConfigError, msg=bad):
                self.add(**bad)
        c = self.add()
        with self.assertRaises(config.ConfigError):
            config.update_secret(c.id, "")

    def test_the_same_app_cannot_be_added_twice(self):
        self.add()
        with self.assertRaises(config.ConfigError):
            self.add(client_secret="another")

    def test_older_files_with_a_name_still_load(self):
        config.client_write("connections.json", {"version": 1, "connections": [{"id": "x1", "name": "Old", "region": REGION, "client_id": "id9", "client_secret": "s"}]})
        c = config.get_connection("x1")
        self.assertEqual((c.client_id, c.accounts), ("id9", []))

    def test_unknown_connection(self):
        with self.assertRaises(config.ConfigError):
            config.get_connection("nope")

    def test_unit_and_separator_default_to_meters_and_comma_and_are_validated(self):
        config.SETTINGS_FILE.write_text('{"client_data": {"mode": "standard", "path": ""}}', encoding="utf-8")
        s = config.load_settings()
        self.assertEqual((s["unit"], s["separator"]), ("meters", "comma"))
        s = config.save_settings(8765, True, "feet", "tab")
        self.assertEqual((s["unit"], s["separator"]), ("feet", "tab"))
        s = config.save_settings(8765, True)   # not given: kept
        self.assertEqual((s["unit"], s["separator"]), ("feet", "tab"))
        for unit, sep in (("yards", None), (None, "pipe")):
            with self.assertRaises(config.ConfigError):
                config.save_settings(8765, True, unit, sep)
        s = config.save_settings(8765, True, camera_height='2.5', csv_folder='  C:\\Migration\\Files ', photo_epsg='32636')
        self.assertEqual((s['camera_height'], s['csv_folder'], s['photo_epsg']), (2.5, 'C:\\Migration\\Files', '32636'))
        s = config.save_settings(8765, True, photo_epsg='')   # empty clears the EPSG code
        self.assertEqual((s['photo_epsg'], s['camera_height']), ('', 2.5))
        for kw in ({'camera_height': '-1'}, {'camera_height': 'abc'}, {'camera_height': '5000'}, {'photo_epsg': '32 6'}, {'csv_folder': 'a\nb'}):
            with self.assertRaises(config.ConfigError, msg=kw):
                config.save_settings(8765, True, **kw)
        config.SETTINGS_FILE.write_text('{"unit": "x", "separator": 5, "camera_height": "x", "photo_epsg": "abc", "csv_folder": 7}', encoding="utf-8")   # a damaged file falls back to the defaults
        s = config.load_settings()
        self.assertEqual((s["unit"], s["separator"], s["camera_height"], s["csv_folder"], s["photo_epsg"]), ("meters", "comma", 1.0, "", ""))
        config.SETTINGS_FILE.write_text('{"client_data": {"mode": "standard", "path": ""}}', encoding="utf-8")

    def test_settings_are_validated_and_saved(self):
        s = config.save_settings("9000", False)
        self.assertEqual((s["port"], s["open_browser"]), (9000, False))
        self.assertEqual(config.load_settings()["port"], 9000)
        for bad in ("80", "99999", "abc", None):
            with self.assertRaises(config.ConfigError, msg=bad):
                config.save_settings(bad, True)
        config.save_settings(8765, True)


class Terms(unittest.TestCase):
    def setUp(self):
        fresh_data()

    def test_version_and_html(self):
        self.assertTrue(terms.version().startswith("Version "))
        self.assertIn("<h2>", terms.terms_html())
        self.assertNotIn("<script", terms.terms_html().lower())

    def test_accept_records_and_validates(self):
        self.assertFalse(terms.accepted())
        with self.assertRaises(config.ConfigError):
            terms.accept("x")
        terms.accept("Ada Lovelace")
        self.assertTrue(terms.accepted())
        self.assertEqual(terms.record()["name"], "Ada Lovelace")

    def test_new_version_asks_again(self):
        terms.accept("Ada Lovelace")
        r = terms.record()
        r["terms_version"] = "Version 0.0"
        config.write_json(terms.RECORD_FILE, r)
        self.assertFalse(terms.accepted())

    def test_unreadable_terms_fail_closed(self):
        terms.accept("Ada Lovelace")
        real = terms.TERMS_FILE
        terms.TERMS_FILE = real.with_name("does-not-exist.md")
        try:
            self.assertFalse(terms.accepted())  # an accepted record does not count when the Terms cannot be read
            with self.assertRaises(config.ConfigError):
                terms.accept("Ada Lovelace")
            with self.assertRaises(config.ConfigError):
                terms.payload()
        finally:
            terms.TERMS_FILE = real

    def test_the_copy_matches_the_repository(self):
        repo = ROOT.parent.parent / "TERMS.md"
        if repo.exists():   # absent when the folder is used on its own
            # same text; line endings are ignored because a Windows checkout may turn the repository's copy into CRLF (the CI job compares the bytes)
            self.assertEqual((ROOT / "TERMS.md").read_bytes().replace(b"\r\n", b"\n"), repo.read_bytes().replace(b"\r\n", b"\n"))


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def setUp(self):
        fresh_data()
        SESSION["writes_allowed"] = False

    def req(self, method, path, body=None, token=True, host=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"Host": host or "127.0.0.1:%d" % self.port}
        if token:
            h["X-Token"] = SESSION["token"]
        if body is not None:
            h["Content-Type"] = "application/json"
        c.request(method, path, json.dumps(body) if body is not None else None, h)
        r = c.getresponse()
        raw = r.read()
        c.close()
        try:
            return r.status, json.loads(raw)
        except ValueError:
            return r.status, raw

    def test_every_page_renders_with_the_token(self):
        for path in ("/", "/settings", "/object-data-checker", "/issue-creator-from-photos"):
            status, html = self.req("GET", path, token=False)
            self.assertEqual(status, 200, path)
            self.assertIn(SESSION["token"].encode(), html)
            self.assertNotIn(b"__TOKEN__", html)
            self.assertNotIn(b"<!--include", html)

    def test_api_needs_the_token(self):
        self.assertEqual(self.req("GET", "/api/session", token=False)[0], 403)

    def test_a_negative_content_length_is_refused_at_once(self):
        for ctype in ("application/json", "application/octet-stream"):
            c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)   # a hang (read until end of stream) would end in a timeout here
            c.putrequest("POST", "/api/terms/accept")
            c.putheader("Host", "127.0.0.1:%d" % self.port)
            c.putheader("Content-Type", ctype)
            c.putheader("Content-Length", "-1")
            c.putheader("X-Token", SESSION["token"])
            c.endheaders()
            self.assertEqual(c.getresponse().status, 400, ctype)
            c.close()

    def test_a_post_without_the_key_is_refused_before_its_body_is_read(self):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)   # the body is announced (30 MB) but never sent: reading it would hang
        c.putrequest("POST", "/api/issue-creator-from-photos/photo?name=a.jpg")
        c.putheader("Host", "127.0.0.1:%d" % self.port)
        c.putheader("Content-Type", "application/octet-stream")
        c.putheader("Content-Length", str(30 * 1024 * 1024))
        c.endheaders()
        self.assertEqual(c.getresponse().status, 403)
        c.close()

    def test_foreign_host_is_refused(self):
        self.assertEqual(self.req("GET", "/", token=False, host="evil.example")[0], 403)

    def test_terms_gate_blocks_the_api_until_accepted(self):
        status, body = self.req("GET", "/api/connections")
        self.assertEqual((status, body.get("terms")), (403, True))
        self.assertEqual(self.req("GET", "/api/session")[0], 200)   # public
        self.assertEqual(self.req("POST", "/api/terms/accept", {"agree": False, "name": "Ada Lovelace"})[0], 400)
        self.assertEqual(self.req("POST", "/api/terms/accept", {"agree": True, "name": "Ada Lovelace"})[0], 200)
        self.assertEqual(self.req("GET", "/api/connections")[0], 200)

    def test_connection_api_never_returns_the_secret(self):
        terms.accept("Ada Lovelace")
        status, c = self.req("POST", "/api/connections", {"region": REGION, "client_id": "id1", "client_secret": "topsecret"})
        self.assertEqual(status, 200)
        self.assertEqual(self.req("GET", "/api/connections")[0], 200)
        self.assertNotIn(b"topsecret", json.dumps(self.req("GET", "/api/connections")[1]).encode())
        self.assertNotIn("topsecret", json.dumps(c))

    def test_creating_an_issue_is_refused_while_read_only(self):
        terms.accept("Ada Lovelace")
        status, body = self.req("POST", "/api/object-data-checker/issue/create", {"connection": "x"})
        self.assertEqual(status, 400)
        self.assertIn("read-only", body["error"])

    def test_writes_switch(self):
        terms.accept("Ada Lovelace")
        self.assertEqual(self.req("POST", "/api/session/writes", {"allowed": True})[1], {"writesAllowed": True})
        self.assertTrue(SESSION["writes_allowed"])

    def test_asset_names_are_checked(self):
        self.assertEqual(self.req("GET", "/assets/../core/config.py", token=False)[0], 404)
        self.assertEqual(self.req("GET", "/assets/app.css", token=False)[0], 200)

    def test_home_lists_the_tools(self):
        status, tl = self.req("GET", "/api/tools")
        self.assertEqual(status, 200)
        self.assertEqual({t["id"] for t in tl}, {"object_data_checker", "issue_creator_from_photos", "issue_creator_from_csv"})

    def upload(self, name, data):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request("POST", "/api/issue-creator-from-photos/photo?name=" + name, data,
                  {"Host": "127.0.0.1:%d" % self.port, "X-Token": SESSION["token"], "Content-Type": "application/octet-stream"})
        r = c.getresponse()
        body = json.loads(r.read())
        c.close()
        return r.status, body

    def test_photo_tool_reports_its_packages_and_refuses_while_read_only(self):
        terms.accept("Ada Lovelace")
        status, s = self.req("GET", "/api/issue-creator-from-photos/status")
        self.assertEqual(status, 200)
        self.assertEqual(set(s), {"ready", "missing", "heif", "install", "python", "extensions", "maxPhotos", "maxBytes"})
        self.assertIn("requirements.txt", s["install"])
        status, body = self.req("POST", "/api/issue-creator-from-photos/create", {"connection": "x"})
        self.assertEqual(status, 400)
        self.assertIn("read-only", body["error"])

    def test_photo_upload_needs_the_packages_or_reads_the_photo(self):
        terms.accept("Ada Lovelace")
        status, body = self.upload("a.jpg", b"not a photo")
        self.assertEqual(status, 400)   # missing packages, or not a photo: both are explained, neither crashes
        self.assertIn("error", body)
        self.assertEqual(self.req("POST", "/api/issue-creator-from-photos/photos/clear", {})[0], 200)


class PhotoMath(unittest.TestCase):
    def test_the_install_command_works_whatever_is_on_the_path(self):
        from core import photos
        real = (photos.sys.platform, photos.shutil.which, photos.subprocess.run)
        saved = dict(photos._LAUNCHER)
        try:
            def ask(this_python):
                photos._LAUNCHER.clear()
                photos.subprocess.run = lambda *a, **k: type("R", (), {"returncode": 0, "stdout": (photos.sys.executable if this_python else "C:\\Other\\python.exe") + "\n"})()
                return photos.install_command()
            photos.sys.platform, photos.shutil.which = "win32", lambda name: "C:\\Windows\\py.exe"
            self.assertTrue(ask(True).startswith('py -m pip install -r "'))                      # py starts this very Python: the short form
            self.assertTrue(ask(False).startswith('"%s" -m pip install' % photos.sys.executable))  # py would start another Python: the full path
            photos.shutil.which = lambda name: None                                              # no launcher at all
            self.assertTrue(ask(True).startswith('"%s" -m pip install' % photos.sys.executable))
            photos.sys.platform, photos.shutil.which = "linux", lambda name: "/usr/bin/py"       # other systems never use py
            self.assertTrue(ask(True).startswith('"%s" -m pip install' % photos.sys.executable))
        finally:
            photos.sys.platform, photos.shutil.which, photos.subprocess.run = real
            photos._LAUNCHER.clear()
            photos._LAUNCHER.update(saved)
        self.assertIn("requirements.txt", photos.install_command())

    def test_utm_zone_is_chosen_from_the_position(self):
        from core import photos
        self.assertEqual(photos.auto_epsg(32.0, 35.0), 32636)     # northern hemisphere, zone 36
        self.assertEqual(photos.auto_epsg(-33.9, 18.4), 32734)    # southern hemisphere, zone 34

    def test_a_photo_with_gps_is_read_and_stored(self):
        from core import photos
        if not photos.status()["ready"]:
            self.skipTest("Pillow and pyproj are not installed")
        import io
        from PIL import Image
        exif = Image.Exif()
        exif[0x0112] = 6   # needs turning
        exif[0x8825] = {1: "S", 2: (33.0, 30.0, 0.0), 3: "W", 4: (70.0, 0.0, 36.0), 5: 1, 6: 20.0}
        buf = io.BytesIO()
        Image.new("RGB", (80, 60)).save(buf, "JPEG", exif=exif)
        try:
            p = photos.store("pic.JPG", buf.getvalue())
            self.assertEqual((p["lat"], p["lon"], p["alt"]), (-33.5, -70.01, -20.0))   # S and W are negative; below sea level
            self.assertEqual(Image.open(io.BytesIO(photos.upright_jpeg(photos.get(p["id"])))).size, (60, 80))
            self.assertTrue(photos.remove(p["id"]))
            with self.assertRaises(ApiError):
                photos.get(p["id"])
            with self.assertRaises(ApiError):
                photos.store("notes.txt", b"x")
        finally:
            photos.clear_all()

    def test_epsg_4326_means_the_utm_zone(self):
        from core import photos
        if not photos.status()["ready"]:
            self.skipTest("Pillow and pyproj are not installed")
        self.assertTrue(photos.epsg_info(4326)["auto"])
        self.assertEqual(photos.epsg_info(32636)["code"], 32636)
        with self.assertRaises(ApiError):
            photos.epsg_info(4979)   # a 3D geographic system: not usable as a map projection

    def test_photo_position_uses_revizto_x_y_z_in_feet(self):
        from core import photos
        if not photos.status()["ready"]:
            self.skipTest("Pillow and pyproj are not installed")
        info = {"lat": 0.0, "lon": 3.0, "alt": 10.0}               # on the central meridian of UTM zone 31: x = 500000 m, y = 0 m
        pos, code = photos.position(info, None, (0, 0, 0), "meters", 1, "meters")
        self.assertEqual(code, 32631)
        t, c = pos["absoluteTargetPosition"], pos["absoluteCameraPosition"]
        self.assertAlmostEqual(t["x"], 500000 * photos.FEET_PER_METER, places=2)   # easting, no sign change
        self.assertAlmostEqual(t["y"], 0, places=2)                                # northing
        self.assertAlmostEqual(t["z"], 10 * photos.FEET_PER_METER, places=6)       # height is Z
        self.assertAlmostEqual(c["z"] - t["z"], photos.FEET_PER_METER, places=6)   # the camera is above, along Z
        self.assertEqual((c["x"], c["y"]), (t["x"], t["y"]))
        self.assertEqual(pos["absoluteCameraForward"], {"x": 0, "y": 0, "z": -1})


class Issues(unittest.TestCase):
    TPL = {"abbr": "QA", "color": 255, "priority": "major", "tags": ["a"], "assigned": "x@example.com", "watchers": ["y@example.com", "not-an-email"],
           "deadline_offset": {"units": 0, "value": 3}}

    def test_category_defaults_override_the_stamps(self):
        def ent(uid, parent, role, fields):
            return {"uuid": uid, "title": uid, "parentUuid": parent, "nodeRole": role, "fields": json.dumps(fields)}
        data = {"count": 4, "entities": [
            ent("outer", "", 2, {"stampColor": 2, "assigned": "outer@example.com", "priority": "minor"}),
            ent("inner", "outer", 2, {"assigned": "inner@example.com", "tags": []}),
            ent("stamp", "inner", 1, {"stampAbbr": "QA", "stampColor": 5, "assigned": "stamp@example.com", "priority": "major", "tags": ["t"]}),
            ent("loose", "", 1, {"stampAbbr": "LS", "stampColor": 7})]}
        real = issues.call
        issues.call = lambda *a, **k: data
        try:
            by = {t["uuid"]: t for t in issues.stamp_templates(None, "p")}
        finally:
            issues.call = real
        s = by["stamp"]
        self.assertEqual((s["abbr"], s["color"], s["assigned"], s["priority"], s["tags"]), ("QA", 2, "inner@example.com", "minor", ["t"]))   # nearest category wins; empty values do not override
        self.assertEqual((by["loose"]["color"], by["loose"]["assigned"]), (7, None))

    def test_stamp_colour_is_read_whatever_its_type(self):
        self.assertEqual([issues.stamp_color(v) for v in (3, 3.0, "3", " 7 ", None, True, "red", 2.5)], [3, 3, 3, 7, None, None, None, None])

    def test_template_fields_parse(self):
        self.assertEqual(issues.parse_template_fields('{"stampAbbr": "QA"}'), {"stampAbbr": "QA"})
        self.assertEqual(issues.parse_template_fields(json.dumps(json.dumps({"a": 1}))), {"a": 1})   # encoded twice
        self.assertEqual(issues.parse_template_fields("not json"), {})
        self.assertEqual(issues.parse_template_fields(None), {})

    def test_issue_fields_use_the_template_defaults(self):
        f = issues.issue_fields("T", self.TPL, ["9007199254740993"], "type-uuid")
        self.assertEqual(f["title"], {"value": "T"})
        self.assertEqual(f["selectionObjects"]["value"][0]["entity_id"], 9007199254740993)
        self.assertEqual(f["watchers"]["value"], ["y@example.com"])
        self.assertEqual(f["customType"]["value"], "type-uuid")
        self.assertIn("deadline", f)

    def test_issue_fields_leave_out_what_the_template_lacks(self):
        f = issues.issue_fields("T", {"abbr": "QA"}, ["1"])
        self.assertEqual(set(f), {"title", "stampAbbr", "selectionObjects"})

    def test_a_lost_sign_in_after_the_issue_exists_is_a_warning_not_a_failure(self):
        calls = []

        def fake_call(conn, method, path, **k):
            calls.append(path)
            if path == "/v5/issue/add":
                return {"id": 5}
            raise AuthRequired()
        tpl = {"uuid": "u" * 36, "role": 1, "abbr": "QA", "type": None, "title": "T"}
        saved = (issues.call, issues.stamp_templates, issues.current_user_email)
        issues.call, issues.stamp_templates = fake_call, lambda *a, **k: [tpl]
        issues.current_user_email = lambda conn: (_ for _ in ()).throw(AuthRequired())
        try:
            r = issues.create_issue({"conn": "c", "project": "p", "project_id": 1, "stamp": "u" * 36, "title": "T", "object_ids": ["1"], "csv": "a\r\n", "comment_text": "hi"})
        finally:
            issues.call, issues.stamp_templates, issues.current_user_email = saved
        self.assertTrue(r["ok"] and r["uuid"])  # the issue is reported, so the page never creates it twice
        self.assertTrue(r["warnings"])
        self.assertEqual(calls, ["/v5/issue/add"])

    def test_multipart(self):
        body, ctype = encode_multipart({"fields": '{"a": 1}'}, {"file_1": ("x.csv", b"a,b\r\n", "text/csv")})
        boundary = ctype.split("boundary=")[1].encode()
        self.assertTrue(body.startswith(b"--" + boundary))
        self.assertTrue(body.endswith(b"--" + boundary + b"--\r\n"))
        self.assertIn(b'filename="x.csv"', body)
        self.assertIn(b"a,b\r\n", body)


class ObjectDataCheckerParams(unittest.TestCase):
    P = "0" * 8 + "-0000-0000-0000-" + "0" * 12

    def test_valid(self):
        p = object_data_checker.clean_params({"project": self.P, "props": [{"c": "Cat", "n": "Prop"}] * 20, "models": [{"scene": "1", "model": "2"}], "sets": [self.P] * 20}, "conn")
        self.assertEqual((len(p["props"]), len(p["sets"])), (object_data_checker.MAX_PROPS, object_data_checker.MAX_SETS))

    def test_invalid(self):
        for b in ({"project": "short"}, {"project": self.P, "models": [{"scene": "x", "model": "2"}]}):
            with self.assertRaises(ApiError):
                object_data_checker.clean_params(b, "conn")

    def _drill(self, pages, limit):
        real = object_data_checker.read_pages
        pages = [[{"objectReviztoId": i, "properties": []} for i in page] for page in pages]
        object_data_checker.read_pages = lambda *a, **k: iter(pages)
        try:
            return object_data_checker.run_drill({"conn": "c", "project": self.P, "props": [{"c": "C", "n": "P"}], "models": [{"scene": "1", "model": "2"}], "limit": limit})
        finally:
            object_data_checker.read_pages = real

    def test_export_is_marked_truncated_when_more_rows_follow_a_full_page(self):
        r = self._drill([range(100), range(100, 101)], 100)   # exactly the limit on a page boundary, one more on the next page
        self.assertEqual((len(r["rows"]), r["truncated"]), (100, True))
        r = self._drill([range(100)], 100)                     # exactly the limit and nothing more
        self.assertEqual((len(r["rows"]), r["truncated"]), (100, False))

    def test_a_type_mask_also_matches_the_shorter_names(self):
        f = object_data_checker.drill_filters({"props": [], "mask": "Wall: Basic: *"})
        self.assertEqual([n["value"] for n in f["nodes"]], ["Wall: Basic: *", "Wall: Basic"])
        self.assertEqual(object_data_checker.drill_filters({"props": [], "mask": "Wall: Basic"})["value"], "Wall: Basic")

    def test_session_projects_are_cleaned(self):
        good = {"conn": "c1", "project": self.P, "projectId": 5, "title": "T", "license": "L", "models": ["1", 2], "ssel": [self.P] * 20, "stamp": self.P,
                "stampInfo": {"uuid": self.P, "abbr": "AB", "title": "S", "color": 3}, "token": "secret", "objs": [1, 2, 3]}
        out = object_data_checker.clean_session_projects([good, {"conn": "c1", "project": "short", "models": ["1"]}, {"conn": "c1", "project": self.P, "models": []}, "x", good])
        self.assertEqual(len(out), 1)  # bad entries dropped, the project saved twice kept once
        many = [dict(good, project="%036d" % i) for i in range(20)]
        self.assertEqual(len(object_data_checker.clean_session_projects(many)), object_data_checker.MAX_PROJECTS)  # list capped
        self.assertEqual(out[0]["models"], ["1", "2"])
        self.assertEqual(len(out[0]["ssel"]), object_data_checker.MAX_SETS)
        self.assertNotIn("token", out[0])
        self.assertNotIn("objs", out[0])
        self.assertEqual(object_data_checker.clean_session_projects("nope"), [])


class _Reply:
    """A stand-in for what urlopen returns."""
    def __init__(self, raw, on_read=None):
        self.raw, self.on_read = raw, on_read

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        if self.on_read:
            self.on_read()
        return self.raw


class SignInAndReplies(unittest.TestCase):
    def setUp(self):
        self.conn = config.Connection("c-test", region_ids()[0], "id", "secret")
        SESSION.setdefault("port", 8000)
        self.real = revizto_api.urllib.request.urlopen
        self.writes = SESSION["writes_allowed"]
        revizto_api.AUTH.sign_out(self.conn.id)

    def tearDown(self):
        revizto_api.urllib.request.urlopen = self.real
        SESSION["writes_allowed"] = self.writes
        revizto_api.AUTH.sign_out(self.conn.id)

    def test_a_sign_in_link_expires_after_ten_minutes(self):
        url = revizto_api.AUTH.start(self.conn)
        state = url.split("state=")[1].split("&")[0]
        revizto_api.AUTH.pending[state]["t"] -= revizto_api.PENDING_SECONDS + 1   # nothing else cleared it out: only the age can stop it
        revizto_api.urllib.request.urlopen = lambda *a, **k: self._token_reply()
        with self.assertRaises(ApiError):
            revizto_api.AUTH.finish(state, "code")
        self.assertFalse(revizto_api.AUTH.signed_in(self.conn.id))

    def test_nothing_is_written_while_read_only_is_on(self):
        seen = []
        revizto_api.urllib.request.urlopen = lambda *a, **k: seen.append(1) or _Reply(b"{}")
        SESSION["writes_allowed"] = False
        for kw in ({"form": {"a": "b"}}, {"files": {"f": ("a.txt", b"x", "text/plain")}}, {"body": {"a": 1}, "write": True}):
            with self.assertRaises(ApiError):
                revizto_api.call(self.conn, "POST", "/v5/anything", **kw)
        self.assertEqual(seen, [])   # nothing was even sent
        SESSION["writes_allowed"] = True
        url = revizto_api.AUTH.start(self.conn)
        revizto_api.urllib.request.urlopen = lambda *a, **k: self._token_reply()
        revizto_api.AUTH.finish(url.split("state=")[1].split("&")[0], "code")
        revizto_api.urllib.request.urlopen = lambda *a, **k: _Reply(b'{"result": 0, "data": 1}')
        self.assertEqual(revizto_api.call(self.conn, "POST", "/v5/anything", form={"a": "b"}), 1)   # allowed once Read-only is off
        SESSION["writes_allowed"] = False
        self.assertEqual(revizto_api.call(self.conn, "POST", "/v5/tree", body={"a": 1}), 1)   # a read that uses POST still works in Read-only mode
        self.assertEqual(revizto_api.call(self.conn, "POST", "/v5/tree", body={"a": 1}, write=False), 1)

    def test_a_write_waiting_to_retry_is_refused_if_read_only_is_switched_on(self):
        SESSION["writes_allowed"] = True
        url = revizto_api.AUTH.start(self.conn)
        revizto_api.urllib.request.urlopen = lambda *a, **k: self._token_reply()
        revizto_api.AUTH.finish(url.split("state=")[1].split("&")[0], "code")
        calls = []

        def busy(*a, **k):
            calls.append(1)
            raise revizto_api.urllib.error.HTTPError("u", 429, "Too Many Requests", {"Retry-After": "1"}, None)
        revizto_api.urllib.request.urlopen = busy
        real_sleep = revizto_api.time.sleep
        revizto_api.time.sleep = lambda s: SESSION.__setitem__("writes_allowed", False)   # Read-only is switched on during the wait
        try:
            with self.assertRaises(ApiError) as cm:
                revizto_api.call(self.conn, "POST", "/v5/comment/add", form={"a": "b"})
        finally:
            revizto_api.time.sleep = real_sleep
        self.assertIn("read-only", str(cm.exception))
        self.assertEqual(len(calls), 1)   # the retry was never sent

    def test_a_photo_without_altitude_gets_a_warning(self):
        from tools import issue_creator_from_photos as pc
        self.assertEqual(pc.position_warnings({"lat": 1.0, "alt": 12.0}), [])
        self.assertEqual(pc.position_warnings({"lat": None, "alt": None}), [])   # no position at all: nothing was placed
        self.assertIn("no altitude", pc.position_warnings({"lat": 1.0, "alt": None})[0])

    def _token_reply(self, on_read=None):
        return _Reply(json.dumps({"result": 0, "access_token": "a", "refresh_token": "r", "expires_in": 3600}).encode(), on_read)

    def test_signing_out_cancels_a_sign_in_that_was_already_open(self):
        url = revizto_api.AUTH.start(self.conn)
        state = url.split("state=")[1].split("&")[0]
        revizto_api.AUTH.sign_out(self.conn.id)   # the user signs out after the sign-in tab was opened
        revizto_api.urllib.request.urlopen = lambda *a, **k: self._token_reply()
        with self.assertRaises(ApiError):
            revizto_api.AUTH.finish(state, "code")
        self.assertFalse(revizto_api.AUTH.signed_in(self.conn.id))

    def test_signing_out_during_the_token_exchange_wins(self):
        url = revizto_api.AUTH.start(self.conn)
        state = url.split("state=")[1].split("&")[0]
        revizto_api.urllib.request.urlopen = lambda *a, **k: self._token_reply(lambda: revizto_api.AUTH.sign_out(self.conn.id))
        with self.assertRaises(ApiError):
            revizto_api.AUTH.finish(state, "code")
        self.assertFalse(revizto_api.AUTH.signed_in(self.conn.id))

    def test_a_user_lookup_started_before_a_sign_out_or_new_sign_in_is_discarded(self):
        def signed_in():
            url = revizto_api.AUTH.start(self.conn)
            revizto_api.urllib.request.urlopen = lambda *a, **k: self._token_reply()
            revizto_api.AUTH.finish(url.split("state=")[1].split("&")[0], "code")
        signed_in()
        revizto_api.USER_EMAIL.pop(self.conn.id, None)

        def user_reply(then):
            return _Reply(json.dumps({"result": 0, "data": {"email": "old@example.com"}}).encode(), then)
        for again in (False, True):   # the user signs out during the lookup; or signs out and in as someone else
            def then():
                revizto_api.AUTH.sign_out(self.conn.id)
                if again:
                    signed_in()
            revizto_api.urllib.request.urlopen = lambda *a, **k: user_reply(then)
            if not again:
                signed_in()
                revizto_api.USER_EMAIL.pop(self.conn.id, None)
                revizto_api.urllib.request.urlopen = lambda *a, **k: user_reply(then)
            with self.assertRaises(ApiError):
                revizto_api.current_user_email(self.conn)
            self.assertNotIn(self.conn.id, revizto_api.USER_EMAIL)
            if not again:
                signed_in()
        revizto_api.urllib.request.urlopen = lambda *a, **k: user_reply(None)   # nothing changed: the email is returned and remembered
        self.assertEqual(revizto_api.current_user_email(self.conn), "old@example.com")
        self.assertEqual(revizto_api.USER_EMAIL[self.conn.id], "old@example.com")

    def test_a_normal_sign_in_still_works(self):
        url = revizto_api.AUTH.start(self.conn)
        state = url.split("state=")[1].split("&")[0]
        revizto_api.urllib.request.urlopen = lambda *a, **k: self._token_reply()
        self.assertEqual(revizto_api.AUTH.finish(state, "code"), self.conn.id)
        self.assertTrue(revizto_api.AUTH.signed_in(self.conn.id))

    def test_an_empty_or_cut_off_reply_is_an_api_error_and_a_write_is_not_retried(self):
        SESSION["writes_allowed"] = True   # the write is attempted here; tearDown puts Read-only back
        url = revizto_api.AUTH.start(self.conn)
        revizto_api.urllib.request.urlopen = lambda *a, **k: self._token_reply()
        revizto_api.AUTH.finish(url.split("state=")[1].split("&")[0], "code")
        calls = []

        def bad(*a, **k):
            calls.append(1)
            return _Reply(b"")
        revizto_api.urllib.request.urlopen = bad
        with self.assertRaises(ApiError) as cm:
            revizto_api.call(self.conn, "POST", "/v5/comment/add", form={"a": "b"})
        self.assertIn("check Revizto", str(cm.exception))
        self.assertEqual(len(calls), 1)

        def cut(*a, **k):
            def boom():
                raise http.client.IncompleteRead(b"{")
            return _Reply(b"", boom)
        revizto_api.urllib.request.urlopen = cut
        with self.assertRaises(ApiError):
            revizto_api.call(self.conn, "GET", "/v5/user")

    def test_a_failed_issue_type_lookup_is_raised_and_not_remembered(self):
        from tools import issue_creator_from_photos as pc
        tpl = {"uuid": "s" * 36, "role": 1, "abbr": "QA", "type": "Clash"}
        real = (pc.issues.stamp_templates, pc.issues.issue_types)
        pc._CACHE.clear()
        pc.issues.stamp_templates = lambda *a, **k: [tpl]

        def down(*a, **k):
            raise ApiError("Revizto is busy")
        pc.issues.issue_types = down
        try:
            with self.assertRaises(ApiError):
                pc._stamp(self.conn, "p" * 36, "s" * 36)
            self.assertEqual(len(pc._CACHE), 0)   # the failure was not remembered as "no type"
            pc.issues.issue_types = lambda *a, **k: [{"name": " clash ", "uuid": "t-1"}]
            self.assertEqual(pc._stamp(self.conn, "p" * 36, "s" * 36)[1:], ("t-1", None))
            pc._CACHE.clear()
            pc.issues.issue_types = lambda *a, **k: [{"name": "Other", "uuid": "t-2"}]
            _, uuid_, warn = pc._stamp(self.conn, "p" * 36, "s" * 36)
            self.assertIsNone(uuid_)
            self.assertIn("was not found", warn)   # a type that really is missing is reported once, not silently dropped
        finally:
            pc.issues.stamp_templates, pc.issues.issue_types = real
            pc._CACHE.clear()

    def test_property_names_keep_their_spelling(self):
        from core import project_data
        real = project_data.call
        project_data.call = lambda *a, **k: [{"categoryDisplayName": "Item ", "displayName": "Code ", "valueType": "string"}, {"categoryDisplayName": " ", "displayName": "x"}]
        try:
            out = project_data.property_definitions(None, "p")
        finally:
            project_data.call = real
        self.assertEqual([(p["c"], p["n"]) for p in out], [("Item ", "Code ")])   # blank names are skipped, the others are not trimmed


if __name__ == "__main__":
    unittest.main()
