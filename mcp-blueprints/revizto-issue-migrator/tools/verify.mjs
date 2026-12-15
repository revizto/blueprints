#!/usr/bin/env node
// Revizto Project Intelligence Issue Migrator — repository gates.
//
// PORTED from plugins/revizto-pi-matrix/tools/verify.mjs (the Matrix's gates), section for section. The product ships as
// one self-contained HTML file (skills/project-intelligence-issue-migrator/assets/issue-migrator.html), built and guarded outside this repository and packaged here
// with a manifest written from the file by tools/build.mjs. These gates re-check, on every push, that nothing in this
// folder has drifted from that release: a hand-edit to the HTML, a version stated differently in two places, a tool list
// that no longer matches the build, or a licence, notice or terms copy that no longer matches the root.
// Declared differences from the Matrix's: the tool list is read with port.mjs's carbonTools (the conn-standard
// MOP_TOOLS / CONN_TOOLS declaration), not a `tools:[...]` literal; the OFL gate is unconditional (the build embeds
// Geist); a product with no connector (P.connectors false) must carry NO install marker, NO tools and NO mcp use;
// a product that writes (P.writes) must declare exactly those write tools, and its write boundary is RUN, not
// pattern-matched: the connection layer and the write gate are cut from each shipped file and driven against a stub
// bridge (tools/write-boundary.mjs). Zero writes with Read-only on, without an approved run, with a used ticket, on
// another connection, from a paused run, for an undeclared write, outside the run's projects, after a pause or
// Read-only during the cooldown, or without the run's lease; exactly one for an approved write. --selftest puts each
// authorisation bypass back into the file (the hook replaced with `return true`, the core's read-only floor skipped,
// the ticket not consumed, ...) and the gate must go red on every one.
//
//   node tools/verify.mjs              run every gate (exit 1 on any failure)
//   node tools/verify.mjs --selftest   inject each defect the gates exist to catch; every one must go red
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { port as claudeaiPort, NATIVE_DIALOG, withoutShim, carbonTools } from '../../../tools/claudeai/port.mjs';
import { checkBuild, BYPASSES } from './write-boundary.mjs';

