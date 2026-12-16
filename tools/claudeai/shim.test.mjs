// Runtime harness for the claude.ai shims: runs the shim (the first <script>) of each committed claude.ai build
// in a fake claude.ai host and checks the bridge the app relies on.   node tools/claudeai/shim.test.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { shimScript, carbonTools } from './port.mjs';
const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const ID = ['1a2b3c4d', '5e6f', '7890', 'abcd', 'ef1234567890'].join('-');      // the documented placeholder id
const OTHER = ['99999999', '1111', '2222', '3333', '444455556666'].join('-');
const results = [];
const ok = (n, c, d='') => { results.push([n, !!c]); console.log((c ? '  PASS  ' : '  FAIL  ') + n + (c ? '' : '  — ' + d)); };
async function run(product, file, table, tableDecl) {
  const src = fs.readFileSync(file, 'utf8');
  const shim = shimScript(src);
  const calls = [];
  const mcp = { callTool: async (server, tool, args) => { calls.push([server, tool, args]);
    if (tool === 'list_projects') { const e = new Error('nope'); e.code = 'not_granted'; throw e; }
    if (tool === 'list_licenses') { const e = new Error('not connected'); e.code = 'server_not_connected'; throw e; }
    if (tool === 'list_clash_tests' || tool === 'list_model_objects' || tool === 'list_issues') { const e = new Error('no answer in 30 s'); e.code = 'timeout'; throw e; }
    return { payload: { ok: true, tool } }; } };
  const sample = Object.assign(async (input, opts) => ({ text: 'ANSWER:' + JSON.stringify(input).length }), {});
  const body = { classList: { add(){} } };
  const win = { claude: { use: async n => n === 'mcp' ? mcp : n === 'sample' ? sample : n === 'downloads' ? { save: async () => {} } : null } };
  const id = ID;
  win.localStorage = { setItem(){}, removeItem(){}, getItem(){ return null; } };
  const fn = new Function('window', 'document', tableDecl + '\n' + shim + '\n;return window;');
  const w = fn(win, { body }, );
  await new Promise(r => setTimeout(r, 20));
  const B = w.RVZ_BRIDGE;
  const r1 = await B.callMcpTool('mcp__' + id + '__list_accounts', { a: 1 });
  ok(product + ': routes by the install name', calls[0] && calls[0][0] === 'Revizto Sydney MCP' && calls[0][1] === 'list_accounts', JSON.stringify(calls[0]));
  ok(product + ': result in the Cowork shape', r1 && r1.structuredContent && r1.structuredContent.ok === true, JSON.stringify(r1));
  const r2 = await B.callMcpTool('mcp__' + OTHER + '__list_accounts', {});
  ok(product + ': an unnamed connector is refused with the classified message', r2.isError && /Failed to parse SSE message .*run the install skill again/.test(r2.content[0].text), JSON.stringify(r2));
  const r3 = await B.callMcpTool('mcp__' + id + '__delete_everything', {});
  ok(product + ': an undeclared tool is refused before the platform', r3.isError && /Unknown tool/.test(r3.content[0].text));
  const r4 = await B.callMcpTool('mcp__' + id + '__list_licenses', {});
  ok(product + ': a connector the viewer has not connected is its own kind, never the removed-connector signature',
     r4.isError && /connector not connected for this viewer/.test(r4.content[0].text) && !/Failed to parse SSE/.test(r4.content[0].text), JSON.stringify(r4));
  let threw = '', r5 = null; try { r5 = await B.callMcpTool('mcp__' + id + '__list_projects', {}); } catch (e) { threw = e.message; }
  const CS = product === 'matrix' || product === 'carbon' || product === 'classification' || product === 'migrator';   // the Matrix's shim on conn-standard
  if (CS) ok(product + ': declined consent surfaces as no bridge', /not granted/.test(threw), threw);
  else ok(product + ': declined consent is the not-connected-for-you kind with the Permissions remedy, not a generic failure',
    !threw && r5 && r5.isError && /connector not connected for this viewer/.test(r5.content[0].text) && /Permissions menu/.test(r5.content[0].text), threw || JSON.stringify(r5));
  const r6 = await B.callMcpTool('mcp__' + id + (product === 'migrator' ? '__list_issues' : product === 'carbon' || product === 'classification' ? '__list_model_objects' : '__list_clash_tests'), {});
  // each product's own classifier: the Blueprint's mcpFailKind matches /timeout/i, the Matrix's /timeout|timed out|abort/i
  const TIMEOUT = CS ? /timeout|timed out|abort/i : /timeout/i;
  ok(product + ': a platform timeout is classified as a timeout by its own classifier', r6.isError && TIMEOUT.test(r6.content[0].text), JSON.stringify(r6));
  w.__calls = calls;
  return w;
}
const M = path.join(REPO, 'plugins/revizto-pi-matrix/skills/project-intelligence-matrix/assets/matrix-claudeai.html');
const Bp = path.join(REPO, 'mcp-blueprints/revizto-project-intelligence/skills/project-intelligence-dashboard/assets/dashboard-claudeai.html');
const entry = '{prefix:"mcp__' + ID + '__",name:"Revizto Sydney MCP"}';
await run('matrix', M, 'CONNECTORS', 'var CONNECTORS=[' + entry + '];');
const wb = await run('blueprint', Bp, 'CONFIG', 'var CONFIG={connectors:[' + entry + ']};');
// Carbon: the Matrix's shim on conn-standard, so the Matrix's branches
const C = path.join(REPO, 'mcp-blueprints/revizto-carbon/skills/project-intelligence-carbon/assets/carbon-claudeai.html');
await run('carbon', C, 'CONNECTORS', 'var CONNECTORS=[' + entry + '];');
// Classification: the Matrix's shim on conn-standard, as Carbon, so Carbon's branches
const F = path.join(REPO, 'mcp-blueprints/revizto-classification/skills/project-intelligence-classification/assets/classification-claudeai.html');
await run('classification', F, 'CONNECTORS', 'var CONNECTORS=[' + entry + '];');
// Issue Migrator: the Matrix's shim on conn-standard, as Carbon (so the common checks above apply to it, consent and
// timeout included), and the one product whose shim declares write tools. Its write checks run on WRITES, not reads
// (PR #16 review, Copilot Medium): each declared write reaches the platform exactly once by the install name, also when
// the platform times out, rate-limits, errors or the viewer declines consent (the shim never retries a write: an
// uncertain create is the app's to reconcile, by tag, never the shim's to re-send); every other write-shaped tool on
// the Revizto surface is refused before the platform; and the shim's write list is exactly the build's own. Then each
// way a shim could break that is put back into a copy of the shim, and must turn at least one check red.
{
  const G = path.join(REPO, 'mcp-blueprints/revizto-issue-migrator/skills/project-intelligence-issue-migrator/assets/issue-migrator-claudeai.html');
  const GC = path.join(REPO, 'mcp-blueprints/revizto-issue-migrator/skills/project-intelligence-issue-migrator/assets/issue-migrator.html');
  await run('migrator', G, 'CONNECTORS', 'var CONNECTORS=[' + entry + '];');
  const WRITE = /(^|_)(update|create|delete|add|remove|set|edit|close|invite|toggle|restore|reorder|change)(_|$)/;
  const buildWrites = carbonTools(fs.readFileSync(GC, 'utf8')).filter(t => WRITE.test(t)).sort();
  // every write-shaped tool the Revizto MCP servers expose, besides the two the migrator declares
  const UNDECLARED = ['delete_issue', 'close_issues', 'add_issue_comment', 'change_issue_assignee', 'add_issue_statuses',
    'add_issue_types', 'update_issue_statuses', 'update_issue_types', 'delete_issue_status', 'delete_issue_type',
    'restore_issue_status', 'restore_issue_type', 'add_workflows', 'update_workflows', 'delete_workflow', 'restore_workflow',
    'add_statuses_to_workflow', 'remove_status_from_workflow', 'reorder_workflow_statuses', 'invite_to_project',
    'remove_from_project', 'set_project_role', 'add_member_to_license', 'remove_from_license', 'set_license_role',
    'invite_account_member', 'edit_account_members', 'remove_account_members', 'create_account_auth_method',
    'update_account_auth_method', 'delete_account_auth_method', 'toggle_account_auth_method'];
  async function migratorWrites(shim) {
    const out = [], chk = (n, c, d = '') => out.push([n, !!c, d]);
    const calls = [], behave = {};
    const mcp = { callTool: async (server, tool, args) => { calls.push([server, tool, args]);
      const b = behave[tool]; if (b) { const e = new Error(b.msg); e.code = b.code; throw e; }
      return { payload: { ok: true, tool } }; } };
    const win = { claude: { use: async n => n === 'mcp' ? mcp : n === 'downloads' ? { save: async () => {} } : null },
      localStorage: { setItem(){}, removeItem(){}, getItem(){ return null; } } };
    let w;
    try { w = new Function('window', 'document', 'var CONNECTORS=[' + entry + '];\n' + shim + '\n;return window;')(win, { body: { classList: { add(){} } } }); }
    catch (e) { return [['migrator: the shim runs', false, e.message]]; }
    await new Promise(r => setTimeout(r, 20));
    const B = w.RVZ_BRIDGE;
    if (!B || typeof B.callMcpTool !== 'function') return [['migrator: the shim exposes the bridge', false, typeof B]];
    const fq = (t, id = ID) => 'mcp__' + id + '__' + t;
    const sent = async (t, args, id) => { const n = calls.length; let r = null, threw = '';
      try { r = await B.callMcpTool(fq(t, id), args); } catch (e) { threw = e.message; }
      return { r, threw, n: calls.slice(n).filter(c => c[1] === t).length, last: calls[calls.length - 1] }; };
    let x = await sent('create_issue', { projectUuid: 'T', title: 'x' });
    chk('migrator: create_issue is forwarded exactly once, by the install name', x.r && !x.r.isError && x.n === 1 && x.last[0] === 'Revizto Sydney MCP', JSON.stringify(x));
    x = await sent('update_issues', { projectUuid: 'T', issueUuids: ['u'] });
    chk('migrator: update_issues is forwarded exactly once', x.r && !x.r.isError && x.n === 1, JSON.stringify(x));
    behave.create_issue = { code: 'timeout', msg: 'no answer in 60 s' };
    x = await sent('create_issue', { projectUuid: 'T', title: 'x' });
    chk('migrator: a create the platform times out is sent once, never retried by the shim, and classified as a timeout',
      x.n === 1 && x.r && x.r.isError && /timeout|timed out|abort/i.test(x.r.content[0].text), JSON.stringify(x));
    behave.update_issues = { code: 'rate_limited', msg: 'slow down' };
    x = await sent('update_issues', { projectUuid: 'T', issueUuids: ['u'] });
    chk('migrator: a rate-limited update is sent once and reported as a 429, never retried by the shim',
      x.n === 1 && x.r && x.r.isError && /rate limit \(429\)/.test(x.r.content[0].text), JSON.stringify(x));
    behave.create_issue = { code: 'tool_error', msg: 'Project is frozen' };
    x = await sent('create_issue', { projectUuid: 'T', title: 'x' });
    chk('migrator: a create the server refuses is sent once and keeps the server\'s words',
      x.n === 1 && x.r && x.r.isError && /Project is frozen/.test(x.r.content[0].text), JSON.stringify(x));
    behave.create_issue = { code: 'not_granted', msg: 'declined' };
    x = await sent('create_issue', { projectUuid: 'T', title: 'x' });
    chk('migrator: a create the viewer declines consent for surfaces as no bridge and is not retried',
      x.n === 1 && /not granted/.test(x.threw), JSON.stringify(x));
    delete behave.create_issue; delete behave.update_issues;
    x = await sent('create_issue', { projectUuid: 'T', title: 'x' }, OTHER);
    chk('migrator: a declared write on a connector the install did not name never leaves', x.n === 0 && x.r && x.r.isError, JSON.stringify(x));
    const leaked = [];
    for (const t of UNDECLARED) { const y = await sent(t, { projectUuid: 'T' });
      if (!(y.n === 0 && y.r && y.r.isError && /Unknown tool/.test(y.r.content[0].text))) leaked.push(t); }
    chk('migrator: each of the ' + UNDECLARED.length + ' undeclared write tools on the Revizto surface is refused before the platform', leaked.length === 0, leaked.join(', '));
    const tl = (/var TOOLS = \{([^}]*)\};/.exec(shim) || [])[1] || '';
    const shimWrites = tl.split(',').map(z => z.split(':')[0].trim()).filter(t => WRITE.test(t)).sort();
    chk('migrator: the shim declares exactly the build\'s own writes (' + buildWrites.join(', ') + ')',
      buildWrites.length === 2 && JSON.stringify(shimWrites) === JSON.stringify(buildWrites), 'shim: ' + shimWrites.join(','));
    return out;
  }
  const mshim = shimScript(fs.readFileSync(G, 'utf8'));
  const base = await migratorWrites(mshim);
  base.forEach(([n, c, d]) => ok(n, c, d));
  if (base.every(r => r[1])) {
    const CALL = 'return mcp.callTool(server, tool, args || {}).then(toResult, fromError);';
    const SHIM_MUTANTS = [
      ['a write the shim retries after an error', s => s.replace(CALL, 'return mcp.callTool(server, tool, args || {}).then(toResult, function(){ return mcp.callTool(server, tool, args || {}).then(toResult, fromError); });')],
      ['a write the shim sends twice', s => s.replace(CALL, 'mcp.callTool(server, tool, args || {}).catch(function(){}); ' + CALL)],
      ['an undeclared write added to the shim\'s list', s => s.replace('var TOOLS = {', 'var TOOLS = {delete_issue:1,')],
      ['the declared-tool check removed', s => s.replace('if(!TOOLS[tool]) return', 'if(false) return')],
      ['the install-name check removed', s => s.replace('if(!pfx) return Promise.resolve(', 'if(!pfx) { pfx = "mcp__" + m[1].toLowerCase() + "__"; names[pfx] = "Revizto Sydney MCP"; } if(false) return Promise.resolve(')],
      ['a declined consent turned into an ordinary error', s => s.replace('throw new Error("No MCP bridge: connector access was not granted', 'return errResult("No MCP bridge: connector access was not granted')],
    ];
    for (const [name, fn] of SHIM_MUTANTS) {
      const m = fn(mshim);
      if (m === mshim) { ok('migrator self-test: the mutant "' + name + '" applies to the shim', false, 'the shim moved: re-anchor it'); continue; }
      const red = (await migratorWrites(m)).some(r => !r[1]);
      ok('migrator self-test: "' + name + '" turns a write check red', red);
    }
  }
}
// Connector-name hosts (2026-12-17). Claude now lists a connector's tools as mcp__<Connector_Name>__<tool>
// (e.g. mcp__Revizto_Sydney_MCP__list_accounts), with no uuid anywhere, and the install skill writes that prefix.
// Each shim must route such a prefix by its install name, keep refusing an unnamed one, and still route a uuid
// prefix beside it. Then the old uuid-only routing is put back into a copy of each shim and must turn a check red.
{
  const NAME = 'mcp__Revizto_Sydney_MCP__', NAME2 = 'mcp__Revizto_Ireland_MCP__';
  async function names(shim, tableVar) {
    const out = [], chk = (n, c, d = '') => out.push([n, !!c, d]);
    const calls = [];
    const mcp = { callTool: async (server, tool, args) => { calls.push([server, tool, args]); return { payload: { ok: true, tool } }; } };
    const win = { claude: { use: async n => n === 'mcp' ? mcp : n === 'sample' ? (async () => ({ text: '' })) : n === 'downloads' ? { save: async () => {} } : null },
      localStorage: { setItem(){}, removeItem(){}, getItem(){ return null; } } };
    const tbl = '[{prefix:"' + NAME + '",name:"Revizto Sydney MCP"},{prefix:"mcp__' + ID + '__",name:"Revizto Ireland MCP"}]';
    const decl = tableVar === 'CONFIG' ? 'var CONFIG={connectors:' + tbl + '};' : 'var CONNECTORS=' + tbl + ';';
    let w; try { w = new Function('window', 'document', decl + '\n' + shim + '\n;return window;')(win, { body: { classList: { add(){} } } }); }
    catch (e) { return [['the shim runs', false, e.message]]; }
    await new Promise(r => setTimeout(r, 20));
    const B = w.RVZ_BRIDGE;
    let r = await B.callMcpTool(NAME + 'list_accounts', {});
    chk('a name-shaped prefix routes by its install name and the full tool name', !r.isError && calls[0] && calls[0][0] === 'Revizto Sydney MCP' && calls[0][1] === 'list_accounts', JSON.stringify([r, calls[0]]));
    r = await B.callMcpTool('mcp__' + ID + '__list_projects', {});
    chk('a uuid prefix beside it still routes by its own name', !r.isError && calls[1] && calls[1][0] === 'Revizto Ireland MCP' && calls[1][1] === 'list_projects', JSON.stringify([r, calls[1]]));
    const n = calls.length; r = await B.callMcpTool(NAME2 + 'list_accounts', {});
    chk('a name-shaped prefix the install did not name is refused with the classified message, never sent',
      calls.length === n && r.isError && /Failed to parse SSE message \(connector Revizto_Ireland_MCP has no connector name/.test(r.content[0].text), JSON.stringify(r));
    r = await B.callMcpTool(NAME + 'delete_everything', {});
    chk('an undeclared tool on a name-shaped prefix is refused before the platform', calls.length === n && r.isError && /Unknown tool/.test(r.content[0].text), JSON.stringify(r));
    chk('routes() names exactly the installed prefixes, uuid or name, any case',
      B.routes && B.routes(NAME) && B.routes(NAME.toUpperCase()) && B.routes('mcp__' + ID + '__') && !B.routes(NAME2) && !B.routes(''), typeof B.routes);
    r = await B.callMcpTool('list_accounts', {});
    chk('a bare tool name is still an unknown tool', calls.length === n && r.isError && /Unknown tool/.test(r.content[0].text), JSON.stringify(r));
    return out;
  }
  const UUID_ONLY = [
    ['names keyed by uuid only', s => s.replace('if(ID_PFX.test(p) && c.name)', 'if(/^mcp__[0-9a-f-]{36}__$/i.test(p) && c.name)')],
    ['calls parsed by uuid only', s => s.replace('var m = /^mcp__([A-Za-z0-9]+(?:[_-][A-Za-z0-9]+)*)__(.+)$/.exec(f);', 'var m = /^mcp__([0-9a-f-]{36})__(.+)$/i.exec(f); if(!m) pfx = "";')],
  ];
  const PRODUCTS = [['matrix', M, 'CONNECTORS'], ['blueprint', Bp, 'CONFIG'], ['carbon', C, 'CONNECTORS'], ['classification', F, 'CONNECTORS'],
    ['migrator', path.join(REPO, 'mcp-blueprints/revizto-issue-migrator/skills/project-intelligence-issue-migrator/assets/issue-migrator-claudeai.html'), 'CONNECTORS']];
  for (const [product, file, tv] of PRODUCTS) {
    const shim = shimScript(fs.readFileSync(file, 'utf8'));
    const base = await names(shim, tv);
    base.forEach(([n, c, d]) => ok(product + ': ' + n, c, d));
    if (!base.every(r => r[1])) continue;
    for (const [name, fn] of UUID_ONLY) {
      const m = fn(shim);
      if (m === shim) { ok(product + ' self-test: the mutant "' + name + '" applies to the shim', false, 'the shim moved: re-anchor it'); continue; }
      ok(product + ' self-test: "' + name + '" turns a connector-name check red', (await names(m, tv)).some(r => !r[1]));
    }
  }
}
const a = await wb.RVZ_BRIDGE.askClaude('SYS', [{ request: 'q' }]);
ok('blueprint: askClaude answers through sample', typeof a === 'string' && /^ANSWER:\d+$/.test(a), JSON.stringify(a));
// a viewer whose mcp capability resolves null: the Blueprint withdraws the bridge and shows its no-bridge state
{
  const src = fs.readFileSync(Bp, 'utf8'); const shim = shimScript(src);
  let nb = 0; const win = { claude: { use: async () => null }, localStorage: { setItem(){}, removeItem(){}, getItem(){ return null; } } };
  const w = new Function('window', 'document', 'noBridgeState', 'var CONFIG={connectors:[]};\n' + shim + '\n;return window;')(win, { body: { classList: { add(){} } } }, () => { nb++; });
  await new Promise(r => setTimeout(r, 30));
  ok('blueprint: no mcp -> bridge withdrawn and no-bridge state shown', !w.RVZ_BRIDGE.callMcpTool && nb === 1, 'callMcpTool ' + typeof w.RVZ_BRIDGE.callMcpTool + ', noBridgeState x' + nb);
}
const fails = results.filter(r => !r[1]).length; console.log(fails ? fails + ' FAILED' : 'all ' + results.length + ' passed'); process.exit(fails ? 1 : 0);
