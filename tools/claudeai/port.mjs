#!/usr/bin/env node
// claude.ai Artifacts port — derives each plugin's claude.ai build from its released Cowork build.
//
// WHY. Since Cowork live artifacts were retired for new artifacts (19 Aug 2026), a session normally has
// the built-in Artifact tool and no `create_artifact`. A page published with the Artifact tool reaches
// connectors through the `mcp` capability, by connector DISPLAY NAME, instead of Cowork's
// window.cowork.callMcpTool bridge keyed by connector id. Organisations that still have live artifacts
// (CMEK, ZDR, HIPAA-ready) keep the Cowork build. Each plugin therefore ships BOTH files.
//
// PORTED, NOT REIMPLEMENTED. Every transform here is a branch of a claude.ai port already running live.
// The Matrix is derived from its claude.ai port, which has run live since 29 Oct 2026; the Blueprint from its
// own claude.ai profile, live since 28 Oct 2026. Their shims (shim.html, shim-blueprint.html) and the
// Matrix's downloads dlBlob (dlblob.js) are those artifacts' own code. Release deltas, declared:
//   R1  no connector is baked in: the shim reads each connector's display name from the page's own
//       connector table, which the install skill fills (the Cowork build's single install edit, plus a
//       `name` beside each `prefix`).
//   R2  the shim's tool list is the build's own declaration, not a hand list.
//   R3  the Blueprint keeps its own published shim (its claude.ai build since 28 Oct 2026): askClaude on the
//       `sample` capability, the no-bridge state when the viewer cannot run connectors, a memory fallback
//       when storage throws; its in-page confirm for discarding a resumable job (a native confirm()
//       returns false in the claude.ai viewer, so Discard could never run); and its `noconn` failure kind
//       for a connector the viewer has not connected. All taken verbatim from that build's source.
//   R4  the Blueprint's connector names come from the install's `name` (Cowork injected them through
//       cowork-artifact-meta; the published profile synthesised that block from baked ids, a release cannot).
//   R5  copy that tells the user to look in Cowork, open Cowork or re-create through Cowork, and the
//       "add the new id via the Add box" remedy (an id added there has no name, so it cannot be reached),
//       now points at the install skill or the artifact's Permissions menu.
//   R6  host-proof form controls (controls.css, injected as <style id="rvz-controls">, as the Matrix's first
//       claude.ai port did): the host can paint native checkboxes, radios and text fields dark on a light page.
//       Checkboxes and radios are drawn white (teal when ticked); fields are white with ink text. Every Revizto
//       artifact carries this — a black box or field on a light page is a defect.
//   R7  the Matrix seeds its connector names from the install's `name` (as R4 does for the Blueprint), so a
//       connection is labelled by its name before the first read; and a connector the viewer has not
//       connected keeps its own kind (`noconn`, worded as the Blueprint's) instead of the `gone` signature the
//       first Matrix port gave it, which skipped the connector and told the viewer to reinstall. Both found by
//       PR review (Greptile).
//   R8  the Blueprint shim (PR #5 review): a tool call the viewer declined returns the "not connected for this
//       viewer" signature (the Blueprint's noconn kind, with the Permissions remedy) instead of throwing into its
//       generic failure; and a platform timeout carries the "timeout" marker its classifier matches.
//   R9  the Carbon Blueprint installs the same conn-standard as the Matrix, so it is the Matrix's port branch for
//       branch on the same anchors. Carbon-only, declared: its head keeps two CDN scripts (Chart.js, Grid.js) and an
//       inlined Grid.js theme (claude.ai loads stylesheets only from Google Fonts, so the port refuses a <link>); its own
//       no-bridge sentence is reworded as the Matrix's; its download() goes through the downloads capability (dlblob.js),
//       keeping its callers' copy-from-a-box fallback; the shim's no-connector sentence names material figures.
//   R10 the Classification Blueprint installs the same conn-standard as Carbon, so it is Carbon's port branch for
//       branch on the same anchors. Classification-only, declared: its build already carries the host-proof controls
//       (design-standard 1.7.0), which the port accepts verbatim and never doubles; its own no-bridge sentence is
//       reworded as Carbon's; its mfDownload() goes through the downloads capability (dlblob.js), its callers keeping
//       their copy-from-a-box fallback; the shim's no-connector sentence names the CSV route and the sample.
//   R11 the Change Tracker reads two files and has no connector: no shim, no bridge, no connector table. Its
//       build already carries the host-proof controls (design-standard 1.7.0), which the port accepts verbatim and
//       never doubles; its anchor download becomes the earlier release's own claude.ai saving through the downloads capability,
//       byte for byte (the route the Change Tracker already used on claude.ai; dlblob.js needs the shim's RVZ_DOWNLOADS_P).
//   R12 the Issue Migrator installs the same conn-standard as Carbon, so it is Carbon's port branch for branch on the same
//       anchors (portCarbon, parameterised: title, shim sentence, save comment). Migrator-only, declared: its head carries no
//       CDN script; its shim's no-connector sentence says issues are read and written only through a connector; it is the
//       one asset that writes (create_issue and update_issues, behind its own read-only floor and single-use write gate),
//       so the shim's tool list is its declaration, writes included, exactly as for the Matrix.
// Not carried over, with reasons: the Matrix port's private-name scan (the release build is scanned for
// names before packaging; the shims are fixed files checked here), and its connector cut (a release
// bakes no connector). Its runtime harness is tools/claudeai/shim.test.mjs.
// Every edit must match its anchor exactly the expected number of times or the port refuses: never
// "mostly applies".
//
//   node tools/claudeai/port.mjs <matrix|blueprint|carbon|classification|changetracker|migrator> <cowork.html> <out.html>
//   node tools/claudeai/port.mjs --check            re-derive both committed claude.ai assets; exit 1 on any byte difference
//   node tools/claudeai/port.mjs --selftest         every refusal must fire
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..');
const SHIM = () => fs.readFileSync(path.join(HERE, 'shim.html'), 'utf8');             // the Matrix's claude.ai shim
const SHIM_BP = () => fs.readFileSync(path.join(HERE, 'shim-blueprint.html'), 'utf8'); // the Blueprint's (its published claude.ai profile)
const DLBLOB = () => fs.readFileSync(path.join(HERE, 'dlblob.js'), 'utf8');
const CONTROLS = () => fs.readFileSync(path.join(HERE, 'controls.css'), 'utf8');
// The Blueprint's Read-only pill turns red when on: its ticked box is white with a red tick, as the pill's own
// accent-color intended, not the teal fill the generic rule gives a ticked box.
const BP_CONTROLS = `.tcs-agree input{--rvz-tick:var(--red,#E40001)}.ap-sure input,.act-block .ab-allow input{--rvz-tick:var(--warn)}\n` +
  `.ro-toggle.on input[type=checkbox]:checked{background-color:var(--white,#fff);border-color:var(--white,#fff);` +
  `background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M4 8.2l2.6 2.6L12 5.4' ` +
  `fill='none' stroke='%23E40001' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E")}\n`;
const controlsFor = product => '<style id="rvz-controls">\n' + CONTROLS() + (product === 'blueprint' ? BP_CONTROLS : '') + '</style>\n';

export const ASSETS = {
  matrix: {
    dir: 'plugins/revizto-pi-matrix/skills/project-intelligence-matrix/assets',
    cowork: 'matrix.html', claudeai: 'matrix-claudeai.html',
  },
  blueprint: {
    dir: 'mcp-blueprints/revizto-project-intelligence/skills/project-intelligence-dashboard/assets',
    cowork: 'dashboard.html', claudeai: 'dashboard-claudeai.html',
  },
  carbon: {
    dir: 'mcp-blueprints/revizto-carbon/skills/project-intelligence-carbon/assets',
    cowork: 'carbon.html', claudeai: 'carbon-claudeai.html',
  },
  classification: {
    dir: 'mcp-blueprints/revizto-classification/skills/project-intelligence-classification/assets',
    cowork: 'classification.html', claudeai: 'classification-claudeai.html',
  },
  changetracker: {
    dir: 'mcp-blueprints/revizto-change-tracker/skills/project-intelligence-change-tracker/assets',
    cowork: 'changetracker.html', claudeai: 'changetracker-claudeai.html',
  },
  migrator: {
    dir: 'mcp-blueprints/revizto-issue-migrator/skills/project-intelligence-issue-migrator/assets',
    cowork: 'issue-migrator.html', claudeai: 'issue-migrator-claudeai.html',
  },
};

export class PortError extends Error {}

