#!/usr/bin/env python3
"""page_checks - the checks build_blueprint.py runs on your own three files (views HTML, app JS, app CSS).

Each check returns a list of problems (empty = pass). They read your files the way a browser would where it matters:
the views are parsed as HTML and allow-listed tag by tag and attribute by attribute; the JavaScript is split into code,
strings and comments so a rule about code is not fooled by a string, and a rule about text is not fooled by code; the
CSS is unescaped and read declaration by declaration. They are deliberately strict: a page that needs something they
refuse can say so to Revizto, but it does not ship.
"""
import html.parser, re

# ----------------------------------------------------------------------------------------------- JavaScript
def js_split(src):
    """(code, strings, comments): code with every string, template text and comment blanked to spaces (quotes kept,
    ${...} expressions kept as code); strings = the literal texts; comments = the comment texts."""
    out, strs, cmts, i, n = [], [], [], 0, len(src)
    stack = []                      # template nesting: brace depth at which each ${ opened
    depth = 0
    def blank(s): return re.sub(r'[^\n]', ' ', s)
    while i < n:
        c = src[i]
        if stack and c == '}' and depth == stack[-1]:
            stack.pop(); out.append('}'); i += 1; c = '`'; j = i; buf = []
            # resume the template text
            while j < n:
                if src[j] == '\\': buf.append(src[j:j + 2]); j += 2; continue
                if src[j] == '`': break
                if src.startswith('${', j): break
                buf.append(src[j]); j += 1
            strs.append(''.join(buf)); out.append(blank(''.join(buf)))
            if j < n and src[j] == '`': out.append('`'); i = j + 1
            elif j < n: out.append('${'); stack.append(depth); i = j + 2
            else: i = j
            continue
        if c == '{': depth += 1
        elif c == '}': depth -= 1
        if src.startswith('//', i):
            j = src.find('\n', i); j = n if j < 0 else j
            cmts.append(src[i:j]); out.append(blank(src[i:j])); i = j; continue
        if src.startswith('/*', i):
            j = src.find('*/', i + 2); j = n if j < 0 else j + 2
            cmts.append(src[i:j]); out.append(blank(src[i:j])); i = j; continue
        if c in '"\'':
            j = i + 1; buf = []
            while j < n and src[j] != c and src[j] != '\n':
                if src[j] == '\\': buf.append(src[j:j + 2]); j += 2; continue
                buf.append(src[j]); j += 1
            closed = j < n and src[j] == c
            strs.append(''.join(buf)); out.append(c + blank(''.join(buf)) + (c if closed else '')); i = j + 1 if closed else j; continue
        if c == '/' and not src.startswith('//', i) and not src.startswith('/*', i) and re.search(r'(^|[(,=:\[!&|?{};+\-*%<>~^]|\b(return|typeof|else|do|case|in|of|void|delete|throw|new)|\))\s*$', ''.join(out[-40:]) if out else ''):
            j = i + 1; cls = False                          # a regular-expression literal: kept as code-blank, never a string
            while j < n and src[j] != '\n':
                if src[j] == '\\': j += 2; continue
                if src[j] == '[': cls = True
                elif src[j] == ']': cls = False
                elif src[j] == '/' and not cls: break
                j += 1
            if j < n and src[j] == '/':
                j += 1
                while j < n and (src[j].isalpha()): j += 1
                out.append(blank(src[i:j])); i = j; continue
        if c == '`':
            j = i + 1; buf = []
            while j < n:
                if src[j] == '\\': buf.append(src[j:j + 2]); j += 2; continue
                if src[j] == '`' or src.startswith('${', j): break
                buf.append(src[j]); j += 1
            strs.append(''.join(buf)); out.append('`' + blank(''.join(buf)))
            if j < n and src[j] == '`': out.append('`'); i = j + 1
            elif j < n: out.append('${'); stack.append(depth); i = j + 2
            else: i = j
            continue
        out.append(c); i += 1
    res = ''.join(out)
    assert len(res) == len(src), 'js_split lost alignment'
    return res, strs, cmts

