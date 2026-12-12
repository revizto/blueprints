#!/usr/bin/env python3
"""check_controls.py - refuse to publish any page whose checkboxes, radios or fields could render black.

    python3 check_controls.py <page.html> [...]        exit 1 if any page fails

A page that renders an <input>, <select> or <textarea> must carry claudeai/controls.css verbatim, once, as
<style id="rvz-controls">: white form controls in any host and theme. Self-tested before every run.
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
CONTROLS = open(os.path.join(HERE, "claudeai", "controls.css"), encoding="utf-8").read()
BLOCK = '<style id="rvz-controls">\n' + CONTROLS + "</style>\n"


def problems(page):
    if not re.search(r"<input\b|<select\b|<textarea\b|type=\\?\"checkbox", page):
        return []
    n = page.count('<style id="rvz-controls">')
    if n != 1:
        return ["%d rvz-controls blocks (need exactly 1)" % n]
    if CONTROLS not in page:
        return ["the rvz-controls block is not controls.css verbatim"]
    return []


def inject(page):
    if page.count('<style id="rvz-controls">'):
        return page
    i = page.find("<script")
    while i >= 0 and re.match(r"<script[^>]*\bsrc=", page[i:i + 300]):
        i = page.find("<script", i + 7)
    if i < 0:
        raise SystemExit("no inline <script> to place the controls before")
    return page[:i] + BLOCK + page[i:]


def selftest():
    good = "<style>x</style>\n" + BLOCK + "<input type=\"checkbox\"><script>1</script>"
    cases = [("clean", good, False), ("missing", good.replace(BLOCK, ""), True),
             ("edited", good.replace("appearance:none;color-scheme:light", "appearance:auto;color-scheme:light"), True),
             ("doubled", good.replace(BLOCK, BLOCK + BLOCK), True), ("no fields", "<p>x</p>", False)]
    blind = [n for n, page, bad in cases if bool(problems(page)) != bad]
    if problems(inject(good.replace(BLOCK, ""))):
        blind.append("inject")
    return blind


if __name__ == "__main__":
    b = selftest()
    if b:
        sys.exit("SELFTEST FAIL: " + ", ".join(b))
    args = sys.argv[1:]
    fix = "--inject" in args
    bad = 0
    for p in [a for a in args if a != "--inject"]:
        s = open(p, encoding="utf-8").read()
        if fix:
            s2 = inject(s)
            if s2 != s:
                open(p, "w", encoding="utf-8").write(s2); print("injected  " + p)
                s = s2
        e = problems(s)
        print(("  FAIL  " if e else "  PASS  ") + os.path.basename(p) + ("  — " + "; ".join(e) if e else ""))
        bad += bool(e)
    sys.exit(1 if bad else 0)