// The page without its port shim: the shim is ours and may name native dialogs in comments. Found by its marker,
// not by a pattern over markup, so no tag spelling (case, attributes, `</script >`) can widen or narrow the cut.
export function withoutShim(text) {
  const k = text.indexOf('PORT SHIM');
  if (k < 0) return text;
  const a = text.lastIndexOf('<script', k), b = text.indexOf('</script', k);
  if (a < 0 || b < 0) return text;
  const e = text.indexOf('>', b);
  return text.slice(0, a) + text.slice(e < 0 ? text.length : e + 1);
}

// The page with every <script>…</script> block taken out, by position (case-insensitive, any attributes, any end-tag
// spelling); the pieces are joined with a newline so text on either side of a removed block can never join into a
// new tag. Used only to ask "is a document-skeleton tag left in the markup?" — never to make text safe.
export function outsideScripts(text) {
  const low = String(text).toLowerCase(), t = String(text), out = [];
  let pos = 0;
  for (;;) {
    let i = low.indexOf('<script', pos);
    while (i >= 0 && /[a-z0-9_-]/.test(low.charAt(i + 7))) i = low.indexOf('<script', i + 7);   // <scripts…> is not a script tag
    if (i < 0) { out.push(t.slice(pos)); break; }
    out.push(t.slice(pos, i));
    const j = low.indexOf('</script', i + 7);
    if (j < 0) break;                                   // an unclosed script runs to the end of the document
    const k = t.indexOf('>', j);
    pos = k < 0 ? t.length : k + 1;
  }
  return out.join('\n');
}

// The port shim's own script body, by the same marker (for the runtime harness).
export function shimScript(text) {
  const k = text.indexOf('PORT SHIM');
  if (k < 0) return '';
  const a = text.indexOf('>', text.lastIndexOf('<script', k)) + 1, b = text.indexOf('</script', k);
  return a > 0 && b > a ? text.slice(a, b) : '';
}

// A native dialog call, bare or through window/globalThis/self, with or without a space before the bracket.
export const NATIVE_DIALOG = /(?:^|[^\w.$])(?:(?:window|globalThis|self)\s*\.\s*)?(confirm|alert|prompt)\s*\(/;

function rep(src, old, neu, count = 1) {
  const c = src.split(old).length - 1;
  if (c !== count) throw new PortError(`anchor occurs ${c} times, need ${count}: ${JSON.stringify(old.slice(0, 90))}`);
  return src.split(old).join(neu);
}

// The Matrix's own tool declaration: the first non-empty `tools:[...]` literal (same rule as verify.mjs).
export function matrixTools(text) {
  for (const m of text.matchAll(/\btools\s*:\s*\[([^\]]*)\]/g)) {
    const names = [...m[1].matchAll(/"([a-z_]+)"/g)].map(x => x[1]);
    if (names.length) return names;
  }
  return [];
}

// The Blueprint's own contract table (same rule as tools/build.mjs): every tool it may call, reads and writes.
export function blueprintTools(text) {
  const i = text.indexOf('const ARG_CONTRACT={');
  const j = text.indexOf('};', i);
  if (i < 0 || j < 0) return [];
  // eslint-disable-next-line no-new-func
  const t = new Function(text.slice(i, j + 2) + '\n;return ARG_CONTRACT;')();
  return Object.keys(t).sort();
}

// Carbon's own declaration: CONN_TOOLS = the core's three reads + MOP_TOOLS + its search-set read (js/04_conn_host.js).
export function carbonTools(text) {
  const mop = /const MOP_TOOLS\s*=\s*\[([^\]]*)\]/.exec(text);
  const conn = /const CONN_TOOLS\s*=\s*\[([^\]]*)\]\.concat\(MOP_TOOLS,\s*\[([^\]]*)\]\)/.exec(text);
  if (!mop || !conn) return [];
  const names = s => [...s.matchAll(/"([a-z_]+)"/g)].map(x => x[1]);
  return names(conn[1]).concat(names(mop[1]), names(conn[2]));
}

// C4: the Matrix shim's no-connector sentence names its own figures; Carbon's names material figures.
const CARBON_NOMCP = ['The synthetic views work in full; live clash figures need a connector.',
  'Carbon ships no sample data; material figures need a connector.'];
// M4: the Classification Blueprint works in full from an export CSV; only its live read needs a connector (no sample ships).
const CLS_NOMCP = 'The export CSV route works in full; a live read needs a connector.';
// R12: the Issue Migrator has no offline route at all.
const MIG_NOMCP = 'Issues are read and written only through a connector.';

// Carbon only: its header comment is user-facing copy, not dev notes. (Carbon ships no sample data, so the shim no
// longer hands over to one; the port refuses a Carbon build whose shim would.)
const CARBON_SHIM_EXTRAS = [
  ['PORT SHIM — claude.ai Artifacts runtime (release; derived by tools/claudeai/port.mjs).',
   'PORT SHIM — claude.ai Artifacts runtime.'],
  ['it maps a Cowork prefix uuid\n   to a connector name', 'it maps each connector in the page\'s table\n   to its display name'],
];
function shimFor(product, tools) {
  const list = '{' + tools.map(x => x + ':1').join(',') + '}';
  if (product === 'blueprint') return rep(SHIM_BP(), '/*@@RVZ_TOOLS@@*/', list);
  let s = SHIM();
  s = rep(s, '/*@@RVZ_CONNECTOR_TABLE@@*/', 'CONNECTORS');
  if (product === 'carbon') s = rep(s, CARBON_NOMCP[0], CARBON_NOMCP[1]);
  if (product === 'classification') s = rep(s, CARBON_NOMCP[0], CLS_NOMCP);
  // the shim's header comment ships to users: plain words, as Carbon's (the first two of Carbon's shim edits)
  if (product === 'classification') for (const [a, b] of CARBON_SHIM_EXTRAS.slice(0, 2)) s = rep(s, a, b);
  if (product === 'carbon') for (const [a, b] of CARBON_SHIM_EXTRAS) s = rep(s, a, b);
  if (product === 'migrator') { s = rep(s, CARBON_NOMCP[0], MIG_NOMCP); for (const [a, b] of CARBON_SHIM_EXTRAS) s = rep(s, a, b); }
  return rep(s, '/*@@RVZ_TOOLS@@*/', list);
}

const GONE = 'If the connector was rebuilt or renamed, run the install skill again: this page reaches only the connectors the install named, so a connector added here by id cannot be reached.';

const INSTALL_AGAIN = 'No connection is configured in this build. Run the install skill again to add your Revizto ' +
  'connectors: this page reaches a connector by the name it has in your Claude connector settings, and only the ' +
  'connectors the install declared.';