const P = {
  "plugin": "revizto-project-intelligence-issue-migrator",
  "source": "./mcp-blueprints/revizto-issue-migrator",
  "product": "Revizto Project Intelligence Issue Migrator",
  "cowork": "issue-migrator.html",
  "claudeai": "issue-migrator-claudeai.html",
  "port": "migrator",
  "connectors": true,
  "tcs": "tcsVersion\\s*:\\s*\"([^\"]+)\"",
  "htmlVersion": "const\\s+BUILD\\s*=\\s*\\{[^}]*version\\s*:\\s*\"([^\"]+)\"",
  "stamp": "const\\s+BUILD\\s*=\\s*\\{\\s*stamp\\s*:\\s*\"([^\"]+)\"",
  "skill": "skills/project-intelligence-issue-migrator",
  "writes": [
    "create_issue",
    "update_issues"
  ]
};
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CONTROLS = fs.readFileSync(path.resolve(ROOT, '..', '..', 'tools/claudeai/controls.css'), 'utf8');
const REPO = path.resolve(ROOT, '..', '..');
const SKILL = P.skill;
const ANCHOR = '/*@@INSTALL_CONNECTORS@@*/';
const UUID = /mcp__[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;

function load() {
  const r = (p, enc = 'utf8') => fs.readFileSync(p, enc);
  const opt = p => fs.existsSync(p) ? r(p, null) : Buffer.alloc(0);
  return {
    html: r(path.join(ROOT, SKILL, 'assets', P.cowork), null),
    claudeai: opt(path.join(ROOT, SKILL, 'assets', P.claudeai)),
    manifest: r(path.join(ROOT, SKILL, 'assets/manifest.json')),
    plugin: r(path.join(ROOT, '.claude-plugin/plugin.json')),
    marketplace: r(path.join(REPO, '.claude-plugin/marketplace.json')),
    skill: r(path.join(ROOT, SKILL, 'SKILL.md')),
    changelog: r(path.join(ROOT, 'CHANGELOG.md')),
    readme: r(path.join(ROOT, 'README.md')),
    licence: opt(path.join(ROOT, 'LICENSE')),
    notice: opt(path.join(ROOT, 'NOTICE')),
    terms: opt(path.join(ROOT, 'TERMS.md')),
    oldLicence: fs.existsSync(path.join(ROOT, 'LICENSE.md')),
    ofl: fs.existsSync(path.join(ROOT, 'OFL.txt')) ? r(path.join(ROOT, 'OFL.txt')) : '',
    rootLicence: r(path.join(REPO, 'LICENSE'), null),
    rootNotice: r(path.join(REPO, 'NOTICE'), null),
    rootTerms: r(path.join(REPO, 'TERMS.md'), null),
  };
}

const WRITE = /(^|_)(update|create|delete|add|remove|set|edit|close|invite|toggle|restore|reorder|change)(_|$)/;
const isRead = t => /^(list|get)_/.test(t) && !WRITE.test(t);
const emailsIn = t => [...new Set(t.replace(/data:[^,"'\s)]*;base64,[A-Za-z0-9+/=\s]+/g, 'data:;base64,')
  .match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g) || [])]
  .filter(e => !/@example\.com$/i.test(e) && e.toLowerCase() !== 'support@revizto.com');

async function gates(f, out = () => {}) {
  const fails = [];
  const ok = (id, name, cond, detail = '') => {
    if (!cond) fails.push(id);
    out((cond ? '  PASS  ' : '  FAIL  ') + name + (!cond && detail ? '  — ' + detail : ''));
  };
  const text = f.html.toString('utf8');
  let man = {}; try { man = JSON.parse(f.manifest); } catch { /* reported below */ }
  const hash = alg => crypto.createHash(alg).update(f.html).digest('hex');

  out('1  ASSET  (the shipped file is the packaged file)');
  ok('filled', 'manifest is filled (the package passed its release checks)', !!man.md5);
  ok('size', 'size matches the manifest', f.html.length === man.size, f.html.length + ' vs ' + man.size);
  ok('md5', 'md5 matches the manifest', hash('md5') === man.md5);
  ok('sha256', 'sha256 matches the manifest', hash('sha256') === man.sha256);
  if (P.connectors) {
    ok('anchor', 'exactly one install marker, inside CONNECTORS=[ ]',
       text.split(ANCHOR).length - 1 === 1 && text.includes('CONNECTORS=[' + ANCHOR + ']'));
    ok('anchor-count', 'manifest records exactly one install marker (the installer asserts anchorCount === 1)',
       man.anchorCount === 1 && man.anchor === ANCHOR, 'anchorCount=' + man.anchorCount + ' anchor=' + man.anchor);
  } else {
    ok('anchor', 'no install marker and no connector table (this product reads no connector)',
       !text.includes('@@INSTALL_CONNECTORS@@') && !/\bCONNECTORS\s*=\s*\[/.test(text));
    ok('anchor-count', 'manifest records no install marker (the installer asserts anchorCount === 0)',
       man.anchorCount === 0 && man.anchor === null, 'anchorCount=' + man.anchorCount + ' anchor=' + man.anchor);
  }

  out('2  PUBLIC  (nothing install- or workspace-specific ships)');
  ok('uuid', 'no connector id baked in', !UUID.test(text));
  const emails = emailsIn(text);
  ok('email', 'e-mail addresses are placeholders or Revizto support only', emails.length === 0, emails.slice(0, 3).join(', '));

  out(P.writes ? '3  DECLARED TOOLS  (reads, plus exactly the release\'s write tools behind read-only and the write gate)'
             : '3  READ-ONLY  (the build declares reads only, and the manifest lists exactly those)');
  const tools = (man.tools && man.tools.read) || [];
  const built = carbonTools(text);
  if (P.connectors) {
    ok('tools-read', 'every manifest tool is a read', tools.length > 0 && tools.every(isRead),
       tools.filter(t => !isRead(t)).join(', ') || '(empty)');
  } else {
    ok('tools-read', 'the manifest declares no tool (this product reads no connector)', Array.isArray(man.tools && man.tools.read) && tools.length === 0);
  }
  const W = P.writes || [];
  const writes = Array.isArray(man.tools && man.tools.write) ? man.tools.write : null;
  ok('tools-write', W.length ? 'manifest declares exactly the release\'s write tools (' + W.join(', ') + ')' : 'manifest declares no write tool',
     !!writes && JSON.stringify(writes) === JSON.stringify(W), writes ? writes.join(', ') || '(empty)' : '(missing)');
  ok('tools-build', "manifest tools equal the build's own declaration",
     (P.connectors ? built.length > 0 : built.length === 0) && JSON.stringify(built) === JSON.stringify(tools.concat(writes || [])),
     'build: ' + built.join(',') + ' | manifest: ' + tools.concat(writes || []).join(','));
  if (W.length) {
    const wb = await checkBuild(text);
    ok('write-guard', 'the write boundary, run against a stub bridge: ' + wb.checks.length + ' checks, zero writes on every refusal, exactly one for an approved write',
       wb.ok && wb.checks.length >= 14, (wb.checks.find(c => !c[0]) || [, 'fewer checks than expected'])[1]);
  }

  out('4  VERSION  (one release, one number, in every file that states it)');
  let v, entry = {};
  try { v = JSON.parse(f.plugin).version; } catch { v = '(unreadable)'; }
  try { entry = (JSON.parse(f.marketplace).plugins || []).find(p => p.name === P.plugin) || {}; } catch { /* empty */ }
  const skillV = (/^metadata:\s*\n\s+version:\s*"([^"]+)"/m.exec(f.skill) || [])[1];
  const logV = (/^##\s+(\d+\.\d+\.\d+)/m.exec(f.changelog) || [])[1];
  const htmlV = (new RegExp(P.htmlVersion).exec(text) || [])[1];
  ok('market-version', 'marketplace entry agrees', entry.version === v, entry.version + ' vs ' + v);
  ok('market-source', 'marketplace entry points at this folder', entry.source === P.source, entry.source);
  ok('skill-version', 'SKILL.md metadata agrees', skillV === v, skillV + ' vs ' + v);
  ok('changelog-version', 'CHANGELOG top entry agrees', logV === v, logV + ' vs ' + v);
  ok('html-version', 'the HTML build and the manifest agree', htmlV === v && man.version === v, htmlV + ' / ' + man.version + ' vs ' + v);
  ok('readme-version', 'README states this version', f.readme.includes('`v' + v + '`') && f.readme.includes('version **' + v + '**'));

  out('5  LICENCE');
  const APACHE_SHA256 = 'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30';
  ok('apache', 'the root LICENSE is the Apache License 2.0, unaltered', crypto.createHash('sha256').update(f.rootLicence).digest('hex') === APACHE_SHA256);
  ok('licence', 'LICENSE is a byte-identical copy of the root licence', f.licence.length > 0 && Buffer.compare(f.licence, f.rootLicence) === 0);
  ok('notice', 'NOTICE is a byte-identical copy of the root notice', f.notice.length > 0 && Buffer.compare(f.notice, f.rootNotice) === 0);
  ok('terms', 'TERMS.md is a byte-identical copy of the root Terms', f.terms.length > 0 && Buffer.compare(f.terms, f.rootTerms) === 0);
  ok('old-licence', 'no LICENSE.md (the retired Revizto Custom Licence) in this folder', !f.oldLicence);
  ok('plugin-licence', 'plugin.json declares Apache-2.0', (() => { try { return JSON.parse(f.plugin).license === 'Apache-2.0'; } catch { return false; } })());
  ok('gate-terms', 'the build names the Repository Terms and Apache 2.0, not the Custom Licence',
     /Revizto Open-Source Repository/.test(text) && /Apache License/.test(text) && !/Custom Licen[cs]e/.test(text));
  const stripTags = t => {
    let s = String(t), prev;
    do { prev = s; s = s.replace(/<\/?(?:b|strong|em|i|a)\b[^<>]*>/gi, ''); } while (s !== prev);
    do { prev = s; s = s.replace(/<[^<>]*>/g, ' '); } while (s !== prev);
    return s.replace(/</g, ' ');
  };
  const ENT = { '&mdash;': '—', '&amp;': '&', '&quot;': '"', '&#39;': "'" };
  const words = t => stripTags(t).replace(/&(?:mdash|amp|quot|#39);/g, e => ENT[e])
    .replace(/[*_#]/g, '').split(/\s+/).filter(Boolean);
  const ti = text.indexOf('<div class="tcs-terms" id="tcsTerms">'), tj = ti < 0 ? -1 : text.indexOf('<h4 class="tcs-notes">', ti);
  const gateW = ti < 0 || tj < 0 ? [] : words(text.slice(ti, tj));
  const termsTxt = f.terms.toString('utf8');
  const refW = words(termsTxt.split(/\n## Terms and Conditions\n/)[1] || '');
  let k = 0; while (k < refW.length && refW[k] === gateW[k]) k++;
  ok('gate-words', 'the in-app Terms are TERMS.md word for word (' + refW.length + ' words)',
     refW.length > 1000 && gateW.length === refW.length && k === refW.length,
     'first difference at word ' + k + ': "' + refW.slice(k, k + 5).join(' ') + '" vs "' + gateW.slice(k, k + 5).join(' ') + '"');
  const termsV = (/^_Version (\d+\.\d+) — /m.exec(termsTxt) || [])[1];
  const tcsV = (new RegExp(P.tcs).exec(text) || [])[1];
  ok('gate-version', 'the in-app Terms re-gate at the version TERMS.md states', !!termsV && tcsV === termsV, tcsV + ' vs ' + termsV);
  ok('ofl', 'OFL.txt ships with the plugin and carries the Geist copyright and the OFL 1.1 text (the build embeds Geist)',
     /font-family:\s*["']?Geist/.test(text) && /Copyright 2024 The Geist Project Authors/.test(f.ofl) && /SIL OPEN FONT LICENSE Version 1\.1/.test(f.ofl));

  out('6  CLAUDE.AI BUILD  (the file the Artifact tool publishes is the port of the file above, nothing else)');
  const ca = f.claudeai, caText = ca.toString('utf8'), cam = man.claudeai || {};
  const caHash = alg => crypto.createHash(alg).update(ca).digest('hex');
  ok('ca-manifest', 'manifest describes ' + P.claudeai + ' as the port of this ' + P.cowork,
     cam.file === P.claudeai && !!cam.portOf && cam.portOf.file === P.cowork && cam.portOf.sha256 === hash('sha256'));
  ok('ca-size', 'size, md5 and sha256 match the manifest',
     ca.length > 0 && ca.length === cam.size && caHash('md5') === cam.md5 && caHash('sha256') === cam.sha256, ca.length + ' vs ' + cam.size);
  let derived = null, why = '';
  try { derived = claudeaiPort(P.port, text); } catch (e) { why = e.message; }
  ok('ca-port', 'it is byte for byte what tools/claudeai/port.mjs derives from ' + P.cowork,
     derived !== null && Buffer.compare(ca, Buffer.from(derived, 'utf8')) === 0, why || 'committed file differs from the derived port');
  if (P.connectors) {
    ok('ca-anchor', 'exactly one install marker, inside CONNECTORS=[ ]',
       caText.split(ANCHOR).length - 1 === 1 && caText.includes('CONNECTORS=[' + ANCHOR + ']'));
  } else {
    ok('ca-anchor', 'no install marker and no connector table', ca.length > 0 && !caText.includes('@@INSTALL_CONNECTORS@@') && !/\bCONNECTORS\s*=\s*\[/.test(caText));
  }
  ok('ca-uuid', 'no connector id baked in', ca.length > 0 && !UUID.test(caText));
  const caEmails = emailsIn(caText);
  ok('ca-email', 'e-mail addresses are placeholders or Revizto support only', caEmails.length === 0, caEmails.slice(0, 3).join(', '));
  if (P.connectors) {
    ok('ca-host', 'it reaches connectors through the mcp capability, never the Cowork bridge',
       /use\("mcp"\)/.test(caText) && !/\b\w+\.cowork\.\w+/.test(caText));
  } else {
    ok('ca-host', 'it saves through the downloads capability and has no connector route at all (no mcp, no bridge)',
       /use\("downloads"\)/.test(caText) && !/use\("mcp"\)/.test(caText) && !/RVZ_BRIDGE/.test(caText) && !/\b\w+\.cowork\.\w+/.test(caText));
  }
  ok('ca-dialog', 'no native dialog (the claude.ai viewer blocks confirm, alert and prompt)',
     ca.length > 0 && !NATIVE_DIALOG.test(withoutShim(caText)));
  ok('ca-controls', 'host-proof controls: white checkboxes, radios and fields in any host theme (rvz-controls)',
     caText.split('<style id="rvz-controls">').length === 2 && caText.includes(CONTROLS));
  if (W.length) {
    const cwb = ca.length ? await checkBuild(caText) : { ok: false, checks: [[false, 'no claude.ai build']] };
    ok('ca-write-guard', 'the write boundary of this build, run against a stub bridge: ' + cwb.checks.length + ' checks, zero writes on every refusal, exactly one for an approved write',
       cwb.ok && cwb.checks.length >= 14, (cwb.checks.find(c => !c[0]) || [, 'fewer checks than expected'])[1]);
  }
  const caTools = (/var TOOLS = \{([^}]*)\};/.exec(caText) || [])[1];
  if (P.connectors) {
    ok('ca-tools', "the shim's tool list is exactly the manifest's tools (reads" + (W.length ? ' and writes' : '') + ')',
       !!caTools && JSON.stringify(caTools.split(',').map(x => x.split(':')[0]).sort()) === JSON.stringify([...tools, ...(writes || [])].sort()), caTools);
  } else {
    ok('ca-tools', 'no shim tool list (no connector)', ca.length > 0 && caTools === undefined, caTools);
  }
  return fails;
}

async function selftest() {
  const base = load();
  const mod = (k, fn) => ({ ...base, [k]: fn(base[k]) });
  const json = (s, fn) => { const o = JSON.parse(s); fn(o); return JSON.stringify(o); };
  const str = b => Buffer.from(b.toString('utf8'));
  const FAKE = 'mcp__' + ['1a2b3c4d', '1111', '2222', '3333', '444455556666'].join('-') + '__';
  const cases = [
    ['size',              mod('html', b => Buffer.concat([b, Buffer.from(' ')]))],
    ['md5',               mod('manifest', s => json(s, o => { o.md5 = '0'.repeat(32); }))],
    ['sha256',            mod('manifest', s => json(s, o => { o.sha256 = '0'.repeat(64); }))],
    ['filled',            mod('manifest', s => json(s, o => { o.md5 = ''; }))],
    ['anchor-count',      mod('manifest', s => json(s, o => { o.anchorCount = 7; }))],
    ['anchor-count',      mod('manifest', s => json(s, o => { delete o.anchorCount; }))],
    ['uuid',              mod('html', b => Buffer.concat([b, Buffer.from('"' + FAKE + '"')]))],
    ['email',             mod('html', b => Buffer.concat([b, Buffer.from('someone@contoso.com')]))],
    ['tools-read',        mod('manifest', s => json(s, o => { o.tools.read.push('update_issues'); }))],
    ['tools-write',       mod('manifest', s => json(s, o => { o.tools.write = ['update_issues']; }))],
    ['market-version',    mod('marketplace', s => json(s, o => { o.plugins.find(p => p.name === P.plugin).version = '9.9.9'; }))],
    ['market-source',     mod('marketplace', s => json(s, o => { o.plugins.find(p => p.name === P.plugin).source = './x'; }))],
    ['skill-version',     mod('skill', s => s.replace(/(metadata:\s*\n\s+version:\s*")[^"]+/, '$19.9.9'))],
    ['changelog-version', mod('changelog', s => s.replace(/^##\s+\d+\.\d+\.\d+/m, '## 9.9.9'))],
    ['html-version',      mod('manifest', s => json(s, o => { o.version = '9.9.9'; }))],
    ['readme-version',    mod('readme', s => s.split('version **').join('version __'))],
    ['licence',           mod('licence', b => Buffer.concat([b, Buffer.from('x')]))],
    ['licence',           mod('licence', () => Buffer.alloc(0))],
    ['apache',            mod('rootLicence', b => Buffer.concat([b, Buffer.from(' ')]))],
    ['notice',            mod('notice', b => Buffer.concat([b, Buffer.from('x')]))],
    ['terms',             mod('terms', b => Buffer.from(b.toString().replace('CHF 1', 'CHF 10')))],
    ['old-licence',       mod('oldLicence', () => true)],
    ['plugin-licence',    mod('plugin', s => json(s, o => { o.license = 'SEE LICENSE IN LICENSE.md'; }))],
    ['gate-terms',        mod('html', b => str(b.toString().replace('Revizto Open-Source Repository', 'Revizto Custom Licence')))],
    ['gate-words',        mod('html', b => str(b.toString().replace('(b) CHF 1 (one Swiss franc)', '(b) CHF 10 (ten Swiss francs)')))],
    ['gate-version',      mod('html', b => str(b.toString().replace(new RegExp(P.tcs), m => m.replace('2.0', '1.1'))))],
    ['ofl',               mod('ofl', () => '')],
    ['ca-manifest',       mod('manifest', s => json(s, o => { delete o.claudeai; }))],
    ['ca-manifest',       mod('html', b => Buffer.concat([b, Buffer.from(' ')]))],
    ['ca-size',           mod('claudeai', b => Buffer.concat([b, Buffer.from(' ')]))],
    ['ca-size',           mod('claudeai', () => Buffer.alloc(0))],
    ['ca-port',           mod('claudeai', b => str(b.toString().replace('</title>', ' </title>')))],
    ['ca-port',           mod('html', b => str(b.toString().replace('</title>', ' </title>')))],
    ['ca-uuid',           mod('claudeai', b => Buffer.concat([b, Buffer.from('"' + FAKE + '"')]))],
    ['ca-email',          mod('claudeai', b => Buffer.concat([b, Buffer.from('someone@contoso.com')]))],
    ['ca-host',           mod('claudeai', b => Buffer.concat([b, Buffer.from('window.cowork.callMcpTool')]))],
    ['ca-dialog',         mod('claudeai', b => Buffer.concat([b, Buffer.from('<script>window.alert ("x")</script>')]))],
    ['ca-controls',       mod('claudeai', b => str(b.toString().replace('<style id="rvz-controls">', '<style id="rvz-ctl">')))],
    ['ca-controls',       mod('claudeai', b => str(b.toString().replace(CONTROLS, CONTROLS.replace('appearance:none;color-scheme:light', 'appearance:auto;color-scheme:light'))))],
  ];
  if (P.connectors) {
    cases.push(
      ['anchor',      mod('html', b => str(b.toString().replace(ANCHOR, '')))],
      ['tools-build', mod('manifest', s => json(s, o => { o.tools.read.pop(); }))],
      ['tools-build', mod('html', b => str(b.toString().replace('const MOP_TOOLS', 'const MOP_TOOLZ')))],
      ['ca-anchor',   mod('claudeai', b => str(b.toString().replace(ANCHOR, '')))],
      ['ca-host',     mod('claudeai', b => str(b.toString().split('use("mcp")').join('use("mcq")')))],
      ['ca-tools',    mod('claudeai', b => str(b.toString().replace('var TOOLS = {list_accounts:1,', 'var TOOLS = {list_accounts:1,update_issues:1,')))],
    );
  } else {
    cases.push(
      ['anchor',      mod('html', b => Buffer.concat([b, Buffer.from('const CONNECTORS=[' + ANCHOR + '];')]))],
      ['tools-read',  mod('manifest', s => json(s, o => { o.tools.read = ['list_projects']; }))],
      ['tools-build', mod('html', b => Buffer.concat([b, Buffer.from('const MOP_TOOLS = ["list_model_objects"];const CONN_TOOLS = ["list_accounts"].concat(MOP_TOOLS, []);')]))],
      ['ca-anchor',   mod('claudeai', b => Buffer.concat([b, Buffer.from('const CONNECTORS=[' + ANCHOR + '];')]))],
      ['ca-host',     mod('claudeai', b => Buffer.concat([b, Buffer.from('window.claude.use("mcp")')]))],
      ['ca-host',     mod('claudeai', b => str(b.toString().split('use("downloads")').join('use("download")')))],
      ['ca-tools',    mod('claudeai', b => Buffer.concat([b, Buffer.from('var TOOLS = {list_accounts:1};')]))],
    );
  }
  if ((P.writes || []).length) {
    cases.push(
      ['tools-write', mod('manifest', s => json(s, o => { o.tools.write.push('delete_issue'); }))],
      ['tools-write', mod('manifest', s => json(s, o => { o.tools.write = []; }))],
      ['tools-build', mod('manifest', s => json(s, o => { o.tools.write.pop(); }))],
    );
    // every authorisation bypass, put back into each shipped file, must turn that file's write gate red; a bypass whose
    // anchor has moved is itself a failure (a mutant that changes nothing would pass for the wrong reason)
    for (const [k, id] of [['html', 'write-guard'], ['claudeai', 'ca-write-guard']]) {
      for (const [name, fn] of BYPASSES) {
        const t = base[k].toString('utf8'), m = fn(t);
        cases.push([id, m === t ? null : mod(k, () => Buffer.from(m)), name]);
      }
    }
  }
  const clean = await gates(base);
  const blind = clean.length ? ['clean tree is not green: ' + clean.join(', ')] : [];
  for (const [id, f, why] of cases) {
    const label = id + (why ? ' (' + why + ')' : '');
    const red = f !== null && (await gates(f)).includes(id);
    console.log((red ? '  PASS  ' : '  FAIL  ') + 'goes red on: ' + label + (f === null ? '  — the mutant no longer applies to the file' : ''));
    if (!red) blind.push(label);
  }
  console.log(blind.length ? '\nSELFTEST FAILED — blind: ' + blind.join(', ') : '\nSELFTEST PASS — all ' + cases.length + ' injected defects went red.');
  return blind.length ? 1 : 0;
}

if (process.argv.includes('--selftest')) process.exit(await selftest());
let total = 0;
const fails = await gates(load(), s => { if (/^  (PASS|FAIL)/.test(s)) total++; console.log(s); });
console.log('\n' + (total - fails.length) + ' passed, ' + fails.length + ' failed');
process.exit(fails.length ? 1 : 0);
