"""Photos for the Issue Creator: the optional packages, reading a photo (GPS, orientation), and turning GPS into Revizto coordinates.

Pillow reads the photos and pyproj converts GPS to map coordinates. Neither is needed by the rest of the program, so they are
imported only when a photo is handled and a missing one is reported (never installed automatically). pillow-heif is optional
and adds HEIC/HEIF photos (the iPhone format).
"""
import atexit
import io
import math
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
from pathlib import Path

from . import config
from .revizto_api import ApiError

FEET_PER_METER = 3.28084           # the factor the original script used; kept so results match it
MAX_PHOTO = 38 * 1024 * 1024       # Revizto accepts attachments up to 38 MB
MAX_PHOTOS = 200                   # most photos held at once
EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff", ".heic", ".heif")
REQUIREMENTS = config.ROOT / "requirements.txt"
_LAUNCHER = {}                     # remembers whether `py` runs this Python (see install_command)


def _py_launcher_is_this_python():
    """True when the Windows `py` launcher exists and starts the very Python that is running this program (asked once, then remembered)."""
    if "answer" not in _LAUNCHER:
        ok = False
        if sys.platform == "win32" and shutil.which("py"):
            try:
                r = subprocess.run(["py", "-c", "import sys; print(sys.executable)"], capture_output=True, text=True, timeout=10)
                ok = r.returncode == 0 and Path(r.stdout.strip()).resolve() == Path(sys.executable).resolve()
            except Exception:  # noqa  (a launcher that cannot be run is as good as none)
                ok = False
        _LAUNCHER["answer"] = ok
    return _LAUNCHER["answer"]


def install_command():
    """The command the page shows for installing the packages: the short `py` form when `py` runs this Python, otherwise the
    full path of this Python, which works whatever is on the PATH and puts the packages where this program looks for them."""
    if _py_launcher_is_this_python():
        return 'py -m pip install -r "%s"' % REQUIREMENTS
    return '"%s" -m pip install -r "%s"' % (sys.executable, REQUIREMENTS)


def packages():
    """What is installed: {"pillow": ..., "pyproj": ..., "heif": bool}. Each value is the version, or None when missing."""
    out = {}
    for key, mod in (("pillow", "PIL"), ("pyproj", "pyproj")):
        try:
            m = __import__(mod)
            out[key] = getattr(m, "__version__", "") or "installed"
        except Exception:  # noqa  (ImportError, or a broken install)
            out[key] = None
    try:
        import pillow_heif  # noqa: F401
        out["heif"] = True
    except Exception:  # noqa
        out["heif"] = False
    return out


def status():
    p = packages()
    missing = [name for name in ("Pillow", "pyproj") if not p[name.lower()]]
    return {"ready": not missing, "missing": missing, "heif": p["heif"], "install": install_command(), "python": sys.executable,
            "extensions": list(EXTENSIONS) if p["heif"] else [e for e in EXTENSIONS if e not in (".heic", ".heif")]}


def _need():
    s = status()
    if not s["ready"]:
        raise ApiError("This tool needs %s. Install them with: %s" % (" and ".join(s["missing"]), s["install"]))


def _pil():
    _need()
    from PIL import Image, ImageOps  # noqa
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:  # noqa
        pass
    return Image, ImageOps


# ---- temporary storage: the photos the page uploaded, kept only until they are cleared or the program stops ----
_LOCK = threading.Lock()
_STORE = {"dir": None, "items": {}}


def _dir():
    if not _STORE["dir"]:
        _STORE["dir"] = Path(tempfile.mkdtemp(prefix="revizto-photos-"))
    return _STORE["dir"]


def clear_all():
    with _LOCK:
        d, _STORE["dir"], _STORE["items"] = _STORE["dir"], None, {}
    if d:
        shutil.rmtree(d, ignore_errors=True)


atexit.register(clear_all)


def remove(pid):
    with _LOCK:
        item = _STORE["items"].pop(pid, None)
    if item:
        try:
            item["path"].unlink()
        except OSError:
            pass
    return bool(item)


def get(pid):
    with _LOCK:
        item = _STORE["items"].get(pid)
    if not item:
        raise ApiError("That photo is no longer held by the program. Add it again.")
    return item


def _ratio(v):
    try:
        return float(v)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _degrees(parts, ref):
    d, m, s = (_ratio(x) for x in parts)
    if None in (d, m, s):
        return None
    v = d + m / 60.0 + s / 3600.0
    return -v if str(ref).upper().startswith(("S", "W")) else v


