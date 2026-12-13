// The Issue Migrator's write boundary, exercised in a SHIPPED file, not by pattern (PR #16 review, Copilot High).
// Imported by tools/verify.mjs (gates write-guard and ca-write-guard, and their --selftest mutants) and by
// tools/write-gate.test.mjs (the same probe as a standalone CI step with a per-check listing).
//
// The connection layer (CONN_HOST, conn-standard core: no DOM by contract) and the page's write gate are cut from the
// file and run against a stub bridge that counts what reaches Revizto. Every refusal must leave zero calls:
//   W1 read-only on              W2 no approved run (no ticket)       W3 an approved run: exactly one call
//   W4 a ticket is used once     W5 a run approved on another connection   W6 a paused run
//   W7 an undeclared write       W8 a write outside the run's projects     W9 the run's source update (control)
//   W10 a write waiting for the shared cooldown when the run is paused    W11 the same, when Read-only comes on
//   W12 the run's lease taken by another tab (the page's real lease code, cut with the gate)
// BYPASSES puts each authorisation bypass back into a copy of the file; each must turn at least one check red.
// A check that cannot fail is not a check.
import vm from 'node:vm';

const PFX = 'mcp__' + ['1a2b3c4d', '5e6f', '7890', 'abcd', 'ef1234567890'].join('-') + '__';
const PFX2 = 'mcp__' + ['99999999', '1111', '2222', '3333', '444455556666'].join('-') + '__';
const ANCHOR = 'const CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/];';

export function appScript(html) { const a = html.lastIndexOf('<script>'), b = html.indexOf('</script>', a); return html.slice(a + 8, b); }
function between(src, from, to, what) {
  const i = src.indexOf(from); const j = i < 0 ? -1 : src.indexOf(to, i);
  if (i < 0 || j < 0) throw new Error('cannot find ' + what + ' in the shipped file (the code moved: re-anchor this test)');
  return src.slice(i, j);
}
function cutLine(src, start, what) {
  const i = src.indexOf(start); if (i < 0) throw new Error('cannot find ' + what);
  return src.slice(i, src.indexOf('\n', i) + 1);
}
export function boundary(src) {
  const core = between(src, 'const LS_NS', 'var CONN_CHROME_VERSION', 'the host and the connection core');
  const gate = between(src, 'const MG_WRITE_TOOLS', 'function verifyWrite', 'the write gate');
  const cp = cutLine(src, 'function currentPrefix()', 'currentPrefix');
  if (core.split(ANCHOR).length !== 2) throw new Error('the install marker is not in the cut exactly once');
  return core.replace(ANCHOR, 'const CONNECTORS=[{prefix:"' + PFX + '",env:"prod",origin:"current",name:"Revizto Sydney MCP"},' +
    '{prefix:"' + PFX2 + '",env:"prod",origin:"current",name:"Revizto Ireland MCP"}];') + '\n' + cp + gate;
}

