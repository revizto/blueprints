#!/usr/bin/env python3
"""check_no_black_pills.py - selected and pressed pills must be the family's teal pill, never black (concrete) and
never a solid teal fill.

    python3 check_no_black_pills.py <page.html> [...]     exit 1 if any page fails

For each watched selector, the LAST background declared for it anywhere in the page's stylesheets must be --teal-tint.
Self-tested before every run: a page whose teal override is removed, or edited back to concrete, must go red.
"""
import os, re, sys

WATCH = ['.tab[aria-selected="true"]', '.seg button[aria-pressed="true"]', '.seg button.on',
         '.ct-toast', '.conf.user', 'button.gridjs-currentPage', '.tour-actions .tour-next']


def css_of(page):
    blocks = re.findall(r"<style[^>]*>(.*?)</style>", page, flags=re.S)
    return re.sub(r"/\*.*?\*/", "", "\n".join(blocks), flags=re.S)


def problems(page):
    css = css_of(page)
    out = []
    for sel in WATCH:
        last = None
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
            sels = [" ".join(x.split()) for x in m.group(1).split(",")]
            if any(x == sel or x.endswith(" " + sel) for x in sels):
                bg = re.findall(r"background(?:-color)?\s*:\s*([^;!}]+)", m.group(2))
                if bg:
                    last = bg[-1].strip()
        if last and "--teal-tint" not in last:
            out.append(f"{sel} is not the teal pill: last background {last}")
    return out


def selftest():
    good = ('<style>.tab[aria-selected="true"]{background:var(--concrete)}</style>'
            '<style>.tab[aria-selected="true"]{background:var(--teal-tint);color:var(--teal-ink)}</style>')
    cases = [("clean", good, False),
             ("override removed", good.split("</style>")[0] + "</style>", True),
             ("override back to concrete", good.replace("var(--teal-tint)", "var(--concrete)"), True),
             ("solid teal fill", good.replace("var(--teal-tint)", "var(--teal-ink)"), True),
             ("override only in a comment", good.replace('.tab[aria-selected="true"]{background:var(--teal-tint)',
                                                          '/* .tab[aria-selected="true"]{background:var(--teal-tint) */.x{color:red'), True)]
    return [n for n, page, bad in cases if bool(problems(page)) != bad]


if __name__ == "__main__":
    blind = selftest()
    if blind:
        sys.exit("SELFTEST FAIL (blind): " + ", ".join(blind))
    bad = 0
    for p in sys.argv[1:]:
        e = problems(open(p, encoding="utf-8").read())
        print(("  FAIL  " if e else "  PASS  ") + os.path.basename(p) + ("  — " + "; ".join(e) if e else ""))
        bad += bool(e)
    sys.exit(1 if bad else 0)
