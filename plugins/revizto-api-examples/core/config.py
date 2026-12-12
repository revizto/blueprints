"""Where the program keeps what the user sets up, and the connections.

Nothing is kept inside the program folder, so copying or zipping the program never copies anyone's data.

* The standard folder of the current user (on Windows `%APPDATA%\\Revizto API Examples`) always holds the Terms acceptance
  record and the preferences (`settings.json`), including the choice about client data below.
* Client data is anything that reveals a client's accounts or projects: the connected accounts (Client ID and Client Secret),
  the CSV run journal, the last Object Data Checker session and the Pictures and Attachments Folder default. It is saved only
  if the user says yes, in the `Client data` folder inside the standard folder or in a folder the user chooses (never inside
  the program folder). Otherwise it is kept in memory and is gone when the program stops. Saving is offered on Windows only.
  On Windows the Client Secret is also encrypted for the current Windows user (DPAPI), so a copied file is useless elsewhere.

A connection is one Revizto account in one region together with the client ID and client secret of the custom app the user
created for it in the Revizto Developer portal (a custom app works on a single Revizto account).
"""
import base64
import copy
import json
import os
import re
import sys
import tempfile
import threading
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_FOLDER = "Revizto API Examples"
CLIENT_SUBFOLDER = "Client data"
# files that hold client data; everything else in the standard folder is general
CLIENT_FILES = ("connections.json", "csv-issue-runs.json", "object-data-checker-last-session.json", "client-preferences.json")
# REVIZTO_API_EXAMPLES_DATA is for tests and for people who want the standard folder somewhere else
_ENV = os.environ.get("REVIZTO_API_EXAMPLES_DATA")


def _standard_dir():
    if _ENV:
        folder = Path(_ENV).expanduser().resolve()
        if folder == ROOT or ROOT in folder.parents:   # the program folder is what gets zipped and shared: nothing of the user's may live in it
            raise SystemExit("REVIZTO_API_EXAMPLES_DATA must point to a folder outside the program folder (%s). Remove it or choose another folder." % ROOT)
        return folder
    if os.name == "nt":
        return Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")) / APP_FOLDER
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_FOLDER
    return Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")) / "revizto-api-examples"


USER_DATA = _standard_dir()
SETTINGS_FILE = USER_DATA / "settings.json"
SAVING_SUPPORTED = os.name == "nt"   # saving client data is offered on Windows only, where the Client Secret can be encrypted (tests switch it on explicitly)
CLIENT_MODES = ("standard", "custom", "none")
UNITS = ("meters", "feet")
SEPARATORS = ("comma", "semicolon", "tab")
DEFAULT_SETTINGS = {"port": 8765, "open_browser": True, "unit": "meters", "separator": "comma",
                    "camera_height": 1.0, "csv_folder": "", "photo_epsg": ""}
_LOCK = threading.RLock()


class ConfigError(Exception):
    """Something the user can fix: a bad value or an unknown connection."""


def _read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as e:
        raise ConfigError("Could not read %s: %s" % (path.name, e))