export async function probe(code) {
  const calls = [];
  const bridge = { callMcpTool: async (fq, args) => { calls.push([fq, args]); return { structuredContent: { ok: true } }; } };
  const store = new Map();
  const ls = { getItem: k => store.has(k) ? store.get(k) : null, setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k),
    key: i => Array.from(store.keys())[i] || null, get length() { return store.size; } };
  const ns = (/const LS_NS = "([^"]+)";/.exec(code) || [])[1], tcs = (/tcsVersion:"([^"]+)"/.exec(code) || [])[1];
  if (!ns || !tcs) throw new Error('LS_NS or the Terms version is not in the cut');
  for (const p of [PFX, PFX2]) ls.setItem(ns + 'tcs@' + p, JSON.stringify({ v: tcs, name: 'harness', at: new Date().toISOString() }));
  ls.setItem(ns + 'ded', PFX);
  const sb = { console: { log() {}, warn() {}, error() {}, info() {} }, setTimeout, clearTimeout, setInterval, clearInterval, Promise, Date, Math, JSON,
    navigator: { userAgent: 'write-gate-test' }, localStorage: ls, cowork: bridge, RVZ_BRIDGE: bridge };
  sb.globalThis = sb; sb.window = sb;
  vm.createContext(sb);
  const glue = `
    function $id(){ return null; } function mgSyncRun(){} function renderDock(){} function persistJob(){}
    function pauseJob(){ if(JOB&&JOB.status==="running") JOB.status="paused"; }
    globalThis.__W={
      job:(o)=>{ JOB=Object.assign({id:"j1",conn:${JSON.stringify(PFX)},srcPrj:"S",tgtPrj:"T",status:"running"},o||{}); JOB_LOOP=true; mgPutLease(JOB.conn); },
      steal:()=>{ localStorage.setItem(leaseKey(JOB.conn),JSON.stringify({owner:"another-tab",until:Date.now()+60000})); },
      noJob:()=>{ JOB=null; JOB_LOOP=false; },
      ro:(v)=>mgSetReadOnly(v),
      gated:(t,a)=>mgGatedCall(t,a,{timeout:2000}),
      direct:(t,a)=>CONN_CORE.callOn(${JSON.stringify(PFX)},t,a,{timeout:2000}),
      arm:(t)=>{ MG_TICKET={tool:t,conn:JOB.conn,jobId:JOB.id}; },
      cool:(ms)=>{ _rlUntil=Date.now()+ms; },
      pause:()=>{ JOB.status="paused"; },
      ded:()=>CONN_CORE.state().dedconn
    };`;
  vm.runInContext(code + '\n' + glue, sb, { filename: 'write-boundary.js' });
  const W = sb.__W, out = [];
  const tryCall = async f => { const n = calls.length; let refused = false, err = null; try { await f(); } catch (e) { refused = true; err = e; } return { refused, sent: calls.length - n, err }; };
  /* the dispatch re-check (W10, W11) is a SECOND layer: W5 and W6 must be refused by the entry gate on its own */
  const atEntry = r => !!(r.err && r.err.atDispatch !== true);
  const ok = (c, m) => out.push([!!c, m]);
  ok(W.ded() === PFX, 'setup: the stub connection is dedicated and consented');
  let r;
  W.job(); r = await tryCall(() => W.gated('create_issue', { projectUuid: 'T', title: 'x' }));
  ok(r.refused && r.sent === 0, 'W1 read-only on: an approved run still writes nothing');
  W.ro(false); W.noJob(); r = await tryCall(() => W.direct('create_issue', { projectUuid: 'T', title: 'x' }));
  ok(r.refused && r.sent === 0, 'W2 read-only off, no approved run: a write is refused before the wire');
  W.job(); r = await tryCall(() => W.gated('create_issue', { projectUuid: 'T', title: 'x' }));
  ok(!r.refused && r.sent === 1 && calls[calls.length - 1][0] === PFX + 'create_issue', 'W3 an approved run on its own connection: exactly one create reaches Revizto');
  r = await tryCall(() => W.direct('create_issue', { projectUuid: 'T', title: 'x' }));
  ok(r.refused && r.sent === 0, 'W4 the ticket of that write cannot be used again');
  W.arm('create_issue'); const a1 = await tryCall(() => W.direct('create_issue', { projectUuid: 'T', title: 'x' }));
  const a2 = await tryCall(() => W.direct('create_issue', { projectUuid: 'T', title: 'x' }));
  ok(a1.sent === 1 && a2.refused && a2.sent === 0, 'W4 one ticket, one write: the second use is refused');
  W.job({ conn: PFX2 }); r = await tryCall(() => W.gated('create_issue', { projectUuid: 'T', title: 'x' }));
  ok(r.refused && r.sent === 0 && atEntry(r), 'W5 a run approved on another connection writes nothing on this one (refused at the entry gate)');
  W.job({ status: 'paused' }); r = await tryCall(() => W.gated('create_issue', { projectUuid: 'T', title: 'x' }));
  ok(r.refused && r.sent === 0 && atEntry(r), 'W6 a paused run writes nothing (refused at the entry gate)');
  W.job(); r = await tryCall(() => W.gated('delete_issue', { projectUuid: 'T' }));
  ok(r.refused && r.sent === 0, 'W7 an undeclared write is refused even inside an approved run');
  W.job(); r = await tryCall(() => W.gated('create_issue', { projectUuid: 'S', title: 'x' }));
  ok(r.refused && r.sent === 0, 'W8 a create outside the run\'s target is refused');
  W.job(); r = await tryCall(() => W.gated('update_issues', { projectUuid: 'S', issueUuids: ['u'] }));
  ok(!r.refused && r.sent === 1, 'W9 control: the run\'s update of its own source issue is sent once');
  W.job(); W.cool(120); r = await tryCall(() => { const p = W.gated('create_issue', { projectUuid: 'T', title: 'x' }); W.pause(); return p; });
  ok(r.refused && r.sent === 0 && !atEntry(r), 'W10 a create approved, then paused while it waits for the cooldown, never reaches Revizto');
  W.job(); W.cool(120); r = await tryCall(() => { const p = W.gated('create_issue', { projectUuid: 'T', title: 'x' }); W.ro(true); return p; });
  ok(r.refused && r.sent === 0 && !atEntry(r), 'W11 a create approved, then Read-only switched on while it waits, never reaches Revizto');
  W.ro(false); W.job(); W.steal(); r = await tryCall(() => W.gated('create_issue', { projectUuid: 'T', title: 'x' }));
  ok(r.refused && r.sent === 0, 'W12 a run whose lease another tab holds sends nothing');
  return out;
}

