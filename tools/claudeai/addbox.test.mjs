// The connection panel's Add box (normPrefix, isConnPrefix) in every Cowork and claude.ai build: a connector NAME, as
// Claude lists its tools (mcp__Revizto_Sydney_MCP__…) or typed with spaces, is accepted beside a uuid; junk is not.
// Fails on the 2.2.0 / 1.0.3 builds, which took a uuid only (2026-12-17).   node tools/claudeai/addbox.test.mjs
import fs from 'node:fs';
import { execSync } from "node:child_process";
const files = process.argv.length > 2 ? process.argv.slice(2) : (() => { const top = execSync("git rev-parse --show-toplevel", { encoding: "utf8" }).trim(); return execSync("git ls-files", { cwd: top, encoding: "utf8" }).split("\n").map(f => f && top + "/" + f); })().filter(f => /assets\/(dashboard|matrix|carbon|classification|issue-migrator)(-claudeai)?\.html$|starter\/parts\/conn-core\.js$/.test(f));
let bad = 0;
// a whole function by its braces (the builds' braces are balanced in strings and regexes alike)
let s = '';
function fnText(name) {
  const i = s.search(new RegExp('function ' + name + '\\('));
  if (i < 0) throw new Error('missing function ' + name);
  let d = 0, j = s.indexOf('{', i);
  for (; j < s.length; j++) { if (s[j] === '{') d++; else if (s[j] === '}' && --d === 0) break; }
  return s.slice(i, j + 1);
}
for (const f of files) {
  s = fs.readFileSync(f, 'utf8');
  const grab = re => { const m = re.exec(s); if (!m) throw new Error('missing in ' + f + ': ' + re); return m[0]; };
  const code = [/const CONN_UUID_RE ?= ?[^\n]+/, /const CONN_NAME_RE ?= ?[^\n;]+;?/, /function connIdOf\(p\) ?\{[^\n]+/, /function isConnPrefix\(p\) ?\{[^\n]+/,
    ].map(grab).join('\n') + '\n' + fnText('normPrefix');
  const { normPrefix, isConnPrefix } = new Function(code + '\nreturn {normPrefix,isConnPrefix};')();
  const U = '1a2b3c4d-5e6f-7890-abcd-ef1234567890';
  const cases = [['Revizto_Sydney_MCP', 'mcp__Revizto_Sydney_MCP__'], ['Revizto Sydney MCP', 'mcp__Revizto_Sydney_MCP__'],
    ['mcp__Revizto_Sydney_MCP__', 'mcp__Revizto_Sydney_MCP__'], ['mcp__Revizto_Sydney_MCP__list_licenses', 'mcp__Revizto_Sydney_MCP__'],
    [U, 'mcp__' + U + '__'],
    // Copilot (PR #18): a name that contains a uuid is that NAME, never the uuid inside it
    ['mcp__Revizto_' + U + '__list_accounts', 'mcp__Revizto_' + U + '__'], ['Revizto_' + U, 'mcp__Revizto_' + U + '__'],
    ['mcp__' + U + '__list_accounts', 'mcp__' + U + '__'], ['connector ' + U + ' (Sydney)', 'mcp__' + U + '__'], ['mcp__' + U.toUpperCase() + '__', null], ['', ''], ['a;rm -rf', ''], ['<b>x</b>', '']];
  for (const [i, want] of cases) { const got = normPrefix(i); const okk = want === null ? got.toLowerCase() === 'mcp__' + U + '__' : got === want;
    if (!okk) { bad++; console.log('FAIL', f.split('/').pop(), JSON.stringify(i), '->', JSON.stringify(got)); } }
  // Copilot (PR #18): on claude.ai the Add box reports success only for a connector the install named (the shim's
  // routes()); in Cowork (no routes()) it behaves as before. Run the build's own addUserConn against both bridges.
  {
    const fn = [fnText('addUserConn')];
    if (!fn) { bad++; console.log('FAIL addUserConn not found', f); }
    else {
      const add = (routes) => new Function('window', code + '\nvar CONFIG={connectors:[]},HOSTCFG={connectors:[]},CONNSTATE={},_connNames=null,_store=[];' +
        'function allConnectors(){return [];}function loadConns(){return _store;}function saveConns(a){_store=a;}' +
        'function loadUserConns(){return _store;}function saveUserConns(a){_store=a;}\n' + fn[0] + '\nreturn addUserConn;')(
        routes ? { RVZ_BRIDGE: { routes } } : {});
      const named = p => p.toLowerCase() === 'mcp__revizto_sydney_mcp__';
      const ca = add(named), cw = add(null);
      const r1 = ca('Revizto Sydney MCP'), r2 = ca('Revizto_Ireland_MCP'), r3 = cw('Revizto_Ireland_MCP');
      if (!(r1 && r1.ok === 'mcp__Revizto_Sydney_MCP__')) { bad++; console.log('FAIL claude.ai Add of an installed name', f, JSON.stringify(r1)); }
      if (!(r2 && r2.err && /re-run the install skill/.test(r2.err) && !r2.ok)) { bad++; console.log('FAIL claude.ai Add of an uninstalled name must refuse', f, JSON.stringify(r2)); }
      if (!(r3 && r3.ok === 'mcp__Revizto_Ireland_MCP__')) { bad++; console.log('FAIL Cowork Add (no routes) unchanged', f, JSON.stringify(r3)); }
    }
  }
  if (!isConnPrefix('mcp__Revizto_Sydney_MCP__') || !isConnPrefix('mcp__' + U + '__') || isConnPrefix('mcp__a b__')) { bad++; console.log('FAIL isConnPrefix', f); }
}
console.log(bad ? bad + ' FAILED' : 'add box: all passed on ' + files.length + ' builds'); process.exit(bad ? 1 : 0);
