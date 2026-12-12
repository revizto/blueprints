"""Talking to the Revizto REST API (v5): regions, OAuth 2.0 sign-in, and one call function for every tool.

Sign-in is the Authorization Code flow with PKCE and a loopback redirect. Tokens are kept in memory only, one set per
connection, and are never written to disk. Standard library only.
"""
import base64
import hashlib
import http.client
import json
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from .session import SESSION

EXPIRED = (-21, -22, -206)   # invalid / expired access token: renew once and retry


class ApiError(Exception):
    def __init__(self, message, code=None, transient=False, unknown=False):
        super().__init__(message)
        self.code = code
        self.transient = transient  # True for outages and timeouts that are worth retrying, False for a definite "no"
        self.unknown = unknown      # True when a write may or may not have been carried out (the reply was lost, cut off or an error from the server)


class AuthRequired(Exception):
    """The connection is not signed in (or its session ended)."""


class Cancelled(Exception):
    pass


# ------------------------------------------------------------------------------------------ regions
# Used when https://regions.revizto.com cannot be reached. The live list wins when it can.
FALLBACK_REGIONS = [("canada", "Canada"), ("frankfurt", "UAE (Frankfurt)"), ("ireland", "Europe (Ireland)"), ("ksa", "Saudi Arabia (KSA)"),
                    ("london", "Europe (London)"), ("saopaulo", "Brazil (Sao Paulo)"), ("singapore", "Singapore"), ("sydney", "Australia (Sydney)"),
                    ("tokyo", "Japan (Tokyo)"), ("virginia", "USA (Virginia)"), ("zurich", "Switzerland (Zurich)")]
_REGIONS = {"list": None}
_REGIONS_LOCK = threading.Lock()


def _safe_base(url):
    """The API host is only trusted when it is https and ends in .revizto.com (the client secret is sent to it)."""
    p = urllib.parse.urlparse(url)
    return p.scheme == "https" and bool(p.hostname) and p.hostname.endswith(".revizto.com") and not p.username


def _fetch_regions():
    try:
        req = urllib.request.Request("https://regions.revizto.com", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=6) as r:
            data = json.loads(r.read())
    except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError, OSError):
        return None
    out = []
    for item in data if isinstance(data, list) else []:
        try:
            rid = str(item["id"])
            api = item["services"]["api"]
            base = "%s://%s" % (api["protocol"], api["host"]) + ("" if str(api.get("port") or 443) == "443" else ":%s" % api["port"])
        except (KeyError, TypeError):
            continue
        if rid != "auto" and re.fullmatch(r"[a-z0-9_-]{2,30}", rid) and _safe_base(base):
            out.append({"id": rid, "name": str(item.get("name") or rid), "base": base})
    return out or None


def regions():
    """[{id, name, base}] from the live list (once per run), else the built-in list."""
    with _REGIONS_LOCK:
        if _REGIONS["list"] is None:
            _REGIONS["list"] = _fetch_regions() or [{"id": i, "name": n, "base": "https://api.%s.revizto.com" % i} for i, n in FALLBACK_REGIONS]
        return _REGIONS["list"]


def region_ids():
    return [r["id"] for r in regions()]


def region_name(region_id):
    return next((r["name"] for r in regions() if r["id"] == region_id), region_id)


def base_url(region):
    for r in regions():
        if r["id"] == region:
            return r["base"]
    raise ApiError("Unknown region: %s" % region)


# ------------------------------------------------------------------------------------------ sign-in and tokens
PENDING_SECONDS = 600   # how long a sign-in link stays valid


