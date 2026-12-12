#!/usr/bin/env python3
"""logo_guard - the customer-logo checks shared by Revizto's page builders.

A customer Blueprint carries the customer's own logo, never Revizto's (Revizto names, logos and other brand assets are
Excluded Materials under the repository's TERMS.md). logo_file(bytes, org=...) -> (problems, mime);
logo_path(cfg_dir, rel, org) -> (problems, path); b64_print_hits(text, LOGO_PRINTS) finds a Revizto logo image inside a
built page. Importing this module runs its self-tests: if a check cannot catch its seeded defect, the import stops.
"""
import json, re, sys, os, copy, hashlib, html, argparse, base64, urllib.parse, unicodedata, struct, zlib, tempfile
import xml.etree.ElementTree as ET
MANIFEST = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'manifest.json'), encoding='utf-8'))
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
LOGO_PRINTS = LOGO_PRINTS + ((74385, 'd446b7297bf6b0dfbc513d260ef2e61feae9921add1f50b7b97c2cc42dcc1d85'),
                             (77046, 'cefc012b1e7da42b3333436423af527cdac55af1d6555b0864f08abe06d4ba49'))   # the Blueprint family's masthead and footer logo PNGs
if sorted(h for _, h in LOGO_PRINTS) != sorted(MANIFEST.get('excludedLogoSha256', [])):
    print("FAIL template: assets/manifest.json excludedLogoSha256 is not the logo fingerprints pinned in logo_guard.py (LOGO_PRINTS)"); sys.exit(1)
# The same two images by their pixels (QA S8 MINOR-1): width, height and the SHA-256 of the decoded image (png_rgba:
# RGBA, 8 bits a channel, fully transparent pixels zeroed), the manifest's excludedLogoPixelSha256. A PNG copy is
# recognised whatever its chunks (text, time, colour profile), compression, filters, colour type, bit depth or
# interlacing. Not recognised: a copy re-encoded as JPEG or WebP, scaled, cropped, recoloured or redrawn.
PIX_PRINTS = ((640, 123, '9d428537d95acff16bd8a26af713035e2fc22f913ed23c46610dd2df48428752'),
              (640, 123, '03801c816b5b66e656fb6e1f057c167393ba5d7ea5e02bae3c98975814264dc2'))   # the same two images, by their pixels
if sorted(f'{w}x{h}:{s}' for w, h, s in PIX_PRINTS) != sorted(MANIFEST.get('excludedLogoPixelSha256', [])):
    print("FAIL template: assets/manifest.json excludedLogoPixelSha256 is not the logo pixel fingerprints pinned in logo_guard.py (PIX_PRINTS)"); sys.exit(1)
PNG_HEAD = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'   # the first 16 bytes of every PNG file
_b = PNG_HEAD   # a stand-in logo: PNG-headed, longer than either real logo, known to the seeds by its own fingerprint
while len(_b) < max(n for n, _ in LOGO_PRINTS) + 64: _b += hashlib.sha256(_b[-32:]).digest()
FAKE = ((len(_b), hashlib.sha256(_b).hexdigest()),); B64 = base64.b64encode(_b).decode()
wrap = lambda s, n, sep: sep.join(s[i:i + n] for i in range(0, len(s), n))

IMGTXT_MSG = ("image syntax (a Markdown image ![alt](target), an HTML image tag with a source, inline <svg> markup or a "
              "data:image URI) is not allowed: the page carries your text as text, never "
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