def read_photo(data):
    """Read what the Issue Creator needs from the photo bytes: size, GPS position, altitude, time taken."""
    Image, ImageOps = _pil()
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception:  # noqa
        raise ApiError("This file could not be read as a photo.")
    info = {"width": img.width, "height": img.height, "format": img.format, "lat": None, "lon": None, "alt": None, "taken": "", "orientation": 1}
    try:
        exif = img.getexif()
        info["orientation"] = int(exif.get(0x0112) or 1)
        gps = exif.get_ifd(0x8825) or {}
        if gps.get(2) and gps.get(4):
            lat, lon = _degrees(gps[2], gps.get(1, "N")), _degrees(gps[4], gps.get(3, "E"))
            if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180 and not (lat == 0 and lon == 0):
                info["lat"], info["lon"] = lat, lon
                alt = _ratio(gps.get(6))
                if alt is not None and math.isfinite(alt):
                    info["alt"] = -alt if gps.get(5) in (1, b"\x01") else alt
        taken = (exif.get_ifd(0x8769) or {}).get(36867) or exif.get(306)
        info["taken"] = str(taken or "")
    except Exception:  # noqa  (a damaged EXIF block: the photo can still be used without a position)
        pass
    return info


def store(name, data):
    """Keep an uploaded photo; returns what the page shows about it."""
    with _LOCK:
        if len(_STORE["items"]) >= MAX_PHOTOS:
            raise ApiError("At most %d photos can be held at once. Create issues for these first, or remove some." % MAX_PHOTOS)
    if len(data) > MAX_PHOTO:
        raise ApiError("That photo is larger than 38 MB, the most Revizto accepts for an attachment.")
    name = re.sub(r"[\\/\x00-\x1f]", "_", str(name or "photo")).strip()[-150:] or "photo"
    allowed = tuple(status()["extensions"])
    if not name.lower().endswith(allowed):
        raise ApiError("%s is not a supported photo type (%s)." % (name, ", ".join(allowed)))
    info = read_photo(data)
    pid = uuid.uuid4().hex
    with _LOCK:  # capacity check, temporary folder, file and registration happen together, so parallel uploads and Clear cannot interleave
        if len(_STORE["items"]) >= MAX_PHOTOS:
            raise ApiError("At most %d photos can be held at once. Create issues for these first, or remove some." % MAX_PHOTOS)
        path = _dir() / (pid + ".bin")
        path.write_bytes(data)
        item = dict(info, id=pid, name=name, size=len(data), path=path)
        _STORE["items"][pid] = item
    return public(item)


def public(item):
    return {k: item[k] for k in ("id", "name", "size", "width", "height", "lat", "lon", "alt", "taken")}


def upright_jpeg(item):
    """The photo as JPEG bytes, turned the right way up. A JPEG that needs no turning is sent as it is."""
    Image, ImageOps = _pil()
    data = item["path"].read_bytes()
    if item["format"] == "JPEG" and item["orientation"] == 1:
        return data
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    out = io.BytesIO()
    img.save(out, "JPEG", quality=92)
    return out.getvalue()


# ---- coordinates ----
def epsg_info(code):
    """Name and kind of an EPSG code, or an ApiError when it is not usable as a map projection."""
    _need()
    import pyproj
    try:
        crs = pyproj.CRS.from_epsg(int(str(code).strip()))
    except Exception:  # noqa
        raise ApiError("EPSG code %s was not found." % str(code)[:12])
    if int(code) == 4326:  # as in the original script: GPS coordinates themselves mean "use the UTM zone of each photo"
        return {"code": 4326, "name": crs.name, "auto": True}
    if not crs.is_projected:
        raise ApiError("EPSG:%s (%s) is not a projected (map) coordinate system, so it cannot be used for positions." % (code, crs.name))
    return {"code": int(code), "name": crs.name}


def auto_epsg(lat, lon):
    """The UTM zone for a position (EPSG 326xx north, 327xx south)."""
    zone = int((lon + 180) // 6) % 60 + 1
    return (32600 if lat >= 0 else 32700) + zone


def to_feet(value, units):
    return value * FEET_PER_METER if units == "meters" else value


def position(info, epsg, adjust, adjust_units, camera_offset, camera_units):
    """The positionPropertiesBcf for an issue: the camera sits `camera_offset` above the point and looks straight down.
    `adjust` = (x, y, z) shift in `adjust_units` ("meters" or "feet"). `epsg` None means the UTM zone of the photo."""
    _need()
    import pyproj
    code = epsg or auto_epsg(info["lat"], info["lon"])
    crs = pyproj.CRS.from_epsg(code)
    x, y = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform(info["lon"], info["lat"])
    if not (math.isfinite(x) and math.isfinite(y)):
        raise ApiError("The position could not be converted with EPSG:%s." % code)
    try:  # most systems are in metres; a system in feet is converted with its own unit factor
        factor = float(crs.axis_info[0].unit_conversion_factor) or 1.0
    except Exception:  # noqa
        factor = 1.0
    x_ft, y_ft = x * factor * FEET_PER_METER, y * factor * FEET_PER_METER
    ax, ay, az = (to_feet(v, adjust_units) for v in adjust)
    px, py = x_ft + ax, y_ft + ay    # Revizto's own X (east), Y (north) and Z (up), in feet: no sign changes or axis swap
    pz = (info["alt"] or 0) * FEET_PER_METER + az
    cam = to_feet(camera_offset, camera_units)
    return {"absoluteTargetPosition": {"x": px, "y": py, "z": pz},
            "absoluteCameraPosition": {"x": px, "y": py, "z": pz + cam},
            "absoluteCameraForward": {"x": 0, "y": 0, "z": -1}}, code
