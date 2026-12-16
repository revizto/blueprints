#!/usr/bin/env python3
"""Build a Revizto-enabled Blueprint page in the Revizto design language, from a config file and your own view code.

Usage:
  python3 build_blueprint.py --config blueprint.config.json --out-dir out/ [--stamp 2026-12-12.1]

Writes, in --out-dir:
  <slug>.html            the page for Cowork's create_artifact (live artifacts)
  <slug>-claudeai.html   the same release for Claude's Artifact tool (derived by the repository's claude.ai port)
  <slug>.manifest.json   version, build stamp, size and sha256 of both pages, the install anchor and the declared tools

The page is assembled from the approved parts in assets/starter/parts (checked byte for byte against
assets/manifest.json), your brand slot, your logo and your three app files (views HTML, app JS, app CSS). Every guard
is first run against a seeded defect and must catch it, or the build stops: a check that cannot fail is not a check.
Any FAIL stops the build and writes nothing. WARN lines are reported and do not stop it.
Python 3.8+. Node 18+ is needed for the claude.ai port and the script parse check.
"""
import argparse, base64, datetime, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); SK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import logo_guard as LG                   # noqa: E402  self-tests on import
import brand as BR                        # noqa: E402  self-tests on import
import check_controls as CHK_CTL          # noqa: E402
import check_no_black_pills as CHK_PILL   # noqa: E402
import page_checks as PC                  # noqa: E402
for _m, _st in ((CHK_CTL, CHK_CTL.selftest), (CHK_PILL, CHK_PILL.selftest)):
    if _st(): print(f'SELFTEST FAIL {_m.__name__}: blind to {_st()} - build stopped'); sys.exit(2)
PARTS = os.path.join(SK, 'assets', 'starter', 'parts')
MAN = json.load(open(os.path.join(SK, 'assets', 'manifest.json'), encoding='utf-8'))
rd = lambda p: open(p, encoding='utf-8', newline='').read()
sha = lambda s: hashlib.sha256(s if isinstance(s, bytes) else s.encode('utf-8')).hexdigest()
ANCHOR = '/*@@INSTALL_CONNECTORS@@*/'
FAIL, WARN = [], []


def guard(name, fn, good, bad, warn_only=False):
    """fn(x) -> list of problems. Must be non-empty on the seeded bad input; then it is run on the real one."""
    if not fn(bad):
        print(f'SELFTEST FAIL {name}: the guard did not catch its seeded defect - build stopped'); sys.exit(2)
    res = fn(good)
    if res:
        (WARN if warn_only else FAIL).append(name)
        for r in res[:12]: print(f"{'WARN' if warn_only else 'FAIL'} {name}: {r}")
        if len(res) > 12: print(f'   ... and {len(res) - 12} more')
    else:
        print(f'PASS {name}')


# ================= 1. config =================
KEYS = {'title', 'titleWord', 'subtitle', 'organisation', 'logo', 'logoAlt', 'accent', 'attribution', 'slug', 'version',
        'readLabel', 'readAgainLabel', 'readHint', 'setup', 'tabs', 'tour', 'about', 'terms', 'reads', 'tools', 'app'}
READ_TOOL = re.compile(r'^(list|get)_[a-z0-9_]+$')
WRITE_VERB = re.compile(r'(^|_)(create|update|delete|add|remove|set|close|change|invite|edit|toggle|restore|reorder|move|upload|import|apply)(_|$)')
CHAIN = {'list_accounts', 'list_licenses', 'list_projects'}


