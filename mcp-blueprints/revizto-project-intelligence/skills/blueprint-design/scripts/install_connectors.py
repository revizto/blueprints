#!/usr/bin/env python3
"""install_connectors.py - write your Revizto MCP connectors into a built Blueprint page, and nothing else.

    python3 install_connectors.py <built page> <connectors.txt> <out page>

connectors.txt holds two lines per connected Revizto region, in install order: the connector's tool prefix as it
appears in this session's tool names (mcp__<connector-id>__), then its display name exactly as in the user's Claude
connector settings (leave the name line empty only for a Cowork live artifact). The lines are read as data and written
as JSON strings, so no quote, backslash or </script> in a name can change the page. The page's single install anchor is
replaced; the script then proves that exactly one line changed. Carried over from the Revizto Blueprints' install step.
"""
import json, re, sys
if len(sys.argv) != 4: sys.exit(__doc__)
src, data, out = sys.argv[1:]
raw = open(data, encoding='utf-8', newline='').read()
lines = (raw[:-1] if raw.endswith('\n') else raw).split('\n')
if len(lines) < 2 or len(lines) % 2: sys.exit('STOP: write two lines per connector (prefix, then name).')
CONNS = list(zip(lines[0::2], lines[1::2]))
if not all(re.fullmatch(r'mcp__[A-Za-z0-9]+(?:[_-][A-Za-z0-9]+)*__', p) for p, _ in CONNS): sys.exit('STOP: a prefix is not mcp__<id>__. Read it from this session\'s tool names.')
if any(re.search(r'[\x00-\x1f\x7f]', n) for _, n in CONNS): sys.exit('STOP: a connector name holds a control character. Tell the user.')
js = lambda v: json.dumps(v, ensure_ascii=False).replace('<', '\\u003c')
ent = ','.join('{prefix:%s,env:"prod",origin:"current"%s}' % (js(p), (',name:' + js(n)) if n else '') for p, n in CONNS)
s = open(src, encoding='utf-8').read()
if 'window.RVZ_BRIDGE = {' in s and any(not n.strip() for _, n in CONNS):
    sys.exit('STOP: the claude.ai build needs every connector\'s exact display name. Ask the user for it; do not publish without it.')
old = 'const CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/];'
if s.count(old) != 1: sys.exit('STOP: install marker missing or repeated. Rebuild the page.')
new = s.replace(old, 'const CONNECTORS=[' + ent + '];')
a, b = s.split('\n'), new.split('\n')
diff = [i for i in range(len(a)) if a[i] != b[i]]
if len(a) != len(b) or len(diff) != 1 or not a[diff[0]].startswith('const CONNECTORS=['): sys.exit('STOP: something other than the connector line changed.')
if '@@INSTALL_CONNECTORS@@' in new: sys.exit('STOP: the marker survived.')
open(out, 'w', encoding='utf-8', newline='').write(new)
print('connector line set:', len(CONNS), 'connector(s)')