def write_json(path, data):
    """Write a JSON file in one step (a half-written file is never left behind) and keep it private where the system allows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, str(path))
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------- client data: where it lives, and the memory-only fallback ----------

_MEM = {}                      # client data held in memory when it is not saved on disk
_STATE = {"locked": 0}         # saved accounts that could not be unlocked (made by another Windows user or computer)


def _choice():
    """(mode, path) the user chose for client data: standard / custom / none, or unset until the first-run question is answered."""
    try:
        s = _read_json(SETTINGS_FILE, {}) or {}
    except ConfigError:
        s = {}
    c = s.get("client_data") if isinstance(s, dict) and isinstance(s.get("client_data"), dict) else {}
    mode = c.get("mode") if c.get("mode") in CLIENT_MODES else "unset"
    path = c.get("path") if isinstance(c.get("path"), str) else ""
    if mode == "custom" and not path:
        mode = "unset"
    if not SAVING_SUPPORTED or _STATE.get("shared"):
        mode = "none"   # a second copy of the program keeps client data in memory, so two copies never write the same files
    return mode, path


LOCK_NAME = ".instance.lock"   # inside a client-data folder: held by the one copy of the program that is using that folder


def _try_lock(path):
    """The open, locked file at `path`, or None when another process holds the lock. Raises OSError when the file cannot be opened at all.
    The operating system drops the lock when the program ends, however it ends."""
    f = open(path, "a+")
    try:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f


def _folder_lock(folder):
    """Lock the client-data folder, or reuse the lock this copy already holds on it. Returns (key, file), or None when another copy holds it."""
    key = os.path.normcase(os.path.realpath(str(folder)))
    held = _STATE.get("datalock")
    if held and held[0] == key:
        return held
    f = _try_lock(Path(folder) / LOCK_NAME)
    return (key, f) if f else None


def _release(pair):
    if pair:
        pair[1].close()


def _swap_data_lock():
    """Called when a new location has been saved: the lock taken on the new folder replaces the one on the old folder."""
    old, new = _STATE.pop("datalock", None), _STATE.pop("pending_lock", None)
    if old and old is not new:
        _STATE["retired_lock"] = old   # released by set_client_data once the old files have been removed: until then nobody else may take that folder
    if new:
        _STATE["datalock"] = new


def claim_data_folder():
    """Called once at start-up. The first copy of the program running for this user holds a lock for as long as it runs; a second copy cannot
    get it and keeps client data in memory only (nothing is read or written), so the two cannot overwrite each other's import progress or run
    the same import twice. Returns False for such a second copy. The operating system releases the lock when the program ends, however it ends."""
    try:
        USER_DATA.mkdir(parents=True, exist_ok=True)
        f = open(USER_DATA / "instance.lock", "a+")
    except OSError:
        _STATE["shared"] = True   # without the lock nothing stops two copies from using the same folder, so this one saves nothing
        return False
    f.close()
    try:
        f = _try_lock(USER_DATA / "instance.lock")
    except OSError:
        f = None
    if f is None:
        _STATE["shared"] = True
        return False
    _STATE["lockfile"] = f   # kept open on purpose
    # the folder the client data is saved in is locked as well: another user, or another data-folder setting, may point a second copy at the same folder
    d = client_dir()
    if d is not None:
        try:
            d.mkdir(parents=True, exist_ok=True)   # a missing folder would be recreated, unlocked, by the first write
            g = _folder_lock(d)
        except OSError as e:
            _STATE["shared"] = True
            _STATE["shared_note"] = "The folder %s cannot be used for saving (%s), so this copy keeps your accounts in memory only. Fix the folder, or choose another location in Settings, and start the program again." % (d, e.strerror or e)
            return False
        if g is None:
            _STATE["shared"] = True
            return False
        _STATE["datalock"] = g
    return True


def client_dir():
    """The folder client data is saved in, or None when it is kept in memory only."""
    mode, path = _choice()
    if mode == "standard":
        return USER_DATA / CLIENT_SUBFOLDER
    if mode == "custom":
        return Path(path)
    return None


def client_read(name, default=None):
    with _LOCK:   # the same lock as a change of location, so a read or write never interleaves with a move
        d = client_dir()
        if d is None:
            return copy.deepcopy(_MEM.get(name, default))
        return _read_json(d / name, default)


def client_write(name, data):
    with _LOCK:
        d = client_dir()
        if d is None:
            _MEM[name] = copy.deepcopy(data)
            return
        try:
            write_json(d / name, data)
        except OSError as e:
            raise ConfigError("Could not save in %s: %s. Change the location in Settings, or choose not to save your accounts." % (d, e.strerror or e))


def _dpapi(data, protect):
    """Encrypt or decrypt bytes for the current Windows user with the system's own DPAPI. Raises OSError if that is not possible."""
    if os.name != "nt":
        raise OSError("Encryption is only available on Windows")
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]
    buf = ctypes.create_string_buffer(data, len(data))
    src, out = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), BLOB()
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(out)):
        raise OSError("Windows could not %s the Client Secret" % ("encrypt" if protect else "decrypt"))
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        kernel32.LocalFree(ctypes.cast(out.pbData, ctypes.c_void_p))


