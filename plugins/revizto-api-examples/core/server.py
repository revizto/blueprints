"""The local web server: pages, static files, the JSON API and its safety checks.

It listens on 127.0.0.1 only. Every /api call must carry a random per-run token (the page gets it when it loads), the Host header
must be local (protects against DNS rebinding), and everything except reading the Terms is refused until the Terms are accepted.
Tools add their pages with `page()` and their API calls with `route()`.
"""
import json
import re
import threading
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import APP_NAME, VERSION, config, hierarchy, terms
from .revizto_api import ApiError, AuthRequired, AUTH
from .session import SESSION

WEB = config.ROOT / "web"
ROUTES = {}   # (method, "/api/...") -> (function, public)
PAGES = {}    # "/path" -> html file name in web/ (without .html)
SERVER = {"httpd": None}
MAX_BODY = 30 * 1024 * 1024   # the biggest JSON the page sends is a CSV attached to an issue
MAX_UPLOAD = 40 * 1024 * 1024  # one photo (Revizto accepts attachments up to 38 MB); a CSV file for Issue Creator from CSV is far smaller (5 MB)
CONTENT_TYPES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
                 ".ico": "image/x-icon", ".json": "application/json; charset=utf-8"}
# the page loads nothing from anywhere else; inline script and style are used by the pages themselves
CSP = ("default-src 'self' blob:; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
       "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


class Request:
    def __init__(self, path, query, body, raw=None):
        self.path, self.query, self.body, self.raw = path, query, body, raw   # raw: the bytes of a file upload (photos)


def connection_of(req):
    """The connection a call is about: the page sends its id as `connection` (in the query string or the body)."""
    cid = str(req.query.get("connection") or req.body.get("connection") or "")
    if not cid:
        raise config.ConfigError("Choose a connection first.")
    return config.get_connection(cid)


def route(method, path, public=False):
    """Register an API function. `public` means it works before the Terms are accepted (the token is always required)."""
    def deco(fn):
        ROUTES[(method, path)] = (fn, public)
        return fn
    return deco


def page(path, name):
    PAGES[path] = name


def _template(text):
    return (text.replace("__TOKEN__", SESSION["token"]).replace("__VERSION__", VERSION).replace("__APP_NAME__", APP_NAME))


def render_page(name):
    html = (WEB / (name + ".html")).read_text(encoding="utf-8")
    html = re.sub(r"<!--include:([a-z_-]+)-->", lambda m: (WEB / "partials" / (m.group(1) + ".html")).read_text(encoding="utf-8"), html)
    return _template(html)


@route("GET", "/api/session", public=True)
def api_session(req):
    return {"app": APP_NAME, "version": VERSION, "termsAccepted": terms.accepted(), "writesAllowed": SESSION["writes_allowed"], "clientData": config.client_data_status()}


@route("GET", "/api/terms", public=True)
def api_terms(req):
    return terms.payload()


@route("POST", "/api/terms/accept", public=True)
def api_terms_accept(req):
    if not req.body.get("agree"):
        raise config.ConfigError("Tick the box to confirm that you agree to the Terms.")
    terms.accept(req.body.get("name"))
    return terms.payload()


@route("POST", "/api/session/writes")
def api_session_writes(req):
    """Switch creating things in Revizto on or off for this run. It is always off at the start."""
    SESSION["writes_allowed"] = bool(req.body.get("allowed"))
    return {"writesAllowed": SESSION["writes_allowed"]}


@route("POST", "/api/quit", public=True)
def api_quit(req):
    httpd = SERVER["httpd"]
    if httpd:
        threading.Timer(0.3, httpd.shutdown).start()
    return {"ok": True}


class Handler(BaseHTTPRequestHandler):
    server_version = "ReviztoApiExamples/" + VERSION

    def log_message(self, *a):
        pass

    def _send(self, code, payload, ctype="application/json; charset=utf-8"):
        data = payload if isinstance(payload, bytes) else (payload if isinstance(payload, str) else json.dumps(payload)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if ctype.startswith("text/html"):
            self.send_header("Content-Security-Policy", CSP)
        self.end_headers()
        self.wfile.write(data)

    def _host_ok(self):
        h = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower().strip("[]")
        return h in ("127.0.0.1", "localhost")

    def _fail(self, e):
        if isinstance(e, AuthRequired):
            return self._send(401, {"error": "Sign in to Revizto first.", "auth": True})
        if isinstance(e, (ApiError, config.ConfigError)):
            return self._send(400, {"error": str(e), "code": getattr(e, "code", None)})
        traceback.print_exc()
        return self._send(500, {"error": "Unexpected error: %s" % e})

    def _dispatch(self, method, path, query, body, raw=None):
        if not self.headers.get("X-Token") == SESSION["token"]:
            return self._send(403, {"error": "forbidden"})
        entry = ROUTES.get((method, path))
        if not entry:
            return self._send(404, {"error": "not found"})
        fn, public = entry
        if not public and not terms.accepted():
            return self._send(403, {"error": "Accept the Terms and Conditions first.", "terms": True})
        try:
            result = fn(Request(path, query, body, raw))
        except Exception as e:  # noqa
            return self._fail(e)
        if isinstance(result, tuple):
            return self._send(result[0], result[1])
        return self._send(200, result)

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, {"error": "forbidden"})
        u = urllib.parse.urlparse(self.path)
        query = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if u.path in PAGES:
            return self._send(200, render_page(PAGES[u.path]), "text/html; charset=utf-8")
        if u.path.startswith("/assets/"):
            return self._asset(u.path[len("/assets/"):])
        if u.path == "/favicon.ico":
            return self._send(204, b"", "image/x-icon")
        if u.path == "/callback":
            return self._callback(query)
        if u.path.startswith("/api/"):
            return self._dispatch("GET", u.path, query, {})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if not self._host_ok() or not self.path.startswith("/api/"):
            return self._send(403, {"error": "forbidden"})
        if self.headers.get("X-Token") != SESSION["token"]:   # before anything is read: a request without the key never gets its body read
            self.close_connection = True
            return self._send(403, {"error": "forbidden"})
        u = urllib.parse.urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n < 0:   # read(-1) would wait for the end of the stream and ignore both size limits
                raise ValueError("negative Content-Length")
            if (self.headers.get("Content-Type") or "").split(";")[0].strip() == "application/octet-stream":  # a file upload: the bytes as they are
                if n > MAX_UPLOAD:
                    return self._send(413, {"error": "That file is too large."})
                query = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
                return self._dispatch("POST", u.path, query, {}, self.rfile.read(n))
            if n > MAX_BODY:
                return self._send(413, {"error": "That request is too large."})
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("body")
        except ValueError:
            return self._send(400, {"error": "Invalid request."})
        return self._dispatch("POST", urllib.parse.urlparse(self.path).path, {}, body)

    def _asset(self, name):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name.startswith("."):
            return self._send(404, {"error": "not found"})
        # The requested name is only compared with the files that really exist in the assets
        # folder; the path that is opened comes from that listing, never from the request.
        known = {p.name: p for p in (WEB / "assets").iterdir() if p.is_file()}
        f = known.get(name)
        ctype = CONTENT_TYPES.get(f.suffix.lower()) if f else None
        if not f or not ctype:
            return self._send(404, {"error": "not found"})
        return self._send(200, f.read_bytes(), ctype)

    def _callback(self, q):
        msg, ok = "", False
        if "error" in q:
            msg = "Revizto reported: %s %s" % (q.get("error"), q.get("error_description", ""))
        elif q.get("code") and q.get("state"):
            try:
                cid = AUTH.finish(q["state"], q["code"])
                ok = True
                try:   # learn the account name and the user's email now, so every page can show them
                    hierarchy.learn(config.get_connection(cid))
                except Exception:  # noqa  (signing in worked; the Settings page can ask again with Test)
                    pass
            except Exception as e:  # noqa
                msg = str(e)
        else:
            msg = "Missing sign-in details."
        title = "Signed in to Revizto" if ok else "Sign-in did not finish"
        text = "You can close this tab and return to %s." % APP_NAME if ok else msg
        esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        html = ("<!doctype html><meta charset='utf-8'><title>%s</title><body style=\"font-family:system-ui,sans-serif;text-align:center;margin-top:15vh;"
                "background:#EEF4F4;color:#1E2E2E\"><h2>%s</h2><p>%s</p></body>" % (esc(title), esc(title), esc(text)))
        return self._send(200, html, "text/html; charset=utf-8")


def run():
    """Start the server, tell the user where it is, and open the home page."""
    settings = config.load_settings()
    httpd = None
    for p in (settings["port"], 0):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            break
        except OSError:
            if p:
                print("Port %d is already in use. Is %s already running (check other terminal windows)?\n"
                      "Starting on a free port instead; the address is shown below." % (p, APP_NAME))
    if httpd is None:
        raise SystemExit("Could not start the local server.")
    SERVER["httpd"] = httpd
    alone = config.claim_data_folder()
    SESSION["port"] = httpd.server_address[1]
    url = "http://127.0.0.1:%d/" % SESSION["port"]
    print("=" * 66)
    print(" %s %s" % (APP_NAME, VERSION))
    print(" Open: %s   (Ctrl+C to stop, or use Quit in the page)" % url)
    print(" Your preferences are kept in: %s" % config.USER_DATA)
    cd = config.client_dir()
    print(" Your accounts and project data are %s" % ("saved in: %s" % cd if cd else "kept in memory only (not saved)"))
    if not alone:
        print(config._STATE.get("shared_note") or " Another copy of %s is already running for you, so this copy saves nothing\n (accounts and import progress stay in memory). Close the other copy to use your saved data." % APP_NAME)
    print("=" * 66)
    if settings["open_browser"]:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
