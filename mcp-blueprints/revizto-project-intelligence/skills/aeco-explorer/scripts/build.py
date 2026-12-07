#!/usr/bin/env python3
"""Build your own AECO Explorer from the Revizto AECO Explorer dataset.

Usage:
  python3 build.py --config explorer.config.json --out aeco-explorer.html [--full preview.html] [--context explorer-context.md]

Every guard carries a self-test: before checking your build, it is run against a seeded defect and must catch
it, or the build stops (a check that cannot fail is not a check). The build stops on any FAIL. WARN lines are
reported and do not stop the build.

Only Python 3.8+ is required. fontTools is optional (adds the glyph-coverage check).
"""
import json, re, sys, os, copy, hashlib, html, argparse, base64, urllib.parse, unicodedata, struct, zlib, tempfile
import xml.etree.ElementTree as ET

SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # the skill folder
DATA = os.path.join(SK, 'data'); TPL = os.path.join(SK, 'assets', 'template')
r = lambda p: open(p, encoding='utf-8').read()
J = lambda n: json.load(open(os.path.join(DATA, n), encoding='utf-8'))

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--config', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--full'); ap.add_argument('--context')
A = ap.parse_args()

FAIL, WARN = [], []
def guard(name, fn, good, bad, warn_only=False):
    """fn(x) -> list of problems. Must be non-empty on the seeded bad input, empty on good."""
    if not fn(bad): print(f"SELFTEST FAIL {name}: guard did not catch its seeded defect - build stopped"); sys.exit(2)
    res = fn(good)
    if not res: print(f"PASS {name}"); return
    lvl = 'WARN' if warn_only else 'FAIL'
    print(f"{lvl} {name}: {len(res)} -> {res[:8]}"); (WARN if warn_only else FAIL).append(name)

def strings(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)

meta = J('meta.json'); manifest = json.load(open(os.path.join(SK, 'assets', 'manifest.json'), encoding='utf-8'))
shipped = {"personas": J('personas.json'), "stages": J('stages.json'), "features": J('features.json'),
           "frameworks": J('frameworks.json'), "glossary": J('glossary.json'), "sources": J('sources-revizto.json')}

# ================= 1. config =================
CFG_KEYS = {'organisation', 'contact', 'jurisdictions', 'personas', 'titles', 'defaultFramework', 'houseLabel', 'houseNotes', 'logo', 'logoAlt', 'glossary', 'slug'}
GLOSS_KEYS = {'term', 'def', 'cat', 'where', 'src'}
NOLOGO_MSG = ("the Revizto logo is not available for customer-built pages, and there is no setting for it (Revizto names, logos "
              "and other brand assets are Excluded Materials in the repository's TERMS.md). Remove the key: the page carries "
              "your organisation's name instead.")
REVIZTO_ORG_MSG = ("organisation: the page carries your organisation's name; \"Revizto\" can't be used as it would read as the "
                   "Revizto wordmark.")
REVIZTO_LOGO_MSG = ("the Revizto logo is not available for customer-built pages (Revizto names, logos and other brand assets "
                    "are Excluded Materials in the repository's TERMS.md). Use your organisation's own logo, or none: the page "
                    "then carries your organisation's name.")
LOGO_TYPES = 'PNG, JPEG, WebP or SVG'
# The two Revizto logo images of the v1.3.1 page, by byte length and SHA-256 (the manifest's excludedLogoSha256). No
# customer page, and no logo file a customer supplies, may contain either image's exact bytes.
LOGO_PRINTS = ((19916, 'f38e097af7c76a3f2346d1fb2b9f3f3876415643b19a7495495e3a99acd40a2f'),
               (21007, '678050a5593ef343caf8c267701d7583297387c362c9f9e6aa86d0f5eb0fbdb0'))   # the two logo PNGs of the v1.3.1 page
if sorted(h for _, h in LOGO_PRINTS) != sorted(manifest.get('excludedLogoSha256', [])):
    print("FAIL template: assets/manifest.json excludedLogoSha256 is not the logo fingerprints pinned in build.py (LOGO_PRINTS)"); sys.exit(1)
# The same two images by their pixels (QA S8 MINOR-1): width, height and the SHA-256 of the decoded image (png_rgba:
# RGBA, 8 bits a channel, fully transparent pixels zeroed), the manifest's excludedLogoPixelSha256. A PNG copy is
# recognised whatever its chunks (text, time, colour profile), compression, filters, colour type, bit depth or
# interlacing. Not recognised: a copy re-encoded as JPEG or WebP, scaled, cropped, recoloured or redrawn.
PIX_PRINTS = ((640, 123, '9d428537d95acff16bd8a26af713035e2fc22f913ed23c46610dd2df48428752'),
              (640, 123, '03801c816b5b66e656fb6e1f057c167393ba5d7ea5e02bae3c98975814264dc2'))   # the same two images, by their pixels
if sorted(f'{w}x{h}:{s}' for w, h, s in PIX_PRINTS) != sorted(manifest.get('excludedLogoPixelSha256', [])):
    print("FAIL template: assets/manifest.json excludedLogoPixelSha256 is not the logo pixel fingerprints pinned in build.py (PIX_PRINTS)"); sys.exit(1)
PNG_HEAD = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'   # the first 16 bytes of every PNG file
_b = PNG_HEAD   # a stand-in logo: PNG-headed, longer than either real logo, known to the seeds by its own fingerprint
while len(_b) < max(n for n, _ in LOGO_PRINTS) + 64: _b += hashlib.sha256(_b[-32:]).digest()
FAKE = ((len(_b), hashlib.sha256(_b).hexdigest()),); B64 = base64.b64encode(_b).decode()
wrap = lambda s, n, sep: sep.join(s[i:i + n] for i in range(0, len(s), n))

IMGTXT_MSG = ("image syntax (a Markdown image ![alt](target), an HTML image tag with a source, inline <svg> markup or a "
              "data:image URI) is not allowed: the page, its copy brief and explorer-context.md carry your text as text, never "
              "as images.")
# An image in text you supply: markup that would load or draw one. Text that only mentions one is fine: "the <img> tag",
# "the <svg> element", "Important![1]", "vec![1, 2, 3]", "![].length", "data: image/png" as prose.
IMG_SYNTAX = re.compile(r'!\[[^\]\n]*\]\(|<\s*(?:img|image|picture|source|object|embed|iframe|frame|video)\b[^>]*\b(?:src|srcset|href|data|poster|srcdoc)\s*='
                        r'|<\s*svg\b(?=[^>]*\s[\w:-]+\s*=|[^>]*>[\s\S]*<\s*/\s*svg\s*>)|<\s*input\b[^>]*\btype\s*=\s*["\']?image|\bdata:image/', re.I)
# Greek and Cyrillic letters that look like the Latin ones in "revizto logo", folded before the checks below.
LOOKALIKE = str.maketrans({'ο': 'o', 'о': 'o', 'е': 'e', 'і': 'i', 'ı': 'i', 'ι': 'i', 'ӏ': 'l', 'ⅼ': 'l', 'ν': 'v', 'ѵ': 'v', 'τ': 't', 'ζ': 'z', 'ɡ': 'g'})
# Digits that read as letters in a name ("Revizt0", "Rev1zto", "R3vizto", QA S8 N4): names are also read with them as
# letters, 1 once as i and once as l.
DIGIT_LOOKALIKE = (str.maketrans('013457', 'oieast'), str.maketrans('013457', 'oleast'))
# A logo path must stay inside the config file's folder (QA S8 N1): not absolute (/x, \x, C:x), no ".." (logo_path
# also follows links).
LOGO_ABS = re.compile(r'\s*(?:[\\/]|[A-Za-z]:)')
def fold(s):   # NFKC (full-width and compatibility forms), format characters such as zero-width spaces removed, case folded, look-alikes mapped
    return ''.join(ch for ch in unicodedata.normalize('NFKC', s) if unicodedata.category(ch) != 'Cf').casefold().translate(LOOKALIKE)
# Default-ignorable code points (Unicode DerivedCoreProperties): invisible wherever they appear, some of them letters.
IGNORABLE = ((0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180F),
             (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF),
             (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3), (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF))
def letters(s):   # letters and digits only: invisible characters, marks, spaces, punctuation and symbols dropped
    return ''.join(ch for ch in s if unicodedata.category(ch)[0] in 'LN' and not any(a <= ord(ch) <= b for a, b in IGNORABLE))
def org_forms(s):
    """The organisation's name as letters and digits only, NFKC-normalised, case-folded, look-alikes mapped: once with
    symbols dropped after NFKC (a circled R reads as R) and once before it (a trade mark sign is not the letters TM); each
    also after decoding HTML character references (a Markdown viewer shows "&#8203;" as an invisible space); and each
    again with digits read as the letters they look like (DIGIT_LOOKALIKE: "Revizt0", "Rev1zto"); and each again without
    trailing trade mark or registered marks written as letters ("Revizto TM", "Revizto (TM)", "Revizto (R)")."""
    n = lambda t: unicodedata.normalize('NFKC', unicodedata.normalize('NFKC', t).casefold())
    forms = {f.translate(LOOKALIKE) for t in (s, html.unescape(s)) for f in (letters(n(t)), letters(n(letters(t))))}
    forms |= {f.translate(d) for f in forms for d in DIGIT_LOOKALIKE}
    return forms | {g for f in forms for g in unmarked(f)}
def unmarked(f):   # f without its trailing letters TM and R, one mark at a time: reviztotmr -> reviztotm -> revizto
    out = []
    while f.endswith(('tm', 'r')): f = f[:-2] if f.endswith('tm') else f[:-1]; out.append(f)
    return out
def names_revizto(s, org=None):
    """True when s, read like the organisation's name (org_forms), still contains "revizto" once the organisation's own
    name is taken out: "Revizto Partners" may name its logo file and alt text after itself, never after Revizto."""
    own = sorted(org_forms(org), key=len, reverse=True) if isinstance(org, str) and org.strip() else []
    for f in org_forms(s):
        for o in own:
            if o: f = f.replace(o, '')
        if 'revizto' in f: return True
    return False
# Words a logo file name adds to a brand name: "revizto-logo-white@2x.png" still reads as the Revizto logo.
LOGO_WORDS = sorted('wordmark brandmark logotype logomark logo mark brand icon symbol emblem lockup horizontal vertical stacked '
                    'primary secondary reversed reverse inverse mono colour color white black red grey gray dark light full rgb '
                    'cmyk small large final official hires web print new copy transparent trans nobg bg png svg jpg jpeg webp'.split(),
                    key=len, reverse=True)
_LW = '|'.join(LOGO_WORDS) + r'|v\d+|\d+x?'
LOGO_EDGE = re.compile(f'^(?:{_LW})|(?:{_LW})$')
def bare_revizto(fn):
    """True when a file name reads as the Revizto mark itself (QA S8 N8): "revizto", alone or with only logo words around
    it (LOGO_WORDS, a file type, a size such as 2x, a number or version), compared like the organisation's name."""
    for f in org_forms(fn):
        g = None
        while g != f: g, f = f, LOGO_EDGE.sub('', f, count=1)
        if f == 'revizto' or 'revizto' in unmarked(f): return True
    return False
def logo_name_revizto(fn, org):
    """A logo file name that reads as Revizto's logo. For an organisation whose own name has "Revizto" in a longer name
    ("Revizto Partners", which the organisation rule allows), only a name that reads as the bare Revizto mark
    (bare_revizto: revizto.png, revizto-logo.svg, logo_revizto.png), as the organisation rule refuses only the bare name,
    so partners-revizto.png builds; for any other organisation, a name that names Revizto at all (names_revizto)."""
    if isinstance(org, str) and any('revizto' in f for f in org_forms(org)): return bare_revizto(fn)
    return names_revizto(fn, org)
def logo_keys(o, path=''):
    """Every key, at any depth, whose letters spell reviztologo once folded (any case, separators, full-width or look-alike letters)."""
    if isinstance(o, dict):
        for k, v in o.items():
            p = f"{path}.{k}" if path else str(k)
            if 'reviztologo' in re.sub(r'[^a-z]', '', fold(str(k))): yield p
            yield from logo_keys(v, p)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from logo_keys(v, f"{path}[{i}]")
