#!/usr/bin/env node
/**
 * Project-list read tests.   node tools/projects/list-projects.test.mjs <asset.html> [<asset.html> ...]
 *
 * The Revizto MCP server checks its own list_projects output against a declared schema and can refuse a whole page
 * ("Invalid structured output for tool 'list_projects': Property '/entities/N/...' ..."). Every item that lists
 * projects reads around that refusal. This file runs that read, from the shipped page, against a scripted server:
 *
 *   P15  a refused EXTRA (today `revision`) is dropped for that connection and the page re-read; never asked twice
 *   P16  a refused COMPACT field (today `owner`) is isolated: tens, then single rows; a row that fails alone is COUNTED
 *   C6   `count` is the page length on some regions and the grand total on others; neither may end the list early
 *   P17  isolation is bounded; past the limit the read says it is incomplete and keeps reading full pages
 *   E    a refusal that names no row is a failure, never an empty licence
 *   UI   prjEmptyCopy, the one writer of every empty state: an incomplete read is never told as "no projects"
 *   W    every place the page writes an empty state calls prjEmptyCopy with the read's unreadable count and limit flag
 *   R    Re-check asks for every refused extra again (prjExtrasReset, and every Re-check path calls it)
 *   S    the connection core's reset is not shadowed by a same-named function elsewhere in the page
 *   L    no picker branch still writes a hard-coded empty-state label of its own
 *   Q    every Re-check path reads the selected licence's projects again after its sweep (projectsRecheck, or the
 *        Blueprint's single-flight refresh): clearing the refused extras alone changes nothing on screen
 *
 * No dependencies and no DOM: the functions are cut out of the page by name (the end of each is found by asking the
 * JavaScript parser, so strings, regexes and comments cannot confuse it) and run in this process. Every check is then
 * re-run against a mutant of the page that reintroduces the defect it guards; a mutant that stays green, or whose
 * anchor is missing, fails the run. A check that cannot fail is not a check.
 */
import fs from 'fs';
import vm from 'vm';

const PFX = 'mcp__test__';
const refuse = (n, field) => "Invalid structured output for tool 'list_projects': Property '/entities/" + n + '/' + field +
  "/uuid': Value does not match the required format: `uuid`.";
const ENVELOPE = "Invalid structured output for tool 'list_projects': Property '/count': Value does not match the required format: `integer`.";
const rows = (n, from = 0) => Array.from({ length: n }, (_, i) => ({ uuid: 'p' + (from + i), title: 'Project ' + (from + i), archived: false, frozen: false }));

/* ---- cut a declaration out of the page ------------------------------------------------------------------------ */
function compiles(src) { try { new vm.Script(src); return true; } catch (_) { return false; } }
function cut(src, name, kind) {
  const re = kind === 'fn' ? new RegExp('(?:async\\s+)?function\\s+' + name + '\\s*\\(', 'g') : new RegExp('const\\s+' + name + '\\s*=', 'g');
  const at = [...src.matchAll(re)].map(m => m.index);
  if (at.length !== 1) return { err: name + ': ' + (at.length ? at.length + ' definitions' : 'not found') };
  const i = at[0], close = kind === 'fn' ? '}' : ';';
  for (let j = src.indexOf(close, i); j > 0; j = src.indexOf(close, j + 1)) {
    const t = src.slice(i, j + 1);
    if (compiles(t)) return { text: t };
    if (j - i > 60000) break;
  }
  return { err: name + ': no end found' };
}
const PARTS = [['SCHEMA_RE', 'const'], ['MCP_PAGE_MAX', 'const'], ['PRJ_PAGE_CAP', 'const'], ['PRJ_ISOLATE_MAX', 'const'],
  ['PRJ_EXTRA_OFF', 'const'], ['isSchemaRejection', 'fn'], ['schemaPointers', 'fn', true], ['schemaRowFields', 'fn'],
  ['localErr', 'fn', true], ['prjExtrasOff', 'fn', true], ['prjExtrasReset', 'fn'], ['listProjectsAll', 'fn'], ['prjEmptyCopy', 'fn']];
function load(src) {
  const body = []; for (const [n, k, optional] of PARTS) { const c = cut(src, n, k);
    if (c.err) { if (optional && /not found/.test(c.err)) continue; throw new Error('cannot cut ' + c.err); } body.push(c.text); }
  const mk = new Function('call', 'callOn', 'console', 'let reqSeq = 0;\n' + body.join('\n') +
    '\nreturn { listProjectsAll, prjEmptyCopy, prjExtrasReset, PRJ_ISOLATE_MAX };');
  return server => {
    const calls = [];
    const send = (tool, a) => { calls.push({ tool, a: JSON.parse(JSON.stringify(a || {})) });
      try { return Promise.resolve(server(a || {})); } catch (e) { return Promise.reject(e); } };
    const api = mk((name, a) => send(name.slice(PFX.length), a), (pfx, tool, a) => send(tool, a), { warn() {}, log() {} });
    return Object.assign(api, { calls });
  };
}