function portMatrix(src) {
  const title = 'Revizto Project Intelligence Matrix';
  const head = '<!DOCTYPE html>\n<html lang="en-NZ">\n<head>\n<meta charset="utf-8">\n' +
    '<meta name="viewport" content="width=device-width,initial-scale=1">\n' +
    `<title>${title}</title>\n<style>\n`;
  if (!src.startsWith(head)) throw new PortError('the Matrix build does not start with the expected head');
  if (src.split('/*@@INSTALL_CONNECTORS@@*/').length - 1 !== 1) throw new PortError('the install marker is missing or repeated');
  if (src.includes('const HOST_FILE_PICKER')) throw new PortError('the build still declares HOST_FILE_PICKER (retired: drag and drop only)');
  const tools = matrixTools(src);
  if (!tools.length) throw new PortError('the Matrix build declares no tools');
  // 1. the host supplies the document skeleton: title + the no-downloads rule, then the build's own CSS
  src = `<title>${title}</title>\n<style>\n` +
    'body.rvz-nodl #btnExpCt,body.rvz-nodl [data-intel-sum="dl"]{display:none!important}\n' + src.slice(head.length);
  src = rep(src, '</style>\n</head>\n<body>\n', '</style>\n\n');
  const tail = '</body>\n</html>';
  if (!src.trimEnd().endsWith(tail)) throw new PortError('the Matrix build does not end with </body></html>');
  src = src.trimEnd().slice(0, -tail.length) + '\n';
  // 2. the host-proof controls (R6) and the shim, before the app script
  src = rep(src, '<script>', controlsFor('matrix') + shimFor('matrix', tools) + '<script>');
  // 3. the bridge name
  src = src.replace(/\b(HOST_W|window|w)\.cowork\b/g, '$1.RVZ_BRIDGE');
  // 4. copy that names Cowork as the host (R6)
  src = rep(src, '"This page is not running inside Cowork, so it cannot reach any connector.',
    '"This viewer cannot run the Revizto connectors for this page, so it cannot reach any connector.');
  src = rep(src, 'This page is not running inside Cowork, so no connector can be reached from here. ',
    'This viewer cannot run the Revizto connectors for this page, so no connector can be reached from here. ');
  src = rep(src, 'connMsg("warn","<b>No MCP bridge in this host.</b> This page is not running inside Cowork, so no "+',
    'connMsg("warn","<b>No MCP bridge in this host.</b> This viewer cannot run the Revizto connectors for this page ' +
    '(not signed in, connector access declined, or not connected), so no "+');
  // the connect-by-id sentence ships twice (once split across two string literals); each becomes one literal
  const by = 'No connection is configured in this build. Add one by connector id';
  if (src.split(by).length - 1 !== 2) throw new PortError('the connect-by-id sentence does not occur exactly twice');
  for (let n = 0; n < 2; n++) {
    const i = src.indexOf(by);
    const j = src.indexOf('</div>', i);
    if (j < 0 || j - i > 400) throw new PortError('the connect-by-id sentence does not end where expected');
    src = src.slice(0, i) + INSTALL_AGAIN + src.slice(j);
  }
  // 5. saves go through the downloads capability
  const a = src.indexOf('function dlBlob(text,mime,name){\n  const b=new Blob');
  if (a < 0) throw new PortError('the anchor-download dlBlob is missing');
  const endMark = 'setTimeout(()=>URL.revokeObjectURL(u),2000);\n}\n';
  const b = src.indexOf(endMark, a);
  if (b < 0) throw new PortError('the anchor-download dlBlob does not end as expected');
  src = src.slice(0, a) + DLBLOB() + src.slice(b + endMark.length);
  // 6. remedies that only make sense in Cowork (R5)
  src = rep(src, '    r: ["Open this artifact inside Cowork.",',
    '    r: ["Allow the Revizto tools from this artifact\'s Permissions menu, or check that the Revizto connector is connected.",');
  src = rep(src, 'If the connector was rebuilt, its id changed — add the new id via the Add box, then press Re-check. ' +
    'Connector ids are per-install, so a rebuild always issues new ones.', GONE);
  src = rep(src, '    r: ["Add the connector\'s new id via the Add box, then press Re-check — a rebuilt connector always issues a new id.",',
    '    r: ["Run the install skill again — this page reaches only the connectors the install named, so a rebuilt or renamed connector needs a new install.",');
  // 7. connector names and the not-connected kind (R7)
  src = rep(src, 'function connHostNames() {\n  if (_connNames) return _connNames;\n  _connNames = {};\n',
    'function connHostNames() {\n  if (_connNames) return _connNames;\n  _connNames = {};\n' +
    '  try { (CONNECTORS || []).forEach(function (c) { if (c && c.prefix && c.name) _connNames[c.prefix] = String(c.name); }); } catch (e) {}\n');
  src = rep(src, '   if (/Failed to parse SSE/i.test(m)) return FAIL_TEXT.gone(m);',
    '   if (/connector not connected for this viewer/i.test(m)) return { k: "noconn", t: "This Revizto connector isn’t connected for you", ' +
    'd: "Connect it in Claude (Settings → Connectors), allow it for this page when asked, then Reload." };\n' +
    '   if (/Failed to parse SSE/i.test(m)) return FAIL_TEXT.gone(m);');
  // 8. the Cowork meta block does not exist here (as the live port)
  src = rep(src, 'cowork-artifact-meta', 'cowork-artifact-meta-unverified', 2);
  // 9. the host flag: saves are zipped (the downloads capability refuses the .vimctst extension)
  src = rep(src, 'const HOST_SAVE_WRAP=null;', 'const HOST_SAVE_WRAP="zip";');
  if (src.includes('createObjectURL')) throw new PortError('an object-URL download survives');
  return src;
}

function repOrNative(src, old, neu, native) {
  if (src.split(old).length - 1 === 0 && src.includes(native)) return src;   // WS89: already native (Blueprint 2.x)
  return rep(src, old, neu);
}