def protect_secret(secret):
    return base64.b64encode(_dpapi(secret.encode("utf-8"), True)).decode("ascii")


def unprotect_secret(text):
    return _dpapi(base64.b64decode(text.encode("ascii")), False).decode("utf-8")


def _cloud_or_git(p):
    """Warnings about a chosen folder: synced to the cloud, or inside a Git working copy."""
    out = []
    names = [x.lower() for x in p.parts]
    if any(n.startswith(("onedrive", "dropbox", "google drive", "googledrive", "icloud", "box sync")) or n in ("box",) for n in names):
        out.append("This folder looks like it is synced to the cloud (OneDrive, Dropbox, Google Drive or similar), so your Client Secrets would be copied online.")
    if any((q / ".git").exists() for q in [p] + list(p.parents)):
        out.append("This folder is inside a Git working copy. Make sure it is never committed or pushed.")
    return out


def _check_custom(path):
    path = str(path or "").strip()
    if not path or len(path) > 1000 or re.search(r"[\x00-\x1f]", path):
        raise ConfigError("Type the full path of the folder.")
    p = Path(path)
    if not p.is_absolute():
        raise ConfigError("Type the full path of the folder, for example C:\\Revizto\\Client data.")
    p = Path(os.path.realpath(str(p)))
    root = Path(os.path.realpath(str(ROOT)))
    if p == root or root in p.parents:
        raise ConfigError("Choose a folder outside the program folder, so that copying the program never copies your data.")
    if p.exists() and not p.is_dir():
        raise ConfigError("That path is a file, not a folder.")
    return p


def _probe(folder):
    try:
        folder.mkdir(parents=True, exist_ok=True)
        t = folder / (".write-test-%s" % uuid.uuid4().hex[:8])
        t.write_text("x", encoding="utf-8")
        t.unlink()
    except OSError as e:
        raise ConfigError("Cannot save in %s: %s" % (folder, e.strerror or e))


def _write_choice(mode, path=""):
    with _LOCK:
        try:
            s = _read_json(SETTINGS_FILE, {}) or {}
        except ConfigError:
            s = {}
        s["client_data"] = {"mode": mode, "path": path}
        write_json(SETTINGS_FILE, s)
        _swap_data_lock()   # the choice is saved: from now on this copy holds the lock of the new folder only


def _delete_client_files(folder):
    """Delete the client data files in a folder. Returns a message naming what could not be deleted, or "" when all is gone."""
    failed = []
    for name in CLIENT_FILES:
        try:
            (folder / name).unlink()
        except FileNotFoundError:
            pass
        except OSError as e:
            failed.append("%s (%s)" % (name, e.strerror or e))
    try:
        folder.rmdir()   # only if it is now empty
    except OSError:
        pass
    if failed:
        return "These files could not be deleted from %s: %s. Close any program that uses them and delete them by hand." % (folder, ", ".join(failed))
    return ""


def client_data_status():
    mode, path = _choice()
    d = client_dir()
    notice = ""
    if d is not None and mode == "custom" and not d.exists():
        notice = "The folder %s was not found. Saved accounts are not available until it is back, or you choose another location." % d
    locked = 0
    if d is not None:
        try:
            load_connections()
            locked = _STATE["locked"]
        except ConfigError as e:
            notice = notice or str(e)
    if _STATE.get("plain_failed"):
        notice = notice or "The Client Secrets in the saved accounts file could not be encrypted, so they are still readable on disk. Connect the accounts again, or choose another location."
    if _STATE.get("shared_note"):
        notice = _STATE["shared_note"]
    elif _STATE.get("shared"):
        notice = "Another copy of the program is already running and using your saved data, so this copy keeps your accounts in memory only and saves nothing. Close the other copy and start this one again to use your saved accounts."
    return {"supported": SAVING_SUPPORTED, "mode": mode, "needsChoice": SAVING_SUPPORTED and mode == "unset", "saving": d is not None,
            "folder": str(d) if d else "", "standardFolder": str(USER_DATA / CLIENT_SUBFOLDER), "preferencesFolder": str(USER_DATA),
            "encrypted": os.name == "nt" and not _STATE.get("plain_failed"), "locked": locked, "notice": notice}


