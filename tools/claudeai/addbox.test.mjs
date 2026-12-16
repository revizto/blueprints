// The connection panel's Add box (normPrefix, isConnPrefix) in every Cowork and claude.ai build: a connector NAME, as
// Claude lists its tools (mcp__Revizto_Sydney_MCP__…) or typed with spaces, is accepted beside a uuid; junk is not.
// Fails on the 2.2.0 / 1.0.3 builds, which took a uuid only (2026-12-17).   node tools/claudeai/addbox.test.mjs
import fs from 'node:fs';
import { execSync } from "node:child_process";
const files = process.argv.length > 2 ? process.argv.slice(2) : (() => { const top = execSync("git rev-parse --show-toplevel", { encoding: "utf8" }).trim(); return execSync("git ls-files", { cwd: top, encoding: "utf8" }).split("\n").map(f => f && top + "/" + f); })().filter(f => /assets\/(dashboard|matrix|carbon|classification|issue-migrator)(-claudeai)?\.html$|starter\/parts\/conn-core\.js$/.test(f));
let bad = 0;
for (const f of files) {
  const s = fs.readFileSync(f, 'utf8');
  const grab = re => { const m = re.exec(s); if (!m) throw new Error('missing in ' + f + ': ' + re); return m[0]; };
  const code = [/const CONN_UUID_RE ?= ?[^\n]+/, /const CONN_NAME_RE ?= ?[^\n;]+;?/, /function connIdOf\(p\) ?\{[^\n]+/, /function isConnPrefix\(p\) ?\{[^\n]+/,
    /function normPrefix\((?:raw|s)\) ?\{[\s\S]*?\n(?:  return[^\n]+\n\}|  return[^\n]+\}\n?)/].map(grab).join('\n');
  const { normPrefix, isConnPrefix } = new Function(code + '\nreturn {normPrefix,isConnPrefix};')();
  const U = '1a2b3c4d-5e6f-7890-abcd-ef1234567890';
  const cases = [['Revizto_Sydney_MCP', 'mcp__Revizto_Sydney_MCP__'], ['Revizto Sydney MCP', 'mcp__Revizto_Sydney_MCP__'],
    ['mcp__Revizto_Sydney_MCP__', 'mcp__Revizto_Sydney_MCP__'], ['mcp__Revizto_Sydney_MCP__list_licenses', 'mcp__Revizto_Sydney_MCP__'],
    [U, 'mcp__' + U + '__'], ['mcp__' + U.toUpperCase() + '__', null], ['', ''], ['a;rm -rf', ''], ['<b>x</b>', '']];
  for (const [i, want] of cases) { const got = normPrefix(i); const okk = want === null ? got.toLowerCase() === 'mcp__' + U + '__' : got === want;
    if (!okk) { bad++; console.log('FAIL', f.split('/').pop(), JSON.stringify(i), '->', JSON.stringify(got)); } }
  if (!isConnPrefix('mcp__Revizto_Sydney_MCP__') || !isConnPrefix('mcp__' + U + '__') || isConnPrefix('mcp__a b__')) { bad++; console.log('FAIL isConnPrefix', f); }
}
console.log(bad ? bad + ' FAILED' : 'add box: all passed on ' + files.length + ' builds'); process.exit(bad ? 1 : 0);