export const BYPASSES = [
  ['a gate that always opens', s => s.replace('if(!t||mgWritesOff()||!MG_WRITE_TOOLS[bare]) return false;', 'return true;')],
  ['a ticket that is not consumed', s => s.replace('const t=MG_TICKET; MG_TICKET=null;', 'const t=MG_TICKET;').replace('finally{ MG_TICKET=null; }', 'finally{}')],
  ['no connection check', s => s.replace('if(t.tool!==bare||t.conn!==pfx||pfx!==JOB.conn||pfx!==currentPrefix()) return false;', 'if(t.tool!==bare) return false;')],
  ['read-only ignored by the page', s => s.replace('function mgWritesOff(){ return MG_RO||', 'function mgWritesOff(){ return false&&MG_RO||')],
  ['the core\'s read-only floor skipped', s => s.replace('function readOnlyRefuses(tool, pfx) {', 'function readOnlyRefuses(tool, pfx) { return false;')],
  ['a paused run still writing', s => s.replace('if(!JOB||!JOB_LOOP||JOB.status!=="running") return false;', 'if(!JOB) return false;')],
  ['the project check removed', s => s.replace('if(!okPrj) return Promise.reject(', 'if(false) return Promise.reject(')],
  ['no re-check at dispatch', s => s.replace('writeDispatch: function (bare, pfx) {', 'writeDispatcX: function (bare, pfx) {')],
  ['no lease check at dispatch', s => s.replace('&&mgOwnLease(JOB.conn));', '&&true);')],
  ['the writeGate hook replaced with return true', s => s.replace('writeGate: function (bare, pfx) { return (typeof mgWriteGate === "function") ? mgWriteGate(bare, pfx) === true : false; }', 'writeGate: function (bare, pfx) { return true; }')],
  ['the writeDispatch hook replaced with return true', s => s.replace('writeDispatch: function (bare, pfx) { return (typeof mgWriteDispatch === "function") ? mgWriteDispatch(bare, pfx) === true : false; }', 'writeDispatch: function (bare, pfx) { return true; }')],
  ['the core\'s write gate always open', s => s.replace('function writeGateOpen(bare, pfx) {', 'function writeGateOpen(bare, pfx) { return true;')],
  ['the connection layer opened read-write', s => s.replace(/(const CONN_HOST = \{[^}]*?)readOnly: true,/, '$1readOnly: false,')],
];

// One shipped file: run every check, then (selftest) every bypass. Never throws: a cut that cannot be made is a failure.
export async function checkBuild(html) {
  let code;
  try { code = boundary(appScript(html)); } catch (e) { return { ok: false, checks: [[false, e.message]], code: null }; }
  let checks;
  try { checks = await probe(code); } catch (e) { checks = [[false, 'the probe threw: ' + e.message]]; }
  return { ok: checks.length > 0 && checks.every(c => c[0]), checks, code };
}
export async function bypassesTurnRed(code) {
  const out = [];
  for (const [name, mut] of BYPASSES) {
    const m = mut(code);
    if (m === code) { out.push([false, 'the bypass "' + name + '" no longer applies (the code moved: re-anchor it)']); continue; }
    let red = false; try { red = (await probe(m)).some(r => !r[0]); } catch (e) { red = true; }
    out.push([red, 'the bypass "' + name + '" turns a check red']);
  }
  return out;
}