def texts(o, path=''):
    if isinstance(o, str): yield path, o
    elif isinstance(o, dict):
        for k, v in o.items(): yield from texts(v, f"{path}.{k}" if path else str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from texts(v, f"{path}[{i}]")
JURS = ['NZ', 'UK', 'AU', 'US', 'EU']
def g_cfg(c):
    out = []; P = {p['id'] for p in shipped['personas']}; SHIPPED_TERMS = {g['term'].lower() for g in shipped['glossary']}
    txt = lambda v, n: isinstance(v, str) and 0 < len(v.strip()) <= n
    if not isinstance(c, dict): return ['config is not a JSON object']
    out += [f"{p}: {NOLOGO_MSG}" for p in logo_keys(c)]
    for k in c:
        if k not in CFG_KEYS: out.append(f"unknown key '{k}' (allowed: {sorted(CFG_KEYS)})")
    out += [f"{p}: {IMGTXT_MSG}" for p, s in texts(c) if IMG_SYNTAX.search(s)]
    if not txt(c.get('organisation'), 80): out.append('organisation: required text, 1-80 characters')
    elif 'revizto' in org_forms(c['organisation']): out.append(REVIZTO_ORG_MSG)
    if 'logo' in c:   # the file itself is checked by G-LOGOFILE
        lg = c['logo']
        if not txt(lg, 260): out.append(f"logo: the path to your own logo file ({LOGO_TYPES}), relative to the config file")
        elif re.match(r'\s*[A-Za-z][A-Za-z0-9+.-]+:', lg): out.append('logo: a path to an image file next to the config, not a URL or a data URI')
        elif logo_name_revizto(re.split(r'[\\/]', lg.strip())[-1], c.get('organisation')): out.append(f"logo: {REVIZTO_LOGO_MSG}")
        elif LOGO_ABS.match(lg) or '..' in [p.strip() for p in re.split(r'[\\/]', lg)]:
            out.append("logo: the path must stay inside the config file's folder (or a folder within it): no absolute path and no '..'")
    if 'logoAlt' in c:
        if 'logo' not in c: out.append('logoAlt: describes your logo, so it needs "logo"')
        elif not txt(c['logoAlt'], 120): out.append('logoAlt: text, 1-120 characters')
        elif names_revizto(c['logoAlt'], c.get('organisation')): out.append(f"logoAlt: {REVIZTO_LOGO_MSG}")
    for k, n in (('contact', 200), ('houseLabel', 60), ('slug', 40)):
        if k in c and not txt(c[k], n): out.append(f"{k}: text, 1-{n} characters")
    for k in ('jurisdictions', 'personas'):
        if k in c and (not isinstance(c[k], list) or not c[k] or not all(isinstance(x, str) for x in c[k])): out.append(f"{k}: a non-empty list of strings (omit the key to keep all)")
    for k in ('titles', 'houseNotes'):
        if k in c and not isinstance(c[k], dict): out.append(f"{k}: an object keyed by role id")
    if 'glossary' in c and not isinstance(c['glossary'], list): out.append('glossary: a list of {term, def}')
    if out: return out
    for j in c.get('jurisdictions', []):
        if j not in JURS: out.append(f"jurisdictions: '{j}' not one of {JURS}")
    for pid in c.get('personas', []):
        if pid not in P: out.append(f"personas: unknown id '{pid}'")
    chosen = set(c.get('personas', P))
    for k in ('titles', 'houseNotes'):
        for pid in c.get(k, {}):
            if pid not in P: out.append(f"{k}: unknown id '{pid}'")
            elif pid not in chosen: out.append(f"{k}.{pid}: that role is not in 'personas', so this would be dropped")
    for pid, t in c.get('titles', {}).items():
        if not txt(t, 60): out.append(f"titles.{pid}: text, 1-60 characters")
    for pid, notes in c.get('houseNotes', {}).items():
        if not isinstance(notes, list) or not notes or not all(txt(n, 400) for n in notes): out.append(f"houseNotes.{pid}: a list of 1-400 character notes")
    if c.get('defaultFramework', 'riba') not in ('riba', 'nzcic', 'aia'): out.append("defaultFramework: riba, nzcic or aia")
    seen = set()
    for g in c.get('glossary', []):
        if not isinstance(g, dict) or not txt(g.get('term'), 60) or not txt(g.get('def'), 600): out.append(f"glossary: each entry needs term (1-60 characters) and def (1-600): {str(g)[:60]}"); continue
        for k in g:
            if k not in GLOSS_KEYS: out.append(f"glossary {g['term']}: unknown key '{k}' (allowed: {sorted(GLOSS_KEYS)})")
        for k in ('cat', 'where'):
            if k in g and not txt(g[k], 40): out.append(f"glossary {g['term']}: {k} must be text, 1-40 characters")
        if g.get('src') and not (isinstance(g['src'], str) and g['src'].startswith('https://')): out.append(f"glossary {g['term']}: src must be an https:// link")
        t = g['term'].strip().lower()
        if t in SHIPPED_TERMS: out.append(f"glossary {g['term']}: already in the shipped glossary")
        if t in seen: out.append(f"glossary {g['term']}: listed twice")
        seen.add(t)
    return out
try: cfg = json.load(open(A.config, encoding='utf-8-sig'))
except Exception as e: print(f"FAIL config: cannot read {A.config}: {e}"); sys.exit(1)
# Self-tests for the refusals G-CFG's own seed does not reach. The Revizto logo is never available on a customer page:
# a config that asks for it, with any value, under any spelling of the key, at any depth, is refused with the Terms
# message. Each image form and each way of disguising the name "Revizto" has its own seed, and text that only looks
# like an image, or a name that only contains "Revizto", must build.
CFG_SELFTESTS = ([(f"reviztoLogo {v!r}", {'organisation': 'x', 'reviztoLogo': v}, NOLOGO_MSG) for v in (True, False, 'true', None)]
                 + [(f"the key {k!r}", {'organisation': 'x', k: True}, NOLOGO_MSG) for k in ('ReviztoLogo', 'revizto_logo', 'reviztoLogo ', 'ｒｅｖｉｚｔｏＬｏｇｏ', 'revizto\u200bLogo', 'reviztοLogo')]
                 + [(f"the organisation {o!r}", {'organisation': o}, REVIZTO_ORG_MSG) for o in (
                     ' REVIZTO ', 'Revizto\u034f', 'Revizto\ufe0f', 'Revizto\u3164', 'Revizto\x00', 'Revizto\u00ae', 'Revizto\u2122',
                     'Revizto.', '"Revizto"', 'Re vizto', 'Rev\u200bizto', '\u24c7evizto', 'R\u0435vizto', 'Revi\u0307zto',
                     '\uff32\uff45\uff56\uff49\uff5a\uff54\uff4f', 'Revizto&#8203;', '&#82;evizto', 'Revizto TM', 'Revizto(TM)', 'Revizto (R)', 'revizto tm (r)', 'Revizto\u2120', 'Revizt0', 'Rev1zto', 'R3VIZT0')]
                 + [("a reviztoLogo key inside a glossary entry", {'organisation': 'x', 'glossary': [{'term': 'a', 'def': 'b', 'reviztoLogo': True}]}, NOLOGO_MSG),
                    ("a Markdown image in a house note", {'organisation': 'x', 'houseNotes': {'bim': ['![m](https://example.invalid/m.png)']}}, IMGTXT_MSG),
                    ("an HTML image in a glossary definition", {'organisation': 'x', 'glossary': [{'term': 'a', 'def': '<img src="m.png">'}]}, IMGTXT_MSG),
                    ("an inline <svg> with attributes", {'organisation': 'x', 'glossary': [{'term': 'a', 'def': '<svg viewBox="0 0 2 2">'}]}, IMGTXT_MSG),
                    ("a closed inline <svg> without attributes", {'organisation': 'x', 'glossary': [{'term': 'a', 'def': '<svg><path d="M0 0h2v2z"/></svg>'}]}, IMGTXT_MSG),
                    ("an <input type=image> in the contact line", {'organisation': 'x', 'contact': '<input type="image">'}, IMGTXT_MSG),
                    ("a data:image URI in the contact line", {'organisation': 'x', 'contact': 'data:image/gif,x'}, IMGTXT_MSG),
                    ("an extra key in a glossary entry", {'organisation': 'x', 'glossary': [{'term': 'a', 'def': 'b', 'logo': 'x'}]}, "unknown key 'logo'"),
                    ("a logo file named for Revizto", {'organisation': 'x', 'logo': 'logos/revizto-logo.png'}, REVIZTO_LOGO_MSG),
                    ("a logo file named for Revizto in full-width letters", {'organisation': 'x', 'logo': '\uff32\uff45\uff56\uff49\uff5a\uff54\uff4f.svg'}, REVIZTO_LOGO_MSG),
                    ("a logo file named for Revizto after a Windows folder", {'organisation': 'x', 'logo': 'C:\\art\\Re_Vizto.PNG'}, REVIZTO_LOGO_MSG),
                    ("logoAlt naming Revizto", {'organisation': 'x', 'logo': 'ours.png', 'logoAlt': 'Revizto logo'}, REVIZTO_LOGO_MSG),
                    ("logoAlt naming Revizto with a trade mark sign", {'organisation': 'x', 'logo': 'ours.png', 'logoAlt': 'Revizto\u2122'}, REVIZTO_LOGO_MSG),
                    ("logoAlt without logo", {'organisation': 'x', 'logoAlt': 'Our logo'}, 'needs "logo"'),
                    ("a logo given as a web address", {'organisation': 'x', 'logo': 'https://example.invalid/m.png'}, 'not a URL'),
                    ("a logo that is not text", {'organisation': 'x', 'logo': True}, 'logo: the path to your own logo file'),
                    ("a logo file named Revizt0 (digit look-alike)", {'organisation': 'x', 'logo': 'Revizt0.png'}, REVIZTO_LOGO_MSG),
                    ("a logo file named r3vizto (digit look-alike)", {'organisation': 'x', 'logo': 'art/r3vizto.png'}, REVIZTO_LOGO_MSG),
                    ("a logo file that mentions Revizto, for an organisation without it in its name", {'organisation': 'x', 'logo': 'ours-for-revizto.png'}, REVIZTO_LOGO_MSG),
                    ("'Revizto Partners' with revizto.png", {'organisation': 'Revizto Partners', 'logo': 'revizto.png'}, REVIZTO_LOGO_MSG),
                    ("'Revizto Partners' with logo_revizto.png", {'organisation': 'Revizto Partners', 'logo': 'logo_revizto.png'}, REVIZTO_LOGO_MSG),
                    ("'Revizto Partners' with Revizto-Logo-White@2x.png", {'organisation': 'Revizto Partners', 'logo': 'Revizto-Logo-White@2x.png'}, REVIZTO_LOGO_MSG),
                    ("'Revizto Partners' with revizto_wordmark_v2.svg", {'organisation': 'Revizto Partners', 'logo': 'revizto_wordmark_v2.svg'}, REVIZTO_LOGO_MSG),
                    ("'Revizto Partners' with REVIZTO TM.png", {'organisation': 'Revizto Partners', 'logo': 'REVIZTO TM.png'}, REVIZTO_LOGO_MSG),
                    ("'Revizto Partners' with revizto-1ogo.png (1 read as l)", {'organisation': 'Revizto Partners', 'logo': 'revizto-1ogo.png'}, REVIZTO_LOGO_MSG),
                    ("logoAlt Revizt0 (digit look-alike)", {'organisation': 'x', 'logo': 'ours.png', 'logoAlt': 'Revizt0'}, REVIZTO_LOGO_MSG),
                    ("logoAlt Rev1zto (digit look-alike)", {'organisation': 'x', 'logo': 'ours.png', 'logoAlt': 'Rev1zto'}, REVIZTO_LOGO_MSG),
                    ("a logo path up out of the config's folder", {'organisation': 'x', 'logo': '../art/ours.png'}, "inside the config file's folder"),
                    ("a logo path that goes up after a folder", {'organisation': 'x', 'logo': 'art/ .. /ours.png'}, "inside the config file's folder"),
                    ("an absolute logo path", {'organisation': 'x', 'logo': '/srv/art/ours.png'}, "inside the config file's folder"),
                    ("a Windows absolute logo path", {'organisation': 'x', 'logo': 'C:\\art\\ours.png'}, "inside the config file's folder"),
                    ("a Windows network logo path", {'organisation': 'x', 'logo': '\\\\server\\art\\ours.png'}, "inside the config file's folder")])
for why, c, msg in CFG_SELFTESTS:
    if not any(msg in m for m in g_cfg(c)): print(f"SELFTEST FAIL G-CFG: {why} was not refused - build stopped"); sys.exit(2)
for why, c in (("the organisation 'Revizto Partners'", {'organisation': 'Revizto Partners'}),
               ("literal '<img>' text in a glossary definition", {'organisation': 'x', 'glossary': [{'term': 'a', 'def': 'The <img> tag embeds a picture.'}]}),
               ("'the <svg> element' as text", {'organisation': 'x', 'glossary': [{'term': 'a', 'def': 'An <svg> element holds vector paths.'}]}),
               ("'Important![1]' in a house note", {'organisation': 'x', 'houseNotes': {'bim': ['Important![1] Clash runs weekly.']}}),
               ("'vec![1, 2, 3]' and '![].length' as code", {'organisation': 'x', 'glossary': [{'term': 'a', 'def': 'let v = vec![1, 2, 3]; if (![].length) return;'}]}),
               ("'data: image/png' as prose", {'organisation': 'x', 'contact': 'Send data: image/png screenshots to the BIM desk.'}),
               ("'Revizto Partners' with a logo file and alt text named after itself", {'organisation': 'Revizto Partners', 'logo': 'revizto-partners-logo.png', 'logoAlt': 'Revizto Partners'}),
               ("the organisation 'Reviztorama'", {'organisation': 'Reviztorama'}),
               ("a logo with its own alt text", {'organisation': 'x', 'logo': 'art/our-logo.svg', 'logoAlt': 'Logo Constructions'}),
               ("a logo file in a folder named for Revizto (only the file name counts)", {'organisation': 'x', 'logo': 'revizto-exports\\ours.png'}),
               ("a logo file in a folder named for Revizto, forward slash", {'organisation': 'x', 'logo': 'revizto-exports/ours.png'}),
               ("'Revizto Partners' with partners-revizto.png (QA S8 N8)", {'organisation': 'Revizto Partners', 'logo': 'partners-revizto.png', 'logoAlt': 'Revizto Partners'}),
               ("'Reviztorama' with reviztorama-logo.png", {'organisation': 'Reviztorama', 'logo': 'reviztorama-logo.png'}),
               ("a logo file name with two dots in it", {'organisation': 'x', 'logo': 'art/our..logo.png'}),
               ("the organisation 'Studio 101' with its own logo", {'organisation': 'Studio 101', 'logo': 'studio-101.png', 'logoAlt': 'Studio 101 logo'})):
    if g_cfg(c): print(f"SELFTEST FAIL G-CFG: {why} was refused ({g_cfg(c)[0][:80]}) - build stopped"); sys.exit(2)
guard("G-CFG config is valid", g_cfg, cfg, {'organisation': 'x', 'glossary': [{'term': 1, 'def': {}}]})
if FAIL: print("BUILD BLOCKED by:", FAIL); sys.exit(1)

ORG = cfg['organisation'].strip()
SLUG = re.sub(r'[^a-z0-9]+', '-', cfg.get('slug', ORG).lower()).strip('-')[:40] or 'org'
CONTACT = cfg.get('contact') or 'Tell the person who maintains this Explorer, with the card and its source. Every claim has one.'
HOUSE_LABEL = cfg.get('houseLabel') or f'In {ORG}'

# ================= 1b. your logo (optional) =================
# "logo" names the organisation's own logo file, relative to the config and inside its folder (logo_path: no absolute
# path, no "..", no link out of the folder). It goes in the v1.3.1 page's two logo slots (the masthead, in the name's
# place, and the start of the footer) as one embedded image: a data: URI holding the file's own bytes, so the page loads
# nothing. The file is checked by its content, never its name or extension: PNG, JPEG, WebP or SVG, at most LOGO_MAX
# bytes (256 KB); at most LOGO_RATIO times as wide as it is high, or as high as it is wide, so it shows in the 28 px
# slot (a raster by its pixels, an SVG by its viewBox and its width and height, one of which it must give); a raster at
# most LOGO_PX px a side and at least LOGO_MIN_PX on its shorter side. An SVG is not rasterised here, so it is accepted
# only as plain vector drawing (SVG_RULES, SVG_ELEMENTS, at most SVG_USE_MAX <use> nested at most SVG_USE_DEPTH deep)
# or refused with the reason. The Revizto logo is never accepted: a file that holds either Revizto logo image, raw (a
# PNG anywhere in the file) or as base64 text read the way c_print reads a page, by its exact bytes (LOGO_PRINTS) or,
# in a PNG, its pixels (PIX_PRINTS), is refused with the Terms message before any other check; so is an SVG whose own
# words (text, title, desc, id, class) name Revizto. Not recognised: a copy re-encoded as JPEG or WebP, scaled, cropped,
# recoloured or redrawn.
LOGO_MAX, LOGO_PX, LOGO_MIN_PX, LOGO_RATIO = 256 * 1024, 2000, 16, 8
SVG_USE_MAX, SVG_USE_DEPTH = 256, 2
def _chr(h):
    n = int(h, 16); return chr(n) if 0 < n < 0x110000 and not 0xD800 <= n <= 0xDFFF else '\ufffd'
def unesc(t):   # CSS and JavaScript escapes decoded, line continuations removed, 'split' + 'strings' joined
    t = re.sub(r'\\(?:\r\n|[\n\r\f])', '', t)
    t = re.sub(r'\\u\{([0-9a-fA-F]{1,6})\}|\\u([0-9a-fA-F]{4})|\\x([0-9a-fA-F]{2})', lambda m: _chr(m.group(m.lastindex)), t)
    t = re.sub(r'\\([0-9a-fA-F]{1,6})[ \t\r\n\f]?', lambda m: _chr(m.group(1)), t)
    t = re.sub(r'\\(.)', r'\1', t, flags=re.S)
    return re.sub(r'(["\'`])\s*\+\s*\1', '', t)
# >>> png_rgba (the derive runs this same code to fingerprint the two Revizto logo images)
ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
def png_unfilter(raw, p, rows, n, bpp):
    """rows rows of n bytes from raw at p with the PNG filters undone, and the next p; None for an unknown filter."""
    out, prev = [], bytearray(n)
    for _ in range(rows):
        f, cur = raw[p], bytearray(raw[p + 1:p + 1 + n]); p += 1 + n
        if f == 1:
            for x in range(bpp, n): cur[x] = (cur[x] + cur[x - bpp]) & 255
        elif f == 2: cur = bytearray((a + b) & 255 for a, b in zip(cur, prev))
        elif f == 3:
            for x in range(n): cur[x] = (cur[x] + (((cur[x - bpp] if x >= bpp else 0) + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(n):
                a, b, c = (cur[x - bpp], prev[x], prev[x - bpp]) if x >= bpp else (0, prev[x], 0)
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                cur[x] = (cur[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        elif f: return None
        out.append(cur); prev = cur
    return out, p
def png_samples(row, n, bd):   # the first n samples of bd bits in a row
    if bd == 8: return list(row[:n])
    if bd == 16: return [row[2 * i] << 8 | row[2 * i + 1] for i in range(n)]
    per, m = 8 // bd, (1 << bd) - 1
    return [row[i // per] >> (8 - bd * (i % per + 1)) & m for i in range(n)]
PNG_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_RGBA = {}
def png_rgba(b):
    """(width, height, pixels) of the PNG at the start of b: its pixels as RGBA, 8 bits a channel (16-bit samples keep
    their high byte, 1- to 4-bit grey is scaled), fully transparent pixels zeroed. None if it is not a PNG this reads."""
    if b[:16] != PNG_HEAD: return None
    i, ck = 8, {}
    while i + 8 <= len(b):
        n, k = int.from_bytes(b[i:i + 4], 'big'), bytes(b[i + 4:i + 8]); d = bytes(b[i + 8:i + 8 + n])
        if len(d) < n or k == b'IEND': break
        ck.setdefault(k, []).append(d); i += 12 + n
    ihdr, plte, trns = (ck.get(k, [b''])[0] for k in (b'IHDR', b'PLTE', b'tRNS')); idat = b''.join(ck.get(b'IDAT', []))
    if len(ihdr) != 13 or not idat: return None
    key = hashlib.sha256(b'|'.join((ihdr, plte, trns, idat))).digest()
    if key in _RGBA: return _RGBA[key]
    w, h, bd, ct, cm, fm, il = struct.unpack('>IIBBBBB', ihdr); ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ct)
    if not ch or bd not in PNG_DEPTHS[ct] or cm or fm or il > 1 or not (0 < w <= LOGO_PX and 0 < h <= LOGO_PX): return None
    passes = [(x0, y0, dx, dy, (w - x0 + dx - 1) // dx, (h - y0 + dy - 1) // dy) for x0, y0, dx, dy in (ADAM7 if il else ((0, 0, 1, 1),))]
    rowlen = lambda pw: (pw * ch * bd + 7) // 8
    need = sum(ph * (1 + rowlen(pw)) for *_, pw, ph in passes if pw and ph)
    try: raw = zlib.decompressobj().decompress(idat, need)   # never more than the image needs
    except zlib.error: return None
    if len(raw) < need: return None
    pal = [tuple(plte[3 * j:3 * j + 3]) + (trns[j] if j < len(trns) else 255,) for j in range(len(plte) // 3)]
    key_t = tuple(struct.unpack('>%dH' % (len(trns) // 2), trns[:len(trns) // 2 * 2])) if ct in (0, 2) and trns else None
    to8 = (lambda v: v >> 8) if bd == 16 else (lambda v: v) if bd == 8 else (lambda v: v * 255 // ((1 << bd) - 1))
    px, p = bytearray(4 * w * h), 0
    for x0, y0, dx, dy, pw, ph in passes:
        if not (pw and ph): continue
        got = png_unfilter(raw, p, ph, rowlen(pw), max(1, ch * bd // 8))
        if got is None: return None
        rows, p = got
        for r, row in enumerate(rows):
            s = png_samples(row, pw * ch, bd)
            for c in range(pw):
                v = tuple(s[c * ch:c * ch + ch])
                if ct == 3:
                    if v[0] >= len(pal): return None
                    q = pal[v[0]]
                elif ct in (0, 4): q = (to8(v[0]),) * 3 + ((to8(v[1]),) if ct == 4 else (0,) if v == key_t else (255,))
                else: q = tuple(to8(x) for x in v[:3]) + ((to8(v[3]),) if ct == 6 else (0,) if v == key_t else (255,))
                o = 4 * ((y0 + r * dy) * w + x0 + c * dx); px[o:o + 4] = bytes(q) if q[3] else bytes(4)
    _RGBA[key] = out = (w, h, bytes(px)); return out
# <<< png_rgba
def pix_hit(b, pix):
    """Pixel fingerprints in pix ((width, height, SHA-256 of png_rgba's pixels)) that the PNG at the start of b matches.
    Decoded only when its header gives a fingerprint's width and height."""
    if not pix or len(b) < 24 or b[:16] != PNG_HEAD: return set()
    w, h = struct.unpack('>II', b[16:24])
    if not any(w == pw and h == ph for pw, ph, _ in pix): return set()
    d = png_rgba(b)
    return {s for pw, ph, s in pix if d and (d[0], d[1]) == (pw, ph) and hashlib.sha256(d[2]).hexdigest() == s}
def b64_print_hits(text, prints):
    """Fingerprints in prints whose image is base64-encoded in text: every character outside the base64 alphabet dropped,
    standard and URL-safe, plain and %-unescaped, every offset, any length, after every PNG header; by its exact bytes
    ((byte length, SHA-256)) or, for a PNG, its pixels ((width, height, pixel SHA-256): pix_hit)."""
    hits, bp, pix = set(), [p for p in prints if len(p) == 2], [p for p in prints if len(p) == 3]
    for t in (text, urllib.parse.unquote(text)):
        for a in (t, t.replace('-', '+').replace('_', '/')):
            s = re.sub(r'[^A-Za-z0-9+/]', '', a)
            for off in range(4):
                u = s[off:]; b = base64.b64decode(u[:len(u) - len(u) % 4]); i = b.find(PNG_HEAD)
                while i >= 0:
                    hits |= {h for n, h in bp if hashlib.sha256(b[i:i + n]).hexdigest() == h}
                    hits |= pix_hit(memoryview(b)[i:], pix)
                    i = b.find(PNG_HEAD, i + 1)
    return hits
def revizto_hits(b, prints):
    """Fingerprints found in a file's bytes: a PNG anywhere inside it (the whole file included), by its exact bytes or
    its pixels, or base64 text in it."""
    hits, bp, pix = set(), [p for p in prints if len(p) == 2], [p for p in prints if len(p) == 3]
    for m in re.finditer(re.escape(PNG_HEAD), b):
        hits |= {h for n, h in bp if hashlib.sha256(b[m.start():m.start() + n]).hexdigest() == h}
        hits |= pix_hit(memoryview(b)[m.start():], pix)
    return hits | b64_print_hits(html.unescape(b.decode('latin-1')), prints)
def size_problem(n):
    """The refusal for a file of n bytes over the limit, with its exact size (QA S8 N5), or []."""
    return [f'logo: the file is {n / 1024:.1f} KB ({n:,} bytes); the limit is {LOGO_MAX:,} bytes'] if n > LOGO_MAX else []
def ratio_problem(what, w, h):
    """The refusal for a logo of w x h that the 28 px masthead slot would shrink to a sliver (QA S8 MINOR-3), or []."""
    if min(w, h) <= 0: return [f'logo: {what} has no width or no height']
    if max(w, h) <= LOGO_RATIO * min(w, h): return []
    return [f"logo: {what} is {max(w, h) / min(w, h):.1f} times as {'wide as it is high' if w > h else 'high as it is wide'}; the "
            f"masthead shows a logo at most {LOGO_RATIO} times as wide as it is high, or as high as it is wide (use a more compact "
            f"version of the logo, or trim the empty space around it)"]
JPEG_SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
def raster_size(b):
    """(media type, width, height) of a PNG, JPEG or WebP file from its header (None for a size it cannot read), or None."""
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return ('image/png',) + (struct.unpack('>II', b[16:24]) if b[12:16] == b'IHDR' and len(b) >= 24 else (None, None))
    if b[:3] == b'\xff\xd8\xff':
        i = 2
        while i < len(b) and b[i] == 0xFF:
            while i < len(b) and b[i] == 0xFF: i += 1
            if i + 3 > len(b): break
            m = b[i]; n = int.from_bytes(b[i + 1:i + 3], 'big'); i += 1
            if m == 0x01 or 0xD0 <= m <= 0xD8: continue
            if m in JPEG_SOF and i + 7 <= len(b): return ('image/jpeg', int.from_bytes(b[i + 5:i + 7], 'big'), int.from_bytes(b[i + 3:i + 5], 'big'))
            if m in (0xD9, 0xDA) or n < 2: break
            i += n
        return ('image/jpeg', None, None)
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        k = b[12:16]
        if k == b'VP8X' and len(b) >= 30: return ('image/webp', 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little'))
        if k == b'VP8L' and len(b) >= 25 and b[20] == 0x2F:
            v = int.from_bytes(b[21:25], 'little'); return ('image/webp', 1 + (v & 0x3FFF), 1 + (v >> 14 & 0x3FFF))
        if k == b'VP8 ' and len(b) >= 30 and b[23:26] == b'\x9d\x01\x2a':
            return ('image/webp', int.from_bytes(b[26:28], 'little') & 0x3FFF, int.from_bytes(b[28:30], 'little') & 0x3FFF)
        return ('image/webp', None, None)
    return None
SVG_NS, XLINK_NS, XML_NS = '{http://www.w3.org/2000/svg}', '{http://www.w3.org/1999/xlink}', '{http://www.w3.org/XML/1998/namespace}'
SVG_ELEMENTS = frozenset('svg g defs symbol use title desc path rect circle ellipse line polyline polygon text tspan linearGradient '
                         'radialGradient stop clipPath mask pattern style filter feBlend feColorMatrix feComponentTransfer '
                         'feComposite feDropShadow feFlood feFuncA feFuncB feFuncG feFuncR feGaussianBlur feMerge feMergeNode '
                         'feMorphology feOffset'.split())
# Each rule is read on the file as written, and after decoding character references and CSS escapes (any order).
SVG_RULES = [(r'<!\s*(?:doctype|entity)', 'a DOCTYPE or entity declaration'),
             (r'<\?(?!xml\s)', 'a processing instruction other than the XML declaration (such as xml-stylesheet)'),
             (r'<!\[cdata\[', 'a CDATA section'),
             (r'<\s*(?:[\w.-]+:)?script\b', 'a script'),
             (r'<\s*(?:[\w.-]+:)?foreignobject\b', 'a foreignObject'),
             (r'<\s*(?:[\w.-]+:)?image\b', 'an embedded image (<image>)'),
             (r'<\s*(?:[\w.-]+:)?(?:animate\w*|set)\b', 'an animation element'),
             (r'\son[a-z]+\s*=', 'an event attribute (onload, onclick and the like)'),
             (r'href\s*=\s*["\'](?!\s*#)', 'a link or reference outside the file (an href other than #id)'),
             (r'url\s*\(\s*(?!["\']?\s*#)', 'a CSS url() other than url(#id)'),
             (r'@import', 'a CSS @import'),
             (r'javascript\s*:', 'a javascript: address'),
             (r'data\s*:', 'a data: address'),
             (r'expression\s*\(', 'a CSS expression()')]
SVG_HOWTO = 'export it as plain SVG (or as PNG) and try again'
SVG_LEN = re.compile(r'\s*([0-9]*\.?[0-9]+(?:[eE][+-]?[0-9]+)?)\s*(px|pt|pc|mm|cm|in)?\s*$')
def svg_sizes(root):
    """[(what, width, height)] an SVG's root gives: its viewBox, and its width and height when both are lengths in one unit."""
    out, vb = [], re.split(r'[\s,]+', (root.get('viewBox') or '').strip())
    if len(vb) == 4:
        try: out.append(('viewBox', float(vb[2]), float(vb[3])))
        except ValueError: pass
    w, h = (SVG_LEN.match(root.get(k) or '') for k in ('width', 'height'))
    if w and h and (w.group(2) or 'px') == (h.group(2) or 'px'): out.append(('width and height', float(w.group(1)), float(h.group(1))))
    return out
def svg_shape_problems(root):
    """The SVG gives its size, and it is no more than LOGO_RATIO to 1 either way (QA S8 MINOR-3)."""
    sz = svg_sizes(root)
    if not sz: return [f'logo: the SVG does not give its size (a viewBox on its root <svg>, or a width and height); {SVG_HOWTO}']
    out = []
    for what, w, h in sz:
        if not (w > 0 and h > 0): out.append(f"logo: the SVG's {what} is {w:g} x {h:g}; both must be more than 0")
        else: out += ratio_problem(f'the SVG ({what} {w:g} x {h:g})', w, h)
    return out
def svg_use_problems(root):
    """<use> draws a copy of what it refers to, so a few nested ones can draw millions of shapes (QA S8 N3): at most
    SVG_USE_MAX in the file, nested at most SVG_USE_DEPTH deep (a <use> of a group that holds a <use> is 2 deep; a loop
    counts as too deep)."""
    uses = list(root.iter(SVG_NS + 'use'))
    if len(uses) > SVG_USE_MAX: return [f'logo: the SVG has {len(uses)} <use> elements; a logo needs at most {SVG_USE_MAX}; {SVG_HOWTO}']
    ids, memo = {el.get('id'): el for el in root.iter() if el.get('id')}, {}
    def target(u):
        ref = (u.get('href') or u.get(XLINK_NS + 'href') or '').strip()
        return ids.get(ref[1:]) if ref.startswith('#') else None
    def depth(el, k):   # the longest chain of <use> starting at or inside el, counted up to k
        if k == 0: return 0
        if (el, k) not in memo:
            memo[el, k] = max([1 + (depth(target(u), k - 1) if target(u) is not None else 0) for u in el.iter(SVG_NS + 'use')] or [0])
        return memo[el, k]
    return ([f'logo: the SVG nests <use> more than {SVG_USE_DEPTH} deep (a <use> of a group that holds a <use> of another, or a '
             f'<use> that refers to itself); {SVG_HOWTO}'] if depth(root, SVG_USE_DEPTH + 1) > SVG_USE_DEPTH else [])
SVG_WORDS = ('text', 'tspan', 'title', 'desc')
def svg_name_problems(root, org):
    """An SVG's own words must not name Revizto (QA S8 MINOR-2): the content of each text, tspan, title and desc element
    and all of it run together (a name split across elements), and every id and class value, read like the
    organisation's name (names_revizto: letters and digits alone, look-alikes mapped; the organisation's own name allowed)."""
    said = [''.join(el.itertext()) for el in root.iter() if el.tag in [SVG_NS + n for n in SVG_WORDS]]
    said += [''.join(said)] + [el.get(k) for el in root.iter() for k in ('id', 'class') if el.get(k)]
    hit = next((s for s in said if names_revizto(s, org)), None)
    return [f'logo: {REVIZTO_LOGO_MSG} (the SVG names Revizto: {hit.strip()[:40]!r})'] if hit is not None else []
def svg_problems(b, org=None):
    try: t = b.decode('utf-8-sig')
    except UnicodeDecodeError: return [f'logo: the SVG is not UTF-8 text; {SVG_HOWTO}']
    views = [v.lower() for v in (t, html.unescape(t), unesc(t), unesc(html.unescape(t)), html.unescape(unesc(t)))]
    out = [f'logo: the SVG has {why}; {SVG_HOWTO}' for rx, why in SVG_RULES if any(re.search(rx, v, re.I) for v in views)]
    if out: return out
    try: root = ET.fromstring(b)   # no DOCTYPE or entity declaration reaches the parser (refused above)
    except ET.ParseError as e: return [f'logo: the SVG is not well-formed XML ({e}); {SVG_HOWTO}']
    if root.tag != SVG_NS + 'svg': return [f'logo: the file\'s root element is not <svg xmlns="http://www.w3.org/2000/svg">; {SVG_HOWTO}']
    for el in root.iter():
        name = el.tag[len(SVG_NS):] if isinstance(el.tag, str) and el.tag.startswith(SVG_NS) else str(el.tag)
        if name not in SVG_ELEMENTS: out.append(f'logo: the SVG has an element a logo does not need ({name}); {SVG_HOWTO}')
        for k in el.attrib:
            if k.startswith('{') and not k.startswith((XLINK_NS, XML_NS)): out.append(f"logo: the SVG has an editor's own attribute ({k}); {SVG_HOWTO}")
    out += svg_shape_problems(root) + svg_use_problems(root) + svg_name_problems(root, org)
    return sorted(set(out))
def logo_file(b, prints=LOGO_PRINTS + PIX_PRINTS, org=None):
    """(problems, media type) for the bytes of a logo file (org: the organisation's name, which its SVG may say)."""
    if not b: return ['logo: the file is empty'], None
    if size_problem(len(b)): return size_problem(len(b)), None
    if revizto_hits(b, prints): return [f'logo: {REVIZTO_LOGO_MSG}'], None
    rs = raster_size(b)
    if rs:
        mime, w, h = rs
        if w is None or h is None: return [f'logo: cannot read the image size from this {mime[6:].upper()} file'], mime
        if not (LOGO_MIN_PX <= min(w, h) and max(w, h) <= LOGO_PX): return [f'logo: the image is {w} x {h} px; each side must be at most {LOGO_PX} px, and the shorter side at least {LOGO_MIN_PX} px'], mime
        if max(w, h) > LOGO_RATIO * min(w, h): return ratio_problem(f'the image ({w} x {h} px)', w, h), mime
        return [], mime
    if b.lstrip(b'\xef\xbb\xbf \t\r\n')[:5].lower().startswith((b'<?xml', b'<svg', b'<!--')): return svg_problems(b, org), 'image/svg+xml'
    return [f"logo: not a {LOGO_TYPES} file (the build reads the file's content, not its name)"], None
def _png(w, h):   # a minimal PNG: header, one row, end (self-tests only; the size checks read the header)
    ch = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d) & 0xFFFFFFFF)
    return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0)) + ch(b'IDAT', zlib.compress(b'\x00' * (w + 1))) + ch(b'IEND', b'')
def _jpg(w, h): return (b'\xff\xd8\xff\xe0' + struct.pack('>H', 16) + b'JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00'
                        + b'\xff\xc0' + struct.pack('>HBHHB', 11, 8, h, w, 1) + b'\x01\x11\x00\xff\xd9')
def _webp(k, w, h):
    c = {'VP8X': lambda: b'VP8X' + struct.pack('<I', 10) + bytes(4) + (w - 1).to_bytes(3, 'little') + (h - 1).to_bytes(3, 'little'),
         'VP8L': lambda: b'VP8L' + struct.pack('<I', 5) + b'\x2f' + ((w - 1) | (h - 1) << 14).to_bytes(4, 'little'),
         'VP8 ': lambda: b'VP8 ' + struct.pack('<I', 10) + b'\x00\x00\x00\x9d\x01\x2a' + struct.pack('<HH', w, h)}[k]()
    return b'RIFF' + struct.pack('<I', 4 + len(c)) + b'WEBP' + c
_ch = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d) & 0xFFFFFFFF)
def _pfilter(f, cur, prev, bpp):   # PNG filter type f applied to a row (self-tests only)
    out = bytearray(len(cur))
    for x in range(len(cur)):
        a, b, c = (cur[x - bpp], prev[x], prev[x - bpp]) if x >= bpp else (0, prev[x], 0)
        pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
        out[x] = (cur[x] - (0, a, b, (a + b) >> 1, a if pa <= pb and pa <= pc else b if pb <= pc else c)[f]) & 255
    return bytes(out)
def _pngx(px, w, h, ct=6, bd=8, il=0, filt=0, extra=(), split=0, level=9):
    """A PNG of the RGBA pixels px, written one of the ways a PNG may be (self-tests only): colour type 6 (8 bits a channel,
    or 16 with each value in the high byte and other bits in the low byte) or 3 (a palette, with tRNS), filter type filt (5: each row the next type in turn), Adam7 interlaced, extra
    chunks before the image data, the data split into IDAT chunks of split bytes."""
    pal = sorted({px[i:i + 4] for i in range(0, len(px), 4)}) if ct == 3 else []
    pi = {q: j for j, q in enumerate(pal)}
    def pix(x, y):
        q = px[4 * (y * w + x):4 * (y * w + x) + 4]
        return bytes([pi[q]]) if ct == 3 else bytes(v for c in q for v in (c, 255 - c)) if bd == 16 else q
    bpp, raw, k = (1 if ct == 3 else bd // 2), b'', 0
    for x0, y0, dx, dy in (ADAM7 if il else ((0, 0, 1, 1),)):
        prev = None
        for y in range(y0, h, dy):
            cur = b''.join(pix(x, y) for x in range(x0, w, dx))
            if not cur: break
            f = k % 5 if filt == 5 else filt; k += 1
            raw += bytes([f]) + _pfilter(f, cur, prev or bytes(len(cur)), bpp); prev = cur
    z = zlib.compress(raw, level); sp = split or len(z)
    head = _ch(b'IHDR', struct.pack('>IIBBBBB', w, h, bd, ct, 0, 0, il))
    head += _ch(b'PLTE', b''.join(q[:3] for q in pal)) + _ch(b'tRNS', bytes(q[3] for q in pal)) if ct == 3 else b''
    return (b'\x89PNG\r\n\x1a\n' + head + b''.join(_ch(c, d) for c, d in extra)
            + b''.join(_ch(b'IDAT', z[i:i + sp]) for i in range(0, len(z), sp)) + _ch(b'IEND', b''))
# A stand-in logo image (self-tests only; not Revizto's): 48 x 16 RGBA, under 100 colours, with transparent and
# half-transparent pixels, known to the seeds by its own pixel fingerprint, FAKE_PIX.
_PW, _PH = 48, 16
_PX = b''.join(bytes((0, 0, 0, 0) if (x + y) % 7 == 0 else (40 * (x % 4), 60 * (y % 4), 120 + 20 * ((x + y) % 3), 255 if x % 5 else 128))
               for y in range(_PH) for x in range(_PW))
_PXH = b''.join(_PX[i:i + 4] if _PX[i + 3] else b'\xff\x80\x10\x00' for i in range(0, len(_PX), 4))   # other colours under the transparent pixels
_PX1 = _PX[:36] + bytes([(_PX[36] + 1) & 255]) + _PX[37:]   # one visible pixel changed
FAKE_PIX = ((_PW, _PH, hashlib.sha256(_PX).hexdigest()),)
_P = lambda **k: _pngx(_PX, _PW, _PH, **k)
TXT = ((b'tEXt', b'Comment\x00re-saved'),)
_pad = lambda n: (lambda p: p[:-12] + _ch(b'zzPd', bytes(n - len(p) - 12)) + p[-12:])(_P())   # a PNG of exactly n bytes
_S = lambda inner, head='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 2">': (head + inner + '</svg>').encode()
XL = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 4 2">'
VB = lambda a: '<svg xmlns="http://www.w3.org/2000/svg" ' + a + '>'
_UB = '<defs><rect id="r" width="1" height="1"/><g id="a"><use href="#r"/></g><g id="b"><use href="#a"/></g></defs>'   # <use> 1 and 2 deep
# Every refusal has its own seed, which must be refused with that refusal's own message (the stand-in logo _b has its
# own fingerprint, FAKE, so the Revizto seeds do not need Revizto's image).
LOGOFILE_SELFTESTS = [
    ('an empty file', b'', (), 'empty'),
    ('a file over 256 KB', _png(2, 2) + bytes(LOGO_MAX), (), f'the limit is {LOGO_MAX:,} bytes'),
    ('a file of 256 KB and one byte', _pad(LOGO_MAX + 1), (), f'the file is 256.0 KB ({LOGO_MAX + 1:,} bytes); the limit is {LOGO_MAX:,} bytes'),
    ('the Revizto logo itself (stand-in)', _b, FAKE, REVIZTO_LOGO_MSG),
    ('the Revizto logo appended to a JPEG', _jpg(8, 8) + _b, FAKE, REVIZTO_LOGO_MSG),
    ('the Revizto logo as base64 text inside an SVG', _S('<desc>' + wrap(B64, 76, '\n') + '</desc>'), FAKE, REVIZTO_LOGO_MSG),
    ('a GIF', b'GIF89a\x02\x00\x02\x00\x00\x00\x00;', (), f'not a {LOGO_TYPES} file'),
    ('text named like an image', b'just some text', (), f'not a {LOGO_TYPES} file'),
    ('a PNG without its header chunk', b'\x89PNG\r\n\x1a\n' + bytes(24), (), 'cannot read the image size'),
    ('a JPEG without a frame header', b'\xff\xd8\xff\xd9', (), 'cannot read the image size'),
    ('a WebP with an unknown chunk', b'RIFF\x08\x00\x00\x00WEBPXXXX', (), 'cannot read the image size'),
    ('a PNG 2001 px wide', _png(2001, 4), (), 'each side must be'),
    ('a PNG 0 px high', _png(4, 0), (), 'each side must be'),
    ('a PNG 15 px high', _png(120, 15), (), 'the shorter side at least'),
    ('a JPEG 15 px wide', _jpg(15, 100), (), 'the shorter side at least'),
    ('a PNG 2000 x 1', _png(2000, 1), (), 'the shorter side at least'),
    ('a PNG 9 times as wide as it is high', _png(144, 16), (), 'times as wide as it is high'),
    ('a JPEG 9 times as high as it is wide', _jpg(16, 144), (), 'times as high as it is wide'),
    ('a WebP (VP8X) 9 times as wide as it is high', _webp('VP8X', 900, 100), (), 'times as wide as it is high'),
    ('a WebP (VP8L) 9 times as high as it is wide', _webp('VP8L', 100, 900), (), 'times as high as it is wide'),
    ('a JPEG 2001 px high', _jpg(4, 2001), (), 'each side must be'),
    ('a WebP (VP8X) 2001 px wide', _webp('VP8X', 2001, 4), (), 'each side must be'),
    ('a WebP (VP8L) 2001 px high', _webp('VP8L', 4, 2001), (), 'each side must be'),
    ('a WebP (VP8) 2001 px wide', _webp('VP8 ', 2001, 4), (), 'each side must be'),
    ('an SVG that is not UTF-8', b'<svg xmlns="http://www.w3.org/2000/svg">\xff</svg>', (), 'not UTF-8'),
    ('an SVG with a DOCTYPE', b'<?xml version="1.0"?><!DOCTYPE svg>' + _S('<g/>'), (), 'a DOCTYPE or entity'),
    ('an SVG with an entity declaration', _S('<!ENTITY x "y">'), (), 'a DOCTYPE or entity'),
    ('an SVG with an xml-stylesheet instruction', b'<?xml-stylesheet type="text/css" href="#s"?>' + _S('<g/>'), (), 'a processing instruction'),
    ('an SVG with CDATA', _S('<style><![CDATA[.a{fill:red}]]></style>'), (), 'a CDATA section'),
    ('an SVG with a script', _S('<script>alert(1)</script>'), (), 'a script'),
    ('an SVG with a prefixed script', _S('<s:script xmlns:s="http://www.w3.org/2000/svg">x</s:script>'), (), 'a script'),
    ('an SVG with a foreignObject', _S('<foreignObject><p>x</p></foreignObject>'), (), 'a foreignObject'),
    ('an SVG with an <image>', _S('<image width="1" height="1" href="#a"/>'), (), 'an embedded image'),
    ('an SVG with <set>', _S('<set attributeName="fill" to="red"/>'), (), 'an animation element'),
    ('an SVG with <animate>', _S('<animate attributeName="x" values="0;1"/>'), (), 'an animation element'),
    ('an SVG with an onclick attribute', _S('<rect width="1" height="1" onclick="x()"/>'), (), 'an event attribute'),
    ('an SVG with an onload on its root', _S('<g/>', head='<svg xmlns="http://www.w3.org/2000/svg" onload="x()">'), (), 'an event attribute'),
    ('an SVG with an external link', _S('<a href="https://example.invalid/"><rect width="1" height="1"/></a>'), (), 'a link or reference outside the file'),
    ('an SVG with an external xlink:href', _S('<use xlink:href="other.svg#a"/>', head=XL), (), 'a link or reference outside the file'),
    ('an SVG with an external <use href>', _S('<use href="other.svg#a"/>'), (), 'a link or reference outside the file'),
    ('an SVG with an external url()', _S('<rect width="1" height="1" fill="url(https://example.invalid/p.svg#g)"/>'), (), 'a CSS url() other than'),
    ('an SVG with a quoted external url() in a style', _S('<style>.a{fill:url("x.svg#g")}</style>'), (), 'a CSS url() other than'),
    ('an SVG with url() written with a character reference', _S('<style>.a{fill:u&#x72;l(x.svg#g)}</style>'), (), 'a CSS url() other than'),
    ('an SVG with url() written with a CSS escape', _S('<style>.a{fill:u\\72l(x.svg#g)}</style>'), (), 'a CSS url() other than'),
    ('an SVG with @import', _S('<style>@import "x.css";</style>'), (), 'a CSS @import'),
    ('an SVG with a javascript: address', _S('<desc>javascript:x()</desc>'), (), 'a javascript: address'),
    ('an SVG with a data: address', _S('<desc>data:text/html,x</desc>'), (), 'a data: address'),
    ('an SVG with a CSS expression()', _S('<style>.a{width:expression(1)}</style>'), (), 'a CSS expression()'),
    ('an SVG that is not well-formed', _S('<g>'), (), 'not well-formed'),
    ('an SVG without the SVG namespace', b'<svg viewBox="0 0 4 2"><rect width="1" height="1"/></svg>', (), 'root element is not'),
    ('an XHTML file around an SVG', b'<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><svg xmlns="http://www.w3.org/2000/svg"/></html>', (), 'root element is not'),
    ('an SVG with an element a logo does not need', _S('<metadata/>'), (), 'an element a logo does not need'),
    ("an SVG with an editor's own attribute", _S('<g xmlns:i="http://www.inkscape.org/namespaces/inkscape" i:label="L"/>'), (), "an editor's own attribute"),
    ('an SVG with @import as a character reference to a CSS escape (QA S8 M3)', _S('<style>@&#92;69mport "x.css";</style>'), (), 'a CSS @import'),
    ('an SVG with @import as a CSS escape of a character reference', _S('<style>@\\26 #105;mport "x.css";</style>'), (), 'a CSS @import'),
    ('an SVG without a size', _S('<g/>', head=VB('')), (), 'does not give its size'),
    ('an SVG whose width and height are percentages, without a viewBox', _S('<g/>', head=VB('width="100%" height="100%"')), (), 'does not give its size'),
    ('an SVG whose viewBox is 9 times as wide as it is high', _S('<g/>', head=VB('viewBox="0 0 90 10"')), (), 'times as wide as it is high'),
    ('an SVG whose width and height are 9 times as high as wide', _S('<g/>', head=VB('width="10" height="90"')), (), 'times as high as it is wide'),
    ('an SVG whose width and height are far wider than its viewBox', _S('<g/>', head=VB('viewBox="0 0 4 2" width="900px" height="10px"')), (), 'times as wide as it is high'),
    ('an SVG with a zero-high viewBox', _S('<g/>', head=VB('viewBox="0 0 4 0"')), (), 'both must be more than 0'),
    ('an SVG with 257 <use> elements', _S('<defs><rect id="r" width="1" height="1"/></defs>' + '<use href="#r"/>' * 257), (), '257 <use> elements'),
    ('an SVG nesting <use> 3 deep', _S(_UB + '<use href="#b"/>'), (), 'nests <use> more than 2 deep'),
    ('an SVG nesting <use> 3 deep through xlink:href', _S(_UB.replace(' href=', ' xlink:href=') + '<use xlink:href="#b"/>', head=XL), (), 'nests <use> more than 2 deep'),
    ('an SVG with a <use> that refers to its own group', _S('<g id="s"><rect width="1" height="1"/><use href="#s"/></g>'), (), 'nests <use> more than 2 deep'),
    ('an SVG whose text says Revizto (QA S8 MINOR-2)', _S('<text x="0" y="2">Revizto</text>'), (), REVIZTO_LOGO_MSG),
    ('an SVG whose tspan says Revizto', _S('<tspan>Revizto</tspan>'), (), REVIZTO_LOGO_MSG),
    ('an SVG titled Revizto logo', _S('<title>Revizto logo</title>'), (), REVIZTO_LOGO_MSG),
    ('an SVG described as Revizto', _S('<desc>The R-e-v-i-z-t-o mark</desc>'), (), REVIZTO_LOGO_MSG),
    ('an SVG with Revizto split across two text elements', _S('<text>Rev</text><text>izto</text>'), (), REVIZTO_LOGO_MSG),
    ('an SVG whose text says R3vizt0', _S('<text>R3vizt0</text>'), (), REVIZTO_LOGO_MSG),
    ('an SVG with an id naming Revizto', _S('<g id="revizto-logo"/>'), (), REVIZTO_LOGO_MSG),
    ('an SVG with a class naming Revizto', _S('<g class="a Revizto_Mark"/>'), (), REVIZTO_LOGO_MSG),
    ('the Revizto logo by its pixels (stand-in)', _P(), FAKE_PIX, REVIZTO_LOGO_MSG),
    ('the Revizto logo with a text chunk added (stand-in; QA S8 MINOR-1)', _P(extra=TXT), FAKE_PIX, REVIZTO_LOGO_MSG),
    ('the Revizto logo with time, international and compressed text chunks', _P(extra=((b'tIME', bytes(7)), (b'iTXt', b'Title\x00\x00\x00\x00\x00x'), (b'zTXt', b'c\x00\x00' + zlib.compress(b'x')))), FAKE_PIX, REVIZTO_LOGO_MSG),
    ('the Revizto logo with every row filter, its data split across IDAT chunks, compressed less', _P(filt=5, split=97, level=1), FAKE_PIX, REVIZTO_LOGO_MSG),
    ('the Revizto logo as a palette PNG with transparency', _P(ct=3, filt=5), FAKE_PIX, REVIZTO_LOGO_MSG),
    ('the Revizto logo with 16 bits a channel', _P(bd=16, filt=5), FAKE_PIX, REVIZTO_LOGO_MSG),
    ('the Revizto logo interlaced (Adam7)', _P(il=1, filt=5), FAKE_PIX, REVIZTO_LOGO_MSG),
    ('the Revizto logo with other colours under its transparent pixels', _pngx(_PXH, _PW, _PH, extra=TXT), FAKE_PIX, REVIZTO_LOGO_MSG),
    ('the Revizto logo with a text chunk, appended to a JPEG', _jpg(8, 8) + _P(extra=TXT), FAKE_PIX, REVIZTO_LOGO_MSG),
    ('the Revizto logo with a text chunk, as base64 text in an SVG', _S('<desc>' + wrap(base64.b64encode(_P(extra=TXT)).decode(), 76, '\n') + '</desc>'), FAKE_PIX, REVIZTO_LOGO_MSG)]
LOGOFILE_ACCEPT = [('a 16 x 16 PNG', _png(16, 16)), ('a PNG exactly 8 times as wide as it is high', _png(128, 16)),
                   ('a JPEG exactly 8 times as high as it is wide', _jpg(16, 128)), ('a PNG of exactly 256 KB', _pad(LOGO_MAX)),
                   ('an SVG exactly 8 times as wide as it is high', _S('<g/>', head=VB('viewBox="0 0 8 1" width="100%"'))),
                   ('an SVG with only a width and height, in mm', _S('<g/>', head=VB('width="80mm" height="20mm"'))),
                   ('an SVG with 256 <use> elements, nested 2 deep', _S(_UB + '<use href="#a"/>' * 254)),
                   ('a 2000 x 2000 PNG', _png(2000, 2000)), ('a JPEG', _jpg(200, 80)),
                   ('a WebP (VP8X)', _webp('VP8X', 300, 100)), ('a WebP (VP8L)', _webp('VP8L', 300, 100)), ('a WebP (VP8)', _webp('VP8 ', 300, 100)),
                   ('a plain SVG with a gradient, a style, a symbol and internal references',
                    b'<?xml version="1.0" encoding="UTF-8"?>\n<!-- sample -->\n' + _S(
                        '<title>Sample</title><defs><linearGradient id="g"><stop offset="0" stop-color="#123"/><stop offset="1" stop-color="#456"/>'
                        '</linearGradient><symbol id="s"><rect width="4" height="4"/></symbol></defs><style>.a{fill:url(\'#g\')}</style>'
                        '<rect class="a" width="20" height="20" fill="url(#g)"/><use href="#s" x="22"/><use xlink:href="#s" x="30"/>'
                        '<text x="2" y="18" font-family="Helvetica, Arial, sans-serif" xml:space="preserve">Ab</text>', head=XL))]
for why, b, pr, msg in LOGOFILE_SELFTESTS:
    got = logo_file(b, LOGO_PRINTS + PIX_PRINTS + tuple(pr))[0]
    if not any(msg in p for p in got): print(f"SELFTEST FAIL G-LOGOFILE: {why} was not refused with '{msg[:40]}' ({(got or ['accepted'])[0][:80]}) - build stopped"); sys.exit(2)
for why, b in LOGOFILE_ACCEPT:
    got = logo_file(b)[0]
    if got: print(f"SELFTEST FAIL G-LOGOFILE: {why} was refused ({got[0][:90]}) - build stopped"); sys.exit(2)
LOGOFILE_ACCEPT_WITH = [   # (why, file, extra fingerprints, organisation): must be accepted
    ('the stand-in logo with one pixel changed', _pngx(_PX1, _PW, _PH), FAKE_PIX, None),
    ('an SVG that names "Revizto Partners" in its text, title and id, for that organisation',
     _S('<title>Revizto Partners</title><g id="revizto-partners-mark"><text>Revizto Partners</text></g>'), (), 'Revizto Partners')]
for why, b, pr, org in LOGOFILE_ACCEPT_WITH:
    got = logo_file(b, LOGO_PRINTS + PIX_PRINTS + tuple(pr), org)[0]
    if got: print(f"SELFTEST FAIL G-LOGOFILE: {why} was refused ({got[0][:90]}) - build stopped"); sys.exit(2)
def logo_path(cfg_dir, rel, org):
    """(problems, path) for the logo file rel names, relative to the config's folder cfg_dir (QA S8 N1): with every link
    followed it must still be inside that folder (or a folder within it), and the file it finally names must not be
    named for Revizto either (logo_name_revizto)."""
    base = os.path.realpath(cfg_dir); p = os.path.realpath(os.path.join(cfg_dir, rel.strip()))
    try: inside = os.path.commonpath([base, p]) == base
    except ValueError: inside = False   # another drive
    if not inside: return [f"logo: {rel!r} leads outside the config file's folder; put the logo file in that folder, or a folder within it"], None
    if logo_name_revizto(os.path.basename(p), org): return [f"logo: {REVIZTO_LOGO_MSG} (the file {rel!r} leads to is {os.path.basename(p)!r})"], None
    return [], p
# logo_path, tried in a temporary folder: a path or link that leads out of the config's folder, and a link to a file
# named for Revizto, are refused; a file in a folder within it, and a link to one, are accepted.
with tempfile.TemporaryDirectory() as _td:
    _c = os.path.join(_td, 'cfg'); os.makedirs(os.path.join(_c, 'art')); os.makedirs(os.path.join(_td, 'out'))
    for _f in (os.path.join(_c, 'art', 'ours-v2.png'), os.path.join(_c, 'art', 'revizto-logo.png'), os.path.join(_td, 'out', 'ours.png')): open(_f, 'wb').close()
    try:
        for _n, _t in (('out.png', os.path.join(_td, 'out', 'ours.png')), ('up.png', os.path.join('..', 'out', 'ours.png')),
                       ('named.png', os.path.join('art', 'revizto-logo.png')), ('in.png', os.path.join('art', 'ours-v2.png'))):
            os.symlink(_t, os.path.join(_c, _n))
        _ln = True
    except (OSError, NotImplementedError): _ln = False   # this system cannot make links (Windows without the right): those seeds are skipped
    _OUT = "leads outside the config file's folder"
    for why, rel, msg in ([('a path up out of the folder', os.path.join('..', 'out', 'ours.png'), _OUT), ('an absolute path', os.path.join(_td, 'out', 'ours.png'), _OUT)]
                          + ([('a link out of the folder', 'out.png', _OUT), ('a relative link up out of the folder', 'up.png', _OUT),
                              ('a link to a file named for Revizto', 'named.png', REVIZTO_LOGO_MSG)] if _ln else [])):
        if not any(msg in p for p in logo_path(_c, rel, 'x')[0]): print(f"SELFTEST FAIL G-LOGOFILE: {why} was not refused with '{msg[:40]}' - build stopped"); sys.exit(2)
    for why, rel in [('a file in a folder within', os.path.join('art', 'ours-v2.png'))] + ([('a link to a file within the folder', 'in.png')] if _ln else []):
        _g = logo_path(_c, rel, 'x')
        if _g[0] or os.path.basename(_g[1]) != 'ours-v2.png': print(f"SELFTEST FAIL G-LOGOFILE: {why} was refused or not followed ({(_g[0] or [_g[1]])[0]}) - build stopped"); sys.exit(2)
LB = LOGO = None
if 'logo' in cfg:
    _lpp, _lp = logo_path(os.path.dirname(os.path.abspath(A.config)), cfg['logo'], ORG)
    if _lpp: print(f"FAIL G-LOGOFILE: {_lpp[0]}"); sys.exit(1)
    if not os.path.isfile(_lp): print(f"FAIL G-LOGOFILE: logo: no file at {cfg['logo']!r} (the path is relative to the config file)"); sys.exit(1)
    if size_problem(os.path.getsize(_lp)): print(f"FAIL G-LOGOFILE: {size_problem(os.path.getsize(_lp))[0]}"); sys.exit(1)
    with open(_lp, 'rb') as _fh: LB = _fh.read(LOGO_MAX + 1)   # bounded: a device or /proc file can report size 0
guard("G-LOGOFILE your logo file, if any, is a safe PNG, JPEG, WebP or SVG and not Revizto's", lambda b: [] if b is None else logo_file(b, org=ORG)[0], LB, b'GIF89a')
if FAIL: print("BUILD BLOCKED by:", FAIL); sys.exit(1)
if LB is not None:
    _mime = logo_file(LB, org=ORG)[1]
    LOGO = {'mime': _mime, 'alt': (cfg.get('logoAlt') or ORG).strip(), 'uri': 'data:' + _mime + ';base64,' + base64.b64encode(LB).decode('ascii')}
    print(f"logo: {cfg['logo']} ({_mime}, {len(LB) / 1024:.1f} KB) in the masthead and footer, alt text {LOGO['alt']!r}")

# ================= 2. guards on the shipped dataset (unchanged from the Revizto build) =================
data = copy.deepcopy(shipped)
def g_ref(d):
    P = {p['id'] for p in d['personas']}; F = {f['id']: f for f in d['features']['features']}; S = d['sources']; out = []
    for f in d['features']['features']:
        for s in f['src']:
            if s not in S: out.append(f"{f['id']} src {s}")
        if not f['src']: out.append(f"{f['id']} has no source")
    for n in d['features']['notFound']:
        for s in n['src']:
            if s not in S: out.append(f"nf src {s}")
    for p in d['personas']:
        for x in p['reviztoFit'] + p.get('new518', []) + [{'f': f} for f in p.get('workflow', {}).get('features', [])]:
            if x['f'] not in F: out.append(f"{p['id']} feature {x['f']}")
        for x in p.get('new518', []):
            if x['f'] in F and not F[x['f']].get('new518'): out.append(f"{p['id']} new518 {x['f']} not 5.18")
        for w in p['worksWith']:
            if w not in P: out.append(f"{p['id']} worksWith {w}")
        for s in p['sources']:
            if not s.get('ref'): out.append(f"{p['id']} empty source")
    for s in d['stages']:
        for x in s.get('revizto', []):
            if x['f'] not in F: out.append(f"stage {s['n']} feature {x['f']}")
    for k in [str(i) for i in range(8)]:
        for fwk in ('nzcic', 'aia', 'iso'):
            if k not in d['frameworks'][fwk]['map']: out.append(f"{fwk} map missing {k}")
    return out
bad = copy.deepcopy(data); bad['personas'][0]['reviztoFit'].append({'f': 'nfc-scan', 'why': 'x'})
guard("G-REF referential integrity", g_ref, data, bad)

def g_mx_rows(d):
    out = []
    for p in d['personas']:
        if len(p['stages']) != 8 or any(c not in 'lcan' for c in p['stages']): out.append(f"{p['id']} stages")
        for i, c in enumerate(p['stages']):
            if c != 'n' and str(i) not in p['stageNotes']: out.append(f"{p['id']} no note @{i}")
            if c == 'n' and str(i) in p['stageNotes']: out.append(f"{p['id']} note on n @{i}")
    for s in d['stages']:
        for k in ('roles', 'primaryRoles', 'supportRoles', 'proles', 'sroles'):
            if k in s: out.append(f"stage {s['n']} carries its own role list '{k}' (second source)")
    return out
def g_mx_lead(d):
    return [f"no persona leads stage {i}" for i in range(8) if not any(p['stages'][i] == 'l' for p in d['personas'])]
bad = copy.deepcopy(data); bad['stages'][3]['roles'] = ['arch']
guard("G-MX one role/stage source", g_mx_rows, data, bad)

ATTRIB = re.compile(r"\b(?:As|According to) [A-Z][a-z]+ [A-Z][a-z]+(?: says| said| puts it|,)|(?<!The )(?<!the )\b[A-Z][a-z]+ [A-Z][a-z]+ (?:says|said|told us)\b")
def g_people(d):
    out = []
    for s in strings({k: d[k] for k in ('personas', 'stages', 'features', 'glossary')}):
        if ATTRIB.search(s): out.append(f"attributed to a named person: {s[:60]}")
        if re.search(r'[“"][^”"]{30,}[”"]', s): out.append(f"quoted speech: {s[:60]}")
        if re.search(r'(NZ)?\$\s?\d{2,3}(,\d{3}|k)\b', s): out.append(f"money figure: {s[:60]}")
        if re.search(r'\b(salary|salaries|per annum)\b', s, re.I): out.append(f"salary: {s[:60]}")
    for p in d['personas']:
        for k in ('sname', 'squote', 'salary'):
            if k in p: out.append(f"{p['id']} has {k}")
    return out
bad = copy.deepcopy(data); bad['personas'][2]['oneLine'] = 'As Jane Exemplar says, it changed how the team delivers.'
guard("G-PEOPLE no fabricated people/quotes/salary", g_people, data, bad)

APPWORDS = {'Site': r'Revizto Site|\bon Site\b|in Site\b', 'Tablet': r'\btablet', 'Workspace': r'\bWorkspace\b', 'Desktop': r'\bdesktop\b'}
def g_apps(d):
    F = {f['id']: f for f in d['features']['features']}; out = []; rows = []
    for p in d['personas']:
        for x in p['reviztoFit'] + p.get('new518', []): rows.append((p['id'], x))
    for s in d['stages']:
        for x in s.get('revizto', []): rows.append((f"stage{s['n']}", x))
    for who, x in rows:
        f = F.get(x['f'])
        if not f: continue
        for app, rx in APPWORDS.items():
            if f['apps'].get(app) == 0 and re.search(rx, x['why'], re.I):
                if not re.search(r"\b(not|no|isn't|aren't|never|only on|only in|desktop only|desktop-only)\b", x['why'], re.I):
                    out.append(f"{who}:{x['f']} claims {app}: {x['why'][:80]}")
    return out
bad = copy.deepcopy(data); bad['personas'][0]['reviztoFit'].append({'f': 'clash', 'why': 'Runs clash tests from Revizto Site on the jobsite.'})
guard("G-APPS app availability respected", g_apps, data, bad)

NEG_CLAIMS = [r'voice[- ]to[- ]text', r'\bNFC\b', r'push notification', r'Revizto Mobile', r'trend analytics', r'compliance (issue )?tagging', r'QTO (module|feature)|quantity take-?off (module|feature)']
NEG = r"\b(no|not|isn't|doesn't|does not|without|never)\b"
def sentences(t): return [x for x in re.split(r'(?<=[.;!?])\s+', t) if x]
def g_claims(d):
    out = []
    rows = [(f"{p['id']}.{k}", s) for p in d['personas'] for k in ('oneLine', 'accountable', 'reviztoFit', 'new518', 'workflow', 'stageNotes', 'deliverables', 'watchOuts', 'house') for s in strings(p.get(k))]
    rows += [(f"glossary {g['term']}", g['def']) for g in d['glossary'] if g.get('org')]
    for who, t in rows:
        for s in sentences(t):
            for rx in NEG_CLAIMS:
                if re.search(rx, s, re.I) and not re.search(NEG, s, re.I): out.append(f"{who}: {s[:90]}")
    for st in d['stages']:
        for s in strings(st.get('revizto')):
            for rx in NEG_CLAIMS:
                if re.search(rx, s, re.I) and not re.search(NEG, s, re.I): out.append(f"stage{st['n']}: {s[:90]}")
    return out
bad = copy.deepcopy(data); bad['personas'][12]['reviztoFit'].append({'f': 'issues', 'why': 'Captures voice-to-text notes on site.'})
guard("G-CLAIMS undocumented capabilities only negated", g_claims, data, bad)

TOK = [('Site', r'Revizto Site|\bon Site\b(?# case-sensitive)'), ('Tablet', r'\btablets?\b|\biPad\b'), ('Workspace', r'\bWorkspace\b'), ('Desktop', r'\bdesktop\b|\bWindows\b|\bPC\b'), ('Mobile', r'\bmobile\b|\bphone\b')]
def g_apptext(d):
    F = {f['id']: f for f in d['features']['features']}; out = []; rows = []
    for p in d['personas']:
        for x in p['reviztoFit'] + p.get('new518', []): rows.append((p['id'], [x['f']], x['why']))
        wf = p.get('workflow') or {}
        for s in wf.get('steps', []): rows.append((p['id'] + '.wf', wf.get('features', []), s))
    for s in d['stages']:
        for x in s.get('revizto', []): rows.append((f"stage{s['n']}", [x['f']], x['why']))
    for who, fids, t in rows:
        if re.search(r'Revizto\+|licen[cs]e tier', t, re.I): out.append(f"{who}: tier in text: {t[:70]}")
        for app, rx in TOK:
            if re.search(rx, t, 0 if app == 'Site' else re.I):
                ok = any(F[f]['apps'].get(a) == 1 for f in fids if f in F for a in (['Tablet', 'Site'] if app == 'Mobile' else [app]))
                if not ok: out.append(f"{who}: names {app} not positively documented for {fids}: {t[:80]}")
    return out
bad = copy.deepcopy(data); bad['personas'][1]['reviztoFit'].append({'f': 'scaledcompare', 'why': 'Compare scaled sheets. Not in Revizto Site.'})
guard("G-APPTEXT availability/tiers only from the truth table", g_apptext, data, bad)

def g_drift(d):
    out = []; F = d['features']['features']
    for who, obj in [(p['id'], p) for p in d['personas']] + [(f"stage{s['n']}", s) for s in d['stages']]:
        for t in strings({k: v for k, v in obj.items() if k not in ('sources', 'quals')}):
            if re.search(r'Revizto\+', t): out.append(f"{who}: tier in prose: {t[:70]}")
            if re.search(r'not stated', t, re.I):
                for f in F:
                    short = f['name'].split(' ')[0:2]
                    if f['apps'] and ' '.join(short).lower() in t.lower(): out.append(f"{who}: says '{f['name']}' apps not stated but truth table states {f['apps']}: {t[:70]}")
    return out
bad = copy.deepcopy(data); bad['personas'][2]['watchOuts'].append('Custom Property CSV Export/Import app coverage is not stated.')
guard("G-DRIFT truth-table corrections reach prose", g_drift, data, bad)

# G-PUBLIC (allowlist): every citation is a public https link, or the bundled feature table
def g_public(d):
    out = []
    for who, lst in [(p['id'], p['sources']) for p in d['personas']] + [(f"stage{s['n']}", s['sources']) for s in d['stages']]:
        for x in lst:
            if not (str(x['ref']).startswith('https://') or x['ref'] == 'features.json'): out.append(f"{who}: {x['ref']}")
    for g in d['glossary']:
        if g.get('src') and not str(g['src']).startswith('https://'): out.append(f"glossary {g['term']}: {g['src']}")
    for k, v in d['sources'].items():
        if not v['url'].startswith('https://'): out.append(k)
    for s in strings(d):
        if re.match(r'^http://', s): out.append(s)
    return out
bad = copy.deepcopy(data); bad['personas'][0]['sources'].append({'title': 'private notes', 'ref': 'notes/roles.md'})
guard("G-PUBLIC citations are public https links", g_public, data, bad)

# ================= 3. customise =================
JURX = re.compile(r'\b(NZ|UK|AU|US|EU|Global)\b')
keepj = set(cfg.get('jurisdictions', JURS)) | {'Global'}
def jur_ok(where):
    toks = set(JURX.findall(where or ''))
    return not toks or bool(toks & keepj)
def customise(d):
    d = copy.deepcopy(d); dropped = {'jurisdiction': 0}
    if 'personas' in cfg:
        keep = set(cfg['personas']); d['personas'] = [p for p in d['personas'] if p['id'] in keep]
        for p in d['personas']: p['worksWith'] = [w for w in p['worksWith'] if w in keep]
    for p in d['personas']:
        for k in ('aliases', 'quals', 'jurisdiction'):
            n = len(p[k]); p[k] = [x for x in p[k] if jur_ok(x.get('where'))]; dropped['jurisdiction'] += n - len(p[k])
        t = cfg.get('titles', {}).get(p['id'])
        if t and t.strip() != p['name']:
            p['aliases'] = [{'name': p['name'], 'where': 'Industry title'}] + p['aliases']; p['name'] = t.strip()
        notes = cfg.get('houseNotes', {}).get(p['id'])
        if notes: p['house'] = list(notes)
    for s in d['stages']:
        n = len(s['jurisdiction']); s['jurisdiction'] = [x for x in s['jurisdiction'] if jur_ok(x.get('where'))]; dropped['jurisdiction'] += n - len(s['jurisdiction'])
    n = len(d['glossary']); d['glossary'] = [g for g in d['glossary'] if jur_ok(g.get('where'))]; dropped['jurisdiction'] += n - len(d['glossary'])
    for g in cfg.get('glossary', []):
        d['glossary'].append({'term': g['term'].strip(), 'def': g['def'].strip(), 'cat': g.get('cat', ORG), 'where': g.get('where', ORG), 'src': g.get('src', ''), 'org': True})
    d['meta'] = {"version": meta['version'], "checked": meta['checked'], "org": ORG, "slug": SLUG,
                 "defaultFw": cfg.get('defaultFramework', 'riba'), "houseLabel": HOUSE_LABEL, "contact": CONTACT,
                 "custom": (f"{ORG}'s own notes and glossary terms are labelled as theirs." if cfg.get('houseNotes') or cfg.get('glossary') else '')}
    return d, dropped
built, dropped = customise(data)
if LOGO: built['meta']['logoAlt'] = LOGO['alt']   # the page data says a logo was supplied; it never holds the image
print(f"customised for {ORG}: {len(built['personas'])} personas, {len(built['glossary'])} glossary terms, {dropped['jurisdiction']} out-of-scope country items hidden")

# re-run the integrity guards on what will actually ship to the page
bad = copy.deepcopy(built); bad['personas'][0]['worksWith'].append('ghost')
guard("G-REF referential integrity (customised)", g_ref, built, bad)
bad = copy.deepcopy(built); bad['personas'][0]['house'] = ['Our crews capture voice-to-text notes on site.']
guard("G-CLAIMS undocumented capabilities only negated (customised)", g_claims, built, bad)
bad = copy.deepcopy(built)
for p in bad['personas']: p['stages'] = ['c'] + p['stages'][1:]
guard("G-MX a persona leads every stage (customised)", g_mx_lead, built, bad, warn_only=('personas' in cfg))

# ================= 4. template =================
T = {n: r(os.path.join(TPL, n)) for n in ('style.css', 'tip.js', 'app.js', 'body.html', 'controls.css')}
sha = lambda t: hashlib.sha256(t.encode('utf-8')).hexdigest()
def g_tpl(t): return [n for n in ('style.css', 'tip.js', 'app.js', 'body.html', 'controls.css') if sha(t[n]) != manifest['template'][n]]
guard("G-TPL template byte-identical to the release", g_tpl, T, dict(T, **{'style.css': T['style.css'].replace('--red:#E40001', '--red:#E40002')}))

# G-PILL: selected and pressed controls end on the family's teal pill, never black (ported from check_no_black_pills.py)
PILLS = ['.tab[aria-selected="true"]', '.seg button[aria-pressed=true]', '.fchip.all[aria-pressed=true]']
def g_pill(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S); out = []
    for sel in PILLS:
        last = None
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
            if any(" ".join(x.split()) == sel or " ".join(x.split()).endswith(" " + sel) for x in m.group(1).split(",")):
                bg = re.findall(r"background(?:-color)?\s*:\s*([^;!}]+)", m.group(2))
                if bg: last = bg[-1].strip()
        if last and "--teal-tint" not in last: out.append(f"{sel}: last background {last}")
    return out
guard("G-PILL selected controls are the teal pill", g_pill, T['style.css'], T['style.css'] + '.tab[aria-selected="true"]{background:var(--concrete)}')

def g_tok(t):
    declared = set(re.findall(r'(--[a-z0-9-]+)\s*:', t[0])); used = set(re.findall(r'var\((--[a-z0-9-]+)', t[1]))
    return sorted(used - declared)
guard("G-TOK no undeclared tokens", g_tok, (T['style.css'], T['body.html'] + T['app.js']), (T['style.css'], 'x{color:var(--brand-teal-9)}'))

def g_grp(d):
    keys = set(re.findall(r"\['([a-z]+)','[^']+'\]", re.search(r'var GROUPS=(\[.*?\]\]);', d['app']).group(1)))
    return [f"{p['id']} group '{p['group']}' has no chip" for p in d['personas'] if p['group'] not in keys]
guard("G-GRP persona groups have filter chips", g_grp, {'personas': built['personas'], 'app': T['app.js']},
      {'personas': built['personas'] + [{'id': 'x', 'group': 'nogroup'}], 'app': T['app.js']})

if FAIL: print("BUILD BLOCKED by:", FAIL); sys.exit(1)

# The template has no logo of its own. With a supplied logo, render() puts it where the v1.3.1 page had its two logo
# images: the masthead (<img class="logo">, in the name's place) and the start of the footer (<img class="fl">, alt ""
# because the footer line names the organisation). Otherwise the organisation's name (escaped below like every
# __ORG__) sits in the masthead.
def slot(t, a, b):
    if t.count(a) != 1: print(f"FAIL template: logo slot anchor found {t.count(a)}x (need 1): {a[:60]!r}"); sys.exit(1)
    return t.replace(a, b)
def render(d, org, contact, logo=None):
    body = T['body.html']
    if logo:
        body = slot(body, '<span class="orgmark" title="__ORG__">__ORG__</span>', '<img class="logo" alt="' + html.escape(logo['alt']) + '" src="' + logo['uri'] + '">')
        body = slot(body, '<footer class="footer">', '<footer class="footer"><img class="fl" alt="" src="' + logo['uri'] + '">')
    body = re.sub(r'__(ORG|CONTACT)__', lambda m: html.escape(org if m.group(1) == 'ORG' else contact), body)
    payload = {"meta": d['meta'], "personas": d['personas'], "stages": d['stages'], "features": d['features'],
               "frameworks": d['frameworks'], "glossary": d['glossary'], "sources": d['sources']}
    djson = (json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
             .replace('</', '<\\/').replace('<!--', '<\\!--').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029'))
    return ('<!-- ' + html.escape(org) + ' AECO Explorer · built with the Revizto AECO Explorer skill ' + meta['version'] + ' -->\n'
            '<style>' + T['style.css'] + '</style>\n' + body +
            '\n<style id="rvz-controls">\n' + T['controls.css'] + '</style>' +
            '\n<script>window.__AECO_DATA__=' + djson + ';</script>\n<script>' + T['tip.js'] + '</script>\n<script>' + T['app.js'] + '</script>\n')

# G-ESC: your text reaches the page as text, never as markup or script
EVIL = '</script><img src=x onerror=alert(1)>'
def g_esc(page):
    out = []
    ends = len(re.findall(r'</script\b', page, re.I))   # any end tag a browser honours, in any case
    if ends != 3: out.append(f"script terminators: {ends} (expected 3)")
    markup = re.sub(r'<script\b[^>]*>.*?</script\b[^>]*>', '', page, flags=re.S | re.I)   # inside a script, text is data (rendered with esc())
    if '<img src=x onerror' in markup: out.append('raw markup from config reached the page')
    return out
evil = copy.deepcopy(built); evil['meta']['org'] = EVIL; evil['personas'][0]['house'] = [EVIL]
naive = T['body.html'].replace('__ORG__', EVIL)
guard("G-ESC config text is escaped", g_esc, render(evil, EVIL, EVIL, {'alt': EVIL, 'uri': 'data:image/png;base64,AAAA'}), naive + '<script></script>')

page = render(built, ORG, CONTACT, LOGO)
def standalone(pg):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'
            + html.escape(ORG) + ' AECO Explorer</title></head><body>' + pg + '</body></html>')
full = standalone(page)

# G-CTL: white form controls in any host theme - the page carries the repository's controls.css once, verbatim
def g_ctl(pg):
    n = pg.count('<style id="rvz-controls">')
    if n != 1: return [f"{n} rvz-controls blocks (need exactly 1)"]
    if '<style id="rvz-controls">\n' + T['controls.css'] + '</style>' not in pg: return ['the rvz-controls block is not controls.css verbatim']
    return []
guard("G-CTL white form controls block present", g_ctl, page, page.replace('<style id="rvz-controls">', '<style>'))

# G-LOGO: customer pages never carry the Revizto logo, and there is no option to add it (the repository's TERMS.md:
# Revizto names, logos and other brand assets are Excluded Materials). The masthead carries the organisation's own logo
# when the config supplies one (G-LOGOFILE has checked the file), otherwise its name as text, exactly once. With a logo
# the only image on the page is that file, as one data: URI, in the v1.3.1 page's two logo slots (masthead and footer);
# without one there is no image at all. G-LOGO reads the artifact fragment and the standalone page as written and refuses
# either if any check below fires. Each check, and each form a check looks for, has its own self-test seed that trips
# that check and no other.
#   c_print        the exact bytes of either Revizto logo image (LOGO_PRINTS: byte length and SHA-256, pinned here and
#                  checked against assets/manifest.json) anywhere on the page, page data and logo slots included. The page is decoded
#                  first (CSS and JavaScript escapes and line continuations, 'split' + 'strings' joined, HTML entities, and
#                  separately %-escapes) and every character outside the base64 alphabet is dropped, so line breaks,
#                  spaces, quotes and separators cannot break the match; standard and URL-safe base64, every offset, any
#                  length, every PNG header in the decoded bytes
#   c_datauri      a data:image URI other than the template's own icons: anywhere on the page, page data included; and in
#                  the CSS the page applies and in attribute values also with spaces after "data:" (browsers accept that
#                  there; in text it is prose)
#   c_url          a CSS url() other than the template's own fonts and icons (TEMPLATE_URL_SHA256), image-set() (also
#                  -webkit-) or @import, in the CSS the page applies: <style> blocks, style attributes and script code.
#                  Visible text is not CSS, so "URL(s)" in a contact line is not a url()
#   c_img          an <img> element other than the two logo slot images
#   c_link         any <link> element: the page links nothing (no icon, touch icon, stylesheet or preload)
#   c_meta         any <meta> other than charset and viewport (so no og:image, twitter:image or other share image)
#   c_embed        <picture>, <source>, <object>, <embed>, <iframe>, <frame>, <video>, svg <image>, <input type=image>,
#                  or a srcset, poster, background, lowsrc or dynsrc attribute
#   c_svg          an inline <svg>, closed or not (TEMPLATE_SVG_SHA256 is empty: the template's icons are CSS data URIs)
#   c_label        an element whose aria-label, alt, title, class or id names a logo, wordmark or brand mark
#   c_placeholder  a logo placeholder: LOGO between double underscores, as the old template's image slots were
#   c_key          a reviztoLogo key, at any depth, in the page data (keys only: a glossary term "reviztoLogo" is text),
#                  page data that is not plain JSON, or the name in the page's code (any case, with or without a separator)
#   c_mark         without a logo: the organisation mark not exactly once on the page, or the name not exactly once in
#                  the masthead; with a logo: any organisation mark (the logo takes the name's place)
#   c_slot         with a supplied logo: the first image in the masthead and in the footer are exactly the slot images
#                  built from the supplied file's bytes and alt text (one data URI, the same in both), and the alt text
#                  does not name Revizto. Every other check reads the page with those two images taken out (c_print reads
#                  it whole), so another image, or the logo's data URI anywhere else, still fails c_img or c_datauri
# c_img to c_placeholder read the page outside its data block: markup and code, decoded as above. The data block is the
# dataset and your text, which the page shows as text, so a glossary definition that mentions "<img>" is not an image
# (and G-CFG refuses image syntax in your text). Not covered: a logo that is not byte-identical (re-encoded, recompressed
# or redrawn), or one assembled at run time in a way these decodings do not undo. The optional smoke test
# (scripts/smoke.js) adds rendered checks: no image elements or links, no background image on the masthead, footer or body.
TEMPLATE_URL_SHA256 = frozenset((   # SHA-256 of each url() argument in style.css and controls.css: 2 fonts, 20 icons
    '135872802957cf1e7795ad6d2ed956753cb57a97afd0c4d84f4e4f312749ac2e', '1632798fdfd7062900461b694d064dde4ec7ac3f135ce050c4599bbfcbd88312',
    '1a46398aa7897384ef246084aa9606ff2a100a8eff99bd71f2dd366af43906ef', '1dee286713c7bd32bba9b493167233e080400ae99ca04e0758019ee2effa1bdf',
    '274f372aefbb1a70f95938747cf9510f915349891c7a3a4555184ae39e47debc', '386917515001c942b9d10658f47b50d12de12b0bd06bf8902ff32f5210d70430',
    '5cd8b3f66ca1871b0a121bbb0eba6c8cf6e4690565fb7dc8ca44e5096cc8f9f4', '7dab220bed12f332340fd3c5d93662b4f92615ae18447da28c06dc0dd334d98d',
    '94619d46d8a45a19a682150b40af94459d9719c74f583e0d76318669e76144d2', '9703a2c3ce880ddb8c253b0bf9916030120a0e8f05ad0e3527893ad434823b0a',
    'a26b704a60a4c312682b765e2b7a73c5da40b9b8c0d6ce25a5951bc83bb4a865', 'b7e5ee1cec481cd189a9a960896fded58c73fe794fb8b6125ee705d2b14633dc',
    'bb8fadb565180d3d51cf4a61d606740cb9cc2e35ab2b833645261ec28a4c6912', 'bc715bf8d5c6298be919320e4e574aadab3346ee8685db51968b9c3f9dac9382',
    'cc21602ccaa06ead78a5f651072611daeacf406cf507004ef7edd4bd7f976001', 'd29a87201c34331dba1a054ea4cc3ff4be057c82e649edecceab5497c8eff178',
    'd3ca030eff1a494a1bf4a38a9ea7f3cd5b2273aa08c67d478494ae8aff84e722', 'd76db00a10dc9f62c692558ce9fd8d66a002afa094bff80d699b5c54ba43625a',
    'ddfa0cec7bdd6ca76b8bcf87e68bdb9861d8d50bd37804c8fabdcecb9428e622', 'ed836ff87ce20470ace8585f48a76e7daabd4147df1b1122ac74e829a19a93f0',
    'f19a719d6c7f4dda8ae9ea8623fe60b148b732341f6c11da16427c12130bfa53', 'f6731fae0815fedd68d0d76d6524c0dfcf9a923e0fda71bf4619bd5c12bb01c3'))
TEMPLATE_SVG_SHA256 = frozenset()   # inline <svg> elements in the template: none
DATA_RX = re.compile(r'<script>window\.__AECO_DATA__=(.*?);</script>', re.S)
URL_RX = re.compile(r'(?<![\w-])url\(\s*(["\']?)(.*?)\1\s*\)', re.S | re.I)
ATTR_RX = re.compile(r'\s([\w:.-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))')
class View:
    """One page, read the ways the checks need: data block, markup + code (never the data), the CSS it applies (never
    its visible text), its attribute values, fully decoded."""
    def __init__(s, pg, mark, logo=None):
        s.whole = html.unescape(unesc(pg)); s.slots = [None, None]
        if logo:   # the supplied logo's two slot images are read by c_slot alone
            for k, rx in enumerate((r'<header class="top".*?</header>', r'<footer class="footer">.*?</footer>')):
                m = re.search(rx, pg, re.S); i = re.search(r'<img\b[^>]*>', m.group(0)) if m else None
                if i: s.slots[k] = i.group(0); pg = pg[:m.start() + i.start()] + pg[m.start() + i.end():]
        s.pg = pg; s.blocks = DATA_RX.findall(pg); rest = DATA_RX.sub('<script></script>', pg)
        code = re.findall(r'<script\b[^>]*>(.*?)</script\b[^>]*>', rest, re.S | re.I)
        markup = re.sub(r'(<script\b[^>]*>).*?(</script\b[^>]*>)', r'\1\2', rest, flags=re.S | re.I).replace(mark, '<span class="orgmark"></span>')
        s.code = unesc('\n'.join(code)); s.mc = unesc(markup) + '\n' + s.code
        styles = re.findall(r'<style\b[^>]*>(.*?)</style\b[^>]*>', markup, re.S | re.I)
        tags = re.findall(r'<[a-z][\w-]*\b[^>]*>', re.sub(r'<style\b[^>]*>.*?</style\b[^>]*>', '', markup, flags=re.S | re.I), re.I)
        vals = [(n.lower(), a or b or c) for t in tags for n, a, b, c in ATTR_RX.findall(t)]
        dec = lambda t: html.unescape(unesc(t)) + '\n' + unesc(html.unescape(t))
        s.css = dec('\n'.join(styles + [v for n, v in vals if n == 'style'] + code))
        s.attrs = dec('\n'.join(v for _, v in vals))
        s.full = html.unescape(unesc(pg))
def c_print(v, x): return [f"Revizto logo image bytes (fingerprint {h[:12]})" for h in sorted(b64_print_hits(v.whole, x['prints']))]
def c_datauri(v, x):
    keep = lambda t: URL_RX.sub(lambda m: '' if sha(m.group(2)) in TEMPLATE_URL_SHA256 else m.group(0), t)
    t, a = keep(v.full), keep(v.css + '\n' + v.attrs)
    return sorted({f"image data URI {m.group(0)[:40]!r}" for u in (t, urllib.parse.unquote(t)) for m in re.finditer(r'data:image/[^"\'()\s,;]*', u, re.I)}
                  | {f"image data URI {m.group(0)[:40]!r}" for u in (a, urllib.parse.unquote(a)) for m in re.finditer(r'data:\s*image/[^"\'()\s,;]*', u, re.I)})
def c_url(v, x):
    return sorted({f"CSS url({m.group(2)[:40]!r}) that is not one of the template's fonts or icons" for m in URL_RX.finditer(v.css) if sha(m.group(2)) not in TEMPLATE_URL_SHA256}
                  | {f"CSS {m.group(0)!r}" for m in re.finditer(r'(?<![\w-])(?:-webkit-)?image-set\(|@import\b', v.css, re.I)})
def c_img(v, x): return [f"<img> element {m.group(0)[:60]!r}" for m in re.finditer(r'<img\b[^>]*>?', v.mc, re.I)]
def c_link(v, x): return [f"<link> element {m.group(0)[:60]!r}" for m in re.finditer(r'<link\b[^>]*>?', v.mc, re.I)]
META_OK = {'<meta charset="utf-8">', '<meta name="viewport" content="width=device-width,initial-scale=1">'}
def c_meta(v, x): return [f"<meta> other than charset and viewport {m.group(0)[:60]!r}" for m in re.finditer(r'<meta\b[^>]*>?', v.mc, re.I) if m.group(0) not in META_OK]
EMBED_RX = re.compile(r'<(?:image|picture|source|object|embed|iframe|frame|video)\b[^>]*>?|<input\b[^>]*\btype\s*=\s*["\']?image\b[^>]*>?'
                      r'|<[a-z][\w-]*\b[^>]*\s(?:srcset|poster|background|lowsrc|dynsrc)\s*=[^>]*>?', re.I)
def c_embed(v, x): return [f"embedded image element or attribute {m.group(0)[:60]!r}" for m in EMBED_RX.finditer(v.mc)]
def c_svg(v, x):
    els = re.findall(r'<svg\b.*?</svg\s*>', v.mc, re.S | re.I); n = len(re.findall(r'<svg\b', v.mc, re.I))
    return [f"inline <svg> that is not the template's own {e[:60]!r}" for e in els if sha(e) not in TEMPLATE_SVG_SHA256] + ([f"{n - len(els)} unclosed inline <svg>"] if n > len(els) else [])
LABEL_RX = re.compile(r'\s(?:aria-label|alt|title|class|id)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))', re.I)
def c_label(v, x):
    return [f"element labelled as a logo {tag[:60]!r}" for tag in re.findall(r'<[a-z][\w-]*\b[^>]*>', v.mc, re.I)
            if any(re.search(r'logo|wordmark|brand-?mark', ''.join(a), re.I) for a in LABEL_RX.findall(tag))]
def c_placeholder(v, x): return [f"logo placeholder {m.group(0)!r}" for m in re.finditer(r'__[A-Z_]*LOGO[A-Z_]*__', v.mc, re.I)]
def c_key(v, x):
    if len(v.blocks) != 1: return [f"{len(v.blocks)} page data blocks (need exactly 1)"]
    try: d = json.loads(v.blocks[0].replace('<\\!--', '<!--'))
    except ValueError: return ['the page data block is not plain JSON']
    return [f"a logo setting in the page data: {p}" for p in logo_keys(d)] + [f"a logo setting in the page's code {m.group(0)!r}" for m in re.finditer(r'revizto.?logo', v.code, re.I)]
def c_mark(v, x):
    top = re.search(r'<header class="top".*?</header>', v.pg, re.S); n = v.pg.count('class="orgmark"')
    if x.get('logo'): return [] if n == 0 else [f"the organisation's logo takes the masthead; its name must not also be set there as text (orgmark {n}x)"]
    return [] if n == 1 and top and top.group(0).count(x['mark']) == 1 else [f"the organisation's name must take the masthead logo's place exactly once (orgmark {n}x)"]
def c_slot(v, x):
    lg = x.get('logo')
    if not lg: return []
    out = [f"the {w} logo slot holds {(got or 'no image')[:60]!r}, not the supplied logo" for w, got, want in (('masthead', v.slots[0], lg['top']), ('footer', v.slots[1], lg['foot'])) if got != want]
    alt = re.search(r'\salt="([^"]*)"', v.slots[0] or '')
    return out + ([f"the masthead logo's alt text names Revizto: {alt.group(1)[:40]!r}"] if alt and names_revizto(html.unescape(alt.group(1)), x['org']) else [])
LOGO_CHECKS = [c_print, c_datauri, c_url, c_img, c_link, c_meta, c_embed, c_svg, c_label, c_placeholder, c_key, c_mark, c_slot]
def logo_hits(x):
    """{check name: problems} for every check that fires on a page of x = {'pages', 'prints', 'mark'}."""
    hits = {}
    for nm, pg in x['pages']:
        v = View(pg, x['mark'], x.get('logo'))
        for c in LOGO_CHECKS:
            for p in c(v, x): hits.setdefault(c.__name__, []).append(f"{nm}: {c.__name__}: {p}")
    return hits
def g_logo(x): return [p for ps in logo_hits(x).values() for p in ps]
MARK = '<span class="orgmark" title="' + html.escape(ORG) + '">' + html.escape(ORG) + '</span>'
# Seeds mutate a small reference page built here from fixed text (not from your config, render() or standalone()), so
# neither a config nor a renderer defect can disarm or confuse the self-test. The clean reference must pass.
REF_MARK = '<span class="orgmark" title="Reference Org">Reference Org</span>'
REF = ('<style>a{color:red}</style><header class="top" id="top"><div class="brandrow">' + REF_MARK + '</div></header>'
       '<main></main><footer class="footer"><div class="fchrome">Send URL(s), image-set(ting) notes and data: image/png files to the @import-team.</div></footer>'
       '<script>window.__AECO_DATA__={"meta":{"org":"Reference Org"}};</script><script>var a=1;</script>')
SA = lambda s, head='': '<!doctype html><html lang="en"><head><meta charset="utf-8">' + head + '<title>x</title></head><body>' + s + '</body></html>'
def refx(change=lambda s: s, head='', prints=()):
    pg = change(REF); return {'pages': (('fragment', pg), ('standalone', SA(pg, head))), 'prints': LOGO_PRINTS + PIX_PRINTS + tuple(prints), 'mark': REF_MARK, 'org': 'Reference Org', 'logo': None}
REF_URI = 'data:image/png;base64,' + base64.b64encode(_png(4, 2)).decode()
def ltags(uri, alt):   # the two logo slot images as the v1.3.1 page wrote them, with the organisation's own image and alt text
    return ('<img class="logo" alt="' + html.escape(alt) + '" src="' + uri + '">', '<img class="fl" alt="" src="' + uri + '">')
def refl(change=lambda s: s, alt='Reference Org', uri=REF_URI, prints=()):   # the reference page with a supplied logo
    top, foot = ltags(uri, alt)
    pg = change(REF.replace(REF_MARK, top).replace('<footer class="footer">', '<footer class="footer">' + foot))
    return {'pages': (('fragment', pg), ('standalone', SA(pg))), 'prints': LOGO_PRINTS + PIX_PRINTS + tuple(prints), 'mark': REF_MARK, 'org': 'Reference Org', 'logo': {'top': top, 'foot': foot}}
at = lambda a, b: (lambda s: s.replace(a, a + b, 1))
BRAND, STY, CODE = '<div class="brandrow">', '<style>', '<script>var a=1;'
DECOY = base64.b64encode(PNG_HEAD + bytes(20) + _b).decode()   # a PNG header that is not the logo, then the logo
SEEDS = [('c_print', 'logo bytes in an attribute', refx(at(BRAND, '<i data-l="' + B64 + '"></i>'), prints=FAKE)),
         ('c_print', 'logo bytes broken into 76-character lines', refx(at(BRAND, '<i data-l="' + wrap(B64, 76, '\n') + '"></i>'), prints=FAKE)),
         ('c_print', 'logo bytes CSS-escaped with line continuations', refx(at(STY, '.q{--l:"' + wrap(B64, 76, '\\\n') + '"}'), prints=FAKE)),
         ('c_print', 'logo bytes split across joined script strings', refx(at(CODE, "var L='" + wrap(B64, 150, "'+'") + "';"), prints=FAKE)),
         ('c_print', 'logo bytes in URL-safe base64', refx(at(BRAND, '<i data-l="' + base64.urlsafe_b64encode(_b).decode() + '"></i>'), prints=FAKE)),
         ('c_print', 'logo bytes %-escaped', refx(at(BRAND, '<i data-l="' + urllib.parse.quote(B64, safe='') + '"></i>'), prints=FAKE)),
         ('c_print', 'logo bytes after other text, unaligned', refx(at(BRAND, '<i data-l="ab c' + B64 + '"></i>'), prints=FAKE)),
         ('c_print', 'logo bytes after a PNG header that is not the logo', refx(at(BRAND, '<i data-l="' + DECOY + '"></i>'), prints=FAKE)),
         ('c_datauri', 'an image data URI in an attribute', refx(at(BRAND, '<i data-l="data:image/gif,x"></i>'))),
         ('c_datauri', 'a CSS-escaped image data URI', refx(at(BRAND, '<i data-l="data\\3a image/gif,x"></i>'))),
         ('c_datauri', 'a %-escaped image data URI in text', refx(at(BRAND, '<i>data%3Aimage/gif,x</i>'))),
         ('c_datauri', 'a URL-encoded SVG data URI', refx(at(BRAND, '<i data-l="data:image/svg+xml,%3Csvg%3E%3C/svg%3E"></i>'))),
         ('c_datauri', 'an image data URI in the page data', refx(lambda s: s.replace('"org":"Reference Org"', '"org":"Reference Org","i":"data:image/gif,x"'))),
         ('c_datauri', 'an image data URI with a space after "data:" in an attribute', refx(at(BRAND, '<i data-l="data: image/gif,x"></i>'))),
         ('c_datauri', 'a %-escaped image data URI with a space in an attribute', refx(at(BRAND, '<i data-l="data%3A%20image/gif,x"></i>'))),
         ('c_url', 'an external CSS background', refx(at(STY, '.top{background:url(https://example.invalid/m.svg)}'))),
         ('c_url', 'a CSS-escaped url()', refx(at(STY, '.top{background:u\\72l(m.png)}'))),
         ('c_url', 'a url() in a style attribute', refx(at(BRAND, '<i style="background:url(&quot;m.png&quot;)"></i>'))),
         ('c_url', 'a url() set by script', refx(at(CODE, 'document.body.style.background="url(m.png)";'))),
         ('c_url', 'image-set()', refx(at(STY, '.top{background:image-set("m.png" 1x)}'))),
         ('c_url', '-webkit-image-set()', refx(at(STY, '.top{background:-webkit-image-set("m.png" 1x)}'))),
         ('c_url', '@import', refx(at(STY, '@import "m.css";'))),
         ('c_img', 'an <img>', refx(at(BRAND, '<img alt="">'))),
         ('c_img', 'an <img> written with a \\x escape in code', refx(at(CODE, 'var s="\\x3cimg>";'))),
         ('c_img', 'an <img> written with a \\u escape in code', refx(at(CODE, 'var s="\\u003cimg>";'))),
         ('c_img', 'an <img> written with a \\u{} escape in code', refx(at(CODE, 'var s="\\u{3c}img>";'))),
         ('c_img', 'an <img> split by a backslash in code', refx(at(CODE, 'var s="<\\img>";'))),
         ('c_img', 'an <img> split by a line continuation in code', refx(at(CODE, 'var s="<im\\\ng>";'))),
         ('c_link', 'a favicon link', refx(head='<link rel="icon" href="m.ico">')),
         ('c_link', 'a touch-icon link', refx(head='<link rel="apple-touch-icon" href="m.png">')),
         ('c_meta', 'an og:image', refx(head='<meta property="og:image" content="m.png">')),
         ('c_meta', 'a twitter:image', refx(head='<meta name="twitter:image" content="m.png">')),
         ('c_embed', 'an <object>', refx(at(BRAND, '<object type="image/svg+xml"></object>'))),
         ('c_embed', 'an <input type=image>', refx(at(BRAND, '<input type="image" alt="x">'))),
         ('c_embed', 'a <picture>', refx(at(BRAND, '<picture></picture>'))),
         ('c_embed', 'a <source>', refx(at(BRAND, '<source media="all">'))),
         ('c_embed', 'an <embed>', refx(at(BRAND, '<embed type="image/png">'))),
         ('c_embed', 'an <iframe>', refx(at(BRAND, '<iframe></iframe>'))),
         ('c_embed', 'a <frame>', refx(at(BRAND, '<frame>'))),
         ('c_embed', 'a <video>', refx(at(BRAND, '<video></video>'))),
         ('c_embed', 'an svg <image>', refx(at(BRAND, '<image href="m.png"/>'))),
         ('c_embed', 'a background attribute', refx(at(BRAND, '<table background="m.png"></table>'))),
         ('c_embed', 'a srcset attribute', refx(at(BRAND, '<i srcset="m.png 1x"></i>'))),
         ('c_embed', 'a poster attribute', refx(at(BRAND, '<i poster="m.png"></i>'))),
         ('c_embed', 'a lowsrc attribute', refx(at(BRAND, '<i lowsrc="m.png"></i>'))),
         ('c_embed', 'a dynsrc attribute', refx(at(BRAND, '<i dynsrc="m.png"></i>'))),
         ('c_svg', 'an unlabelled inline <svg>', refx(at(BRAND, '<svg viewBox="0 0 2 2"><path d="M0 0h2v2z"/></svg>'))),
         ('c_svg', 'an inline <svg> built by code from split strings', refx(at(CODE, 'var s="<s"+"vg></svg>";'))),
         ('c_svg', 'an unclosed inline <svg>', refx(at(BRAND, '<svg viewBox="0 0 2 2"><path d="M0 0h2v2z"/>'))),
         ('c_label', 'an element labelled Revizto logo', refx(at(BRAND, '<span role="img" aria-label="Revizto logo"></span>'))),
         ('c_label', 'a logo class', refx(at(BRAND, '<i class="brand-logo"></i>'))),
         ('c_label', 'a logo alt text', refx(at(BRAND, '<i alt="logo"></i>'))),
         ('c_label', 'a logo title', refx(at(BRAND, '<i title="Revizto logo"></i>'))),
         ('c_label', 'a logo id', refx(at(BRAND, '<i id="site-logo"></i>'))),
         ('c_label', 'a wordmark class', refx(at(BRAND, '<i class="wordmark"></i>'))),
         ('c_label', 'a brandmark class', refx(at(BRAND, '<i class="brandmark"></i>'))),
         ('c_label', 'a brand-mark class', refx(at(BRAND, '<i class="brand-mark"></i>'))),
         ('c_placeholder', 'a logo placeholder', refx(at(BRAND, '<i data-src="__' + 'LOGO__"></i>'))),
         ('c_key', 'a reviztoLogo key nested in the page data', refx(lambda s: s.replace('{"meta":{"org":"Reference Org"}}', '{"meta":{"org":"Reference Org","x":[{"revizto_logo":true}]}}'))),
         ('c_key', 'a reviztoLogo setting in the code', refx(at(CODE, 'var reviztoLogo=1;'))),
         ('c_key', 'a REVIZTO_LOGO setting in the code', refx(at(CODE, 'var REVIZTO_LOGO=1;'))),
         ('c_key', 'page data that is not plain JSON', refx(lambda s: s.replace('"Reference Org"}};', '"Reference Org"}};document.title=1;'))),
         ('c_mark', "no organisation name in the logo's place", refx(lambda s: s.replace(REF_MARK, ''))),
         ('c_mark', 'a second organisation mark outside the masthead', refx(lambda s: s.replace('<main></main>', '<main><span class="orgmark">x</span></main>'))),
         ('c_mark', 'the organisation mark in the page body, not the masthead', refx(lambda s: s.replace(REF_MARK, '').replace('<main></main>', '<main>' + REF_MARK + '</main>'))),
         ('c_slot', 'a logo slot image that is not the supplied file', refl(lambda s: s.replace(REF_URI, 'data:image/png;base64,' + base64.b64encode(_png(5, 2)).decode(), 1))),
         ('c_slot', 'the supplied logo missing from the masthead', refl(lambda s: s.replace(ltags(REF_URI, 'Reference Org')[0], '', 1))),
         ('c_slot', 'the supplied logo missing from the footer', refl(lambda s: s.replace(ltags(REF_URI, 'Reference Org')[1], '', 1))),
         ('c_slot', 'a logo alt text that names Revizto', refl(alt='Revizto logo')),
         ('c_img', 'a second image outside the logo slots', refl(at('<main>', '<img alt="" src="m.png">'))),
         ('c_datauri', 'the supplied logo outside its slots', refl(at('<main>', '<i data-l="' + REF_URI + '"></i>'))),
         ('c_print', 'the Revizto logo supplied as the customer logo', refl(uri='data:image/png;base64,' + B64, prints=FAKE)),
         ('c_print', "the Revizto logo's pixels, re-saved with a text chunk, supplied as the customer logo",
          refl(uri='data:image/png;base64,' + base64.b64encode(_P(extra=TXT)).decode(), prints=FAKE_PIX)),
         ('c_mark', "the organisation's name left as text beside its logo", refl(at(BRAND, REF_MARK)))]
_ref = {**logo_hits(refx()), **logo_hits(refl())}
if _ref: print(f"SELFTEST FAIL G-LOGO: the guard flags its own clean reference page (fixed text, not your config) via {sorted(_ref)} - the guard is at fault; build stopped"); sys.exit(2)
for chk, why, x in SEEDS:
    fired = set(logo_hits(x))
    if chk not in fired: print(f"SELFTEST FAIL G-LOGO: guard did not catch {why} ({chk}) - build stopped"); sys.exit(2)
    if fired != {chk}: print(f"SELFTEST FAIL G-LOGO: the seed for {chk} ({why}) also tripped {sorted(fired - {chk})}; each seed must trip its own check alone - build stopped"); sys.exit(2)
if {c.__name__ for c in LOGO_CHECKS} != {s[0] for s in SEEDS}: print("SELFTEST FAIL G-LOGO: every check needs a seed and every seed a check - build stopped"); sys.exit(2)
# What the slots must hold, built here from the file's own bytes (not from render()'s data URI).
LOGO_X = dict(zip(('top', 'foot'), ltags('data:' + LOGO['mime'] + ';base64,' + base64.b64encode(LB).decode('ascii'), LOGO['alt']))) if LOGO else None
guard("G-LOGO no Revizto logo; the organisation's own logo or its name in the masthead", g_logo,
      {'pages': (('fragment', page), ('standalone', full)), 'prints': LOGO_PRINTS + PIX_PRINTS, 'mark': MARK, 'org': ORG, 'logo': LOGO_X}, SEEDS[0][2])
try:
    import io, base64
    from fontTools.ttLib import TTFont
    cmaps = [set(TTFont(io.BytesIO(base64.b64decode(m.group(1)))).getBestCmap().keys())
             for m in re.finditer(r"url\(data:font/woff;base64,([A-Za-z0-9+/=]+)\)", T['style.css'])]
    cover = set.intersection(*cmaps) if cmaps else set()
    def g_glyph(text): return sorted({c for c in text if ord(c) > 126 and ord(c) not in cover}) if cmaps else ['no fonts found']
    guard("G-GLYPH glyph coverage (shipped text)", g_glyph, json.dumps(data, ensure_ascii=False) + T['body.html'] + T['app.js'], '›')
    yours = json.dumps([cfg.get(k) for k in ('organisation', 'contact', 'titles', 'houseNotes', 'glossary', 'houseLabel', 'logoAlt')], ensure_ascii=False)
    guard("G-GLYPH glyph coverage (your text; missing glyphs fall back to a system font)", g_glyph, yours, '›', warn_only=True)
except ImportError:
    print("SKIP G-GLYPH: fontTools not installed (pip install fonttools to run it). Cosmetic only.")

# ================= 5. context brief for Claude (pairs with the Blueprint) =================
# Built on every run (written only with --context) so G-MDIMG checks it before anything is written.
bp = json.load(open(os.path.join(DATA, 'blueprint-personas.json'), encoding='utf-8'))
LOGO_NOTE = [f"Logo: the page shows {ORG}'s own logo (alt text: {LOGO['alt']}). The image itself is not part of this brief."] if LOGO else []
PB = {p['id']: p for p in built['personas']}; FB = {f['id']: f for f in built['features']['features']}
L = [f"# {ORG} AECO Explorer — context for Claude", '',
     f"Built with the Revizto AECO Explorer skill {meta['version']}. Revizto facts checked {meta['checked']} (rechecked {meta.get('rechecked','')}) against Revizto {meta['reviztoRelease']}.",
     f"Stage model: {cfg.get('defaultFramework','riba').upper()} view; persona stage marks use RIBA Plan of Work 2020 stages 0-7.",
     f"Countries in scope: {', '.join(sorted(keepj - {'Global'}))}."] + LOGO_NOTE + ['',
     '## How to use this with the Revizto Project Intelligence Blueprint', '',
     'When a Blueprint persona is selected, frame answers for the matching role(s) below: what they are accountable for at the current stage, the questions they should ask, and the pitfalls. Live figures come only from the Blueprint; this brief adds role context, never numbers.', '']
for b in bp['map']:
    ids = [i for i in b['explorer'] if i in PB]
    L.append(f"- Blueprint **{b['blueprint']}** → " + (', '.join(f"{PB[i]['name']} (`{i}`)" for i in ids) if ids else '_no matching role in this Explorer_') + (f" — {b['note']}" if b.get('note') else ''))
L += ['', '## Roles', '']
for p in built['personas']:
    L += [f"### {p['name']} (`{p['id']}`)", '', p['oneLine'], '',
          'Stages (RIBA 0-7): ' + ' '.join(f"{i}:{'LCA·'['lcan'.index(c)]}" for i, c in enumerate(p['stages'])), '',
          '**Accountable for:** ' + '; '.join(p['accountable']), '',
          '**Where Revizto fits:** ' + '; '.join(f"{FB[x['f']]['name']}: {x['why']}" for x in p['reviztoFit']), '',
          '**Questions to ask on your project:**'] + [f"- {q}" for q in p['discovery']] + ['', '**Common pitfalls:**'] + [f"- {q}" for q in p['watchOuts']]
    if p.get('house'): L += ['', f"**{HOUSE_LABEL}:**"] + [f"- {q}" for q in p['house']]
    L.append('')
L += ['## Not documented by Revizto (do not assume)', ''] + [f"- {n['claim']}: {n['say']}" for n in built['features']['notFound']]
# explorer-context.md is Markdown that Claude, chat apps and Markdown viewers render. md_safe() keeps it text and keeps
# it readable: outside inline code spans, every '<' that could open an HTML tag, comment, processing instruction or
# autolink gets a backslash ("\<", which a viewer shows as "<"), and every '![' becomes '!\['. A '<' a backslash already
# escapes, character references such as &lt;, and everything inside a code span stay as they are, so nothing is escaped
# twice and `List<string>` or `<Project>-<Originator>` in backticks reads as written. Code spans are recognised only on
# a line that starts a block (after a blank line, or a "- " list item or a heading) and has no ']' (no link can take a
# backtick away from a span); there a line's spans are the ones CommonMark finds. Anywhere else every '<' is escaped,
# which at worst shows a backslash and never renders HTML. Fenced and indented code blocks are not recognised: none
# comes from the dataset, and your text sits inside a heading or a list item. The brief and Ask Claude prompt the page
# copies are plain text for pasting into a chat, so the page copies them as they are (G-MDIMG brief_copy).
MD_BLOCK = ('- ', '# ', '## ', '### ', '#### ', '##### ', '###### ')
def md_spans(line):
    """[(start, end)] of a line's inline code spans, scanned as CommonMark does: a backslash escapes the next character
    outside a span; a run of n backticks opens a span that the next run of exactly n closes."""
    out, i = [], 0
    while i < len(line):
        if line[i] == '\\': i += 2; continue
        if line[i] != '`': i += 1; continue
        j = i
        while j < len(line) and line[j] == '`': j += 1
        close = next((m for m in re.finditer(r'`+', line[j:]) if len(m.group(0)) == j - i), None)
        if close: out.append((i, j + close.end())); i = j + close.end()
        else: i = j
    return out
def md_code_ok(line, prev): return (not prev.strip() or line.startswith(MD_BLOCK)) and ']' not in line
def md_safe(s):
    out, prev = [], ''
    for line in s.split('\n'):
        spans = md_spans(line) if md_code_ok(line, prev) else []
        o, i = [], 0
        while i < len(line):
            end = next((e for a, e in spans if a == i), None)
            if end: o.append(line[i:end]); i = end; continue
            if line[i] == '\\': o.append(line[i:i + 2]); i += 2; continue
            if line[i] == '<' and re.match(r'[A-Za-z/!?]', line[i + 1:i + 2]): o.append('\\<'); i += 1; continue
            if line.startswith('![', i): o.append('!\\['); i += 2; continue
            o.append(line[i]); i += 1
        out.append(''.join(o)); prev = line
    return '\n'.join(out)
CTX = md_safe('\n'.join(L) + '\n')

# G-MDIMG: nothing renders as HTML or as an image from explorer-context.md, and the page copies plain text.
#   md_html     explorer-context.md has no '<' that could open HTML (followed by a letter, '/', '!' or '?') unless a
#               backslash escapes it or it sits in a code span on a line where spans are recognised (md_unsafe, written
#               apart from md_safe): no HTML tag, comment, processing instruction or autolink, so no HTML image, style,
#               frame or embed, can render from it
#   md_image    explorer-context.md has no '![' outside such a code span: no Markdown image, inline or by reference
#   md_datauri  explorer-context.md has no data:image URI
#   brief_copy  the template's copy() puts the text it is given on the clipboard, or in the copy box, as it is (COPY_JS
#               pinned; no mdSafe, no &lt; or other escaping), and nothing else writes to the clipboard or the box
#   brief_src   the strings the brief and prompt are built from (roles, page meta, features, stages, sources) carry no
#               image syntax (IMG_SYNTAX, the rule G-CFG applies to your text)
# Not covered: links (a link is not an image), what a chat app does with pasted plain text, a page changed after the
# build. Each check has its own self-test seed that trips that check and no other; md_safe (escapes once, never twice,
# leaves code spans) and the guard's input (an image in the context, a role or the page meta must reach it) are
# self-tested too.
MD_TOK = re.compile(r'\\[\s\S]|`+|<(?=[A-Za-z/!?])|!\[')
def md_unsafe(ctx):
    """[(token, line, column)] for each '<' that could open HTML and each '![' outside a recognised code span."""
    out, prev = [], ''
    for ln, line in enumerate(ctx.split('\n'), 1):
        spans_ok = (not prev.strip() or re.match(r'(?:- |#{1,6} )', line) is not None) and ']' not in line
        pos = 0
        while True:
            m = MD_TOK.search(line, pos)
            if not m: break
            tk, pos = m.group(0), m.end()
            if tk[0] == '`':
                c = re.compile(r'(?<!`)' + tk + r'(?!`)').search(line, pos) if spans_ok else None
                if c: pos = c.end()
            elif tk[0] != '\\': out.append((tk, ln, m.start() + 1))
        prev = line
    return out
def md_html(x): return [f"explorer-context.md: HTML at line {ln}, column {col}" for tk, ln, col in md_unsafe(x['ctx']) if tk == '<']
def md_image(x): return [f"explorer-context.md: Markdown image at line {ln}, column {col}" for tk, ln, col in md_unsafe(x['ctx']) if tk == '![']
def md_datauri(x): return [f"explorer-context.md: {m.group(0)!r}" for m in re.finditer(r'data:image/[^\s)]{0,30}', x['ctx'], re.I)]
COPY_JS = "function copy(text,what){function fb(){$('#cpTa').value=text;"
def brief_copy(x):
    a = x['app']; out = []; i = a.find('function copy(text,what){'); body = a[i:a.find('}}', i) + 2] if i >= 0 else ''
    if a.count(COPY_JS) != 1 or body.count('navigator.clipboard.writeText(text)') != 1: out.append('app.js copy() does not copy the text it is given, as it is')
    if 'mdSafe' in a or re.search(r'&lt;|&amp;|\.replace\(', body): out.append('app.js escapes the text it copies (the brief and prompt are plain text)')
    if a.count('clipboard.writeText(') != 1 or a.count("$('#cpTa').value=") != 1: out.append('app.js writes to the clipboard or the copy box outside copy()')
    return out
def brief_src(x): return [f"copy brief text {w}: image syntax {m.group(0)[:40]!r}" for w, t in x['brief'] for m in [IMG_SYNTAX.search(t)] if m]
MD_CHECKS = [md_html, md_image, md_datauri, brief_copy, brief_src]
def md_hits(x):
    """{check name: problems} for every check that fires on x = {'ctx', 'app', 'brief'}."""
    hits = {}
    for c in MD_CHECKS:
        for p in c(x): hits.setdefault(c.__name__, []).append(f"{c.__name__}: {p}")
    return hits
def g_mdimg(x): return [p for ps in md_hits(x).values() for p in ps]
def md_input(ctx, d): return {'ctx': ctx, 'app': T['app.js'], 'brief': list(texts({k: d[k] for k in ('personas', 'meta', 'features', 'stages', 'sources')}))}
# Seeds mutate a fixed reference (not your config or the template), whose text only looks like HTML or an image.
REF_APP = "function copy(text,what){function fb(){$('#cpTa').value=text;openModal('mCopy')}try{navigator.clipboard.writeText(text)}catch(e){fb()}}"
REF_MD = {'ctx': ('# Reference Org\n\n- A < B, x -> y, 3<4; data: image/png as prose; &lt;b&gt;; \\<b> already escaped\n- Important!\\[1]\n'
                  '- In code: `List<string>` and ``<Project>-<Originator>``\n'), 'app': REF_APP,
          'brief': [('meta.org', 'Reference Org'), ('personas[0].house[0]', 'The <svg> element; Important![1]; vec![1, 2, 3]; data: image/png as prose; <Project>-<Originator>.')]}
def mdx(ctx='', app=lambda a: a, brief=()): return {'ctx': REF_MD['ctx'] + ctx, 'app': app(REF_APP), 'brief': REF_MD['brief'] + list(brief)}
MD_SEEDS = [('md_html', 'an HTML tag with a style attribute', mdx(ctx='<b style="background:url(m.png)">x\n')),
            ('md_html', 'a closing tag', mdx(ctx='x</b>\n')),
            ('md_html', 'an HTML comment', mdx(ctx='<!-- x -->\n')),
            ('md_html', 'a processing instruction', mdx(ctx='<?x?>\n')),
            ('md_html', 'an HTML tag after a closed code span', mdx(ctx='- `a` <b>\n')),
            ('md_html', 'an HTML tag after an escaped backtick', mdx(ctx='- \\`<b>`\n')),
            ('md_html', 'an HTML tag in backticks on a continuation line', mdx(ctx='- a\n`<b>`\n')),
            ('md_html', 'an HTML tag in backticks on a line with a link', mdx(ctx='- [x](a`) <b> `\n')),
            ('md_image', 'a Markdown image by reference', mdx(ctx='![m][r]\n\n[r]: https://example.invalid/m.png\n')),
            ('md_datauri', 'a data:image URI', mdx(ctx='data:image/gif,x\n')),
            ('brief_copy', 'copy() runs mdSafe on the text again', mdx(app=lambda a: "function mdSafe(t){return t}" + a.replace('function copy(text,what){', 'function copy(text,what){text=mdSafe(text);'))),
            ('brief_copy', 'copy() writes something other than the text it is given', mdx(app=lambda a: a.replace('writeText(text)', 'writeText(what)'))),
            ('brief_copy', 'copy() HTML-escapes the text before writing it', mdx(app=lambda a: a.replace('try{', "try{text=text.replace(/</g,'&lt;');"))),
            ('brief_copy', 'a second clipboard write', mdx(app=lambda a: a + "navigator.clipboard.writeText('x');")),
            ('brief_src', 'a Markdown image in a house note', mdx(brief=[('personas[0].house[1]', '![m](https://example.invalid/m.png)')]))]
_ref = md_hits(REF_MD)
if _ref: print(f"SELFTEST FAIL G-MDIMG: the guard flags its own clean reference (fixed text, not your config) via {sorted(_ref)} - the guard is at fault; build stopped"); sys.exit(2)
for chk, why, x in MD_SEEDS:
    fired = set(md_hits(x))
    if chk not in fired: print(f"SELFTEST FAIL G-MDIMG: guard did not catch {why} ({chk}) - build stopped"); sys.exit(2)
    if fired != {chk}: print(f"SELFTEST FAIL G-MDIMG: the seed for {chk} ({why}) also tripped {sorted(fired - {chk})}; each seed must trip its own check alone - build stopped"); sys.exit(2)
if {c.__name__ for c in MD_CHECKS} != {s[0] for s in MD_SEEDS}: print("SELFTEST FAIL G-MDIMG: every check needs a seed and every seed a check - build stopped"); sys.exit(2)
if md_hits({'ctx': md_safe('<b style="x">![m][r] <!-- c --> </b> <?x?>'), 'app': REF_APP, 'brief': []}):
    print("SELFTEST FAIL G-MDIMG: md_safe left HTML or a Markdown image in explorer-context.md - build stopped"); sys.exit(2)
# md_safe escapes once and never twice (QA S7 TB1), leaves character references, existing escapes and code spans alone
# (a span closes only on a run of as many backticks as opened it, QA S8 M2),
# and escapes a '<' in backticks where it cannot be sure they make a code span (a link on the line, a continuation line).
_mp = ('- already &lt;b&gt; and !\\[x] and AT&T and \\<i> and <b>bold</b> and ![i]\n'
       '- code `List<string>` and ``<Project>-<Originator>``; name files <Project>-<Originator>-<Volume>\n'
       '- [x](a`) <b> `\n`<c>`\n'
       '- `a`` <b> ` and ``c` <i> ``\n')
_mw = ('- already &lt;b&gt; and !\\[x] and AT&T and \\<i> and \\<b>bold\\</b> and !\\[i]\n'
       '- code `List<string>` and ``<Project>-<Originator>``; name files \\<Project>-\\<Originator>-\\<Volume>\n'
       '- [x](a`) \\<b> `\n`\\<c>`\n'
       '- `a`` <b> ` and ``c` <i> ``\n')
if md_safe(_mp) != _mw or md_safe(_mw) != _mw:
    print("SELFTEST FAIL G-MDIMG: md_safe escapes text twice, or changes text it must leave alone (character references, existing "
          "escapes, code spans), or trusts backticks it cannot be sure of - build stopped"); sys.exit(2)
_w = copy.deepcopy(built); _w['personas'][0]['house'] = ['![m](https://example.invalid/m.png)']
_v = copy.deepcopy(built); _v['meta']['houseLabel'] = '![m](https://example.invalid/m.png)'
for why, chk, x in (("an image in explorer-context.md", 'md_image', md_input(CTX + '![m][r]\n', built)),
                    ("an image in a role's house note", 'brief_src', md_input(CTX, _w)),
                    ("an image in the page meta", 'brief_src', md_input(CTX, _v))):
    if chk not in md_hits(x): print(f"SELFTEST FAIL G-MDIMG: what the guard reads misses {why} ({chk}) - build stopped"); sys.exit(2)
guard("G-MDIMG nothing renders as HTML or an image from explorer-context.md or the copy brief", g_mdimg, md_input(CTX, built), MD_SEEDS[0][2])

if FAIL: print("BUILD BLOCKED by:", FAIL); sys.exit(1)
open(A.out, 'w', encoding='utf-8').write(page)
if A.full:
    open(A.full, 'w', encoding='utf-8').write(full)
if A.context:
    open(A.context, 'w', encoding='utf-8').write(CTX)

print(f"BUILT {A.out} {len(page)//1024} KB · {ORG} · personas {len(built['personas'])} · features {len(built['features']['features'])} · glossary {len(built['glossary'])}"
      + (f" · logo {LOGO['mime']}" if LOGO else '') + (f" · WARN {WARN}" if WARN else ''))
