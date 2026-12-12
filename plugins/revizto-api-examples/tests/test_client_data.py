"""Where client data lives: the standard folder, a folder the user chooses, or memory only; and the encrypted Client Secret."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["REVIZTO_API_EXAMPLES_DATA"] = tempfile.mkdtemp(prefix="revizto-api-examples-test-")   # always a fresh temporary folder, never saved data

from core import config  # noqa: E402
config.SAVING_SUPPORTED = True   # saving is offered on Windows only; the tests exercise it on every system
if not config.USER_DATA.is_relative_to(Path(tempfile.gettempdir()).resolve()):   # a test run deletes saved settings and client data: never the real ones
    raise SystemExit("The tests must run on a temporary data folder, not on %s" % config.USER_DATA)
from core.revizto_api import region_ids  # noqa: E402

SECRET = "super-secret-value-123"


class ClientData(unittest.TestCase):
    def setUp(self):
        config._release(config._STATE.pop("datalock", None))   # a lock left by an earlier test would keep its folder from being removed
        shutil.rmtree(config.USER_DATA / config.CLIENT_SUBFOLDER, ignore_errors=True)
        config.SETTINGS_FILE.unlink(missing_ok=True)
        config._MEM.clear()
        self.custom = Path(tempfile.mkdtemp(prefix="revizto-api-examples-custom-"))
        self.addCleanup(shutil.rmtree, self.custom, True)

    def tearDown(self):
        config.set_client_data("standard")
        config._release(config._STATE.pop("datalock", None))
        shutil.rmtree(config.USER_DATA / config.CLIENT_SUBFOLDER, ignore_errors=True)
        config._MEM.clear()

    def add(self):
        return config.add_connection(region_ids()[0], "cid", SECRET, region_ids())

    def test_nothing_is_saved_until_the_user_chooses(self):
        self.assertEqual(config.client_data_status()["mode"], "unset")
        self.assertTrue(config.client_data_status()["needsChoice"])
        self.assertIsNone(config.client_dir())
        c = self.add()
        self.assertEqual(config.get_connection(c.id).client_secret, SECRET)   # usable in this session
        self.assertFalse((config.USER_DATA / config.CLIENT_SUBFOLDER).exists())

    def test_standard_folder_keeps_the_secret_encrypted_on_windows(self):
        config.set_client_data("standard")
        c = self.add()
        f = config.client_dir() / "connections.json"
        text = f.read_text(encoding="utf-8")
        self.assertIn("cid", text)   # the rest stays readable
        if os.name == "nt":
            self.assertNotIn(SECRET, text)
            self.assertIn("client_secret_protected", text)
        self.assertEqual(config.get_connection(c.id).client_secret, SECRET)

    @unittest.skipUnless(os.name == "nt", "DPAPI is Windows only")
    def test_a_secret_that_cannot_be_decrypted_is_left_out_with_a_count(self):
        config.set_client_data("standard")
        config.client_write("connections.json", {"version": 3, "connections": [
            {"id": "x", "region": region_ids()[0], "client_id": "c", "client_secret_protected": "AAAA", "accounts": []}]})
        self.assertEqual(config.load_connections(), [])
        self.assertEqual(config.client_data_status()["locked"], 1)

    @unittest.skipUnless(os.name == "nt", "DPAPI is Windows only")
    def test_locked_accounts_survive_saving_and_moving_the_others(self):
        config.set_client_data("standard")
        locked = {"id": "x", "region": region_ids()[0], "client_id": "c", "client_secret_protected": "AAAA", "accounts": []}
        config.client_write("connections.json", {"version": 3, "connections": [locked]})
        self.add()   # saving another account must not delete the one that cannot be opened here
        raw = config.client_read("connections.json")["connections"]
        self.assertIn(locked, raw)
        self.assertEqual(len(raw), 2)
        config.set_client_data("custom", str(self.custom / "mine"))   # nor must moving
        self.assertIn(locked, config.client_read("connections.json")["connections"])

    @unittest.skipUnless(os.name == "nt", "DPAPI is Windows only")
    def test_a_move_copies_the_file_when_every_account_is_locked(self):
        config.set_client_data("standard")
        locked = {"id": "x", "region": region_ids()[0], "client_id": "c", "client_secret_protected": "AAAA", "accounts": []}
        config.client_write("connections.json", {"version": 3, "connections": [locked]})
        self.assertEqual(config.load_connections(), [])   # nothing usable, but the record must not be lost
        config.set_client_data("custom", str(self.custom / "mine"))
        self.assertEqual(config.client_read("connections.json")["connections"], [locked])

    def test_the_move_marker_stays_until_the_new_location_is_saved(self):
        config.set_client_data("standard")
        self.add()
        target = self.custom / "mine"
        real, seen = config._write_choice, []
        def spy(*a, **k):
            seen.append((target / config.MARKER).exists())
            return real(*a, **k)
        config._write_choice = spy
        try:
            config.set_client_data("custom", str(target))
        finally:
            config._write_choice = real
        self.assertEqual(seen, [True])   # a stop at this moment leaves the marker, so the half-finished copy is not trusted later
        self.assertFalse((target / config.MARKER).exists())   # and it is gone once the choice is saved

    def test_a_lock_that_cannot_be_opened_means_this_copy_saves_nothing(self):
        saved = dict(config._STATE)
        lockpath = config.USER_DATA / "instance.lock"
        config.USER_DATA.mkdir(parents=True, exist_ok=True)
        lockpath.unlink(missing_ok=True)
        lockpath.mkdir()   # a folder in its place: opening it as a file fails
        try:
            self.assertFalse(config.claim_data_folder())
            self.assertIsNone(config.client_dir())
        finally:
            lockpath.rmdir()
            config._STATE.clear()
            config._STATE.update(saved)

    def test_the_data_folder_override_cannot_point_inside_the_program_folder(self):
        import subprocess
        for inside in (config.ROOT / "user-data", config.ROOT):
            env = dict(os.environ, REVIZTO_API_EXAMPLES_DATA=str(inside))
            r = subprocess.run([sys.executable, "-B", "-c", "import core.config"], cwd=str(config.ROOT), env=env, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0, inside)
            self.assertIn("outside the program folder", r.stderr)
        env = dict(os.environ, REVIZTO_API_EXAMPLES_DATA=str(self.custom))
        self.assertEqual(subprocess.run([sys.executable, "-B", "-c", "import core.config"], cwd=str(config.ROOT), env=env, capture_output=True).returncode, 0)

    def _holder(self):
        """Stands in for another copy of the program: tests clean up whatever lock it still holds."""
        held = []
        self.addCleanup(lambda: [f.close() for f in held])
        return held

    def test_a_folder_in_use_by_another_copy_cannot_be_chosen(self):
        config.set_client_data("standard")
        c = self.add()
        old = config.client_dir()
        target = self.custom / "mine"
        target.mkdir()
        held = self._holder()
        held.append(config._try_lock(target / config.LOCK_NAME))   # the other copy
        self.assertIsNotNone(held[0])
        with self.assertRaises(config.ConfigError) as cm:
            config.set_client_data("custom", str(target))
        self.assertIn("Another copy", str(cm.exception))
        self.assertEqual(config.client_dir(), old)   # nothing moved
        self.assertEqual(config.get_connection(c.id).client_secret, SECRET)

    def test_the_lock_follows_the_data_to_its_new_folder(self):
        config.set_client_data("standard")
        self.add()
        old = config.client_dir()
        config._STATE["datalock"] = config._folder_lock(old)   # as claim_data_folder does at start-up
        target = self.custom / "mine"
        config.set_client_data("custom", str(target))
        probe = config._try_lock(old / config.LOCK_NAME)
        self.assertIsNotNone(probe)   # the old folder is free again
        probe.close()
        self.assertIsNone(config._try_lock(target / config.LOCK_NAME))   # and this copy holds the new one

    def test_the_old_folder_stays_locked_until_its_files_are_removed(self):
        config.set_client_data("standard")
        self.add()
        old = config.client_dir()
        config._STATE["datalock"] = config._folder_lock(old)
        real, seen = config._delete_client_files, []
        def spy(folder):
            probe = config._try_lock(folder / config.LOCK_NAME)
            seen.append(probe is None)   # still held while the files are being deleted
            if probe:
                probe.close()
            return real(folder)
        config._delete_client_files = spy
        try:
            config.set_client_data("custom", str(self.custom / "mine"))
        finally:
            config._delete_client_files = real
        self.assertEqual(seen, [True])
        probe = config._try_lock(old / config.LOCK_NAME)
        self.assertIsNotNone(probe)   # and free afterwards
        probe.close()

    def _restart_on(self, folder):
        """Forget the locks as a fresh start would, then claim them again for the chosen folder."""
        saved = dict(config._STATE)
        if config._STATE.get("lockfile"):
            config._STATE.pop("lockfile").close()
        config._release(config._STATE.pop("datalock", None))
        return saved

    def test_a_missing_client_folder_is_created_and_locked_at_start(self):
        target = self.custom / "mine"
        config.set_client_data("custom", str(target))
        saved = self._restart_on(target)
        shutil.rmtree(target)   # the folder went missing while the program was closed
        try:
            self.assertTrue(config.claim_data_folder())
            self.assertTrue(target.exists())
            self.assertIsNone(config._try_lock(target / config.LOCK_NAME))   # created, and held by this copy
        finally:
            if config._STATE.get("lockfile"):
                config._STATE.pop("lockfile").close()
            config._release(config._STATE.pop("datalock", None))
            config._STATE.clear()
            config._STATE.update(saved)

    def test_a_client_folder_that_cannot_be_created_means_this_copy_saves_nothing(self):
        target = self.custom / "mine"
        config.set_client_data("custom", str(target))
        saved = self._restart_on(target)
        shutil.rmtree(target)
        target.write_text("a file where the folder should be", encoding="utf-8")
        try:
            self.assertFalse(config.claim_data_folder())
            self.assertIsNone(config.client_dir())
            self.assertIn("cannot be used", config.client_data_status()["notice"])
        finally:
            if config._STATE.get("lockfile"):
                config._STATE.pop("lockfile").close()
            config._STATE.clear()
            config._STATE.update(saved)
            target.unlink()

    def test_a_folder_with_a_move_marker_is_refused_and_nothing_is_deleted(self):
        target = self.custom / "mine"
        target.mkdir()
        config.write_json(target / "connections.json", {"version": 3, "connections": []})
        (target / config.MARKER).write_text("x", encoding="utf-8")
        with self.assertRaises(config.ConfigError) as cm:
            config.set_client_data("custom", str(target))
        self.assertIn("marker", str(cm.exception))
        self.assertTrue((target / "connections.json").exists())
        self.assertTrue((target / config.MARKER).exists())

    def test_a_copy_started_on_a_folder_another_copy_uses_saves_nothing(self):
        saved = dict(config._STATE)
        config.set_client_data("custom", str(self.custom / "mine"))
        config._release(config._STATE.pop("datalock"))   # as if it had not been taken yet, as at a fresh start
        held = self._holder()
        held.append(config._try_lock(self.custom / "mine" / config.LOCK_NAME))   # the other copy
        try:
            self.assertFalse(config.claim_data_folder())
            self.assertIsNone(config.client_dir())
        finally:
            if config._STATE.get("lockfile"):
                config._STATE.pop("lockfile").close()
            config._release(config._STATE.pop("datalock", None))
            config._STATE.clear()
            config._STATE.update(saved)
            config.set_client_data("standard")

    def test_saving_is_offered_on_windows_only(self):
        src = (Path(config.__file__)).read_text(encoding="utf-8")
        self.assertIn('SAVING_SUPPORTED = os.name == "nt"', src)   # the data-folder override must not switch saving on elsewhere

    def test_preferences_and_terms_stay_in_the_standard_folder_and_the_folder_default_is_client_data(self):
        config.save_settings(8765, True, csv_folder="C:\\Files")
        self.assertEqual(config.load_settings()["csv_folder"], "")   # not chosen yet: memory only, not remembered
        config.set_client_data("standard")
        config.save_settings(8765, True, csv_folder="C:\\Files", unit="feet")
        self.assertEqual(config.load_settings()["csv_folder"], "C:\\Files")
        self.assertNotIn("csv_folder", config.SETTINGS_FILE.read_text(encoding="utf-8"))
        self.assertTrue((config.client_dir() / "client-preferences.json").exists())

    def test_moving_to_a_chosen_folder_moves_everything_and_cleans_up(self):
        config.set_client_data("standard")
        self.add()
        config.client_write("csv-issue-runs.json", {"version": 1, "files": {}})
        old = config.client_dir()
        warnings = config.set_client_data("custom", str(self.custom / "mine"))
        self.assertEqual(warnings, [])
        self.assertEqual(config.client_dir(), Path(os.path.realpath(str(self.custom / "mine"))))
        self.assertTrue((config.client_dir() / "connections.json").exists())
        self.assertTrue((config.client_dir() / "csv-issue-runs.json").exists())
        self.assertFalse((old / "connections.json").exists())
        self.assertEqual(config.load_connections()[0].client_secret, SECRET)

    def test_a_chosen_folder_must_be_outside_the_program_folder_and_absolute(self):
        for bad in (str(config.ROOT), str(config.ROOT / "data"), "relative\\folder", "", "a\nb"):
            with self.assertRaises(config.ConfigError, msg=bad):
                config.set_client_data("custom", bad)
        self.assertEqual(config.client_data_status()["mode"], "unset")

    def test_a_folder_that_already_holds_saved_data_is_used_as_it_is(self):
        config.set_client_data("custom", str(self.custom))
        self.add()
        config.set_client_data("standard")   # moved to the standard folder; the custom one is now empty
        shutil.copytree(config.client_dir(), self.custom, dirs_exist_ok=True)   # a copy of saved data placed in a chosen folder
        w = config.set_client_data("custom", str(self.custom))
        self.assertTrue(any("already contained" in x for x in w))
        self.assertEqual(config.load_connections()[0].client_secret, SECRET)
        self.assertTrue((config.USER_DATA / config.CLIENT_SUBFOLDER / "connections.json").exists())   # the previous location was not deleted

    def test_stop_saving_deletes_the_files_but_keeps_the_session_working(self):
        config.set_client_data("standard")
        c = self.add()
        d = config.client_dir()
        config.set_client_data("none")
        self.assertFalse((d / "connections.json").exists())
        self.assertIsNone(config.client_dir())
        self.assertEqual(config.get_connection(c.id).client_secret, SECRET)
        self.assertFalse(config.client_data_status()["saving"])
        self.assertFalse(config.client_data_status()["needsChoice"])   # the answer is remembered

    def test_forget_deletes_everything_saved(self):
        config.set_client_data("standard")
        self.add()
        config.forget_client_data()
        self.assertEqual(config.load_connections(), [])
        self.assertFalse((config.client_dir() / "connections.json").exists())

    def test_a_move_that_fails_changes_nothing(self):
        config.set_client_data("standard")
        c = self.add()
        old = config.client_dir()
        real = config._connection_rows   # stands in for the encryption failing (on Windows) or any other failure while the copy is made
        config._connection_rows = lambda conns, encrypt: (_ for _ in ()).throw(RuntimeError("cannot prepare the accounts"))
        try:
            with self.assertRaises(config.ConfigError):
                config.set_client_data("custom", str(self.custom / "mine"))
        finally:
            config._connection_rows = real
        self.assertEqual(config.client_dir(), old)   # the choice did not move
        self.assertEqual(config.get_connection(c.id).client_secret, SECRET)
        self.assertFalse((self.custom / "mine" / "connections.json").exists())   # and nothing was left in the new folder

    def test_a_move_stops_when_the_old_data_cannot_be_read(self):
        config.set_client_data("standard")
        self.add()
        old = config.client_dir()
        (old / "csv-issue-runs.json").write_text("{ not json", encoding="utf-8")
        with self.assertRaises(config.ConfigError):
            config.set_client_data("custom", str(self.custom / "mine"))
        self.assertEqual(config.client_dir(), old)
        self.assertTrue((old / "connections.json").exists())   # nothing was deleted
        self.assertFalse((self.custom / "mine" / "connections.json").exists())

    def test_a_move_stops_when_a_saved_file_holds_null(self):
        config.set_client_data("standard")
        self.add()
        old = config.client_dir()
        (old / "csv-issue-runs.json").write_text("null", encoding="utf-8")   # a progress file that is there but empty of meaning
        with self.assertRaises(config.ConfigError) as cm:
            config.set_client_data("custom", str(self.custom / "mine"))
        self.assertIn("csv-issue-runs.json", str(cm.exception))
        self.assertEqual(config.client_dir(), old)
        self.assertEqual((old / "csv-issue-runs.json").read_text(encoding="utf-8"), "null")   # kept, not dropped

    def test_a_move_stops_when_the_accounts_file_has_the_wrong_shape(self):
        config.set_client_data("standard")
        old = config.client_dir()
        for text in ("null", "[]", '{"connections": {"a": 1}}', '{"connections": "x"}'):
            (old / "connections.json").write_text(text, encoding="utf-8")
            with self.assertRaises(config.ConfigError, msg=text):
                config.set_client_data("custom", str(self.custom / "mine"))
            self.assertEqual((old / "connections.json").read_text(encoding="utf-8"), text)   # kept, not deleted
            self.assertEqual(config.client_dir(), old)

    def test_a_move_stops_when_an_account_record_is_malformed(self):
        config.set_client_data("standard")
        old = config.client_dir()
        good = {"id": "a", "region": region_ids()[0], "client_id": "c", "client_secret": "placeholder", "accounts": []}
        for bad in ({"region": region_ids()[0], "client_id": "c2", "client_secret": "placeholder"},   # no id, but the Client ID and Secret are still there
                    "text", None, {"id": "b", "region": "", "client_id": "c3"}):
            text = json.dumps({"version": 3, "connections": [good, bad]})
            (old / "connections.json").write_text(text, encoding="utf-8")
            with self.assertRaises(config.ConfigError, msg=str(bad)):
                config.set_client_data("custom", str(self.custom / "mine"))
            self.assertEqual((old / "connections.json").read_text(encoding="utf-8"), text)   # nothing was lost
            self.assertEqual(config.client_dir(), old)

    def test_a_second_copy_cannot_save_preferences(self):
        config._STATE["shared"] = True
        try:
            with self.assertRaises(config.ConfigError):
                config.save_settings(8765, True, unit="feet")
        finally:
            config._STATE.pop("shared")
        self.assertEqual(config.save_settings(8765, True, unit="feet")["unit"], "feet")   # the first copy still can

    def test_a_move_is_undone_when_the_choice_cannot_be_written(self):
        config.set_client_data("standard")
        c = self.add()
        old = config.client_dir()
        real = config._write_choice
        config._write_choice = lambda *a, **k: (_ for _ in ()).throw(OSError("disk full"))
        try:
            with self.assertRaises(config.ConfigError):
                config.set_client_data("custom", str(self.custom / "mine"))
        finally:
            config._write_choice = real
        self.assertEqual(config.client_dir(), old)
        self.assertEqual(config.get_connection(c.id).client_secret, SECRET)
        mine = self.custom / "mine"
        self.assertFalse(mine.exists() and any(p.name != config.LOCK_NAME for p in mine.iterdir()))   # no copy and no marker left behind

    @unittest.skipUnless(os.name == "nt", "plaintext secrets are encrypted on Windows only")
    def test_a_plaintext_secret_in_an_adopted_folder_is_encrypted(self):
        config.write_json(self.custom / "connections.json", {"version": 1, "connections": [
            {"id": "old1", "region": region_ids()[0], "client_id": "c", "client_secret": SECRET, "accounts": []}]})
        config.set_client_data("custom", str(self.custom))
        text = (self.custom / "connections.json").read_text(encoding="utf-8")
        self.assertNotIn(SECRET, text)
        self.assertEqual(config.get_connection("old1").client_secret, SECRET)

    def test_a_file_that_cannot_be_deleted_is_reported_not_hidden(self):
        from unittest import mock
        config.set_client_data("standard")
        self.add()
        with mock.patch("pathlib.Path.unlink", side_effect=PermissionError(13, "Access is denied")):
            with self.assertRaises(config.ConfigError) as cm:
                config.forget_client_data()
        self.assertIn("connections.json", str(cm.exception))
        config.forget_client_data()   # once it can be deleted, it works
        self.assertFalse((config.client_dir() / "connections.json").exists())

    def test_reads_and_writes_wait_for_a_move_in_progress(self):
        import threading
        config.set_client_data("standard")
        done = []
        with config._LOCK:   # a move holds this lock
            t = threading.Thread(target=lambda: (config.client_write("csv-issue-runs.json", {"version": 1, "files": {}}), done.append(1)))
            t.start()
            t.join(0.3)
            self.assertEqual(done, [])   # the write waits
        t.join(2)
        self.assertEqual(done, [1])

    def test_a_journal_update_waits_for_a_location_change(self):
        import threading
        from core import csv_progress
        config.set_client_data("standard")
        done = []
        t = threading.Thread(target=lambda: (csv_progress.mark("fp", "p", "o", 1, "sending"), done.append(1)))
        with config._LOCK:   # a move is in progress
            t.start()
            t.join(0.3)
            self.assertEqual(done, [])   # the whole read-change-write waits, not just single reads and writes
        t.join(2)
        self.assertEqual(done, [1])
        self.assertEqual(csv_progress.rows("fp")[1]["state"], "sending")

    def test_a_second_copy_of_the_program_saves_nothing(self):
        saved = dict(config._STATE)
        try:
            config.set_client_data("standard")
            c = self.add()
            self.assertTrue(config.claim_data_folder())    # the first copy gets the lock
            first = config._STATE.pop("lockfile")
            try:
                with open(config.USER_DATA / "instance.lock", "a+") as probe:   # stands in for a second copy: it cannot get the lock
                    probe.seek(0)
                    if os.name == "nt":
                        import msvcrt
                        with self.assertRaises(OSError):
                            msvcrt.locking(probe.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl
                        with self.assertRaises(OSError):
                            fcntl.flock(probe, fcntl.LOCK_EX | fcntl.LOCK_NB)
                config._STATE["lockfile"] = first
                self.assertFalse(config.claim_data_folder())   # the real second copy
                self.assertEqual(config.client_dir(), None)    # keeps everything in memory
                self.assertTrue(config.client_data_status()["notice"])
                with self.assertRaises(config.ConfigError):
                    config.set_client_data("custom", str(self.custom / "x"))
                config.add_connection(region_ids()[0], "other", SECRET, region_ids())   # goes to memory only
                config._STATE.pop("shared")
                self.assertEqual(len(config.load_connections()), 1)   # the first copy's saved data is untouched
            finally:
                first.close()
        finally:
            config._release(config._STATE.pop("datalock", None))
            config._STATE.clear()
            config._STATE.update(saved)

    def test_the_standard_folder_is_outside_the_program_folder(self):
        self.assertNotIn(config.ROOT, [config.USER_DATA, *config.USER_DATA.parents])


if __name__ == "__main__":
    unittest.main()