def g_cfg(c):
    out = []
    if not isinstance(c, dict): return ['the config is not a JSON object']
    extra = set(c) - KEYS
    if extra: out.append(f'unknown keys {sorted(extra)} (allowed: {sorted(KEYS)})')
    for k in ('title', 'organisation'):
        if not isinstance(c.get(k), str) or not c[k].strip(): out.append(f'{k} is required (a non-empty string)')
    if isinstance(c.get('organisation'), str) and 'revizto' in LG.org_forms(c['organisation']): out.append(LG.REVIZTO_ORG_MSG)
    if isinstance(c.get('title'), str) and 'revizto' in LG.org_forms(c['title']):
        out.append('title: name the page for what it does; "Revizto" alone would read as Revizto\'s own product')
    out += [f'{p}: {LG.NOLOGO_MSG}' for p in LG.logo_keys(c)]
    if 'logoAlt' in c and 'logo' not in c: out.append('logoAlt: describes your logo, so it needs "logo"')
    if isinstance(c.get('logoAlt'), str) and LG.names_revizto(c['logoAlt'], c.get('organisation')): out.append(f'logoAlt: {LG.REVIZTO_LOGO_MSG}')
    tabs = c.get('tabs')
    if not isinstance(tabs, list) or not tabs or not all(isinstance(t, dict) for t in tabs): out.append('tabs: a list of {id, label, group} with at least one view')
    else:
        ids = [t.get('id') for t in tabs]
        if any(not isinstance(i, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,31}', i) for i in ids): out.append('tabs: every id is lower-case letters, digits and hyphens, starting with a letter')
        if len(set(map(str, ids))) != len(ids): out.append('tabs: ids repeat')
        if any(not isinstance(t.get('label'), str) or not t['label'].strip() for t in tabs): out.append('tabs: every tab needs a label')
        if len(tabs) > 6: out.append('tabs: at most 6 views; group the rest inside a view')
    tools = c.get('tools')
    if not isinstance(tools, dict) or not tools: out.append('tools: {tool_name: [argument names you send]} for every Revizto MCP tool your app calls')
    else:
        for t, args in tools.items():
            if t in CHAIN: out.append(f'tools: {t} is already declared by the connection layer; leave it out')
            elif not READ_TOOL.match(t) or WRITE_VERB.search(t): out.append(f'tools: {t} is not a read tool (list_* or get_*); this starter is read-only')
            if not isinstance(args, list) or not args or not all(isinstance(a, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9]*', a) for a in args):
                out.append(f'tools: {t} needs the list of argument names you send')
    tour = c.get('tour')
    if not isinstance(tour, list) or len(tour) < 3: out.append('tour: at least three steps (welcome, your views, the end): every Blueprint has a tour')
    else:
        tids = {t.get('id') for t in tabs or [] if isinstance(t, dict)}
        for i, s in enumerate(tour):
            if not isinstance(s, dict) or not s.get('title') or not s.get('body'): out.append(f'tour[{i}]: needs title and body'); continue
            if s.get('tab') and s['tab'] not in tids: out.append(f"tour[{i}]: tab {s['tab']!r} is not one of the tabs")
            for key in ('target', 'targetEnd'):
                if s.get(key) is not None and not isinstance(s.get(key), str): out.append(f'tour[{i}]: {key} is a CSS selector or null')
    terms = c.get('terms')
    if not isinstance(terms, dict) or not (terms.get('file') or terms.get('text')) or not terms.get('version'):
        out.append('terms: {version, file or text}: your own terms for this page; the gate shows them before anything is read')
    elif not re.fullmatch(r'[0-9][0-9A-Za-z.\-]{0,15}', str(terms['version'])): out.append('terms.version: a short version such as 1.0')
    if 'accent' in c:
        try: BR.parse(c['accent'])
        except ValueError as e: out.append(f'accent: {e}')
    if 'attribution' in c and not isinstance(c['attribution'], bool): out.append('attribution: true or false')
    app = c.get('app')
    if not isinstance(app, dict) or not all(isinstance(app.get(k), str) for k in ('js', 'css', 'views')): out.append('app: {js, css, views}: paths to your app files, relative to the config')
    if 'version' in c and not re.fullmatch(r'\d+\.\d+\.\d+', str(c['version'])): out.append('version: MAJOR.MINOR.PATCH')
    for path, s in LG.texts(c):
        if LG.IMG_SYNTAX.search(s): out.append(f'{path}: {LG.IMGTXT_MSG}')
        if re.search(r'[\x00-\x08\x0b-\x1f\x7f\u2028\u2029]', s) or (path not in ('about',) and not path.startswith(('about[', 'terms.text', 'tour[')) and '\n' in s):
            out.append(f'{path}: control characters or line breaks; write one line of plain text')
    for k in ('title', 'titleWord', 'organisation', 'subtitle', 'readLabel', 'readAgainLabel'):
        if isinstance(c.get(k), str) and re.search(r'[<>"`\\]', c[k]): out.append(f'{k}: the characters < > " ` \\ are not allowed in names and labels')
    for k in ('title', 'organisation'):
        if isinstance(c.get(k), str):
            plain = ''.join(ch for ch in __import__('unicodedata').normalize('NFKD', c[k]) if not __import__('unicodedata').combining(ch))
            if plain != c[k] and 'revizto' in LG.org_forms(plain): out.append(LG.REVIZTO_ORG_MSG if k == 'organisation' else 'title: "Revizto" alone would read as Revizto\'s own product')
    if isinstance(terms, dict) and isinstance(terms.get('text'), list) and any('replace with your own' in str(x).lower() for x in terms['text']):
        out.append('terms: still the example text; write your own terms')
    return out


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--config', required=True); ap.add_argument('--out-dir', required=True)
ap.add_argument('--stamp', help='build stamp (default: today, .1)')
ap.add_argument('--allow-example', action='store_true', help='build the shipped example unchanged (for testing this skill only)')
A = ap.parse_args()
CFG_DIR = os.path.dirname(os.path.abspath(A.config))
try: cfg = json.load(open(A.config, encoding='utf-8'))
except Exception as e: print(f'FAIL config: {A.config} is not readable JSON ({e})'); sys.exit(1)
GOOD = {'title': 'x', 'organisation': 'x', 'tabs': [{'id': 'a', 'label': 'A'}], 'tools': {'get_x': ['projectUuid']},
        'tour': [{'title': 'a', 'body': 'b'}] * 3, 'terms': {'version': '1.0', 'text': ['t']}, 'app': {'js': 'a', 'css': 'b', 'views': 'c'}}
if g_cfg(GOOD): print(f'SELFTEST FAIL G-CFG: a valid config was refused: {g_cfg(GOOD)[0]}'); sys.exit(2)
guard('G-CFG config is valid', g_cfg, cfg, dict(GOOD, tools={'update_issues': ['projectUuid']}))
if FAIL: print('BUILD BLOCKED by:', FAIL); sys.exit(1)

ORG = cfg['organisation'].strip(); TITLE = cfg['title'].strip(); VERSION = str(cfg.get('version', '1.0.0'))
# PR #16 review 7: the browser-storage namespace is the WHOLE slug, so two pages never share consent or choices on one
# origin; a slug too long to keep whole keeps its start and a hash of all of it.
_SLUG_FULL = re.sub(r'[^a-z0-9]+', '-', str(cfg.get('slug') or (ORG + ' ' + TITLE)).lower()).strip('-') or 'blueprint'
SLUG = _SLUG_FULL if len(_SLUG_FULL) <= 48 else _SLUG_FULL[:40].rstrip('-') + '-' + hashlib.sha256(_SLUG_FULL.encode()).hexdigest()[:7]
NS = 'bp-' + SLUG + '-'
STAMP = A.stamp or datetime.date.today().isoformat() + '.1'
if not re.fullmatch(r'\d{4}-\d{2}-\d{2}\.\d+', STAMP): print('FAIL --stamp: YYYY-MM-DD.N'); sys.exit(1)


def rel(p):
    base = os.path.realpath(CFG_DIR); full = os.path.realpath(os.path.join(CFG_DIR, p))
    try: inside = os.path.commonpath([base, full]) == base
    except ValueError: inside = False
    if not inside: print(f'FAIL config: {p!r} leads outside the config folder'); sys.exit(1)
    if not os.path.isfile(full): print(f'FAIL config: no file at {p!r} (paths are relative to the config)'); sys.exit(1)
    return full


APP_JS, APP_CSS, APP_VIEWS = (rd(rel(cfg['app'][k])) for k in ('js', 'css', 'views'))
TERMS_SRC = rd(rel(cfg['terms']['file'])) if cfg['terms'].get('file') else '\n\n'.join(map(str, cfg['terms']['text']))
EXAMPLE_TERMS = 'replace with your own' in TERMS_SRC.lower()

# ================= 2. the approved parts =================
def g_parts(m):
    out = []
    for n, h in m['parts'].items():
        p = os.path.join(PARTS, n)
        if not os.path.isfile(p): out.append(f'{n}: missing'); continue
        if sha(open(p, 'rb').read()) != h: out.append(f'{n}: changed since release (sha256). Reinstall the plugin; never edit the parts')
    return out
_bad = json.loads(json.dumps(MAN)); _bad['parts'][next(iter(_bad['parts']))] = '0' * 64
guard('G-PARTS the approved parts are unchanged', g_parts, MAN, _bad)
if FAIL: print('BUILD BLOCKED by:', FAIL); sys.exit(1)
PT = {n: rd(os.path.join(PARTS, n)) for n in MAN['parts']}

# ================= 3. brand slot and logo =================
BRAND_CSS = ''
if cfg.get('accent'):
    s = BR.slot(cfg['accent'])
    for r in s['report']: print('brand:', r)
    for w in s['warnings']: print('WARN brand:', w); WARN.append('brand')
    BRAND_CSS = BR.css(s)
LOGO = None
if cfg.get('logo'):
    lp, path = LG.logo_path(CFG_DIR, cfg['logo'], ORG)
    if lp: print(f'FAIL G-LOGOFILE: {lp[0]}'); sys.exit(1)
    if not os.path.isfile(path): print(f"FAIL G-LOGOFILE: logo: no file at {cfg['logo']!r}"); sys.exit(1)
    with open(path, 'rb') as fh: LB = fh.read(LG.LOGO_MAX + 1)
    probs, mime = LG.logo_file(LB, org=ORG)
    if probs: print(f'FAIL G-LOGOFILE: {probs[0]}'); sys.exit(1)
    LOGO = {'alt': (cfg.get('logoAlt') or ORG).strip(), 'uri': 'data:' + mime + ';base64,' + base64.b64encode(LB).decode('ascii')}
    print(f"PASS G-LOGOFILE {cfg['logo']} ({mime}, {len(LB) / 1024:.1f} KB)")

# ================= 4. assemble =================
E = lambda s: html.escape(str(s), quote=True).replace('(', '&#40;')
def jsq(v): return json.dumps(v, ensure_ascii=False).replace('<', '\\u003c').replace('(', '\\u0028').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
def terms_html(src):
    out = []
    for blk in re.split(r'\n\s*\n', src.strip()):
        b = ' '.join(blk.split())
        if b: out.append(f'<h4>{E(b[3:])}</h4>' if b.startswith('## ') else f'<p>{E(b)}</p>')
    return '\n'.join(out)
tabs_html, prev = [], object()
for t in cfg['tabs']:
    g = t.get('group')
    if g != prev:
        if tabs_html: tabs_html.append('    <span class="tsep" aria-hidden="true"></span>')
        if g: tabs_html.append(f'    <span class="tgrp" aria-hidden="true">{E(g)}</span>')
        prev = g
    i = E(t['id'])
    tabs_html.append(f'    <button class="tab" type="button" role="tab" id="tab-{i}" aria-controls="panel-{i}" aria-selected="false" tabindex="-1" data-tab="{i}">{E(t["label"])}</button>')
full_title = TITLE + (' · ' + cfg['titleWord'] if cfg.get('titleWord') else '')
title_html = E(TITLE) + (f' <span class="brandword">· {E(cfg["titleWord"])}</span>' if cfg.get('titleWord') else '')
mark = (f'<img class="logo" alt="{E(LOGO["alt"])}" src="{LOGO["uri"]}">' if LOGO else f'<span class="brandorg">{E(ORG)}</span>') + '\n    <div class="dv" aria-hidden="true"></div>'
foot = f'<img class="fl plate" alt="{E(LOGO["alt"])}" src="{LOGO["uri"]}">' if LOGO else f'<div class="forg">{E(ORG)}</div>'
READ_LABEL = cfg.get('readLabel') or 'Read'; setup = cfg.get('setup') or {}
reads = cfg.get('reads') or 'the data read by ' + ', '.join(sorted(cfg['tools']))
agree = (f'I have read and agree to the {ORG} terms above and, for its live reads, to the Revizto MCP Server Terms and Conditions. '
         f'I understand that reading from Revizto with {full_title} is conditional on my acceptance.')
shell = PT['shell.html']
for k, v in (('@@MASTHEAD_MARK@@', mark), ('@@TITLE_HTML@@', title_html), ('@@BRANDCRED@@', f'<span class="brandcred">{E(cfg.get("subtitle") or ORG)}</span>'),
             ('@@TITLE_ATTR@@', E(full_title)), ('@@TABS@@', '\n'.join(tabs_html)), ('@@READ_LABEL@@', E(READ_LABEL)),
             ('@@SETUP_TITLE@@', E(setup.get('title', 'Read this project'))),
             ('@@SETUP_BODY@@', E(setup.get('body', f'Choose a server, licence and project, then press {READ_LABEL}. Nothing is bundled or cached: every figure is read live from your project. Read-only.'))),
             ('@@VIEWS@@', APP_VIEWS.rstrip('\n')), ('@@FOOTER_MARK@@', foot), ('@@COPYRIGHT@@', E(f'© {datetime.date.today().year} {ORG}')),
             ('@@ATTRIBUTION@@', '<span class="pill">Built on Revizto</span>' if cfg.get('attribution') else ''),
             ('@@TERMS_HTML@@', terms_html(TERMS_SRC)), ('@@READS_TEXT@@', E(', and ' + reads)), ('@@TITLE_TEXT@@', E(full_title))):
    if k not in shell: print(f'FAIL template: {k} missing from the shell part'); sys.exit(1)
    shell = shell.replace(k, v)
host = PT['host.js']
for k, v in (('@@NS@@', NS), ('@@STAMP@@', STAMP), ('@@VERSION@@', VERSION), ('@@TCS@@', str(cfg['terms']['version'])),
             ('@@APP_TOOLS@@', json.dumps(sorted(cfg['tools']))), ('@@APP_NAME_JSON@@', jsq(full_title)),
             ('@@ARG_CONTRACT@@', json.dumps({t: list(a) for t, a in sorted(cfg['tools'].items())})),
             ('@@MEANING_ARGS@@', json.dumps(sorted({a for args in cfg['tools'].values() for a in args})))):
    if host.count(k) != 1: print(f'FAIL template: {k} not exactly once in host.js'); sys.exit(1)
    host = host.replace(k, v)


def g_meaning(h):
    # PR #16 review 7: every argument your app declares decides WHAT is read, so a server that refuses one fails the read;
    # it is never stripped and retried (a stripped filter changes the figures without a word)
    m = re.search(r'\n  meaningArgs: (\[[^\]]*\]),', h)
    if not m: return ['host.js declares no meaningArgs']
    have = set(json.loads(m.group(1)))
    return [f'argument {a!r} of {t} is not protected from stripping' for t, args in sorted(cfg['tools'].items()) for a in args if a not in have]


guard('G-MEANING your declared arguments fail the read rather than being stripped', g_meaning, host,
      re.sub(r'\n  meaningArgs: \[[^\]]*\],', '\n  meaningArgs: [],', host))
if PT['terms.js'].count('@@AGREE_TEXT@@') != 1: print('FAIL template: @@AGREE_TEXT@@ not exactly once in terms.js'); sys.exit(1)
terms_js = PT['terms.js'].replace('@@AGREE_TEXT@@', E(agree).replace('\\', '\\\\'))
about = ''.join(f'<p style="margin:0 0 12px">{E(p)}</p>' for p in (cfg.get('about') or [f'{full_title}, built by {ORG} on the Revizto MCP Server.']))
config_js = ('const APP_TITLE=' + jsq(full_title) + ';\nconst APP_TABS=' + jsq([{'id': t['id'], 'label': t['label']} for t in cfg['tabs']])
             + ';\nconst APP_TOUR=' + jsq([{k: s[k] for k in ('tab', 'target', 'targetEnd', 'center', 'title', 'body') if s.get(k) is not None} for s in cfg['tour']])
             + ';\nconst APP_ABOUT_HTML=' + jsq(about) + ';\nconst READ_LABEL=' + jsq(READ_LABEL) + ';\nconst READ_AGAIN_LABEL=' + jsq(cfg.get('readAgainLabel') or 'Re-read')
             + ';\nconst READ_HINT=' + jsq(cfg.get('readHint') or 'Read this project live') + ';\n')
CSS_ORDER = ['ds-fonts.css', 'ds-tokens.css', '@BRAND', 'ds-icons.css', 'ds-components.css', 'bp-10_base.css', 'bp-20_shell.css', 'bp-30_family.css', '@APPCSS']
JS_ORDER = ['@CONFIG', '@HOST', 'conn-core.js', 'conn-chrome.js', 'adapter.js', 'ds-icons.js', 'ds-tip.js', 'chrome.js', '@TERMS',
            'io.js', 'page.js', 'tabs.js', '@APPJS', 'wiring.js', 'shell.js', 'boot.js']
nl = lambda s: s if s.endswith('\n') else s + '\n'
SUB = {'@BRAND': BRAND_CSS, '@APPCSS': nl(APP_CSS), '@CONFIG': config_js, '@HOST': host, '@TERMS': terms_js, '@APPJS': nl(PC.defuse_dialog_words(APP_JS))}
head = PT['head.html'].replace('@@TITLE_TEXT@@', E(full_title))
CONTROLS_BLOCK = '<style id="rvz-controls">\n' + PT['controls.css'] + '</style>\n'
page = (head + ''.join(SUB.get(n, PT.get(n)) for n in CSS_ORDER) + PT['style_close.html'] + CONTROLS_BLOCK + '</head>\n' + shell
        + PT['script_open.html'] + ''.join(SUB.get(n, PT.get(n)) for n in JS_ORDER) + PT['tail.html'])
APP_SCRIPT = page[page.rindex('<script>') + 8: page.rindex('</script>')]

# ================= 5. guards on the page =================
DS_TOKENS = set(re.findall(r'(--[a-z0-9-]+)\s*:', PT['ds-tokens.css']))
FAMILY_CLASSES = set()
for _n in MAN['parts']:
    if _n.endswith('.css'): FAMILY_CLASSES |= set(re.findall(r'\.([A-Za-z_][\w-]*)', re.sub(r'url\([^)]*\)', '', PT[_n])))
FAMILY_CLASSES |= {'tab', 'tabs', 'btn', 'primary', 'card', 'metric', 'ico', 'tour-card'}
guard('G-APPCSS your sheet uses design tokens and your own classes only', lambda c: PC.check_css(c, DS_TOKENS, FAMILY_CLASSES), APP_CSS,
      '.x{font-size:11px;color:#123456}')
guard('G-PILLS selected and pressed pills are teal, never black', CHK_PILL.problems, page,
      page.replace('</style>\n<style id="rvz-controls">', '.tab[aria-selected="true"]{background:var(--concrete)}</style>\n<style id="rvz-controls">', 1))
guard('G-CONTROLS white form controls, once, verbatim', CHK_CTL.problems, page, page.replace(CONTROLS_BLOCK, '', 1))
def g_anchor(p):
    n = p.count(ANCHOR)
    return [] if n == 1 and 'CONNECTORS=[' + ANCHOR + ']' in p else [f'the install anchor occurs {n} times or is not inside CONNECTORS=[ ]']
guard('G-ANCHOR one install anchor', g_anchor, page, page.replace(ANCHOR, ''))
UUID_PFX = re.compile(r'mcp__[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', re.I)
# hosts that list tools by connector NAME (2026-12-17): a name-shaped prefix baked as a value, or under a prefix key in any quote style
NAME_PFX = re.compile(r'''[=:(,\[]\s*(["'`])mcp__[A-Za-z0-9]+(?:[_-][A-Za-z0-9]+)*__\1|["']?\bprefix["']?\s*:\s*["'`]mcp__[A-Za-z0-9]''')
NOID = lambda p: (UUID_PFX.findall(p) + [m.group(0) for m in NAME_PFX.finditer(p)])[:3]
guard('G-NOID no connector id is baked in', NOID, page, page + 'mcp__' + '-'.join(('7' * 8, '7' * 4, '7' * 4, '7' * 4, '7' * 12)) + '__')
guard('G-NOID no connector name is baked in', NOID, page, page + '<script>var C=[{"prefix":"mcp__Revizto_Sydney_MCP__"}];</script>')
DECLARED = set(cfg['tools']) | CHAIN
guard('G-TOOLS your app calls Revizto only through callOn, with declared read tools', lambda js: PC.check_tools(js, DECLARED, READ_TOOL, WRITE_VERB),
      APP_JS, 'const c=callOn; c(p,"update_issues",{})')
def top_level(code):
    """code with everything inside braces, brackets and parentheses blanked: only top-level statements remain"""
    out, d = [], 0
    for ch in code:
        if ch in '{[(': d += 1; out.append(ch if d == 1 else ' '); continue
        if ch in '}])': d -= 1; out.append(ch if d == 0 else ' '); continue
        out.append(ch if d == 0 or ch == '\n' else ' ')
    return ''.join(out)
PART_JS = ''.join(PT[n] for n in MAN['parts'] if n.endswith('.js'))
FN_RX = r'(?m)^\s*(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\('
VAR_RX = r'(?m)^(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*='
def _top_names(js):
    top = top_level(PC.js_split(js)[0]); names = set(re.findall(r'(?<![\w$.])(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)', top))
    for m in re.finditer(r'(?<![\w$.])(?:const|let|var)\s+([^;]+)', top): names |= set(re.findall(r'(?:^|,)\s*([A-Za-z_$][\w$]*)\s*(?==|,|$)', m.group(1)))
    return names
PART_NAMES = (set().union(*(_top_names(PT[n]) for n in MAN['parts'] if n.endswith('.js')))
              | {'APP_TITLE', 'APP_TABS', 'APP_TOUR', 'APP_ABOUT_HTML', 'READ_LABEL', 'READ_AGAIN_LABEL', 'READ_HINT', 'CONN_HOST', 'BUILD', 'CONNECTORS', 'APP_TOOLS', 'CONN_TOOLS', 'LS_NS'})
HOOKS = {'appRead', 'appReset', 'appOnProjectChange', 'appOnTab', 'appResize', 'appFilterCount', 'readInvalidate'}
def g_override(js):
    top = top_level(PC.js_split(js)[0])
    mine = set(re.findall(r'(?<![\w$.])(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)', top))
    for m in re.finditer(r'(?<![\w$.])(?:const|let|var)\s+([^;]+)', top):
        mine |= set(re.findall(r'(?:^|,)\s*([A-Za-z_$][\w$]*)\s*(?==|,|$)', m.group(1)))
    mine |= set(re.findall(r'(?<![\w$.])class\s+([A-Za-z_$][\w$]*)', top))
    assigned = set(re.findall(r'(?<![\w$.])([A-Za-z_$][\w$]*)\s*(?:=(?![=>])|\+=)', top))
    code = PC.js_split(js)[0]
    assigned |= set(re.findall(r'\b(?:window|globalThis|self)\s*\.\s*([A-Za-z_$][\w$]*)\s*=(?!=)', code))
    out = [f'{n} is already defined by the page: rename yours (a second definition silently replaces the standard one)' for n in sorted((mine & PART_NAMES) - HOOKS)]
    out += [f'{n} = ...: assigning to a page name replaces it for the whole page; use your own name' for n in sorted((assigned & PART_NAMES) - HOOKS - mine)]
    return out
guard('G-OVERRIDE your app does not replace a page function', g_override, APP_JS, 'connMsg = function(){}')
guard('G-HOOKS appRead and appReset are defined', lambda js: [] if re.search(r'(?m)^\s*(?:async\s+)?function\s+appRead\s*\(', js) and re.search(r'(?m)^\s*function\s+appReset\s*\(', js) else ['your app must define appRead() and appReset()'], APP_JS, 'function other(){}')
SHELL_IDS = set(re.findall(r'\bid="([^"]+)"', PT['shell.html']))
guard('G-VIEWS your views are allow-listed markup, one panel per tab', lambda v: PC.check_views(v, cfg['tabs'], SHELL_IDS), APP_VIEWS,
      '<div/onclick="x()"></div><image src="https://x/y.svg">')
RESERVED = {'note': 'the design standard draws .note as a warning strip', 'msg': 'a status strip', 'status': 'a status strip', 'connmsg': 'the connection status line',
            'ro-toggle': 'the read-only safety lock', 'srcbadge': 'live connection status', 'noproj-on': 'hides every panel', 'live': 'the live-data badge state',
            'warnb': 'a warning badge state', 'tab-act': 'a write-action tab', 'cb-noread': 'hides the tabs until the first read'}
def g_classes(src):
    used = set()
    for m in re.finditer(r'class\s*=\s*["\']([^"\']+)["\']', src): used |= set(m.group(1).split())
    for m in re.finditer(r'classList\.(?:add|toggle)\(\s*["\']([\w-]+)', src): used.add(m.group(1))
    out = [f'class "{c}" belongs to the family ({why}): name your own class (for example ex-{c})' for c, why in sorted(RESERVED.items()) if c in used]
    out += [f'class "{c}" belongs to a family component: name your own class' for c in sorted(used) if re.match(r'(tcs|tour|conn)-', c)]
    return out
guard('G-CLASSES your markup does not borrow a family state class', g_classes, APP_VIEWS + APP_JS, '<span class="note">x</span>')
TOUR_DOC = shell
def g_tour(p):
    out = []
    if 'id="btnTour"' not in p or 'const Tour=(function(){' not in p: out.append('the Tour button or the tour driver is missing')
    for i, s in enumerate(cfg['tour']):
        for key in ('target', 'targetEnd'):
            sel = s.get(key)
            if sel and re.fullmatch(r'#[\w-]+', sel) and f'id="{sel[1:]}"' not in TOUR_DOC: out.append(f'tour[{i}].{key} {sel} is not on the page')
    return out
guard('G-TOUR the guided tour is present and its targets exist', g_tour, page, page.replace('const Tour=(function(){', 'const TourX=(function(){'))
def g_terms(p):
    out = [f'the Terms gate lacks {need}' for need in ('id="tcsScrim"', 'id="tcsTerms"', 'tcsVersion:"' + str(cfg['terms']['version']) + '"', 'Revizto MCP Server Terms and Conditions') if need not in p]
    # PR #16 review 9: the box asks the user to agree to the MCP Server terms, so the dialog links them
    m = re.search(r'id="tcsTerms">(.*?)class="tcs-notes"', p, re.S)
    if not m or 'href="https://revizto.com/legal/revizto-mcp-server"' not in m.group(1): out.append('the Terms dialog does not link the Revizto MCP Server Terms (https://revizto.com/legal/revizto-mcp-server)')
    if len(re.sub(r'<[^>]+>', '', terms_html(TERMS_SRC))) < 200: out.append('your terms text is under 200 characters: write real terms for this page (what it is, no warranty, whose data, who to contact)')
    return out
guard('G-TERMS the Terms gate carries your terms and the MCP Server terms', g_terms, page, page.replace('id="tcsTerms"', 'id="tcsX"'))
guard('G-TERMS-LINK the Terms dialog links the Revizto MCP Server terms', g_terms, page, page.replace('href="https://revizto.com/legal/revizto-mcp-server"', 'href="#"'))
PRINTS = LG.LOGO_PRINTS + LG.FAKE   # FAKE: the module's stand-in logo, so the guard can be seeded without shipping a real one
def g_logo(p): return [f'a Revizto logo image (fingerprint {h[:12]})' for h in sorted(LG.b64_print_hits(p, PRINTS))]
guard('G-LOGO no Revizto logo image anywhere on the page', g_logo, page, page + 'data:image/png;base64,' + LG.B64)
guard('G-NOSAMPLE no bundled sample data', PC.check_sample, APP_JS, 'const SAMPLE_DATA=[1]')
if EXAMPLE_TERMS and not A.allow_example: print('FAIL G-NOSAMPLE: your terms are still the example text ("replace with your own"): write your own'); FAIL.append('G-NOSAMPLE')
guard('G-MARKUP your app writes no images, frames, scripts or handlers', PC.check_markup_in_js, APP_JS, 'el.innerHTML="<img src=x>"')
guard('G-DIALOG no native dialogs (the claude.ai viewer blocks them)', PC.check_dialogs, APP_JS, 'alert("x")')
guard('G-ESCAPE server text reaches HTML through esc()', PC.check_escape, APP_JS, 'el.innerHTML = "<b>" + prj["title"] + "</b>";')
guard('G-ESCAPE-WIDE other values concatenated into HTML (check each is safe)', PC.check_escape_wide, APP_JS, 'el.innerHTML = "<b>" + who + "</b>";', warn_only=True)
def node_check(src):
    node = shutil.which('node')
    if not node: return None
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f: f.write(src); fn = f.name
    try:
        r = subprocess.run([node, '--check', fn], capture_output=True, text=True, timeout=60)
        lines = r.stderr.strip().splitlines()
        return [] if r.returncode == 0 else [next((l for l in lines if 'Error' in l), 'syntax error') + ' near: ' + ' '.join(lines[1:3])[:160]]
    finally: os.unlink(fn)
if node_check('1') is None:
    print('FAIL G-PARSE node is not installed: the page script cannot be checked and the claude.ai port cannot run. Install Node 18+.'); sys.exit(1)
guard('G-PARSE the page script parses', node_check, APP_SCRIPT, 'function (')
if FAIL: print('BUILD BLOCKED by:', FAIL); sys.exit(1)

# ================= 6. claude.ai port (the repository's port.mjs, carried in scripts/claudeai) =================
with tempfile.TemporaryDirectory() as td:
    cw, ca = os.path.join(td, 'cowork.html'), os.path.join(td, 'claudeai.html')
    open(cw, 'w', encoding='utf-8', newline='').write(page)
    r = subprocess.run(['node', os.path.join(HERE, 'claudeai', 'port_starter.mjs'), E(full_title), cw, ca], capture_output=True, text=True)
    if r.returncode != 0: print('FAIL G-PORT the claude.ai port refused the page: ' + (r.stderr or r.stdout).strip()[:400]); sys.exit(1)
    cpage = open(ca, encoding='utf-8').read()
print('PASS G-PORT claude.ai build derived by the repository port')
for name, fn in (('G-PILLS', CHK_PILL.problems), ('G-CONTROLS', CHK_CTL.problems), ('G-LOGO', g_logo), ('G-NOID', NOID)):
    res = fn(cpage)
    print(f'{"FAIL" if res else "PASS"} {name} (claude.ai build)' + (f': {res[0]}' if res else ''))
    if res: FAIL.append(name + ' (claude.ai)')
if FAIL: print('BUILD BLOCKED by:', FAIL); sys.exit(1)

os.makedirs(A.out_dir, exist_ok=True)
cow, cla = os.path.join(A.out_dir, SLUG + '.html'), os.path.join(A.out_dir, SLUG + '-claudeai.html')
open(cow, 'w', encoding='utf-8', newline='').write(page); open(cla, 'w', encoding='utf-8', newline='').write(cpage)
desc = lambda s, p: {'file': os.path.basename(p), 'size': len(s.encode('utf-8')), 'sha256': sha(s)}
man = {'title': full_title, 'organisation': ORG, 'slug': SLUG, 'version': VERSION, 'stamp': STAMP, 'namespace': NS,
       'anchor': 'const CONNECTORS=[' + ANCHOR + '];', 'anchorCount': 1,
       'tools': {'read': sorted(CHAIN | set(cfg['tools'])), 'write': []},
       'cowork': desc(page, cow), 'claudeai': desc(cpage, cla), 'builtWith': {'skill': MAN['skill'], 'version': MAN['version']}}
json.dump(man, open(os.path.join(A.out_dir, SLUG + '.manifest.json'), 'w', encoding='utf-8'), indent=1)
print(f"\nBUILT {full_title} {VERSION} build {STAMP}\n  {cow} ({man['cowork']['size']:,} B)\n  {cla} ({man['claudeai']['size']:,} B)"
      f"\n  read tools: {', '.join(man['tools']['read'])}" + (f"\n  warnings: {', '.join(sorted(set(WARN)))}" if WARN else ''))