function portBlueprint(src) {
  const head = '<!doctype html><html lang="en">\n<head>\n<meta charset="utf-8">\n' +
    '<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>';
  if (!src.startsWith(head)) throw new PortError('the Blueprint build does not start with the expected head');
  if (!/const CONFIG=\{connectors:\[\n \/\*[\s\S]*?\*\/\n\],readOnly:/.test(src)) throw new PortError('CONFIG.connectors does not ship empty');
  const tools = blueprintTools(src);
  if (!tools.length) throw new PortError('the Blueprint build has no ARG_CONTRACT');
  // 1. the host supplies the document skeleton
  src = '<title>' + src.slice(head.length);
  src = rep(src, '</style>\n</head>\n<body>\n', '</style>\n\n');
  const tail = '</body>\n</html>';
  if (!src.trimEnd().endsWith(tail)) throw new PortError('the Blueprint build does not end with </body></html>');
  src = src.trimEnd().slice(0, -tail.length) + '\n';
  // 2. the host-proof controls (R6) and the shim, before the app script
  src = rep(src, '<script>\nconst CONFIG={connectors:[', controlsFor('blueprint') + shimFor('blueprint', tools) + '<script>\nconst CONFIG={connectors:[');
  // 3. the bridge name
  src = src.replace(/\bwindow\.cowork\b/g, 'window.RVZ_BRIDGE');
  // 4. connector display names from the install (R5)
  src = rep(src, 'function connHostNames(){\n  if(_connNames)return _connNames;\n  _connNames={};\n',
    'function connHostNames(){\n  if(_connNames)return _connNames;\n  _connNames={};\n' +
    '  (CONFIG.connectors||[]).forEach(function(c){if(c&&c.prefix&&c.name)_connNames[c.prefix]=String(c.name);});\n');
  // 5. the in-page confirm for Discard (R3, the published profile's fix taken verbatim)
  src = repOrNative(src, 'if(disc)disc.onclick=()=>{if(confirm("Discard tracking for this job? The "+fmt(done)+" changes already made stay in Revizto — this only stops the remaining "+fmt(rem)+" from being picked up here.")){PENDING_RESUME=null;JOB=null;try{localStorage.removeItem(jobKey());}catch(e){}b.hidden=true;b.innerHTML="";}};}',
    'if(disc)disc.onclick=()=>{confirmLoad("Discard tracking for this job?","The "+fmt(done)+" changes already made stay in Revizto — this only stops the remaining "+fmt(rem)+" from being picked up here.","Discard tracking").then(ok=>{if(!ok)return;PENDING_RESUME=null;JOB=null;try{localStorage.removeItem(jobKey());}catch(e){}b.hidden=true;b.innerHTML="";});};}', 'confirmLoad("Discard tracking for this job?","The "+fmt(done)+" changes already made stay in Revizto');
  // 6. the `noconn` failure kind (R3, verbatim from the published build's routing)
  src = repOrNative(src, 'if(/Failed to parse SSE/i.test(m))return{k:"gone",',
    '/* the claude.ai runtime reports a connector the viewer has not connected. Distinct from `gone`\n' +
    '     (a removed or rebuilt connector) — the remedy is to connect it, not to re-add an id. Never produced in Cowork. */\n' +
    '  if(/connector not connected for this viewer/i.test(m))return{k:"noconn",t:"This Revizto connector isn’t connected for you",' +
    'd:"Connect it in Claude (Settings → Connectors), allow it for this page when asked, then Reload."};\n' +
    '  if(/Failed to parse SSE/i.test(m))return{k:"gone",', 'if(/connector not connected for this viewer/i.test(m))return{k:"noconn",');
  src = rep(src, 'If the connector was rebuilt, its id changed — add the new id via the Add box in the header, then press Re-check. ' +
    'Connector ids are per-install, so a rebuild always issues new ones.', GONE);
  // 7. copy (R5)
  src = rep(src, 'No connection is configured in this build. Add one by connector id — you can find it in Cowork under the Revizto MCP ' +
    'connector. A connection added here is remembered on this device, but its tools only return data once they have been ' +
    'authorised for this artifact (re-create it through the install skill).', INSTALL_AGAIN);
  src = rep(src, 'This copy of the Blueprint has no connection to Claude\'s MCP bridge, so it cannot read anything and has no ' +
    'bundled data to show instead. Install the Revizto Project Intelligence plugin and run the <b>project-intelligence-dashboard</b> ' +
    'skill on your own computer — that is what authorises the Revizto MCP tools for the artifact. See the README.',
    'This copy of the Blueprint cannot reach the Revizto connectors from this view, so it cannot read anything and has no ' +
    'bundled data to show instead. Allow the Revizto tools from this artifact\'s Permissions menu, or check that the Revizto ' +
    'connector is connected; if it was renamed or re-added since the install, run the <b>project-intelligence-dashboard</b> ' +
    'skill again. See the README.');
  src = rep(src, 'Live brief unavailable here — open in Cowork with the MCP connected, or use a prompt\'s Copy button.',
    'Live brief unavailable here — the Revizto connector or Claude is not available in this view; use a prompt\'s Copy button.');
  return src;
}

// C3: Carbon's saves. Its callers show the text in a box when download() returns false (this viewer cannot save at all);
// a save the viewer declines is their answer; a platform fault shows the same box.
const CARBON_DOWNLOAD = `/* PORT: Carbon's saves go through the downloads capability (dlBlob above). */
function download(name,text,mime){
  if(window.RVZ_DOWNLOADS_OK===false) return false;
  dlBlob(text,mime||"text/csv",name).catch(function(){
    try{ showModalMsg("Save "+name,'<p class="cmeta">Saving files is not available here. Copy the text out of this box.</p>'+
      '<textarea class="ctl" rows="10" style="width:100%" aria-label="'+esc(name)+'">'+esc(text)+'</textarea>'); }catch(e){}
  });
  return true;
}
`;

// R12: the migrator's save comment names no other product
const MIGRATOR_DOWNLOAD = CARBON_DOWNLOAD.replace("/* PORT: Carbon's saves go through", '/* PORT: saves go through');
const CARBON_OPTS = { product: 'carbon', title: 'Revizto Project Intelligence Carbon Blueprint', download: CARBON_DOWNLOAD };
const MIGRATOR_OPTS = { product: 'migrator', title: 'Revizto Project Intelligence Issue Migrator', download: MIGRATOR_DOWNLOAD };

function portCarbon(src, o = CARBON_OPTS) {
  const title = o.title;
  const head = '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n' +
    '<meta name="viewport" content="width=device-width, initial-scale=1">\n';
  if (!src.startsWith(head + `<title>${title}</title>\n`)) throw new PortError('the Carbon build does not start with the expected head');
  if (src.split('/*@@INSTALL_CONNECTORS@@*/').length - 1 !== 1 || !src.includes('CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/]')) {
    throw new PortError('the install marker is missing, repeated, or not inside CONNECTORS=[ ]');
  }
  if (/<input[^>]*type\s*=\s*["']?file/i.test(src)) throw new PortError('a file input survives (drag and drop only)');
  if (/<link[^>]*rel\s*=\s*["']?stylesheet/i.test(src)) throw new PortError('an external stylesheet survives (claude.ai loads stylesheets only from Google Fonts)');
  const tools = carbonTools(src);
  if (!tools.length) throw new PortError('the Carbon build declares no tools');
  // 1. the host supplies the document skeleton: the title, the CDN scripts and the build's own CSS stay
  src = src.slice(head.length);
  src = rep(src, '</style>\n</head>\n<body>\n', '</style>\n\n');
  const tail = '</body>\n</html>';
  if (!src.trimEnd().endsWith(tail)) throw new PortError('the Carbon build does not end with </body></html>');
  src = src.trimEnd().slice(0, -tail.length) + '\n';
  // 2. the host-proof controls (R6) and the shim, before the app script
  // The Carbon build carries design-standard's rvz-controls block itself. Accept it when it is controls.css
  // verbatim and single; refuse an edited or doubled one; inject only when the build has none.
  const ctl = src.split('<style id="rvz-controls">').length - 1;
  if (ctl > 1 || (ctl === 1 && !src.includes(controlsFor('carbon')))) throw new PortError('the build carries a host-proof controls block that is not controls.css verbatim, or more than one');
  src = rep(src, '<script>', (ctl ? '' : controlsFor('carbon')) + shimFor(o.product, tools) + '<script>');
  // 3. the bridge name
  src = src.replace(/\b(HOST_W|window|w)\.cowork\b/g, '$1.RVZ_BRIDGE');
  // 4. copy that names Cowork as the host (conn-standard, as the Matrix) and Carbon's own (C2)
  src = rep(src, '"This page is not running inside Cowork, so it cannot reach any connector.',
    '"This viewer cannot run the Revizto connectors for this page, so it cannot reach any connector.');
  src = rep(src, 'This page is not running inside Cowork, so no connector can be reached from here. ',
    'This viewer cannot run the Revizto connectors for this page, so no connector can be reached from here. ');
  src = rep(src, 'connMsg("warn","<b>No MCP bridge in this host.</b> This page is not running inside Cowork, so no connector can be reached. ',
    'connMsg("warn","<b>No MCP bridge in this host.</b> This viewer cannot run the Revizto connectors for this page ' +
    '(not signed in, connector access declined, or not connected), so no connector can be reached. ');
  const by = 'No connection is configured in this build. Add one by connector id';
  if (src.split(by).length - 1 !== 1) throw new PortError('the connect-by-id sentence does not occur exactly once');
  { const i = src.indexOf(by), j = src.indexOf('</div>', i);
    if (j < 0 || j - i > 400) throw new PortError('the connect-by-id sentence does not end where expected');
    src = src.slice(0, i) + INSTALL_AGAIN + src.slice(j); }
  // 5. saves go through the downloads capability (C3)
  const a = src.indexOf('function download(name,text,mime){ try{ const b=new Blob');
  if (a < 0) throw new PortError('the anchor-download download() is missing');
  const endMark = '}catch(e){ return false; } }\n';
  const b = src.indexOf(endMark, a);
  if (b < 0 || b - a > 600) throw new PortError('the anchor-download download() does not end as expected');
  src = src.slice(0, a) + DLBLOB() + o.download + src.slice(b + endMark.length);
  // 6. remedies that only make sense in Cowork (R5), as the Matrix
  src = rep(src, '    r: ["Open this artifact inside Cowork.",',
    '    r: ["Allow the Revizto tools from this artifact\'s Permissions menu, or check that the Revizto connector is connected.",');
  src = rep(src, 'If the connector was rebuilt, its id changed — add the new id via the Add box, then press Re-check. ' +
    'Connector ids are per-install, so a rebuild always issues new ones.', GONE);
  src = rep(src, '    r: ["Add the connector\'s new id via the Add box, then press Re-check — a rebuilt connector always issues a new id.",',
    '    r: ["Run the install skill again — this page reaches only the connectors the install named, so a rebuilt or renamed connector needs a new install.",');
  // 7. connector names and the not-connected kind (R7), as the Matrix
  src = rep(src, 'function connHostNames() {\n  if (_connNames) return _connNames;\n  _connNames = {};\n',
    'function connHostNames() {\n  if (_connNames) return _connNames;\n  _connNames = {};\n' +
    '  try { (CONNECTORS || []).forEach(function (c) { if (c && c.prefix && c.name) _connNames[c.prefix] = String(c.name); }); } catch (e) {}\n');
  src = rep(src, '   if (/Failed to parse SSE/i.test(m)) return FAIL_TEXT.gone(m);',
    '   if (/connector not connected for this viewer/i.test(m)) return { k: "noconn", t: "This Revizto connector isn’t connected for you", ' +
    'd: "Connect it in Claude (Settings → Connectors), allow it for this page when asked, then Reload." };\n' +
    '   if (/Failed to parse SSE/i.test(m)) return FAIL_TEXT.gone(m);');
  // 8. the Cowork meta block does not exist here (as the Matrix)
  src = rep(src, 'cowork-artifact-meta', 'cowork-artifact-meta-unverified', 2);
  if (src.includes('createObjectURL')) throw new PortError('an object-URL download survives');
  return src;
}

// M3: the Classification Blueprint's saves. dlBlob resolves true (saved) or false (declined) and throws when this viewer
// cannot save; mfSaveFile (js/40_views.js) answers the throw with the copy-from-a-box dialog.
const CLS_DOWNLOAD = `/* PORT: the Classification Blueprint's saves go through the downloads capability (dlBlob above). */
async function mfDownload(name,text,mime){ return dlBlob(text,mime||"text/csv",name); }
`;

function portClassification(src) {
  const title = 'Revizto Project Intelligence Classification Blueprint';
  const head = '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n' +
    '<meta name="viewport" content="width=device-width, initial-scale=1">\n';
  if (!src.startsWith(head + `<title>${title}</title>\n`)) throw new PortError('the Classification build does not start with the expected head');
  if (src.split('/*@@INSTALL_CONNECTORS@@*/').length - 1 !== 1 || !src.includes('CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/]')) {
    throw new PortError('the install marker is missing, repeated, or not inside CONNECTORS=[ ]');
  }
  if (/<input[^>]*type\s*=\s*["']?file/i.test(src)) throw new PortError('a file input survives (drag and drop only)');
  if (/<link\b[^>]*>/i.test(src)) throw new PortError('an external stylesheet or font survives (claude.ai loads stylesheets only from Google Fonts; Geist is embedded)');
  // M1: the controls ship in the build (design-standard 1.7.0); accept them as they are, once, verbatim
  if (src.split('<style id="rvz-controls">').length !== 2 || !src.includes(controlsFor('classification'))) {
    throw new PortError('the build must carry the host-proof controls once, verbatim (design-standard 1.7.0 D5)');
  }
  const tools = carbonTools(src);
  if (!tools.length) throw new PortError('the Classification build declares no tools');
  // 1. the host supplies the document skeleton: the title and the build's own CSS (and its controls block) stay
  src = src.slice(head.length);
  src = rep(src, '</style>\n</head>\n<body>\n', '</style>\n\n');
  const tail = '</body>\n</html>';
  if (!src.trimEnd().endsWith(tail)) throw new PortError('the Classification build does not end with </body></html>');
  src = src.trimEnd().slice(0, -tail.length) + '\n';
  // 2. the shim, before the app script (no second controls block: M1)
  src = rep(src, '<script>', shimFor('classification', tools) + '<script>');
  // 3. the bridge name
  src = src.replace(/\b(HOST_W|window|w)\.cowork\b/g, '$1.RVZ_BRIDGE');
  // 4. copy that names Cowork as the host (conn-standard, as the Matrix) and the Classification Blueprint's own (M2)
  src = rep(src, '"This page is not running inside Cowork, so it cannot reach any connector.',
    '"This viewer cannot run the Revizto connectors for this page, so it cannot reach any connector.');
  src = rep(src, 'This page is not running inside Cowork, so no connector can be reached from here. ',
    'This viewer cannot run the Revizto connectors for this page, so no connector can be reached from here. ');
  src = rep(src, 'connMsg("warn","<b>No MCP bridge in this host.</b> This page is not running inside Cowork, so no connector can be reached. ',
    'connMsg("warn","<b>No MCP bridge in this host.</b> This viewer cannot run the Revizto connectors for this page ' +
    '(not signed in, connector access declined, or not connected), so no connector can be reached. ');
  const by = 'No connection is configured in this build. Add one by connector id';
  if (src.split(by).length - 1 !== 1) throw new PortError('the connect-by-id sentence does not occur exactly once');
  { const i = src.indexOf(by), j = src.indexOf('</div>', i);
    if (j < 0 || j - i > 400) throw new PortError('the connect-by-id sentence does not end where expected');
    src = src.slice(0, i) + INSTALL_AGAIN + src.slice(j); }
  // 5. saves go through the downloads capability (M3)
  const dlA = 'async function mfDownload(name,text,mime){ const b=new Blob';
  const a = src.indexOf(dlA);
  if (a < 0 || src.split(dlA).length !== 2) throw new PortError('the anchor-download mfDownload() is missing or repeated');
  const endMark = 'return true; }\n';
  const b = src.indexOf(endMark, a);
  if (b < 0 || b - a > 400) throw new PortError('the anchor-download mfDownload() does not end as expected');
  src = src.slice(0, a) + DLBLOB() + CLS_DOWNLOAD + src.slice(b + endMark.length);
  // 6. remedies that only make sense in Cowork (R5), as Carbon
  src = rep(src, '    r: ["Open this artifact inside Cowork.",',
    '    r: ["Allow the Revizto tools from this artifact\'s Permissions menu, or check that the Revizto connector is connected.",');
  src = rep(src, 'If the connector was rebuilt, its id changed — add the new id via the Add box, then press Re-check. ' +
    'Connector ids are per-install, so a rebuild always issues new ones.', GONE);
  src = rep(src, '    r: ["Add the connector\'s new id via the Add box, then press Re-check — a rebuilt connector always issues a new id.",',
    '    r: ["Run the install skill again — this page reaches only the connectors the install named, so a rebuilt or renamed connector needs a new install.",');
  // 7. connector names and the not-connected kind (R7), as Carbon
  src = rep(src, 'function connHostNames() {\n  if (_connNames) return _connNames;\n  _connNames = {};\n',
    'function connHostNames() {\n  if (_connNames) return _connNames;\n  _connNames = {};\n' +
    '  try { (CONNECTORS || []).forEach(function (c) { if (c && c.prefix && c.name) _connNames[c.prefix] = String(c.name); }); } catch (e) {}\n');
  src = rep(src, '   if (/Failed to parse SSE/i.test(m)) return FAIL_TEXT.gone(m);',
    '   if (/connector not connected for this viewer/i.test(m)) return { k: "noconn", t: "This Revizto connector isn’t connected for you", ' +
    'd: "Connect it in Claude (Settings → Connectors), allow it for this page when asked, then Reload." };\n' +
    '   if (/Failed to parse SSE/i.test(m)) return FAIL_TEXT.gone(m);');
  // 8. the Cowork meta block does not exist here (as Carbon)
  src = rep(src, 'cowork-artifact-meta', 'cowork-artifact-meta-unverified', 2);
  if (src.includes('createObjectURL')) throw new PortError('an object-URL download survives');
  return src;
}

// R11: the Change Tracker's saving. CT_COWORK_DL is the Cowork build's anchor download (changetracker/build.py COWORK_DL);
// CT_CLAUDE_DL is the earlier release's own claude.ai saving, byte for byte (its downloads capability, Blob retry and copy-box fallback).
const CT_COWORK_DL = "function download(name,text,msg){\n  try{var b=new Blob([text],{type:\"text/csv;charset=utf-8\"}),u=URL.createObjectURL(b),a=document.createElement(\"a\");\n    a.href=u;a.download=name;document.body.appendChild(a);a.click();\n    setTimeout(function(){URL.revokeObjectURL(u);a.remove();},1000);toast(\"Download started: \"+name);}\n  catch(e){copyBox(name,text);}\n}\n";
const CT_CLAUDE_DL = "/* Artifact port: browser downloads are blocked in the viewer, so saving goes through the downloads capability, with a copy box as fallback. */\nvar DL=null;\nfunction getDL(){if(DL===null)DL=(window.claude&&window.claude.use)?Promise.resolve(window.claude.use(\"downloads\")).catch(function(){return null;}):Promise.resolve(null);return DL;}\nfunction download(name,text,msg){\n  getDL().then(function(d){\n    if(!d){copyBox(name,text);return;}\n    d.save({filename:name,data:text}).then(function(){toast(msg);},function(e){\n      var code=String(e&&(e.code||e.name||e.message)||\"\");\n      if(/declin|cancel|dismiss|denied|not_granted|abort/i.test(code)){toast(\"Download cancelled\");return;}\n      d.save({filename:name,data:new Blob([text],{type:\"text/csv;charset=utf-8\"})}).then(function(){toast(msg);},function(){copyBox(name,text);});\n    });\n  });\n}\n";

function portChangeTracker(src) {
  const title = 'Revizto Project Intelligence Change Tracker';
  const head = '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n' +
    '<meta name="viewport" content="width=device-width, initial-scale=1">\n';
  if (!src.startsWith(head + `<title>${title}</title>\n<style>\n`)) throw new PortError('the Change Tracker build does not start with the expected head');
  if (/<input[^>]*type\s*=\s*["']?file/i.test(src)) throw new PortError('a file input survives (drag and drop only)');
  if (/<link[^>]*rel\s*=\s*["']?stylesheet/i.test(src)) throw new PortError('an external stylesheet survives (claude.ai loads stylesheets only from Google Fonts)');
  if (/@@INSTALL_CONNECTORS@@|\bCONNECTORS\s*=\s*\[|callMcpTool|\.cowork\b|use\("mcp"\)/.test(src)) {
    throw new PortError('the Change Tracker build carries a connector or a bridge; it reads files only');
  }
  // T2: design-standard 1.7.0 puts the host-proof controls in the build; accept them as they are, never add a second
  if (src.split('<style id="rvz-controls">').length !== 2 || !src.includes(controlsFor('changetracker'))) {
    throw new PortError('the build must carry the host-proof controls (controls.css) verbatim, exactly once');
  }
  // 1. the host supplies the document skeleton: the title and the build's own CSS stay
  src = src.slice(head.length);
  src = rep(src, '</style>\n</head>\n<body>\n', '</style>\n\n');
  const tail = '</body>\n</html>';
  if (!src.trimEnd().endsWith(tail)) throw new PortError('the Change Tracker build does not end with </body></html>');
  src = src.trimEnd().slice(0, -tail.length) + '\n';
  // 2. saves go through the downloads capability: the earlier release's own route
  src = rep(src, CT_COWORK_DL, CT_CLAUDE_DL);
  if (src.includes('createObjectURL')) throw new PortError('an object-URL download survives');
  return src;
}

export function port(product, src) {
  let out;
  if (product === 'matrix') out = portMatrix(src);
  else if (product === 'blueprint') out = portBlueprint(src);
  else if (product === 'carbon') out = portCarbon(src);
  else if (product === 'changetracker') out = portChangeTracker(src);
  else if (product === 'classification') out = portClassification(src);
  else if (product === 'migrator') out = portCarbon(src, MIGRATOR_OPTS);
  else throw new PortError('unknown product ' + product);
  // post-conditions, both products
  const left = out.match(/\b\w+\.cowork\.\w+/g);
  if (left) throw new PortError('a Cowork bridge reference survives: ' + left.slice(0, 2).join(', '));
  if (/not running inside Cowork|open in Cowork|inside Cowork\.|find it in Cowork|on your own computer — that is what authorises|via the Add box/.test(out)) {
    throw new PortError('copy still sends the user to Cowork or to the Add box');
  }
  if (product === 'changetracker') {
    // R11: a page that reads files only carries no shim, no bridge and no mcp capability
    if (/PORT SHIM|RVZ_BRIDGE|use\("mcp"\)/.test(out)) throw new PortError('a connector shim in a page that reads files only');
  } else if (!out.includes('use("mcp")') || out.split('window.RVZ_BRIDGE = {').length !== 2) throw new PortError('the shim is missing or duplicated');
  if (/@@RVZ_/.test(out)) throw new PortError('a shim placeholder survives');
  if (out.split('<style id="rvz-controls">').length !== 2 || !out.includes(CONTROLS())) throw new PortError('the host-proof controls are missing or duplicated');
  if (product === 'carbon' && /loadSample\(|sample works in full/.test(out)) throw new PortError('carbon: the shim offers a sample, and Carbon ships no sample data');
  if (product === 'migrator' && /Carbon|sample works in full/.test(out)) throw new PortError('migrator: another product\'s name or a sample offer survives');
  if (NATIVE_DIALOG.test(withoutShim(out))) {
    throw new PortError('a native dialog survives (the claude.ai viewer blocks confirm, alert and prompt)');
  }
  if (/mcp__[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i.test(out)) throw new PortError('a connector id is baked in');
  // A release bakes no connector in ANY spelling (Greptile, PR #18): the connector table itself must ship empty, and no
  // prefix key (bare, "quoted" or 'quoted') may carry an mcp__ value in any quote style, nor may any string literal be a
  // connector prefix used as a value (uuid- or name-shaped: hosts that list tools by name, 2026-12-17).
  if (/\bCONNECTORS\s*=\s*\[/.test(out) && !/\bCONNECTORS=\[\/\*@@INSTALL_CONNECTORS@@\*\/\];/.test(out)) throw new PortError('the connector table does not ship empty');
  if (/const CONFIG=\{connectors:\[/.test(out) && !/const CONFIG=\{connectors:\[\n \/\*[\s\S]*?\*\/\n\],readOnly:/.test(out)) throw new PortError('CONFIG.connectors does not ship empty');
  if (/["']?\bprefix["']?\s*:\s*["'`]mcp__[A-Za-z0-9]/.test(out)) throw new PortError('a connector name is baked in');
  if (/[=:(,\[]\s*(["'`])mcp__[A-Za-z0-9]+(?:[_-][A-Za-z0-9]+)*__\1/.test(out)) throw new PortError('a connector prefix is baked in as a value');
  if (/^<!doctype|<html[\s>]|<\/?body>|<\/?head>/im.test(outsideScripts(out))) {
    throw new PortError('a document skeleton tag survives (the Artifact tool supplies it)');
  }
  return out;
}

const sha = b => crypto.createHash('sha256').update(b).digest('hex');

export function check(out = console.log) {
  const bad = [];
  for (const [product, a] of Object.entries(ASSETS)) {
    const dir = path.join(REPO, a.dir);
    let want;
    try { want = port(product, fs.readFileSync(path.join(dir, a.cowork), 'utf8')); }
    catch (e) { bad.push(product); out(`  FAIL  ${product}: the port refuses the Cowork build — ${e.message}`); continue; }
    const have = fs.existsSync(path.join(dir, a.claudeai)) ? fs.readFileSync(path.join(dir, a.claudeai)) : null;
    const same = have && Buffer.compare(have, Buffer.from(want, 'utf8')) === 0;
    if (!same) bad.push(product);
    out((same ? '  PASS  ' : '  FAIL  ') + `${product}: ${a.claudeai} is the port of ${a.cowork}` +
      (same ? '' : ` — committed ${have ? sha(have).slice(0, 12) : '(missing)'}, derived ${sha(want).slice(0, 12)}`));
  }
  return bad;
}

// The block each manifest carries for the claude.ai build: what the install skill checks before publishing.
export function describe(product) {
  const a = ASSETS[product], dir = path.join(REPO, a.dir);
  const cw = fs.readFileSync(path.join(dir, a.cowork));
  const buf = fs.readFileSync(path.join(dir, a.claudeai));
  return {
    file: a.claudeai,
    size: buf.length,
    md5: crypto.createHash('md5').update(buf).digest('hex'),
    sha256: sha(buf),
    portOf: { file: a.cowork, sha256: sha(cw) },
  };
}

export function selftest() {
  const bad = [];
  const refuses = (name, fn) => { try { fn(); bad.push(name); } catch (e) { if (!(e instanceof PortError)) bad.push(name + ' (' + e.message + ')'); } };
  const m = fs.readFileSync(path.join(REPO, ASSETS.matrix.dir, ASSETS.matrix.cowork), 'utf8');
  const b = fs.readFileSync(path.join(REPO, ASSETS.blueprint.dir, ASSETS.blueprint.cowork), 'utf8');
  try { port('matrix', m); port('blueprint', b); } catch (e) { bad.push('the shipped builds port: ' + e.message); }
  refuses('matrix: wrong head', () => port('matrix', m.replace('<!DOCTYPE html>', '<!doctype html>')));
  refuses('matrix: no install marker', () => port('matrix', m.replace('/*@@INSTALL_CONNECTORS@@*/', '')));
  refuses('matrix: no dlBlob', () => port('matrix', m.replace('function dlBlob(text,mime,name){', 'function dlBlob2(text,mime,name){')));
  refuses('matrix: no save flag', () => port('matrix', m.replace('const HOST_SAVE_WRAP=null;', 'const HOST_SAVE_WRAP=0;')));
  refuses('matrix: copy anchor moved', () => port('matrix', m.replace('This page is not running inside Cowork, so no connector', 'This page is not inside Cowork, so no connector')));
  refuses('matrix: second app script', () => port('matrix', m.replace('</style>\n</head>', '</style>\n<script></script>\n</head>')));
  refuses('matrix: file picker back', () => port('matrix', m.replace('<script>', '<script>const HOST_FILE_PICKER=1;')));
  refuses('matrix: a baked connector', () => port('matrix', m.replace('/*@@INSTALL_CONNECTORS@@*/', '/*@@INSTALL_CONNECTORS@@*/{prefix:"mcp__' + ['1a2b3c4d', '1111', '2222', '3333', '444455556666'].join('-') + '__"}')));
  refuses('matrix: a baked connector name', () => port('matrix', m.replace('/*@@INSTALL_CONNECTORS@@*/', '/*@@INSTALL_CONNECTORS@@*/{prefix:"mcp__Revizto_Sydney_MCP__"}')));
  // Greptile (PR #18): every spelling of a baked connector, before or after the marker, is refused
  for (const [k, e] of [['quoted key', '{"prefix":"mcp__Revizto_Sydney_MCP__","name":"Revizto Sydney MCP"}'],
      ['single quotes', "{prefix:'mcp__Revizto_Sydney_MCP__'}"], ['single-quoted key', "{'prefix':'mcp__Revizto_Sydney_MCP__'}"],
      ['template literal', '{prefix:`mcp__Revizto_Sydney_MCP__`}'], ['spaced', '{ prefix : "mcp__Revizto_Sydney_MCP__" }'],
      ['built prefix', '{prefix:P}'], ['string elsewhere', '{}']]) {
    const bake = k === 'string elsewhere' ? s => s.replace('</script>', 'var P="mcp__Revizto_Sydney_MCP__";</script>') : s => s;
    refuses('matrix: a baked connector (' + k + ', after the marker)', () => port('matrix', bake(m.replace('/*@@INSTALL_CONNECTORS@@*/', '/*@@INSTALL_CONNECTORS@@*/' + e))));
    refuses('matrix: a baked connector (' + k + ', before the marker)', () => port('matrix', bake(m.replace('/*@@INSTALL_CONNECTORS@@*/', e + ',/*@@INSTALL_CONNECTORS@@*/'))));
  }
  refuses('blueprint: a baked connector (quoted key)', () => port('blueprint', b.replace('],readOnly:', '{"prefix":"mcp__Revizto_Sydney_MCP__","name":"x"},\n],readOnly:')));
  refuses('matrix: native alert', () => port('matrix', m.replace('</script>', 'alert("x");</script>')));
  refuses('matrix: native confirm through window', () => port('matrix', m.replace('</script>', 'window.confirm ("x");</script>')));
  refuses('matrix: nobridge remedy moved', () => port('matrix', m.replace('Open this artifact inside Cowork.', 'Open this artifact in Cowork.')));
  refuses('matrix: gone remedy moved', () => port('matrix', m.replace('add the new id via the Add box, then', 'add the new id via the Add box and then')));
  // 2.0.0 carries the noconn kind natively: the port refuses only when NEITHER the native kind NOR the anchor to add it is there
  refuses('blueprint: noconn anchor moved', () => port('blueprint', b.replace('if(/Failed to parse SSE/i.test(m))return{k:"gone",', 'if(/Failed to parse SSE/.test(m))return{k:"gone",')
    .replace('if(/connector not connected for this viewer/i.test(m))return{k:"noconn",', 'if(/connector not connected/i.test(m))return{k:"noconn",')));
  refuses('matrix: names anchor moved', () => port('matrix', m.replace('function connHostNames() {\n  if (_connNames)', 'function connHostNames() {\n if (_connNames)')));
  refuses('matrix: gone signature moved', () => port('matrix', m.replace('   if (/Failed to parse SSE/i.test(m)) return FAIL_TEXT.gone(m);', '   if (/Failed to parse SSE/.test(m)) return FAIL_TEXT.gone(m);')));
  refuses('matrix: unported bridge use', () => port('matrix', m.replace('</script>', 'top.cowork.callMcpTool;</script>')));
  refuses('blueprint: wrong head', () => port('blueprint', b.replace('<!doctype html><html lang="en">', '<!DOCTYPE html><html lang="en">')));
  refuses('blueprint: baked connector', () => port('blueprint', b.replace('const CONFIG={connectors:[\n', 'const CONFIG={connectors:[\n{prefix:"x"},\n')));
  refuses('blueprint: no contract', () => port('blueprint', b.replace('const ARG_CONTRACT={', 'const ARG_CONTRACTS={')));
  refuses('blueprint: names anchor moved', () => port('blueprint', b.replace('function connHostNames(){\n  if(_connNames)', 'function connHostNames(){\n if(_connNames)')));
  refuses('blueprint: no-bridge copy moved', () => port('blueprint', b.replace('has no connection to Claude\'s MCP bridge', 'has no link to Claude\'s MCP bridge')));
  refuses('blueprint: native confirm back', () => port('blueprint', b.replace('function closeConfirm()', 'function x(){confirm("y")}\nfunction closeConfirm()')));
  // 2.0.0 carries the in-page Discard confirm natively: neither it nor the 1.0.x native confirm -> refuse
  refuses('blueprint: discard anchor moved', () => port('blueprint', b.replace('confirmLoad("Discard tracking for this job?","The "', 'confirmLoad("Discard this job?","The "')));
  refuses('blueprint: brief copy moved', () => port('blueprint', b.replace('open in Cowork with the MCP connected', 'open Cowork with the MCP connected')));
  refuses('unknown product', () => port('carbonx', m));
  // Carbon: every anchor its port depends on, and each thing it must refuse
  const c = fs.readFileSync(path.join(REPO, ASSETS.carbon.dir, ASSETS.carbon.cowork), 'utf8');
  try { port('carbon', c); } catch (e) { bad.push('the shipped Carbon build ports: ' + e.message); }
  refuses('carbon: wrong head', () => port('carbon', c.replace('<!DOCTYPE html>', '<!doctype html>')));
  refuses('carbon: title moved', () => port('carbon', c.replace('<title>Revizto Project Intelligence Carbon Blueprint</title>', '<title>Carbon</title>')));
  refuses('carbon: no install marker', () => port('carbon', c.replace('/*@@INSTALL_CONNECTORS@@*/', '')));
  refuses('carbon: a baked connector (quoted key)', () => port('carbon', c.replace('CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/]', "CONNECTORS=[{'prefix':'mcp__Revizto_Sydney_MCP__'},/*@@INSTALL_CONNECTORS@@*/]")));
  refuses('carbon: marker outside the table', () => port('carbon', c.replace('CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/]', 'CONNECTORS=[]/*@@INSTALL_CONNECTORS@@*/')));
  refuses('carbon: a baked connector', () => port('carbon', c.replace('CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/]', 'CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/{prefix:"mcp__' + ['1a2b3c4d', '1111', '2222', '3333', '444455556666'].join('-') + '__"}]')));
  refuses('carbon: file input back', () => port('carbon', c.replace('<p id="impMsg"', '<input type="file" id="impFile"><p id="impMsg"')));
  refuses('carbon: external stylesheet back', () => port('carbon', c.replace('<style id="gridjs-theme">', '<link rel="stylesheet" href="https://cdn.jsdelivr.net/x.css"><style id="gridjs-theme">')));
  refuses('carbon: controls block edited', () => port('carbon', c.replace('appearance:none;color-scheme:light', 'appearance:auto;color-scheme:light')));
  refuses('carbon: controls block doubled', () => port('carbon', c.replace('<style id="rvz-controls">', '<style id="rvz-controls"></style>\n<style id="rvz-controls">')));
  refuses('carbon: no tools', () => port('carbon', c.replace('const MOP_TOOLS', 'const MOP_TOOLZ')));
  refuses('carbon: download anchor moved', () => port('carbon', c.replace('function download(name,text,mime){ try{ const b=new Blob', 'function download(name,text,mime){ try{ var b=new Blob')));
  refuses('carbon: boot copy moved', () => port('carbon', c.replace('This page is not running inside Cowork, so no connector can be reached. Carbon ships', 'This page is not inside Cowork, so no connector can be reached. Carbon ships')));
  refuses('carbon: connect-by-id moved', () => port('carbon', c.replace('Add one by connector id', 'Add one by id')));
  refuses('carbon: nobridge remedy moved', () => port('carbon', c.replace('Open this artifact inside Cowork.', 'Open this artifact in Cowork.')));
  refuses('carbon: names anchor moved', () => port('carbon', c.replace('function connHostNames() {\n  if (_connNames)', 'function connHostNames() {\n if (_connNames)')));
  refuses('carbon: gone signature moved', () => port('carbon', c.replace('   if (/Failed to parse SSE/i.test(m)) return FAIL_TEXT.gone(m);', '   if (/Failed to parse SSE/.test(m)) return FAIL_TEXT.gone(m);')));
  refuses('carbon: native alert', () => port('carbon', c.replace('</script>\n</body>', 'alert("x");</script>\n</body>')));
  refuses('carbon: unported bridge use', () => port('carbon', c.replace('</script>\n</body>', 'top.cowork.callMcpTool;</script>\n</body>')));
  // Classification: every anchor its port depends on, and each thing it must refuse
  const f = fs.readFileSync(path.join(REPO, ASSETS.classification.dir, ASSETS.classification.cowork), 'utf8');
  const fblk = controlsFor('classification');
  try { port('classification', f); } catch (e) { bad.push('the shipped Classification build ports: ' + e.message); }
  refuses('classification: wrong head', () => port('classification', f.replace('<!DOCTYPE html>', '<!doctype html>')));
  refuses('classification: title moved', () => port('classification', f.replace('<title>Revizto Project Intelligence Classification Blueprint</title>', '<title>Classification</title>')));
  refuses('classification: no install marker', () => port('classification', f.replace('/*@@INSTALL_CONNECTORS@@*/', '')));
  refuses('classification: marker outside the table', () => port('classification', f.replace('CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/]', 'CONNECTORS=[]/*@@INSTALL_CONNECTORS@@*/')));
  refuses('classification: a baked connector', () => port('classification', f.replace('CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/]', 'CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/{prefix:"mcp__' + ['1a2b3c4d', '1111', '2222', '3333', '444455556666'].join('-') + '__"}]')));
  refuses('classification: file input back', () => port('classification', f.replace('<div id="srcDyn"></div>', '<input type="file" id="x"><div id="srcDyn"></div>')));
  refuses('classification: external font back', () => port('classification', f.replace('<style>\n', '<link rel="stylesheet" href="https://fonts.googleapis.com/x">\n<style>\n')));
  refuses('classification: no tools', () => port('classification', f.replace('const MOP_TOOLS', 'const MOP_TOOLZ')));
  refuses('classification: controls missing', () => port('classification', f.replace(fblk, '')));
  refuses('classification: controls doubled', () => port('classification', f.replace(fblk, fblk + fblk)));
  refuses('classification: controls edited', () => port('classification', f.replace(fblk, fblk.replace('appearance:none', 'appearance:auto'))));
  refuses('classification: download anchor moved', () => port('classification', f.replace('async function mfDownload(name,text,mime){ const b=new Blob', 'async function mfDownload(name,text,mime){ var b=new Blob')));
  refuses('classification: no-bridge copy moved', () => port('classification', f.replace('This page is not running inside Cowork, so no connector can be reached. Use the Export', 'This page is not inside Cowork, so no connector can be reached. Use the Export')));
  refuses('classification: connect-by-id moved', () => port('classification', f.replace('Add one by connector id', 'Add one by id')));
  refuses('classification: native alert', () => port('classification', f.replace('</script>\n</body>', 'alert("x");</script>\n</body>')));
  refuses('classification: unported bridge use', () => port('classification', f.replace('</script>\n</body>', 'top.cowork.callMcpTool;</script>\n</body>')));
  // the Change Tracker: its branch's anchors, and each thing it must refuse
  const t = fs.readFileSync(path.join(REPO, ASSETS.changetracker.dir, ASSETS.changetracker.cowork), 'utf8');
  const tctl = controlsFor('changetracker');
  try { port('changetracker', t); } catch (e) { bad.push('the shipped Change Tracker build ports: ' + e.message); }
  refuses('changetracker: wrong head', () => port('changetracker', t.replace('<!DOCTYPE html>', '<!doctype html>')));
  refuses('changetracker: title moved', () => port('changetracker', t.replace('<title>Revizto Project Intelligence Change Tracker</title>', '<title>Change Tracker</title>')));
  refuses('changetracker: file input back', () => port('changetracker', t.replace('<p class="ct-dropmsg"', '<input type="file" id="f"><p class="ct-dropmsg"')));
  refuses('changetracker: external stylesheet back', () => port('changetracker', t.replace('<style>\n', '<link rel="stylesheet" href="https://cdn.jsdelivr.net/x.css"><style>\n')));
  refuses('changetracker: a connector table', () => port('changetracker', t.replace('</script>\n</body>', 'var CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/];</script>\n</body>')));
  refuses('changetracker: a bridge call', () => port('changetracker', t.replace('</script>\n</body>', 'window.cowork.callMcpTool("x");</script>\n</body>')));
  refuses('changetracker: controls missing', () => port('changetracker', t.replace(tctl, '')));
  refuses('changetracker: controls doubled', () => port('changetracker', t.replace(tctl, tctl + tctl)));
  refuses('changetracker: controls edited', () => port('changetracker', t.replace(tctl, tctl.replace('appearance:none', 'appearance:auto'))));
  refuses('changetracker: download anchor moved', () => port('changetracker', t.replace(CT_COWORK_DL, CT_COWORK_DL.replace('a.download=name;', 'a.download=String(name);'))));
  refuses('changetracker: an object-URL download left over', () => port('changetracker', t.replace('</script>\n</body>', 'URL.createObjectURL(new Blob([]));</script>\n</body>')));
  refuses('changetracker: native alert', () => port('changetracker', t.replace('</script>\n</body>', 'alert("x");</script>\n</body>')));
  // R12: the Issue Migrator, Carbon's branch with its own title, shim sentence and save comment
  const g = fs.readFileSync(path.join(REPO, ASSETS.migrator.dir, ASSETS.migrator.cowork), 'utf8');
  try { port('migrator', g); } catch (e) { bad.push('the shipped Issue Migrator build ports: ' + e.message); }
  refuses('migrator: title moved', () => port('migrator', g.replace('<title>Revizto Project Intelligence Issue Migrator</title>', '<title>Migrator</title>')));
  refuses('migrator: no install marker', () => port('migrator', g.replace('/*@@INSTALL_CONNECTORS@@*/', '')));
  refuses('migrator: a baked connector', () => port('migrator', g.replace('CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/]', 'CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/{prefix:"mcp__' + ['1a2b3c4d', '1111', '2222', '3333', '444455556666'].join('-') + '__"}]')));
  refuses('migrator: download anchor moved', () => port('migrator', g.replace('function download(name,text,mime){ try{ const b=new Blob', 'function download(name,text,mime){ try{ var b=new Blob')));
  refuses('migrator: native confirm', () => port('migrator', g.replace('</script>\n</body>', 'confirm("x");</script>\n</body>')));
  refuses('migrator: another product named', () => port('migrator', g.replace('</script>\n</body>', 'var t="Carbon";</script>\n</body>')));
  refuses('migrator: no tools', () => port('migrator', g.replace('const MOP_TOOLS', 'const MOP_TOOLZ')));
  // the skeleton check looks only outside scripts, however a script tag is spelt
  const SKEL = /^<!doctype|<html[\s>]|<\/?body>|<\/?head>/im;
  const cases = [
    ['a stray <body> outside scripts is found', 'x<body>y', true],
    ['a <body> inside a script is ignored', '<script>var a="<body>";</script>', false],
    ['an upper-case <SCRIPT> block is ignored', '<SCRIPT type="x">var a="<body>"</SCRIPT >', false],
    ['nested script spelling cannot hide a tag', '<scr<script></script>ipt><body>', true],
    ['nested script spelling does not rebuild a script tag', '<scr<script></script>ipt>', false],
    ['an unclosed script runs to the end', 'a<script>var b="<body>"', false],
    ['<scripts> is not a script tag', '<scripts><body></scripts>', true],
  ];
  for (const [name, input, want] of cases) {
    const rest = outsideScripts(input);
    const got = SKEL.test(rest) || (name.includes('rebuild') && /<script/i.test(rest));
    if (got !== want) bad.push('outsideScripts: ' + name);
  }
  return bad;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  if (args.includes('--selftest')) {
    const bad = selftest();
    console.log(bad.length ? 'SELFTEST FAIL: ' + bad.join('; ') : 'SELFTEST PASS — the port refuses every input it cannot fully apply');
    process.exit(bad.length ? 1 : 0);
  }
  if (args.includes('--write-matrix-manifest')) {
    // Run after package_release.py has written the Matrix manifest: adds the claude.ai block, touching nothing else.
    const a = ASSETS.matrix, mf = path.join(REPO, a.dir, 'manifest.json');
    const bad = check(() => {});
    if (bad.includes('matrix')) { console.error('refused: ' + a.claudeai + ' is not the port of ' + a.cowork + ' — run the port first'); process.exit(1); }
    const man = JSON.parse(fs.readFileSync(mf, 'utf8'));
    if (!man.md5) { console.error('refused: the Matrix manifest is unfilled (package_release.py has not passed)'); process.exit(1); }
    man.claudeai = describe('matrix');
    fs.writeFileSync(mf, JSON.stringify(man, null, 2) + '\n');
    console.log('wrote the claude.ai block of ' + path.relative(REPO, mf) + '  sha256 ' + man.claudeai.sha256.slice(0, 12));
    process.exit(0);
  }
  if (args.includes('--check')) {
    console.log('claude.ai builds are the port of the Cowork builds');
    process.exit(check().length ? 1 : 0);
  }
  if (args.length !== 3) { console.error('usage: port.mjs <matrix|blueprint|carbon|classification|changetracker|migrator> <cowork.html> <out.html> | --check | --selftest'); process.exit(2); }
  try {
    const out = port(args[0], fs.readFileSync(args[1], 'utf8'));
    fs.writeFileSync(args[2], out);
    console.log(`wrote ${args[2]}  ${Buffer.byteLength(out).toLocaleString('en-NZ')} B  sha256 ${sha(Buffer.from(out)).slice(0, 12)}`);
  } catch (e) {
    if (e instanceof PortError) { console.error('PORT REFUSED: ' + e.message); process.exit(1); }
    throw e;
  }
}