FORBIDDEN_IDS = ['claude', 'mcp']
def calls_of(code, src):
    """[(tool or None, start)] for every callOn( in code; tool is the literal second argument, None if not a literal."""
    res = []
    for m in re.finditer(r'\bcallOn\b', code):
        k = m.end()
        while k < len(code) and code[k] in ' \t\n': k += 1
        if k >= len(code) or code[k] != '(':
            res.append((None, m.start(), 'callOn used without a direct call (aliased or passed on)')); continue
        d, j = 0, k
        while j < len(code):                                  # first top-level comma
            ch = code[j]
            if ch in '([{': d += 1
            elif ch in ')]}':
                d -= 1
                if d == 0: break
            elif ch == ',' and d == 1: break
            j += 1
        if j >= len(code) or code[j] != ',':
            res.append((None, m.start(), 'callOn with fewer than two arguments')); continue
        rest = src[j + 1:]
        lit = re.match(r'\s*(["\'])([A-Za-z0-9_]+)\1\s*[,)]', rest)
        res.append((lit.group(2) if lit else None, m.start(), None if lit else 'callOn with a computed tool name'))
    return res

def check_tools(js, declared, read_rx, write_rx):
    code, _, _ = js_split(js); out = []
    for tool, _, why in calls_of(code, js):
        if why: out.append(why + ': name the tool literally, callOn(prefix, "get_x", {...})')
        elif tool not in declared: out.append(f'your app calls {tool} but the config does not declare it (add it to "tools" with its argument names)')
        elif write_rx.search(tool) or not read_rx.match(tool): out.append(f'{tool} is not a read tool: this starter is read-only')
    for name in FORBIDDEN_IDS:
        if re.search(r'(?<![\w$.])' + re.escape(name) + r'(?![\w$])', code) or re.search(r'\.\s*' + re.escape(name) + r'(?![\w$])', code):
            out.append(f'{name}: not available to your app. Call Revizto only through callOn(); keep data in memory; load nothing')
    if re.search(r'\b(window|globalThis|self|top|parent|frames|this)\s*\[', code): out.append('computed access to the global object (window[...]): name what you use')
    for rx, why in RAW_BANNED:                       # read on the raw text too, so no tokenizer edge case can hide them
        m = re.search(rx, js)
        if m: out.append(f'"{m.group(0).strip()}": {why}')
    return sorted(set(out))

RAW_BANNED = [
    (r'\b(bridgeCall|_hostCall|callMcpTool|RVZ_BRIDGE|RVZ_DOWNLOADS_P|cowork)\b', 'the connection internals are not available to your app; call Revizto only through callOn()'),
    (r'\b(eval|Function|Reflect|Proxy|constructor|importScripts|globalThis|XMLHttpRequest|WebSocket|EventSource|sendBeacon|createContextualFragment|DOMParser|srcdoc|indexedDB|localStorage|sessionStorage)\b', 'not available to your app (it runs code from text, reaches the global object, loads, or stores outside the page)'),
    (r'\b(fetch|import|open|Image|Worker|SharedWorker)\s*\(', 'loads or opens something; the page loads nothing'),
    (r'\b(setTimeout|setInterval)\s*\(\s*[`"\']', 'a timer given a string runs it as code; pass a function'),
    (r'\b(location|document\.cookie|document\.domain)\s*(\.\s*\w+\s*)?=(?!=)|\blocation\s*\.\s*(assign|replace|reload)\s*\(|\bdocument\.write', 'navigates or writes the document'),
    (r'\.\s*src\s*=(?!=)|setAttribute\s*\(\s*["\'](src|href|srcdoc|on\w+)["\']', 'sets a source, link or handler from code'),
]

def check_dialogs(js):
    code, _, _ = js_split(js)
    return [m.group(1) + '()' for m in re.finditer(r'(?:^|[^\w.$])(?:(?:window|globalThis|self)\s*\.\s*)?(confirm|alert|prompt)\s*\(', code)]

SAMPLE_ID = re.compile(r'(?i)(sample|demo|dummy|fake|mock|lorem|fixture)[_$]?(data|rows?|records?|dataset)$')
def check_sample(js):
    code, strs, cmts = js_split(js); out = []
    for m in re.finditer(r'[A-Za-z_$][\w$]*', code):
        if SAMPLE_ID.search(m.group(0)): out.append(f'{m.group(0)}: a Blueprint ships no bundled data; read it live, or show the empty state')
    if re.search(r'\[\s*(?:\{[^{}\[\]]*\}\s*,\s*){20,}', js): out.append('a literal list of 20+ records: bundled data? read it live instead')
    if re.search(r'(?i)lorem ipsum', ' '.join(strs)): out.append('lorem ipsum text: write the real copy')
    return sorted(set(out))[:6]