_ABSENT = {"__absent__": True}   # what client_read gives for a file that does not exist (a file holding null gives None)
MARKER = ".move-in-progress"   # present in a folder while a move into it is half done: such a folder is not saved data


def _unstage(folder):
    for name in CLIENT_FILES + (MARKER,):
        try:
            (folder / name).unlink()
        except OSError:
            pass


def _stage(folder, conns, others):
    """Write client data into a folder that holds none yet. On any failure what was written there is removed again.
    The marker file is written first and stays until the new location has been saved (set_client_data removes it then), so a move that was cut short
    on either side of that moment is recognised and cleaned up later."""
    written = []
    try:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / MARKER).write_text("A move of saved client data into this folder did not finish. These files can be deleted.\n", encoding="utf-8")
        written.append(MARKER)
        for name, v in others.items():
            write_json(folder / name, v)
            written.append(name)
        if conns or _STATE.get("locked_rows"):   # accounts that cannot be opened here are copied too
            write_json(folder / "connections.json", {"version": 3, "connections": _connection_rows(conns, os.name == "nt")})
            written.append("connections.json")
    except (OSError, ConfigError) as e:
        for name in written:
            try:
                (folder / name).unlink()
            except OSError:
                pass
        raise ConfigError("Could not save in %s: %s. Nothing was changed." % (folder, getattr(e, "strerror", None) or e))
    except Exception:
        for name in written:
            try:
                (folder / name).unlink()
            except OSError:
                pass
        raise ConfigError("Could not encrypt the Client Secrets for saving. Nothing was changed.")


def set_client_data(mode, path=""):
    try:
        return _set_client_data(mode, path)
    finally:
        pending = _STATE.pop("pending_lock", None)   # still here only when the move did not complete
        if pending and pending is not _STATE.get("datalock"):
            _release(pending)
        _release(_STATE.pop("retired_lock", None))   # the old folder is free for others now that its files are gone


def _set_client_data(mode, path=""):
    """Choose where client data is kept (standard / custom / none) and move what exists. The new choice takes effect only after everything
    has been copied there; if that fails, nothing changes. Returns the warnings about the chosen folder."""
    if not SAVING_SUPPORTED:
        raise ConfigError("Saving accounts on this computer is not offered on this system. They are kept in memory only.")
    if _STATE.get("shared"):
        raise ConfigError("Another copy of the program is already running and using your saved data, so this copy cannot change where it is saved. Close the other copy and start this one again.")
    if mode not in CLIENT_MODES:
        raise ConfigError("Choose where to save your accounts.")
    warnings = []
    with _LOCK:
        old = client_dir()
        if mode == "standard":
            new = USER_DATA / CLIENT_SUBFOLDER
        elif mode == "custom":
            new = _check_custom(path)
            warnings = _cloud_or_git(new)
        else:
            new = None
        if new is not None:
            _probe(new)
        same = new is not None and old is not None and os.path.normcase(os.path.realpath(str(new))) == os.path.normcase(os.path.realpath(str(old)))
        if same:
            return warnings
        choice = (mode, str(new) if mode == "custom" else "")
        if new is not None:   # no other copy of the program may be using that folder
            try:
                _STATE["pending_lock"] = _folder_lock(new)
            except OSError as e:
                raise ConfigError("Cannot save in %s: %s" % (new, e.strerror or e))
            if _STATE["pending_lock"] is None:
                _STATE.pop("pending_lock")
                raise ConfigError("Another copy of the program is using that folder. Close the other copy, or choose another folder.")
        if new is not None and (new / MARKER).exists():
            # either a move that was cut short, or a finished one whose marker could not be removed: the folder alone cannot tell, so nothing is deleted
            raise ConfigError("This folder has an unfinished-move marker and may contain saved client data. Choose another folder, or check what is in it and delete the file %s yourself." % (new / MARKER))
        if new is not None and any((new / n).exists() for n in CLIENT_FILES):
            # the folder already holds client data (for example copied from an older version): use it as it is
            _write_choice(*choice)
            _MEM.clear()
            warnings.append("That folder already contained saved data, which is now in use. What was saved in the previous location was left there.")
            try:
                load_connections()   # also encrypts any plaintext Client Secret found in it
            except ConfigError:
                pass
            return warnings
        # a file that cannot be read stops the move: carrying on without it would delete the only copy
        conns = load_connections()
        others = {}
        for name in CLIENT_FILES:
            if name != "connections.json":
                v = client_read(name, _ABSENT)
                if v == _ABSENT:
                    continue   # there is no such file
                if v is None:   # a file that is there but holds null: moving it would turn it into "nothing saved", which is not what it says
                    raise ConfigError("The saved file %s is not in the expected format, so the location was not changed. Fix or delete that file, then try again." % name)
                others[name] = v
        if new is not None:
            _stage(new, conns, others)   # raises, with nothing changed, if the copy or the encryption fails
            try:
                _write_choice(*choice)
            except (OSError, ConfigError) as e:
                _unstage(new)
                raise ConfigError("Could not save your choice: %s. Nothing was changed." % (getattr(e, "strerror", None) or e))
            try:
                (new / MARKER).unlink()   # the choice is saved: the copy is now the real thing
            except OSError:
                pass
            _MEM.clear()
        else:
            _MEM.clear()
            _MEM.update(copy.deepcopy(others))
            if conns or _STATE.get("locked_rows"):
                _MEM["connections.json"] = {"version": 3, "connections": _connection_rows(conns, False)}
            _write_choice(*choice)
        if old is not None:
            problem = _delete_client_files(old)
            if problem:
                raise ConfigError("Your accounts were moved, but the old copy is still there. " + problem)
    return warnings