/* ---- scripted servers ----------------------------------------------------------------------------------------- */
const fail = m => { throw Object.assign(new Error(m), { mcpMsg: m }); };
function server({ n, bad = () => false, revision = false, pageCount = false, envelope = false }) {
  return a => {
    if (envelope) fail(ENVELOPE);
    if (revision && (a.include || []).includes('revision')) fail(refuse(0, 'revision'));
    const lim = a.limit || 100, start = lim * (a.page || 0), end = Math.min(n, start + lim);
    for (let i = start; i < end; i++) if (bad(i)) fail(refuse(i - start, 'owner'));
    const page = rows(Math.max(0, end - start), start);
    return { entities: page, count: pageCount ? page.length : n };
  };
}

/* ---- checks: [name, run(api-factory) -> true | reason, mutant(src) -> src] ------------------------------------- */
const sub = (re, to) => s => s.replace(re, to);
const CHECKS = [
  ['P15 a refused extra is dropped and the page re-read; the connection never asks for it again',
    async mk => { const api = mk(server({ n: 25, revision: true }));
      const a = await api.listProjectsAll(PFX, 'L', null), b = await api.listProjectsAll(PFX, 'L', null);
      const asked = api.calls.filter(c => (c.a.include || []).includes('revision')).length;
      if (a.arr.length !== 25 || b.arr.length !== 25) return 'listed ' + a.arr.length + ' then ' + b.arr.length + ' of 25';
      if (asked !== 1) return 'revision asked ' + asked + ' times (want 1: the refused call)';
      return (a.droppedExtras || []).includes('revision') ? true : 'droppedExtras ' + JSON.stringify(a.droppedExtras); },
    sub(/if\s*\(\s*!hit\.length\s*\)\s*throw e;/, 'throw e;')],
  ['P16 one refused row is isolated and counted; the other 24 list (count = grand total)',
    async mk => { const r = await mk(server({ n: 25, bad: i => i === 13 })).listProjectsAll(PFX, 'L', null);
      return r.arr.length === 24 && r.unreadable === 1 && JSON.stringify(r.unreadableAt) === '[13]' && !r.isolationCapped ? true
        : JSON.stringify({ listed: r.arr.length, unreadable: r.unreadable, at: r.unreadableAt, capped: r.isolationCapped }); },
    sub(/unreadableAt\.push\(idx\);/, '')],
  ['C6 with count = the PAGE LENGTH, the projects after an unreadable one still list',
    async mk => { const r = await mk(server({ n: 25, bad: i => i === 13, pageCount: true })).listProjectsAll(PFX, 'L', null);
      return r.arr.length === 24 && r.unreadable === 1 ? true : JSON.stringify({ listed: r.arr.length, unreadable: r.unreadable }); },
    sub(/unreadableAt\.push\(idx\);/, 'unreadableAt.push(idx);if(total!=null&&idx>=total-1)return {rows:rows,short:true};')],
  ['P16 a page refused on a compact field is isolated, never failed whole',
    async mk => { try { const r = await mk(server({ n: 25, bad: i => i === 13 })).listProjectsAll(PFX, 'L', null);
      return r.arr.length === 24 ? true : 'listed ' + r.arr.length; } catch (e) { return 'threw: ' + e.message.slice(0, 80); } },
    sub(/if\s*\(\s*!isRowSchema\(e\)\s*\)\s*throw e;(\s*)const iso/, 'throw e;$1const iso')],
  ['P17 isolation is bounded; past the limit the read says it is incomplete',
    async mk => { const api = mk(server({ n: 250, bad: i => i < 200 && i % 2 === 0 }));
      const r = await api.listProjectsAll(PFX, 'L', null);
      if (!r.isolationCapped || !r.truncated) return JSON.stringify({ capped: r.isolationCapped, truncated: r.truncated });
      return api.calls.length <= api.PRJ_ISOLATE_MAX + 10 ? true : api.calls.length + ' calls'; },
    sub(/PRJ_ISOLATE_MAX\s*=\s*60/, 'PRJ_ISOLATE_MAX = 100000')],
  ['P17 a capped page is not the end of the list: later full pages are still read',
    async mk => { const r = await mk(server({ n: 250, bad: i => i < 200 && i % 2 === 0 })).listProjectsAll(PFX, 'L', null);
      return r.arr.some(p => p.uuid === 'p249') ? true : 'p200-p249 never read (' + r.arr.length + ' listed)'; },
    sub(/short\s*=\s*iso\.short/, 'short = true')],
  ['E a refusal that names no row fails the read, never an empty licence',
    async mk => { try { const r = await mk(server({ n: 25, envelope: true })).listProjectsAll(PFX, 'L', null);
      return 'returned ' + r.arr.length + ' projects, ' + r.unreadable + ' unreadable'; } catch (e) { return /Invalid structured output/.test(e.mcpMsg || e.message) ? true : 'threw ' + e.message; } },
    sub(/function isRowSchema\(e\)\s*\{/, 'function isRowSchema(e){return true;')],
  ['UI stopped at the limit with nothing readable: label and head say so, the note says not every project was checked',
    async mk => { const c = mk(() => ({})).prjEmptyCopy({ capped: true });
      if (/No projects in this licence/.test(c.label + c.head)) return 'reads as empty: ' + c.label + ' / ' + c.head;
      return /before the limit/.test(c.label) && /found before the check limit/.test(c.head) && c.notes.some(t => /Not every project in this licence could be checked/.test(t)) ? true : JSON.stringify(c); },
    sub(/if\s*\(\s*cap\s*\)\s*notes\.push\(/, 'if(false)notes.push(')],
  ['UI the picker label for a capped empty read is never the unreadable or empty label',
    async mk => { const c = mk(() => ({})).prjEmptyCopy({ capped: true, unreadable: 4 });
      return c.label === 'No readable projects found before the limit' ? true : 'label ' + c.label; },
    sub(/cap\s*\?\s*"No readable projects found before the limit"\s*:/, 'false?"":')],
  ['UI unreadable projects are counted, with the cause',
    async mk => { const c = mk(() => ({})).prjEmptyCopy({ unreadable: 2 });
      return c.label === 'No readable projects' && c.notes.some(t => /^2 projects in this licence can.t be read .* server fault/.test(t)) ? true : JSON.stringify(c); },
    sub(/if\s*\(\s*u\s*\)\s*notes\.push\(/, 'if(false)notes.push(')],
  ['UI an archived-only result keeps the unreadable and incomplete-read notes',
    async mk => { const c = mk(() => ({})).prjEmptyCopy({ archived: 3, unreadable: 1, capped: true });
      return /archived/i.test(c.label) && c.notes.length === 3 && /^3 archived or frozen projects/.test(c.notes[0]) ? true : JSON.stringify(c); },
    sub(/if\s*\(\s*a\s*\)\s*notes\.push\(/, 'if(false)notes.push(')],
  ['UI a licence that really has no projects says exactly that',
    async mk => { const c = mk(() => ({})).prjEmptyCopy({});
      return c.label === 'No projects in this licence' && c.head === 'No projects in this licence' && !c.notes.length ? true : JSON.stringify(c); },
    sub(/\(u\s*\?\s*"No readable projects"\s*:\s*"No projects in this licence"\)/, '"No readable projects"')],
];

/* W reads the page text: the function above is only as good as its callers' arguments */
CHECKS.push(['W every call of prjEmptyCopy passes the read\'s unreadable count and its limit flag',
  async (mk, src) => { const calls = [...src.matchAll(/prjEmptyCopy\s*\(\s*\{([^}]*)\}/g)].map(m => m[1]);
    if (!calls.length) return 'no call of prjEmptyCopy({...}) in the page';
    const bad = calls.filter(a => !/\bunreadable\s*:/.test(a) || !/\bcapped\s*:/.test(a));
    return bad.length ? bad.length + ' of ' + calls.length + ' calls omit unreadable or capped: ' + bad[0].slice(0, 80) : true; },
  sub(/(prjEmptyCopy\s*\(\s*\{[^}]*?)capped\s*:\s*[^,}]+,?/, '$1')]);

CHECKS.push(['R Re-check asks again: after prjExtrasReset the refused extra is requested once more',
  async mk => { const api = mk(server({ n: 25, revision: true }));
    await api.listProjectsAll(PFX, 'L', null); api.prjExtrasReset(); const b = await api.listProjectsAll(PFX, 'L', null);
    const asked = api.calls.filter(c => (c.a.include || []).includes('revision')).length;
    return asked === 2 && b.arr.length === 25 && (b.droppedExtras || []).includes('revision') ? true : 'revision asked ' + asked + ' times (want 2: once per load around the reset)'; },
  sub(/function prjExtrasReset\s*\(\s*\)\s*\{/, 'function prjExtrasReset(){return;')]);
CHECKS.push(['R every Re-check path (each call of connGoneReset) resets the refused extras with it',
  async (mk, src) => { const at = [...src.matchAll(/(?<!function\s)\b(?:c\.)?connGoneReset\(\)/g)].map(m => m.index);
    if (!at.length) return 'no Re-check path calls connGoneReset()';
    const bad = at.filter(i => !/prjExtrasReset\(\)/.test(src.slice(Math.max(0, i - 200), i + 300)));
    return bad.length ? bad.length + ' of ' + at.length + ' Re-check paths leave refused extras off: …' + src.slice(Math.max(0, bad[0] - 80), bad[0] + 40).replace(/\s+/g, ' ') : true; },
  sub(/(?:c\.)?prjExtrasReset\(\);\s*(?:\/\*[^*]*\*\/)?(?=\s*(?:if\s*\(typeof connGoneReset[^)]*\))?(?:c\.)?connGoneReset\(\))/, '')]);
CHECKS.push(['S the connection reset and its helpers are each declared once (a later same-named function would shadow them)',
  async (mk, src) => { const n = k => [...src.matchAll(new RegExp('(?:^|[^.\\w$])function\\s+' + k + '\\s*\\(', 'g'))].length;
    const over = ['resetCache', 'connGoneReset', 'prjExtrasReset', 'listProjectsAll', 'prjEmptyCopy'].filter(k => n(k) > 1);
    return over.length ? 'declared more than once: ' + over.join(', ') : true; },
  sub(/function prjEmptyCopy\s*\(/, 'function resetCache(){}\nfunction resetCache(){ CACHE={}; }\nfunction prjEmptyCopy(')]);
CHECKS.push(['L no picker branch writes its own empty-state label (they all go through prjEmptyCopy)',
  async (mk, src) => { const legacy = [/<option value=''>No projects in this licence/, /No active projects — tick Include archived<\/option>/, /"That licence has " \+ all\.length/];
    const hit = legacy.filter(r => r.test(src));
    return hit.length ? 'hard-coded empty state still in the page: ' + hit.map(String).join(' | ') : true; },
  sub(/function prjEmptyCopy\s*\(/, 'var __legacyPicker = "<option value=\'\'>No projects in this licence</option>";\nfunction prjEmptyCopy(')]);

const RECHECK_RELOAD = /(?:c\.|CONN_CORE\.)?projectsRecheck\(\)|\brefresh\(\)/;
CHECKS.push(['Q every Re-check path reads the licence\'s projects again after its sweep',
  async (mk, src) => { const at = [...src.matchAll(/Re-checking…/g)].map(m => m.index);
    if (!at.length) return 'no Re-check path ("Re-checking…") in the page';
    const bad = at.filter(i => !RECHECK_RELOAD.test(src.slice(i, i + 900)));
    return bad.length ? bad.length + ' of ' + at.length + ' Re-check paths never read the projects again: …' + src.slice(bad[0], bad[0] + 160).replace(/\s+/g, ' ') : true; },
  s => { const i = s.indexOf('Re-checking…'); if (i < 0) return s; const seg = s.slice(i, i + 900);
    return s.slice(0, i) + seg.replace(new RegExp(RECHECK_RELOAD.source, 'g'), 'void 0') + s.slice(i + 900); }]);

async function run(src) {
  let mk = null, loadErr = ''; try { mk = load(src); } catch (e) { loadErr = 'load: ' + e.message; }
  const out = [];   /* the page-text checks (W, R wiring, S, L) still run when a function cannot be cut out */
  for (const [, check] of CHECKS) { let r; try { r = await check(mk, src); } catch (e) { r = mk ? 'threw: ' + (e && e.message) : loadErr; } out.push(r); }
  return out;
}

const files = process.argv.slice(2);
if (!files.length) { console.log('usage: node tools/projects/list-projects.test.mjs <asset.html> [...]'); process.exit(2); }
let bad = 0;
for (const f of files) {
  const src = fs.readFileSync(f, 'utf8'); const name = f.split('/').pop();
  const before = bad;
  const res = await run(src);
  res.forEach((r, i) => { if (r === true) console.log('  PASS  ' + name + ' · ' + CHECKS[i][0]); else { bad++; console.log('  FAIL  ' + name + ' · ' + CHECKS[i][0] + '\n        ' + r); } });
  for (let i = 0; i < CHECKS.length; i++) {
    const m = CHECKS[i][2](src);
    if (m === src) { bad++; console.log('  FAIL  ' + name + ' · self-test: the mutant for "' + CHECKS[i][0] + '" no longer applies — the code moved'); continue; }
    const r = (await run(m))[i];
    if (r === true) { bad++; console.log('  FAIL  ' + name + ' · self-test: "' + CHECKS[i][0] + '" stays green on the defect it guards'); }
  }
  if (bad === before) console.log('  ' + name + ': ' + CHECKS.length + ' checks, each proven to fail on its defect');
}
console.log(bad ? '\nPROJECT READ: FAIL (' + bad + ')' : '\nPROJECT READ: PASS');
process.exit(bad ? 1 : 0);