TEXT_PROPS = r'(?:title|name|label|text|value|description|email|fields|message|subject|assignee|reporter|comment|summary|tag|tags|type|status|stamp|abbr|firstname|lastname|fullname|company|department|location|role|region)'
def _sinks(code, src):
    """argument text (from src) of every HTML sink: innerHTML/outerHTML assignment, insertAdjacentHTML, connMsg, showModalMsg"""
    res = []
    for m in re.finditer(r'\.(?:innerHTML|outerHTML)\s*\+?=(?!=)', code):
        e = code.find(';', m.end()); e = len(code) if e < 0 else e
        res.append(src[m.end():e])
    for m in re.finditer(r'\b(insertAdjacentHTML|connMsg|showModalMsg|document\.write)\s*\(', code):
        d, j = 1, m.end()
        while j < len(code) and d:
            d += code[j] in '([{'; d -= code[j] in ')]}'; j += 1
        res.append(src[m.end():j - 1])
    return res
def _unwrapped(arg, rx):
    hits = []
    for m in re.finditer(rx, arg):
        before = arg[:m.start()]; stack = []          # the calls still open to the left of the value
        for k, ch in enumerate(before):
            if ch == '(': stack.append(k)
            elif ch == ')' and stack: stack.pop()
        if any(re.search(r'(?<![\w$])(esc|fmtN|fmt|pct|icon|Number|encodeURIComponent|Math\.\w+)\s*$', before[:p]) for p in stack): continue
        if re.search(r'[\w$\])]\s*\[\s*$', before): continue      # used as a key: LABELS[r.status]
        hits.append(m.group(0))
    return hits
def check_escape(js):
    """FAIL list: a text-like property of a server record reaching an HTML sink without esc()."""
    code, _, _ = js_split(js); out = []
    rx = r'\b[A-Za-z_$][\w$]*(?:\??\.[A-Za-z_$][\w$]*|\[\s*["\'][\w$]+["\']\s*\])*(?:\??\.' + TEXT_PROPS + r'|\[\s*["\']' + TEXT_PROPS + r'["\']\s*\])(?![\w$])(?!\s*\??[.\[])'
    for arg in _sinks(code, js):
        out += [f'{h} reaches HTML without esc(): {arg.strip()[:70]}' for h in _unwrapped(arg, rx)]
    return sorted(set(out))
def check_escape_wide(js):
    """WARN list: any other member expression or bare variable concatenated into an HTML sink without a safe wrapper."""
    code, _, _ = js_split(js); out = []
    for arg in _sinks(code, js):
        a_code = js_split(arg)[0]
        for m in re.finditer(r'\+\s*([A-Za-z_$][\w$]*(?:\??\.[A-Za-z_$][\w$]*|\[[^\]]+\])*)\s*(?=\+|$|\))', a_code):
            v = m.group(1)
            if re.fullmatch(r'(i|j|k|n|idx|max|min|len|count|total)|.*\.(length|size|n|count|total|d)|[A-Z_]+', v): continue   # .d: classifyFailure's detail is HTML already
            if not _unwrapped(arg[:m.start(1)] + v, re.escape(v) + r'$'): continue
            out.append(f'{v} is concatenated into HTML without esc(): escape it, or format it with fmtN() if it is a number')
        bare = re.fullmatch(r'\s*(?:["\'][\w-]*["\']\s*,\s*)?([A-Za-z_$][\w$.]*)\s*', arg)
        if bare and not re.search(r'\b(html|HTML|markup)\b|Html$', bare.group(1)): out.append(f'{bare.group(1)} goes into HTML as it is: escape text, or name the variable ...Html if it is markup you built with esc()')
    return sorted(set(out))[:8]