def forget_client_data():
    """Delete everything saved as client data (and what is held in memory). The location choice stays."""
    with _LOCK:
        d = client_dir()
        _MEM.clear()
        if d is not None:
            problem = _delete_client_files(d)
            if problem:
                raise ConfigError(problem)

def load_settings():
    s = dict(DEFAULT_SETTINGS)
    try:
        s.update(_read_json(SETTINGS_FILE, {}) or {})
    except ConfigError:
        pass
    s["csv_folder"] = ""
    if client_dir() is not None:   # the folder default names a client's files, so it is client data
        try:
            s["csv_folder"] = (client_read("client-preferences.json", {}) or {}).get("csv_folder", "")
        except (ConfigError, AttributeError):
            pass
    try:
        s["port"] = int(s["port"])
    except (TypeError, ValueError):
        s["port"] = DEFAULT_SETTINGS["port"]
    s["open_browser"] = bool(s.get("open_browser", True))
    if s.get("unit") not in UNITS:
        s["unit"] = DEFAULT_SETTINGS["unit"]
    if s.get("separator") not in SEPARATORS:
        s["separator"] = DEFAULT_SETTINGS["separator"]
    try:
        h = float(s.get("camera_height"))
        s["camera_height"] = h if 0 <= h <= 1000 and h == h else DEFAULT_SETTINGS["camera_height"]
    except (TypeError, ValueError):
        s["camera_height"] = DEFAULT_SETTINGS["camera_height"]
    folder = s.get("csv_folder")
    s["csv_folder"] = folder.strip() if isinstance(folder, str) and len(folder) <= 1000 and not re.search(r"[\x00-\x1f]", folder) else ""
    epsg = str(s.get("photo_epsg") or "").strip()
    s["photo_epsg"] = epsg if re.fullmatch(r"[0-9]{3,6}", epsg) else ""
    return s


class Connection:
    """One Revizto account in one region, with the credentials of the custom app made for it."""
    __slots__ = ("id", "region", "client_id", "client_secret", "accounts")

    def __init__(self, id, region, client_id, client_secret, accounts=None):
        self.id, self.region, self.client_id, self.client_secret = id, region, client_id, client_secret
        self.accounts = list(accounts or [])   # names of the Revizto accounts the custom app is authorized for, learned at sign-in

    def public(self):
        """What the page may see: never the secret itself."""
        return {"id": self.id, "region": self.region, "client_id": self.client_id, "has_secret": bool(self.client_secret), "accounts": self.accounts}

    def as_dict(self):
        return {"id": self.id, "region": self.region, "client_id": self.client_id, "client_secret": self.client_secret, "accounts": self.accounts}


