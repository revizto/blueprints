"""Where the program keeps what the user sets up, and the connections.

Everything lives in the `user-data` folder next to the program. Git ignores it, so connection details are never committed.
A connection is one Revizto account in one region together with the client ID and client secret of the custom app the user
created for it in the Revizto Developer portal (a custom app works on a single Revizto account).
"""
import json
import os
import re
import tempfile
import threading
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# REVIZTO_API_EXAMPLES_DATA is for tests and for people who want the folder somewhere else
USER_DATA = Path(os.environ.get("REVIZTO_API_EXAMPLES_DATA") or (ROOT / "user-data"))
CONNECTIONS_FILE = USER_DATA / "connections.json"
SETTINGS_FILE = USER_DATA / "settings.json"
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


def load_settings():
    s = dict(DEFAULT_SETTINGS)
    try:
        s.update(_read_json(SETTINGS_FILE, {}) or {})
    except ConfigError:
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
        data = _read_json(CONNECTIONS_FILE, {"connections": []})
    out = []
    for c in (data.get("connections") if isinstance(data, dict) else None) or []:
        if isinstance(c, dict) and c.get("id") and c.get("region") and c.get("client_id"):   # an older "name" field is ignored
            out.append(Connection(str(c["id"]), str(c["region"]), str(c["client_id"]), str(c.get("client_secret") or ""),
                                  [str(a) for a in c["accounts"]] if isinstance(c.get("accounts"), list) else []))
    return out


def _save(conns):
    write_json(CONNECTIONS_FILE, {"version": 2, "connections": [c.as_dict() for c in conns]})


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
        if unit is not None:
            s["unit"] = unit
        if separator is not None:
            s["separator"] = separator
        for key, value in (("camera_height", camera_height), ("csv_folder", csv_folder), ("photo_epsg", photo_epsg)):
            if value is not None:
                s[key] = value
        write_json(SETTINGS_FILE, s)
    return load_settings()