# ----------------------------------------------------------------------------------------------- CSS
def css_unescape(c):
    c = re.sub(r'\\([0-9a-fA-F]{1,6})\s?', lambda m: chr(int(m.group(1), 16)) if 0 < int(m.group(1), 16) < 0x110000 else '', c)
    return re.sub(r'\\(.)', r'\1', c)
COLOUR_PROPS = re.compile(r'^(color|background|background-color|border(-(top|right|bottom|left|block|inline)(-(start|end))?)?(-color)?|outline(-color)?|fill|stroke|box-shadow|text-shadow|text-decoration(-color)?|caret-color|accent-color|column-rule(-color)?|scrollbar-color|filter|backdrop-filter|mask|-webkit-mask|background-image|border-image)$')
ALLOWED_WORDS = {'none', 'transparent', 'currentcolor', 'inherit', 'initial', 'unset', 'revert', 'solid', 'dashed', 'dotted', 'double',
                 'inset', 'auto', 'thin', 'medium', 'underline', 'overline', 'line-through', 'no-repeat', 'repeat', 'center', 'top',
                 'bottom', 'left', 'right', 'cover', 'contain', 'pointer', 'default', 'text', 'not-allowed', 'grab', 'move', 'help',
                 'disc', 'decimal', 'circle', 'square', 'outside', 'inside', 'var', 'calc', 'from', 'to', 'linear-gradient', 'deg'}
LAYOUT_BANNED = re.compile(r'^(zoom|font|font-family|src|behavior|-moz-binding)$')
def css_decls(c):
    """[(selector, property, value)] for every declaration, any nesting (media blocks flattened)."""
    c = re.sub(r'/\*.*?\*/', '', c, flags=re.S); out = []
    for m in re.finditer(r'([^{};]*)\{([^{}]*)\}', c):
        sel = ' '.join(m.group(1).split())
        for d in m.group(2).split(';'):
            if ':' in d:
                p, v = d.split(':', 1); out.append((sel, p.strip().lower(), v.strip()))
    return out
def check_css(c, ds_tokens, family_classes):
    raw = c; c = css_unescape(re.sub(r'/\*.*?\*/', '', c, flags=re.S)); out = []
    if '\\' in re.sub(r'/\*.*?\*/', '', raw, flags=re.S): out.append('CSS escapes (\\): write names and values plainly')
    low = c.lower()
    for bad, why in (('@import', 'an import'), ('@font-face', 'a font (the page embeds Geist)'), ('url(', 'a url(): your sheet loads and embeds no images or files'),
                     ('image-set(', 'an image set'), ('!important', '!important: your rules come last already; do not force them'),
                     ('expression(', 'a CSS expression'), ('color-scheme', 'a colour scheme (Revizto pages are light only)'),
                     ('prefers-color-scheme', 'a dark-scheme query (light only)'), ('@layer', 'a cascade layer'), ('@container', 'a container query (use the two breakpoints)')):
        if bad in low: out.append(why)
    for m in re.finditer(r'@media([^{]*)\{', c):
        q = ' '.join(m.group(1).lower().split()); q = re.sub(r'^(only )?screen and ', '', q)
        if q not in ('(max-width:640px)', '(max-width: 640px)', '(max-width:1024px)', '(max-width: 1024px)', '(prefers-reduced-motion:reduce)', '(prefers-reduced-motion: reduce)'):
            out.append(f'@media {q}: use (max-width:640px), (max-width:1024px) or (prefers-reduced-motion:reduce) only')
    c = re.sub(r'@keyframes\s+[\w-]+\s*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}', '', c)     # animations: no selectors to check
    decls = css_decls(c)
    own_props = {p for _, p, _ in decls if p.startswith('--') and p not in ds_tokens}
    for sel, p, v in decls:
        vl = v.lower()
        if p.startswith('--'):
            if p in ds_tokens: out.append(f'{p} is a design-standard token: never redeclare it (the brand slot is "accent" in the config)')
            elif re.search(r'#[0-9a-f]{3,8}\b|\b(rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|color-mix)\s*\(', vl) or re.fullmatch(r'[a-z]+', vl.strip()) and vl.strip() not in ALLOWED_WORDS:
                out.append(f'{p}: {v}: your custom properties hold tokens, numbers or lengths, not colours')
            continue
        for one in sel.split(','):
            bare = one
            while re.search(r':(not|has|is|where|matches|-webkit-any)\([^()]*\)', bare): bare = re.sub(r':(not|has|is|where|matches|-webkit-any)\([^()]*\)', '', bare)
            mine = [k for k in re.findall(r'\.([A-Za-z_][\w-]*)', bare) if k not in family_classes]
            if not mine and not one.strip().startswith('@'):
                out.append(f'{one.strip()}: restyles the page itself; every selector needs one of your own classes (descendants of yours may be family classes)')
        if LAYOUT_BANNED.match(p): out.append(f'{p}: not in your sheet (type is the page\'s; zoom breaks the scale)'); continue
        if (p == 'scale' and re.match(r'\s*0?\.\d', vl)) or (p == 'transform' and re.search(r'scale[xy3d]*\(\s*0?\.\d', vl)):
            out.append(f'{p} {v}: shrinking text below the 12px floor; size with tokens instead')
        if p == 'font-size' and not re.fullmatch(r'var\(--fs-[1-5]\)|inherit', vl): out.append(f'font-size {v}: use var(--fs-1) .. var(--fs-5) (12px floor)')
        if 'radius' in p and not all(re.fullmatch(r'var\(--r-(xs|md|lg)\)|999px|50%|0', x) for x in vl.split()): out.append(f'{p} {v}: var(--r-xs|md|lg), 999px, 50% or 0')
        if re.search(r'#[0-9a-f]{3,8}\b', vl) or re.search(r'\b(rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|color-mix|device-cmyk)\s*\(', vl):
            out.append(f'{p}: {v}: colours come from palette tokens only (var(--teal-deep), var(--muted) ...)')
        elif COLOUR_PROPS.match(p):
            for w in re.findall(r'(?<![\w-])([a-z][a-z-]*)(?![\w-]*\()', re.sub(r'var\(--[a-z0-9-]+\)', ' ', vl)):
                if w not in ALLOWED_WORDS and not re.fullmatch(r'(px|em|rem|vh|vw|ms|s)', w):
                    out.append(f'{p}: "{w}" in {v}: colours come from palette tokens only'); break
        for t in re.findall(r'var\((--[a-z0-9-]+)', vl):
            if t not in ds_tokens and t not in own_props: out.append(f'{t} is neither a design token nor a custom property your sheet declares')
    return sorted(set(out))