def _check_secret(client_secret):
    client_secret = str(client_secret or "").strip()
    if not client_secret:
        raise ConfigError("Enter the Client Secret of your custom app.")
    if re.search(r"\s", client_secret) or len(client_secret) > 500:
        raise ConfigError("The Client Secret must not contain spaces.")
    return client_secret


def _clean(region, client_id, client_secret, region_ids):
    region, client_id = str(region or "").strip(), str(client_id or "").strip()
    if region not in region_ids:
        raise ConfigError("Choose a Revizto region from the list.")
    if not client_id or re.search(r"\s", client_id) or len(client_id) > 200:
        raise ConfigError("Enter the Client ID of your custom app (no spaces).")
    return region, client_id, _check_secret(client_secret)


def load_connections():
    with _LOCK:
        data = client_read("connections.json", {"connections": []})
        if not isinstance(data, dict) or not isinstance(data.get("connections"), list):   # a file of the wrong shape is not "no accounts": nothing may be moved or deleted on that basis
            raise ConfigError("The saved accounts file (connections.json) is not in the expected format. Fix or delete that file, then try again.")
        if any(not (isinstance(c, dict) and c.get("id") and c.get("region") and c.get("client_id")) for c in data["connections"]):   # a record that cannot be used may still hold a recoverable Client ID and Secret
            raise ConfigError("The saved accounts file (connections.json) contains an invalid account record. Fix that record before saving or changing location.")
        out, locked, plain, locked_rows = [], 0, False, []
        for c in data["connections"]:
            if isinstance(c, dict) and c.get("id") and c.get("region") and c.get("client_id"):   # an older "name" field is ignored
                secret = str(c.get("client_secret") or "")
                if c.get("client_secret_protected"):
                    try:
                        secret = unprotect_secret(str(c["client_secret_protected"]))
                    except (OSError, ValueError):   # saved by another Windows user or on another computer: it cannot be opened here
                        locked += 1
                        locked_rows.append(copy.deepcopy(c))   # kept as it is, so saving or moving the other accounts does not delete it
                        continue
                elif secret:
                    plain = True
                out.append(Connection(str(c["id"]), str(c["region"]), str(c["client_id"]), secret,
                                      [str(a) for a in c["accounts"]] if isinstance(c.get("accounts"), list) else []))
        _STATE["locked"] = locked
        _STATE["locked_rows"] = locked_rows
        if plain and client_dir() is not None and os.name == "nt":   # a plaintext secret in a saved file (for example from an older version): encrypt it now
            try:
                for c in data["connections"]:
                    if isinstance(c, dict) and c.get("client_secret") and not c.get("client_secret_protected"):
                        c["client_secret_protected"] = protect_secret(str(c.pop("client_secret")))
                data["version"] = 3
                client_write("connections.json", data)
            except (OSError, ConfigError):   # the secrets stay readable on disk: say so, and do not claim they are encrypted
                _STATE["plain_failed"] = True
            else:
                _STATE["plain_failed"] = False
        elif not plain:
            _STATE["plain_failed"] = False
        return out


def _connection_rows(conns, encrypt):
    rows = []
    for c in conns:
        d = c.as_dict()
        if encrypt:   # only the Client Secret is encrypted; the rest stays readable so a person can see what is saved
            d["client_secret_protected"] = protect_secret(d.pop("client_secret"))
        rows.append(d)
    rows.extend(copy.deepcopy(_STATE.get("locked_rows") or []))   # accounts saved by another Windows user or computer stay in the file untouched
    return rows


def _save(conns):
    client_write("connections.json", {"version": 3, "connections": _connection_rows(conns, client_dir() is not None and os.name == "nt")})

def get_connection(cid):
    for c in load_connections():
        if c.id == cid:
            return c
    raise ConfigError("That Revizto account is no longer saved. Choose or connect an account.")


