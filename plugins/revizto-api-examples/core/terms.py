"""The Terms and Conditions the user must accept before anything works.

The text is TERMS.md in this folder (a byte-identical copy of the repository's), shown as it is. The acceptance (name, time,
version of the Terms) is recorded in terms-accepted.json in the program's standard folder (see core/config.py). A new version of the Terms asks again.
"""
import datetime
import hashlib
import html
import re

from . import APP_NAME, VERSION
from .config import ROOT, USER_DATA, write_json, _read_json, ConfigError

TERMS_FILE = ROOT / "TERMS.md"
RECORD_FILE = USER_DATA / "terms-accepted.json"
API_TERMS_URL = "https://revizto.com/legal/api-terms"
REPO_TERMS_NAME = "Revizto Open-Source Repository Terms and Conditions"

# Short labels shown above the text; they sum up what the Terms say about these examples.
CHIPS = ["Experimental example", "May change or break", "Runs on your computer", "Use at your own risk", "Not a supported Revizto API"]


def _terms_bytes():
    try:
        return TERMS_FILE.read_bytes()
    except OSError as e:  # fail closed: an unreadable file must never count as empty Terms that can be accepted
        raise ConfigError("Could not read TERMS.md. Restore the file before using the program.") from e


def version():
    """The version line at the top of TERMS.md, for example 'Version 2.0 — 13 November 2026'. Falls back to a hash of the file."""
    raw = _terms_bytes().decode("utf-8", errors="replace")
    m = re.search(r"^\s*_?\s*(Version\s+[^\r\n_]+?)\s*_?\s*$", raw, flags=re.M)
    return m.group(1).strip() if m else "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def short_version():
    m = re.match(r"Version\s+([0-9][0-9.]*)", version())
    return m.group(1) if m else version()


def _linkify(escaped):
    return re.sub(r"(https?://[^\s<>\")]+[^\s<>\".,;)])", lambda m: '<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>' % (m.group(1), m.group(1)), escaped)


def terms_html():
    """TERMS.md as HTML. The file only uses an italic version line, '#' and '##' headings and plain paragraphs. Everything is escaped."""
    raw = _terms_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")
    out = []
    for block in re.split(r"\n\s*\n", raw.strip()):
        block = block.strip()
        if not block:
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", block, flags=re.S)
        if m:
            level = min(len(m.group(1)) + 1, 5)  # the page has its own h2; shift the file's headings down one level
            out.append("<h%d>%s</h%d>" % (level, html.escape(m.group(2).strip()), level))
        elif re.match(r"^_[^_].*_$", block, flags=re.S):
            out.append('<p class="tcs-ver">%s</p>' % html.escape(block.strip("_ ")))
        else:
            out.append("<p>%s</p>" % _linkify(html.escape(block).replace("\n", "<br>")))
    return "\n".join(out)


def record():
    try:
        r = _read_json(RECORD_FILE, None)
    except ConfigError:
        return None
    return r if isinstance(r, dict) else None


def accepted():
    r = record()
    try:
        return bool(r and r.get("terms_version") == version())
    except ConfigError:  # Terms cannot be read: nothing counts as accepted
        return False


def accept(name):
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    if len(name) < 2 or len(name) > 120:
        raise ConfigError("Type your name (2 to 120 characters) to confirm that you agree.")
    rec = {"terms_version": version(), "name": name, "accepted_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "app": APP_NAME, "app_version": VERSION}
    write_json(RECORD_FILE, rec)
    return rec


def payload():
    """Everything the page needs to show the Terms."""
    r = record()
    ok = accepted()
    return {"app": APP_NAME, "appVersion": VERSION, "version": version(), "shortVersion": short_version(), "html": terms_html(), "accepted": ok,
            "record": ({"name": r.get("name"), "at": r.get("accepted_at"), "version": r.get("terms_version")} if ok and r else None),
            "chips": CHIPS, "apiTermsUrl": API_TERMS_URL, "repoTermsName": REPO_TERMS_NAME,
            "agreeText": "I have read and agree to the %s (%s) and to the Revizto API Terms and Conditions. I understand that %s is an experimental example that runs on my computer, "
                         "and that access to and use of it is conditional on my acceptance." % (REPO_TERMS_NAME, version().split(" — ")[0], APP_NAME)}
