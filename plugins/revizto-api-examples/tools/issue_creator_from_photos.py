"""Issue Creator from Photos: one Revizto issue per photo, with the photo as the issue's picture, placed where the photo was taken.

The page uploads the photos to this program (they stay on your computer, in a temporary folder), then asks for one issue per photo.
Creating issues is a change in Revizto, so it needs Read-only to be unticked. Needs Pillow and pyproj (see requirements.txt).
"""
import json
import math
import os
import threading
import time
import uuid

from core import issues, photos
from core.revizto_api import ApiError, AuthRequired, call, current_user_email
from core.server import connection_of, page, route
from core.session import SESSION
from tools import register_tool

page("/issue-creator-from-photos", "issue_creator_from_photos")
register_tool("issue_creator_from_photos", "Issue Creator from Photos", "/issue-creator-from-photos",
              "Create a Revizto issue for each photo, with the photo attached and the issue placed where the photo was taken (from its GPS data). Works with 360° photos too.")

BASE = "/api/issue-creator-from-photos"
TEMPLATE_TTL = 300
_CACHE = {}
_LOCK = threading.Lock()


@route("GET", BASE + "/status")
def api_status(req):
    s = photos.status()
    s["maxPhotos"], s["maxBytes"] = photos.MAX_PHOTOS, photos.MAX_PHOTO
    return s


@route("POST", BASE + "/photo")
def api_photo(req):
    """One photo, sent as the raw file with its name in the query."""
    if not req.raw:
        raise ApiError("No file was received.")
    return photos.store(req.query.get("name"), req.raw)


@route("POST", BASE + "/photo/remove")
def api_photo_remove(req):
    return {"removed": photos.remove(str(req.body.get("id", "")))}


@route("POST", BASE + "/photos/clear")
def api_photos_clear(req):
    photos.clear_all()
    return {"ok": True}


@route("GET", BASE + "/epsg")
def api_epsg(req):
    return photos.epsg_info(req.query.get("code", ""))


def _number(v, label, low=-1e6, high=1e6):
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise ApiError("%s must be a number." % label)
    if not math.isfinite(x) or not low <= x <= high:
        raise ApiError("%s is out of range." % label)
    return x


def _units(v):
    if v not in ("meters", "feet"):
        raise ApiError("Choose meters or feet.")
    return v


def _stamp(conn, project, stamp):
    """The stamp template, its issue type UUID and a warning if the type was not found, remembered for a few minutes so a batch asks Revizto once.
    A failed lookup is raised before anything is written and is never remembered."""
    key = (conn.id, project, stamp)
    with _LOCK:
        hit = _CACHE.get(key)
        if hit and time.time() - hit[0] < TEMPLATE_TTL:
            return hit[1], hit[2], hit[3]
    tpl = next((t for t in issues.stamp_templates(conn, project) if t["uuid"] == stamp and t["role"] != 2), None)
    if not tpl:
        raise ApiError("That stamp template was not found in this project.")
    if not tpl["abbr"]:
        raise ApiError("That stamp template has no stamp abbreviation, so an issue cannot be created from it.")
    type_uuid, type_warning = None, None
    if tpl.get("type"):   # the template names its issue type; if Revizto cannot say which UUID that is, stop here rather than quietly use the default type
        type_uuid = next((t["uuid"] for t in issues.issue_types(conn, project) if t["name"].strip().lower() == str(tpl["type"]).strip().lower()), None)
        if not type_uuid:
            type_warning = 'The template\'s issue type "%s" was not found in this project, so the default type was used.' % tpl["type"]
    with _LOCK:
        _CACHE[key] = (time.time(), tpl, type_uuid, type_warning)
    return tpl, type_uuid, type_warning


def position_warnings(item):
    """Things the user should know about where the issue was placed."""
    if item["lat"] is not None and item["alt"] is None:
        return ["This photo has no altitude, so its height was taken as 0 (plus your adjustment and the camera height). Check the issue's height in the 3D view."]
    return []


@route("POST", BASE + "/create")
def api_create(req):
    if not SESSION["writes_allowed"]:
        raise ApiError("The program is in read-only mode. Untick \"Read-only\" in the page header before creating issues.")
    b, conn = req.body, connection_of(req)
    project, stamp = str(b.get("project", "")), str(b.get("stamp", ""))
    if len(project) != 36 or len(stamp) != 36:
        raise ApiError("Choose a project and a stamp first.")
    try:
        project_id = int(b.get("project_id"))
    except (TypeError, ValueError):
        project_id = 0
    if project_id <= 0:
        raise ApiError("This project's numeric ID is missing. Reload the project list and try again.")
    title = str(b.get("title", "")).strip()
    if not title or len(title) > 255:
        raise ApiError("Enter an issue title of 1 to 255 characters.")
    adj = b.get("adjust") or {}
    adjust = tuple(_number(adj.get(k, 0), "The position adjustment " + k.upper()) for k in ("x", "y", "z"))
    adjust_units = _units(adj.get("units", "meters"))
    cam = b.get("camera") or {}
    camera = _number(cam.get("offset", 1), "The camera offset", 0, 10000)
    camera_units = _units(cam.get("units", "meters"))
    epsg = str(b.get("epsg") or "").strip()
    code = None
    if epsg and epsg.lower() != "auto":
        info = photos.epsg_info(epsg)
        code = None if info.get("auto") else info["code"]   # 4326 means the UTM zone of each photo, as in the original script
    item = photos.get(str(b.get("photo", "")))
    tpl, type_uuid, type_warning = _stamp(conn, project, stamp)
    try:
        who = current_user_email(conn)
    except ApiError:
        who = None
    if not who:
        raise ApiError("The email address of the signed-in user could not be read from Revizto, so the photo cannot be added to the issue.")

    jpeg = photos.upright_jpeg(item)
    jpg_name = os.path.splitext(item["name"])[0] + ".jpg"
    fields = issues.issue_fields(title, tpl, [], type_uuid)
    fields.pop("selectionObjects", None)  # nothing is linked: the photo's position places the issue
    fields["reporter"] = {"value": who}
    if "assignee" not in fields:  # the category and stamp name nobody, so the issue goes to the signed-in user
        fields["assignee"] = {"value": who}
    warnings = [type_warning] if type_warning else []
    if "stampColor" not in fields:  # the template gave no usable colour, so Revizto shows the stamp in white
        warnings.append("The stamp template has no colour Revizto's API could read (value: %r), so the stamp has no colour." % (tpl.get("color_raw"),))
    placed = None
    if item["lat"] is not None:
        pos, placed = photos.position(item, code, adjust, adjust_units, camera, camera_units)
        fields["positionPropertiesJson"] = pos
        warnings.extend(position_warnings(item))
    issue_uuid = str(uuid.uuid4())
    call(conn, "POST", "/v5/issue/add", form={"project_id": str(project_id), "uuid": issue_uuid, "fields": json.dumps(fields)},
         files={"preview": (jpg_name, jpeg, "image/jpeg")})
    try:  # the issue exists now; a problem with the comment is a warning, so the page never creates the issue twice
        why = issues.post_comment(conn, project_id, issue_uuid, who, "markup", file_bytes=jpeg, filename=jpg_name, content_type="image/jpeg")
    except ApiError as e:
        why = str(e)
    except AuthRequired:  # the issue exists: report it as a warning so the page never creates it twice
        why = "your Revizto sign-in ended"
    if why:
        warnings.append("The issue was created, but the photo could not be added as a comment: %s" % why)
    return {"ok": True, "uuid": issue_uuid, "positioned": placed is not None, "epsg": placed, "warnings": warnings}