def add_connection(region, client_id, client_secret, region_ids):
    region, client_id, client_secret = _clean(region, client_id, client_secret, region_ids)
    with _LOCK:
        conns = load_connections()
        if any(c.region == region and c.client_id == client_id for c in conns):
            raise ConfigError("This Client ID is already connected in that region. Use Update Client Secret on it instead.")
        c = Connection(uuid.uuid4().hex[:12], region, client_id, client_secret)
        conns.append(c)
        _save(conns)
    return c


def update_secret(cid, client_secret):
    """Replace the Client Secret (for example after it was renewed in the Developer Portal)."""
    client_secret = _check_secret(client_secret)
    with _LOCK:
        conns = load_connections()
        for c in conns:
            if c.id == cid:
                c.client_secret = client_secret
                _save(conns)
                return c
    raise ConfigError("That Revizto account is no longer saved.")


def set_accounts(cid, names):
    """Remember the names of the Revizto accounts a connection is authorized for, so they show without signing in."""
    names = [str(n)[:200] for n in names][:50]
    with _LOCK:
        conns = load_connections()
        for c in conns:
            if c.id == cid:
                if c.accounts != names:
                    c.accounts = names
                    _save(conns)
                return c
    raise ConfigError("That Revizto account is no longer saved.")


def delete_connection(cid):
    with _LOCK:
        conns = load_connections()
        keep = [c for c in conns if c.id != cid]
        if len(keep) == len(conns):
            raise ConfigError("That Revizto account is no longer saved.")
        _save(keep)


def save_settings(port, open_browser, unit=None, separator=None, camera_height=None, csv_folder=None, photo_epsg=None):
    """Preferences the user can change on the Settings page. The port and the browser choice apply from the next start; the unit and the
    CSV separator are the defaults the tool pages show the next time they open. `unit` and `separator` are left as they are when not given."""
    if _STATE.get("shared"):   # settings.json also holds the save location, which the copy that owns the data may be changing right now
        raise ConfigError("Another copy of the program is using your saved settings. Close this copy and change preferences in the other one.")
    if unit is not None and unit not in UNITS:
        raise ConfigError("The unit must be meters or feet.")
    if separator is not None and separator not in SEPARATORS:
        raise ConfigError("The CSV separator must be comma, semicolon or tab.")
    if camera_height is not None:
        try:
            camera_height = float(camera_height)
        except (TypeError, ValueError):
            camera_height = -1
        if not 0 <= camera_height <= 1000:
            raise ConfigError("The camera height must be a number from 0 to 1000.")
    if csv_folder is not None:
        csv_folder = str(csv_folder).strip()
        if len(csv_folder) > 1000 or re.search(r"[\x00-\x1f]", csv_folder):
            raise ConfigError("The Pictures and Attachments Folder is not a usable path.")
    if photo_epsg is not None:
        photo_epsg = str(photo_epsg).strip()
        if photo_epsg and not re.fullmatch(r"[0-9]{3,6}", photo_epsg):
            raise ConfigError("The EPSG code must be a number such as 32636, or empty for the UTM zone of each photo.")
    try:
        port = int(port)
    except (TypeError, ValueError):
        raise ConfigError("The port must be a number between 1024 and 65535.")
    if not 1024 <= port <= 65535:
        raise ConfigError("The port must be a number between 1024 and 65535.")
    with _LOCK:
        try:
            s = _read_json(SETTINGS_FILE, {}) or {}
        except ConfigError:
            s = {}
        s.update({"port": port, "open_browser": bool(open_browser)})
        s.pop("csv_folder", None)   # an older version kept it here; it is client data now
        if unit is not None:
            s["unit"] = unit
        if separator is not None:
            s["separator"] = separator
        for key, value in (("camera_height", camera_height), ("photo_epsg", photo_epsg)):
            if value is not None:
                s[key] = value
        write_json(SETTINGS_FILE, s)
        if csv_folder is not None and client_dir() is not None:   # not saved when client data is kept in memory only
            prefs = client_read("client-preferences.json", {}) or {}
            prefs["csv_folder"] = csv_folder
            client_write("client-preferences.json", prefs)
    return load_settings()