# ----------------------------------------------------------------------------------------------- views HTML
TAGS = {'div', 'section', 'aside', 'article', 'header', 'footer', 'nav', 'h2', 'h3', 'h4', 'h5', 'p', 'span', 'b', 'strong', 'i', 'em',
        'small', 'code', 'kbd', 'abbr', 'time', 'sub', 'sup', 'br', 'hr', 'ul', 'ol', 'li', 'dl', 'dt', 'dd', 'table', 'thead', 'tbody',
        'tfoot', 'tr', 'th', 'td', 'caption', 'colgroup', 'col', 'button', 'label', 'input', 'select', 'option', 'optgroup', 'textarea',
        'details', 'summary', 'fieldset', 'legend', 'figure', 'figcaption', 'progress', 'meter', 'output', 'a', 'mark', 'blockquote'}
ATTRS = {'id', 'class', 'role', 'hidden', 'tabindex', 'title', 'type', 'name', 'value', 'placeholder', 'checked', 'disabled', 'readonly',
         'min', 'max', 'step', 'for', 'colspan', 'rowspan', 'scope', 'headers', 'href', 'target', 'rel', 'open', 'selected', 'multiple',
         'rows', 'cols', 'datetime', 'low', 'high', 'optimum', 'span', 'maxlength', 'size', 'autocomplete', 'spellcheck', 'lang', 'dir'}