class Auth:
    """OAuth 2.0 Authorization Code + PKCE (loopback redirect). Tokens are kept per connection, in memory only
    (never written to disk) and rotated safely. Closing the program signs you out."""

    def __init__(self):
        self.lock = threading.RLock()
        self.pending = {}
        self.tokens = {}
        self.gen = {}  # connection id -> number that grows at every sign-out, so a sign-in begun earlier can be told apart and refused

    def signed_in(self, conn_id):
        t = self.tokens.get(conn_id)
        return bool(t and t.get("refresh_token"))

    def redirect_uri(self):
        return "http://127.0.0.1:%d/callback" % SESSION["port"]

    def start(self, conn):
        verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        state = secrets.token_urlsafe(24)
        with self.lock:
            now = time.time()
            self.pending = {k: v for k, v in self.pending.items() if v["t"] > now - PENDING_SECONDS}
            self.pending[state] = {"verifier": verifier, "conn": conn, "t": now, "redirect": self.redirect_uri(), "gen": self.gen.get(conn.id, 0)}
        q = {"response_type": "code", "client_id": conn.client_id, "redirect_uri": self.redirect_uri(), "state": state,
             "code_challenge": challenge, "code_challenge_method": "S256"}
        return "%s/v5/oauth2/authorize?%s" % (base_url(conn.region), urllib.parse.urlencode(q))

    def finish(self, state, code):
        with self.lock:
            p = self.pending.pop(state, None)
        if not p or time.time() - p["t"] > PENDING_SECONDS:   # a sign-in link only works for ten minutes, even if nothing cleared it out
            raise ApiError("This sign-in link is no longer valid. Start the sign-in again.")
        conn = p["conn"]
        self._token(conn, {"grant_type": "authorization_code", "code": code, "redirect_uri": p["redirect"], "code_verifier": p["verifier"]}, p["gen"], new_session=True)
        return conn.id

    def _token(self, conn, form, gen=None, new_session=False):
        form = dict(form, client_id=conn.client_id, client_secret=conn.client_secret)
        req = urllib.request.Request(base_url(conn.region) + "/v5/oauth2/token", data=urllib.parse.urlencode(form).encode(),
                                     headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = json.loads(r.read())
        except urllib.error.HTTPError as e:
            try:
                body = json.loads(e.read())
            except Exception:
                body = {}
            raise ApiError("Sign-in failed (%s): %s" % (e.code, body.get("error_description") or body.get("message") or body.get("error") or e.reason),
                           body.get("result"), transient=(e.code == 429 or e.code >= 500))
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as e:
            raise ApiError("Could not reach Revizto to sign in (%s)." % e, transient=True)
        if body.get("result", 0) != 0:
            raise ApiError("Sign-in failed: %s" % body.get("message"), body.get("result"))
        with self.lock:
            if gen is not None and self.gen.get(conn.id, 0) != gen:  # signed out (or the connection changed) while the exchange was running
                raise ApiError("You signed out while this sign-in was in progress. Start the sign-in again.")
            if new_session:   # a new sign-in may be a different user: lookups that began before now must not leave their answer behind
                self.gen[conn.id] = self.gen.get(conn.id, 0) + 1
                USER_EMAIL.pop(conn.id, None)
            old = self.tokens.get(conn.id, {})
            self.tokens[conn.id] = {"access_token": body["access_token"], "refresh_token": body.get("refresh_token", old.get("refresh_token")),
                                    "expires_at": time.time() + int(body.get("expires_in", 3600)) - 60}

    def access_token(self, conn, bad=None):
        """A valid access token. Refreshes (one caller at a time: refresh tokens rotate) when it has expired."""
        with self.lock:
            t = self.tokens.get(conn.id)
            if not t:
                raise AuthRequired()
            if time.time() < t.get("expires_at", 0) and t.get("access_token") != bad:
                return t["access_token"]
            if not t.get("refresh_token"):
                raise AuthRequired()
            try:
                self._token(conn, {"grant_type": "refresh_token", "refresh_token": t["refresh_token"]}, self.gen.get(conn.id, 0))
            except ApiError as e:
                if e.transient:  # an outage is not a rejection: keep the session and let the caller try again
                    raise ApiError("Could not renew your Revizto session just now (%s). Try again in a moment." % e)
                self.tokens.pop(conn.id, None)
                raise AuthRequired()
            return self.tokens[conn.id]["access_token"]

    def sign_out(self, conn_id):
        with self.lock:
            self.tokens.pop(conn_id, None)
            self.gen[conn_id] = self.gen.get(conn_id, 0) + 1   # sign-in links and token exchanges begun before now can no longer sign this connection in
            self.pending = {k: v for k, v in self.pending.items() if v["conn"].id != conn_id}
        USER_EMAIL.pop(conn_id, None)


AUTH = Auth()
USER_EMAIL = {}  # connection id -> email of the signed-in user, from Get current user's info; kept in memory only, like the tokens


def encode_multipart(form, files=None):
    """Encode text fields (a dict) and files ({field name: (file name, bytes, content type)}) as multipart/form-data.
    Returns (body bytes, Content-Type header value)."""
    boundary = "----ReviztoApiExamples" + uuid.uuid4().hex
    out = []
    for k, v in (form or {}).items():
        out.append(('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n' % (boundary, k)).encode("utf-8"))
        out.append(str(v).encode("utf-8") + b"\r\n")
    for k, (fname, content, ctype) in (files or {}).items():
        out.append(('--%s\r\nContent-Disposition: form-data; name="%s"; filename="%s"\r\nContent-Type: %s\r\n\r\n' % (boundary, k, fname.replace('"', ""), ctype)).encode("utf-8"))
        out.append(content + b"\r\n")
    out.append(("--%s--\r\n" % boundary).encode("utf-8"))
    return b"".join(out), "multipart/form-data; boundary=" + boundary


def call(conn, method, path, params=None, body=None, form=None, files=None, ok=(0,), write=None):
    """One Revizto API call for a connection. Returns the `data` of the response. Handles expired tokens and rate limits.
    `form` / `files` send multipart/form-data (used for writes). A write is never retried after a server error or a lost
    connection, because the request may already have been carried out, and it is refused while Read-only is on. `ok` lists the
    `result` codes that count as success.
    `write` says whether the call changes data in Revizto. Leave it out and multipart/form-data means a write; pass it when that
    is not so: write=True for a change sent as JSON, write=False for a read that uses POST (such as get-tree)."""
    qs = ("?" + urllib.parse.urlencode(params)) if params else ""
    if write is None:
        write = form is not None or files is not None
    if write and not SESSION["writes_allowed"]:   # the last line of defence: whatever tool calls this, nothing is written in Read-only mode
        raise ApiError("The program is in read-only mode. Untick \"Read-only\" in the page header to allow changes in Revizto.")
    bad = None
    renewed = False  # a refused token is renewed once; if the new one is refused too, the problem is access, not expiry
    for attempt in range(8):
        token = AUTH.access_token(conn, bad)
        if write and not SESSION["writes_allowed"]:   # checked again before every send: Read-only may have been switched on during a retry wait
            raise ApiError("The program is in read-only mode. Untick \"Read-only\" in the page header to allow changes in Revizto.")
        headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        elif form is not None or files is not None:
            data, headers["Content-Type"] = encode_multipart(form, files)
        req = urllib.request.Request(base_url(conn.region) + path + qs, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                try:
                    payload = json.loads(r.read())
                    if not isinstance(payload, dict):
                        raise ValueError("not a JSON object")
                except (ValueError, http.client.IncompleteRead) as e:   # an empty, cut-off or odd reply: never retried for a write
                    raise ApiError("Revizto returned an invalid or incomplete response for %s.%s" % (path, " The change may or may not have been made, so check Revizto before trying again." if write else ""), unknown=bool(write)) from e
        except urllib.error.HTTPError as e:
            if write and e.code >= 500:
                raise ApiError("Revizto returned an error (HTTP %s). The change may or may not have been made, so check Revizto before trying again." % e.code, unknown=True)
            if e.code == 429 or e.code >= 500:
                wait = e.headers.get("Retry-After") if e.headers else None
                time.sleep(min(float(wait) if wait and wait.isdigit() else 2 ** attempt, 30))
                continue
            if e.code == 401 and not renewed:
                bad, renewed = token, True
                continue
            if e.code == 401:
                raise ApiError("Revizto refused the request (HTTP 401). Your account may not have access to this item.")
            raise ApiError("HTTP %s for %s" % (e.code, path))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if write:
                raise ApiError("Lost the connection to Revizto (%s). The change may or may not have been made, so check Revizto before trying again." % e, unknown=True)
            if attempt >= 3:
                raise ApiError("Could not reach Revizto (%s)." % e)
            time.sleep(1 + attempt)
            continue
        if type(payload.get("result")) is not int:   # a reply with no usable result tells nothing about whether the change was made
            raise ApiError("Revizto returned an invalid or incomplete response for %s.%s" % (path, " The change may or may not have been made, so check Revizto before trying again." if write else ""), unknown=bool(write))
        code = payload.get("result")
        if code in EXPIRED and not renewed:
            bad, renewed = token, True
            continue
        if code not in ok:
            raise ApiError("%s (result %s)" % (payload.get("message", "API error"), code), code)
        return payload.get("data")
    raise ApiError("Revizto is rate limiting requests. Wait a minute and try again.")


def is_email(x):
    return isinstance(x, str) and 3 <= len(x) <= 255 and "@" in x and " " not in x


def current_user_email(conn):
    """The email address of the user who is signed in on this connection (GET /v5/user)."""
    if conn.id in USER_EMAIL:
        return USER_EMAIL[conn.id]
    gen = AUTH.gen.get(conn.id, 0)   # which sign-in this lookup belongs to
    d = call(conn, "GET", "/v5/user") or {}
    email = d.get("email") if isinstance(d, dict) else None
    if is_email(email):
        with AUTH.lock:
            if AUTH.gen.get(conn.id, 0) != gen:   # signed out, or signed in again, while the request ran: that answer may belong to the previous user
                raise ApiError("Your Revizto sign-in changed while this was running. Try again.")
            USER_EMAIL[conn.id] = email
        return email
    return None
