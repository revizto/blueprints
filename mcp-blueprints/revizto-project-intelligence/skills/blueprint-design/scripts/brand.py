#!/usr/bin/env python3
"""brand.py - turn an organisation's brand colour into the Blueprint's one brand slot, safely.

    python3 brand.py --accent "#0A5BD3"     prints the slot values and the contrast report (JSON with --json)

The Revizto design language keeps one colour for the one important action on a view (the primary button, the
eyebrow labels, the title accent). In a customer Blueprint that colour can be the organisation's own. Everything
else (surfaces, text, teal selection, the warn/error/ok set, the data ramps, the concrete footer) stays as designed,
so the page still reads as the family and its states still mean the same thing.

The accent carries white text on the primary button and is itself text on white and on paper, so it must reach 4.5:1
against both (WCAG 2.2 AA, normal text). A colour that does not is darkened in 1% lightness steps, keeping its hue,
until it does; the report gives the before and after ratios. A colour close to the warning, error or teal colours is
reported as a warning: a red or orange action can read as an alarm, a teal one as a selected control.
Self-tested on import: each check must fail on a seeded bad colour.
"""
import argparse, colorsys, json, re, sys

WHITE, PAPER = '#FFFFFF', '#F4F6F6'
WARN, ERROR, OK = '#C2410C', '#B42318', '#009999'
REVIZTO_RED = '#E40001'
MIN = 4.5

def parse(h):
    m = re.fullmatch(r'#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3})', str(h).strip())
    if not m: raise ValueError(f'not a hex colour: {h!r} (use #RRGGBB)')
    s = m.group(1)
    if len(s) == 3: s = ''.join(c * 2 for c in s)
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
def hexc(rgb): return '#%02X%02X%02X' % tuple(max(0, min(255, round(c))) for c in rgb)
def _lin(c):
    c /= 255; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def lum(rgb): r, g, b = (_lin(c) for c in rgb); return 0.2126 * r + 0.7152 * g + 0.0722 * b
def contrast(a, b):
    la, lb = lum(parse(a)), lum(parse(b)); hi, lo = max(la, lb), min(la, lb); return (hi + 0.05) / (lo + 0.05)
def lab(rgb):
    r, g, b = (_lin(c) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047; y = 0.2126 * r + 0.7152 * g + 0.0722 * b; z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z); return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))
def de76(a, b): return sum((p - q) ** 2 for p, q in zip(lab(parse(a)), lab(parse(b)))) ** 0.5
def worst(h): return min(contrast(h, WHITE), contrast(h, PAPER))
def darken_to_pass(h):
    r, g, b = (c / 255 for c in parse(h)); hh, l, s = colorsys.rgb_to_hls(r, g, b)
    while worst(hexc(tuple(c * 255 for c in colorsys.hls_to_rgb(hh, l, s)))) < MIN and l > 0: l = max(0.0, l - 0.01)
    return hexc(tuple(c * 255 for c in colorsys.hls_to_rgb(hh, l, s)))
def mix(h, other, t):
    a, b = parse(h), parse(other); return hexc(tuple(p + (q - p) * t for p, q in zip(a, b)))

def slot(accent):
    """{'given','accent','accentDark','accentTint','adjusted','report':[...],'warnings':[...]}"""
    given = hexc(parse(accent)); out = {'given': given, 'report': [], 'warnings': []}
    ok = worst(given) >= MIN
    acc = given if ok else darken_to_pass(given)
    out.update(accent=acc, adjusted=acc != given, accentDark=mix(acc, '#000000', 0.65), accentTint=mix(acc, WHITE, 0.92))
    out['report'].append(f'{given} on white {contrast(given, WHITE):.2f}:1, on paper {contrast(given, PAPER):.2f}:1'
                         + ('' if ok else f'; below {MIN}:1, so darkened to {acc} ({contrast(acc, WHITE):.2f}:1 / {contrast(acc, PAPER):.2f}:1), same hue'))
    for name, sem in (('warning', WARN), ('error', ERROR)):
        d = de76(acc, sem)
        if d < 15: out['warnings'].append(f'{acc} is close to the {name} colour {sem} (deltaE {d:.0f}): the main action may read as a {name}. Consider another brand colour for the slot.')
    if lum(parse(acc)) < 0.02: out['warnings'].append(f'{acc} is nearly black: the main action would read as a black pill, which the family keeps for nothing. Consider a lighter brand colour.')
    d = de76(acc, OK)
    if d < 15: out['warnings'].append(f'{acc} is close to the teal used for selection and "ok" ({OK}, deltaE {d:.0f}): selected and primary controls may look alike.')
    return out

def css(s): return ':root{--red:%s;--red-dark:%s;--red-tint:%s}\n' % (s['accent'], s['accentDark'], s['accentTint'])

def _selftest():
    bad = []
    if worst(REVIZTO_RED) < MIN: bad.append('Revizto red must pass as shipped')
    s = slot('#FFD400')
    if not s['adjusted'] or worst(s['accent']) < MIN: bad.append('a light colour was not darkened to pass')
    if slot('#0A5BD3')['adjusted']: bad.append('a passing blue was changed')
    if not slot('#C2410C')['warnings']: bad.append('an action colour equal to the warning colour was not flagged')
    if not slot('#000000')['warnings']: bad.append('a black action colour was not flagged')
    try: parse('blue'); bad.append('a colour name was accepted')
    except ValueError: pass
    if bad: sys.exit('SELFTEST FAIL brand.py: ' + '; '.join(bad))
_selftest()

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--accent', required=True); ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    try: s = slot(a.accent)
    except ValueError as e: sys.exit(f'brand.py: {e}')
    if a.json: print(json.dumps(s, indent=1)); sys.exit(0)
    print('accent slot:', s['accent'], '(adjusted)' if s['adjusted'] else '')
    for r in s['report']: print(' ', r)
    for w in s['warnings']: print('  WARN', w)
    print(css(s), end='')