VOID = {'br', 'hr', 'input', 'col', 'wbr'}
INPUT_TYPES = {'checkbox', 'radio', 'text', 'search', 'number', 'date', 'range', 'button', 'email', 'url', 'time', 'month', 'week'}
class _V(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.out = []; self.ids = []; self.classes = set(); self.stack = []
    def handle_starttag(self, tag, attrs):
        if tag not in TAGS: self.out.append(f'<{tag}>: not allowed in views (allowed: text, layout, tables, lists, form controls, links)'); return
        for k, v in attrs:
            v = v or ''
            if k.startswith('on'): self.out.append(f'<{tag} {k}>: inline event handlers are not allowed; wire events in app.js')
            elif k == 'style': self.out.append(f'<{tag} style>: inline styles are not allowed in views; use classes in app.css')
            elif not (k in ATTRS or k.startswith('aria-') or k.startswith('data-')): self.out.append(f'<{tag} {k}>: attribute not allowed in views')
            elif k == 'href' and not re.match(r'(https://|#|mailto:)', v.strip(), re.I): self.out.append(f'<a href="{v[:40]}">: links are https://, mailto: or #anchor only')
            elif k == 'type' and tag == 'input' and v.lower() not in INPUT_TYPES: self.out.append(f'<input type="{v}">: not allowed (no file, image, submit or password inputs)')
            if k == 'id': self.ids.append(v)
            if k == 'class': self.classes |= set(v.split())
            if k.startswith('data-') and re.search(r'(?i)javascript:|<|https?:', v): self.out.append(f'<{tag} {k}>: data attributes carry plain values only')
        if tag == 'a' and dict(attrs).get('target') == '_blank' and 'noopener' not in (dict(attrs).get('rel') or ''): self.out.append('<a target="_blank"> needs rel="noopener noreferrer"')
        if tag not in VOID: self.stack.append(tag)
    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1] == tag: self.stack.pop()
    def handle_endtag(self, tag):
        if tag in VOID: return
        if not self.stack or self.stack[-1] != tag: self.out.append(f'</{tag}>: does not close the open <{self.stack[-1] if self.stack else "nothing"}>; your views must be balanced'); return
        self.stack.pop()
    def unknown_decl(self, data): self.out.append('<![...]> (CDATA or a declaration): not allowed in views')
    def handle_decl(self, decl): self.out.append('<!DOCTYPE ...>: not allowed in views')
    def handle_pi(self, data): self.out.append('<?...?>: not allowed in views')
def check_views(v, tabs, shell_ids):
    if re.search(r'<!\[|<\?', v): out0 = ['<![...]> or <?...?>: not allowed in views']
    else: out0 = []
    p = _V(); p.feed(v); p.close(); out = out0 + list(p.out)
    if p.stack: out.append(f'unclosed <{p.stack[-1]}>: your views must be balanced')
    if p.rawdata.strip(): out.append('the views end inside a tag or attribute: close it')
    for t in tabs:
        if not re.search(r'id="panel-' + re.escape(t['id']) + r'"[^>]*role="tabpanel"[^>]*aria-labelledby="tab-' + re.escape(t['id']) + '"', v):
            out.append(f"no panel for tab {t['id']!r} (id=\"panel-{t['id']}\" role=\"tabpanel\" aria-labelledby=\"tab-{t['id']}\" hidden)")
    ids = p.ids
    out += [f'id {i!r} is used twice on the page' for i in sorted({x for x in ids if ids.count(x) > 1} | (set(ids) & set(shell_ids)))]
    return sorted(set(out))

def check_markup_in_js(js):
    """your app's strings must not draw images, frames or scripts, or load anything (the page carries only your logo)"""
    _, strs, _ = js_split(js); out = []
    for t in strs:
        m = re.search(r'(?i)<\s*(img|image|picture|source|svg|video|audio|iframe|frame|object|embed|script|link|style|base|meta|form)\b|\bsrc\s*=|\bsrcset\s*=|url\s*\(|javascript:|\bon[a-z]+\s*=', t)
        if m: out.append(f'"{m.group(0)}" in a string your app writes: no images, frames, scripts, inline handlers or loads')
    return sorted(set(out))[:6]

def defuse_dialog_words(js):
    """Inside strings and comments only, write the "(" after confirm, alert or prompt as \\u0028, so copy such as
    "to confirm (nothing changes)" is not read as a native dialog by the claude.ai port. Code is untouched."""
    code = js_split(js)[0]; pos = []
    for m in re.finditer(r'(confirm|alert|prompt)\s*\(', js):
        k = m.end() - 1
        if code[k] != '(': pos.append(k)
    for k in reversed(pos): js = js[:k] + '\\u0028' + js[k + 1:]
    return js
