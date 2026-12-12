/* Issue Creator from CSV: choose where and what, download the template, upload the filled-in file, check the preview, create the issues one by one. */
const $ = (s) => document.querySelector(s);
const mk = RV.mk;
const BASE = '/api/issue-creator-from-csv';
const TOKEN = (document.querySelector('meta[name="rv-token"]') || {}).content || '';
const S = {conns: [], conn: '', licenses: [], license: '', projects: [], project: '', origin: '', plan: null, results: {}, running: false, stop: false, error: '', notice: '', loading: false, limits: {maxIssues: 1000}, problemsOnly: false, wake: null};
const curConn = () => S.conns.find((c) => c.id === S.conn) || null;
const signedIn = () => { const c = curConn(); return !!(c && c.signedIn); };
const canCreate = () => !!(RV.session && RV.session.writesAllowed);
const curProject = () => S.projects.find((p) => p.uuid === S.project) || null;
const kb = (n) => (n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB');
const plural = (n, w) => n + ' ' + w + (n === 1 ? '' : 's');

/* ---------- account, project ---------- */
function renderSelects() {
  RV.fillAccountSelect($('#sel_conn'), S.conns, S.conn, (v) => { if (S.running) return; S.conn = v; invalidate(); loadLicenses(); });
  $('#sel_conn').disabled = S.running;   /* the run keeps going to the account it started with, so the choice stays put until it ends */
  RV.projectPicker($('#proj_pick'), {licenses: S.licenses, value: S.project, disabled: !S.conn || !signedIn() || S.loading || S.running, placeholder: !S.conn ? 'Choose a Revizto account first' : S.loading ? 'Loading projects…' : 'Choose a project',
    onPick: (l, p) => { S.license = l.uuid; S.project = p.uuid; invalidate(); renderAll(); }});
  $('#proj_note').textContent = !S.conn ? 'Choose a Revizto account first' : !signedIn() ? 'Sign in to this account first' : S.loading ? 'Loading projects…' : '';
}
function renderSignin() {
  const el = $('#signin'); el.replaceChildren();
  const show = !!(curConn() && !signedIn()); el.hidden = !show; if (!show) return;
  const b = mk('button', 'ap-btn', 'Sign in to Revizto'); b.type = 'button';
  b.addEventListener('click', async () => {
    const w = window.open('about:blank', '_blank');
    try { const r = await RV.api('/api/connections/signin', {id: S.conn}); if (!w) throw new Error('Your browser blocked the sign-in tab. Allow pop-ups for this page, then press Sign in again.'); w.location.href = r.url; S.notice = 'Finish signing in in the new browser tab. This page continues on its own.'; renderMsg(); waitForSignin(); }
    catch (e) { if (w) w.close(); S.error = e.message; renderMsg(); }
  });
  el.append(b);
}
let signinTimer = null;
function waitForSignin() {
  clearInterval(signinTimer); const t0 = Date.now();
  signinTimer = setInterval(async () => {
    try { S.conns = await RV.api('/api/connections'); } catch (e) { return; }   /* only the account state: the choices the user made meanwhile stay as they are */
    if (signedIn()) { clearInterval(signinTimer); S.notice = ''; S.error = ''; loadLicenses(true); }
    else if (Date.now() - t0 > 300000) { clearInterval(signinTimer); S.notice = ''; renderMsg(); }
  }, 1500);
}
function signedOut(connId) { const c = S.conns.find((x) => x.id === connId); if (c) c.signedIn = false; }
function fail(e, what, connId) {
  if (e.auth) { signedOut(connId || S.conn); if (!connId || connId === S.conn) S.error = 'Your Revizto session ended. Sign in again.'; } else S.error = what + ': ' + e.message;
  renderAll();
}
async function loadLicenses(keep) {   /* keep: the same account is being refreshed (after a sign-in), so a project chosen already stays chosen if it still exists */
  S.licenses = []; S.projects = []; if (!keep) S.license = S.project = ''; S.error = ''; S.loading = false;
  renderAll();
  if (!signedIn()) return;
  const conn = S.conn, stale = () => S.conn !== conn;
  S.loading = true; renderAll();
  try {
    const r = await RV.api('/api/accounts?connection=' + conn); if (stale()) return;
    if (!r.accounts.length) { S.loading = false; S.error = 'This Revizto account has no license this app can use.'; return renderAll(); }
    const lic = await RV.api('/api/license-projects?connection=' + conn + '&account=' + r.accounts[0].uuid); if (stale()) return;
    S.licenses = lic; S.projects = lic.flatMap((l) => l.projects);
  } catch (e) { if (stale()) return; S.loading = false; return fail(e, 'Projects'); }
  S.loading = false;
  if (keep && S.project && !S.projects.some((p) => p.uuid === S.project)) { S.license = S.project = ''; invalidate(); return; }   /* the chosen project is gone: only then is the preview discarded */
  renderAll();
}

/* ---------- the issue origin, its options and the CSV template ---------- */
const COLS = {
  common: [['Issue Title', 'Up to 255 characters. May be blank.'], ['Stamp', 'The stamp abbreviation (up to 4 characters), exactly as in Revizto. Blank: no stamp. A stamp fills the blank cells below with its own defaults.'],
    ['Issue type', 'The issue type name, as in Revizto. Blank: the stamp\'s type; with a Status but no stamp type, "Standard issue"; otherwise none.'], ['Status', 'The status name, as in Revizto. It must belong to the issue type\'s workflow. Blank: Revizto\'s starting status.'],
    ['Priority', 'blocker, critical, major, minor, trivial or none.'], ['Assignee', 'An email address.'], ['Reporter', 'An email address. Blank: you.'], ['Deadline', 'Like 2026-12-31 or 2026-12-31 17:30.'],
    ['Tags', 'Separated with |, for example site|urgent.'], ['Watchers', 'Emails separated with |.'], ['Public', 'Yes or No.'], ['Comment', 'Text added as a comment.'],
    ['Image file', 'A .png or .jpg file inside the Pictures and Attachments Folder. It becomes the issue picture and a markup comment.'], ['Attachment files', 'Files inside the Pictures and Attachments Folder, separated with |. Each is added as a file comment.']],
  note: 'For Priority, Assignee, Tags, Watchers and Deadline, a blank cell uses the stamp\'s default, and [none] sends nothing even if the stamp has a default.'
};
function renderHelp() {
  const el = $('#col_help'); el.replaceChildren();
  const t = mk('table'), rows = [];
  if (S.origin === '2d') rows.push(['Sheet path, number, title', 'Filled in for you: they tell you which sheet each row is. Copy a row to create several issues on the same sheet. Rows with nothing filled in besides these are skipped.'], ['X (0 to 1 from left), Y (0 to 1 from bottom)', 'Where on the sheet, as a share of its width and height. Blank: the centre.']);
  if (S.origin === '3d') rows.push(['X, Y, Z', 'The position in Revizto model coordinates, in the unit chosen in step 3. All three are needed.']);
  rows.push(...COLS.common);
  for (const [a, b] of rows) { const tr = mk('tr'); tr.append(mk('th', '', a), mk('td', '', b)); t.append(tr); }
  el.append(t, mk('p', 'ap-note', COLS.note), mk('p', 'ap-note', 'Leave the first columns of the CSV template (marked "do not edit") as they are, also in rows you add or copy.'));
}
function renderOrigin() {
  $('#f_unit').hidden = $('#f_cam').hidden = S.origin !== '3d';
  renderHelp();
}
function dl(name, text) {
  const a = mk('a'); a.href = URL.createObjectURL(new Blob([text], {type: 'text/csv;charset=utf-8'})); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
async function downloadTemplate() {
  const q = new URLSearchParams({connection: S.conn, project: S.project, origin: S.origin, unit: $('#o_unit').value, separator: $('#o_sep').value});
  $('#btn_tpl').disabled = true; $('#tpl_note').textContent = S.origin === '2d' ? 'Reading the project\'s sheets…' : '';
  try { const r = await RV.api(BASE + '/template?' + q); dl(r.filename, r.text); $('#tpl_note').textContent = S.origin === '2d' ? 'CSV template saved with ' + plural(r.rows, 'sheet') + '.' : 'CSV template saved.'; }
  catch (e) { $('#tpl_note').textContent = ''; fail(e, 'CSV template'); }
  renderTemplateBtn();
}
function renderTemplateBtn() { $('#btn_tpl').disabled = !(S.origin && S.project && signedIn()) || S.running; }

/* an uploaded file is bound to the choices it was checked with: changing any of them discards the preview */
let previewGen = 0;   /* every upload and every change of a choice starts a new generation: an answer for an older one is thrown away */
function invalidate() {
  if (S.running) return;
  previewGen++;
  if (S.plan || S.checking) { S.plan = null; S.results = {}; S.checking = false; S.notice = 'The choices changed, so the file needs to be uploaded again.'; }
  renderAll();
}

/* ---------- upload and preview ---------- */
async function sendFile(file) {
  if (S.running) return;   /* a run in progress owns the preview and the results */
  const p = curProject();
  if (!S.conn || !signedIn() || !p) { S.error = 'Choose the account and the project first.'; return renderAll(); }
  if (!S.origin) { S.error = 'Choose the issue origin first.'; return renderAll(); }
  const gen = ++previewGen; S.checking = true;
  S.error = ''; S.notice = 'Checking ' + file.name + '…'; S.plan = null; S.results = {}; renderAll();
  const q = new URLSearchParams({connection: S.conn, project: S.project, project_id: p.id, origin: S.origin, unit: $('#o_unit').value, camera: $('#o_cam').value, folder: $('#o_folder').value.trim(), name: file.name});
  const conn = S.conn, project = S.project;
  let r, d = {};
  try { r = await fetch(BASE + '/preview?' + q, {method: 'POST', headers: {'X-Token': TOKEN, 'Content-Type': 'application/octet-stream'}, body: file}); } catch (e) { if (gen !== previewGen) return; S.checking = false; S.notice = ''; S.error = 'Could not reach the local program.'; return renderAll(); }
  try { d = await r.json(); } catch (e) { d = {}; }
  if (gen !== previewGen || conn !== S.conn || project !== S.project) return;   /* the file or a choice changed while this one was being checked */
  S.checking = false;
  S.notice = '';
  if (!r.ok) { if (d.auth) { signedOut(conn); S.error = 'Your Revizto session ended. Sign in again.'; } else S.error = d.error || ('HTTP ' + r.status); return renderAll(); }
  S.plan = d; S.results = {}; renderAll();
}

function todoRows() {
  if (!S.plan) return [];
  return S.plan.rows.filter((r) => r.state !== 'error' && !r.previous && !['created', 'created_warn', 'unknown'].includes((S.results[r.row] || {}).state));
}
function resultText(res) {
  if (res.state === 'created') return 'Created' + (res.number ? ' (issue ' + res.number + ')' : '');
  if (res.state === 'created_warn') return 'Created' + (res.number ? ' (issue ' + res.number + ')' : '') + '. ' + res.message;
  if (res.state === 'unknown') return 'Unknown outcome, check Revizto. ' + res.message;
  return 'Failed: ' + res.message;
}
function renderPreview() {
  const host = $('#preview'), n = $('#notice'); host.replaceChildren(); n.replaceChildren(); n.hidden = true;
  const d = S.plan; if (!d) return;
  const c = d.counts;
  const prev = d.previous || {created: 0, unknown: 0};
  if (prev.created || prev.unknown) {
    n.hidden = false;
    const lines = [];
    if (prev.created) lines.push(plural(prev.created, 'row') + ' of this file ' + (prev.created === 1 ? 'was' : 'were') + ' already created in an earlier run and will be skipped.');
    if (prev.unknown) lines.push(plural(prev.unknown, 'row') + (prev.unknown === 1 ? ' has' : ' have') + ' an unknown outcome from an earlier run (the program stopped before Revizto answered). They are skipped: look for them in Revizto before adding them again.');
    n.append(mk('span', '', lines.join(' ')));
    const b = mk('button', 'ap-btn alt', 'Forget saved progress'); b.type = 'button'; b.disabled = S.running || S.forgetting;
    b.addEventListener('click', async () => {
      if (S.forgetting || S.running) return;
      const gen = previewGen;   /* an answer for a plan that is no longer the one on screen is thrown away */
      S.forgetting = true; renderAll();   /* Create stays off until the answer is in, so a run cannot start on the old list of rows */
      try { const r = await RV.api(BASE + '/forget', {import: d.import}); if (gen === previewGen && S.plan === d) S.plan = Object.assign(S.plan, r); } catch (e) { if (gen === previewGen && S.plan === d) S.error = e.message; }
      S.forgetting = false; renderAll();
    });
    n.append(b);
  }
  const sum = mk('div', 'cv-sum');
  const stat = (cls, num, label) => { const s = mk('span', cls); s.append(mk('b', '', String(num)), document.createTextNode(' ' + label)); sum.append(s); };
  stat('ok', c.ok, 'ready'); stat('warn', c.warning, 'with a warning'); stat('bad', c.error, 'with errors (will be skipped)'); stat('', c.skipped, 'empty rows ignored');
  host.append(sum);
  if (d.extra && d.extra.length) host.append(mk('p', 'ap-note cv-warn', 'These columns are not part of the CSV template and are ignored: ' + d.extra.join(', ') + '.'));
  const tools = mk('div', 'cv-tools'), lab = mk('label', 'cv-check'), cb = mk('input'); cb.type = 'checkbox'; cb.checked = S.problemsOnly;
  cb.addEventListener('change', () => { S.problemsOnly = cb.checked; renderPreview(); });
  lab.append(cb, document.createTextNode(' Show only rows with errors or warnings')); tools.append(lab); host.append(tools);
  const t = mk('table', 'cv-table'), head = mk('tr');
  for (const h of ['Row', 'Issue Title', 'Check', 'What will be sent', 'Result']) head.append(mk('th', '', h));
  t.append(mk('thead')); t.firstChild.append(head);
  const body = mk('tbody'); let shown = 0;
  for (const r of d.rows) {
    if (S.problemsOnly && r.state === 'ok') continue;
    if (++shown > 1500) break;
    const tr = mk('tr'), res = S.results[r.row];
    tr.append(mk('td', 'cv-n', String(r.row)), mk('td', '', r.title || '(no title)'), mk('td', 'cv-st ' + r.state, r.state === 'ok' ? 'OK' : r.state === 'warning' ? 'Warning' : 'Error'));
    const m = mk('td', 'cv-msg');
    for (const e of r.errors) m.append(mk('div', 'cv-bad', e));
    for (const w of r.warnings) m.append(mk('div', 'cv-warn', w));
    const sent = mk('div', 'cv-res');
    for (const [k, v] of Object.entries(r.resolved)) { const s = mk('span'); s.append(mk('b', '', k + ': '), document.createTextNode(v)); sent.append(s); }
    m.append(sent); tr.append(m);
    const rs = mk('td', 'cv-msg ' + (res ? (res.state === 'created' ? 'cv-ok' : res.state === 'failed' ? 'cv-bad' : 'cv-warn') : ''), res ? resultText(res) : r.previous ? (r.previous === 'created' || r.previous === 'created_warn' ? 'Already created earlier' : 'Unknown outcome earlier') : '');
    tr.append(rs); body.append(tr);
  }
  t.append(body);
  const sc = mk('div', 'cv-scroll'); sc.append(t); host.append(sc);
  if (shown > 1500) host.append(mk('p', 'ap-note', 'Showing the first 1,500 rows. All rows are checked and used.'));
  if (d.files.length) {
    const det = mk('details', 'cv-files'), s = mk('summary', '', plural(d.files.length, 'file') + ' will be uploaded to Revizto (' + kb(d.files.reduce((a, f) => a + f.size, 0)) + ')');
    const ul = mk('ul'); for (const f of d.files.slice(0, 500)) ul.append(mk('li', '', f.path + ' · ' + kb(f.size)));
    if (d.files.length > 500) ul.append(mk('li', '', '… and ' + (d.files.length - 500) + ' more'));
    det.append(s, ul); host.append(det);
  }
  renderDownloads(host);
}
function renderDownloads(host) {
  /* rows handled in an earlier run count too, so the reports can be downloaded as soon as there is a preview */
  const vals = S.plan.rows.map((r) => S.results[r.row] || (r.previous ? {state: r.previous} : null)).filter(Boolean), cnt = (s) => vals.filter((x) => x.state === s).length;
  const box = mk('div', 'cv-dl');
  const add = (label, which, n) => { const b = mk('button', 'ap-btn alt', label + (n === undefined ? '' : ' (' + n + ')')); b.type = 'button'; b.addEventListener('click', async () => { try { const r = await RV.api(BASE + '/report?import=' + S.plan.import + '&which=' + which); dl(r.filename, r.text); } catch (e) { S.error = e.message; renderMsg(); } }); box.append(b); };
  host.append(mk('p', 'ap-note', 'Created: ' + (cnt('created') + cnt('created_warn')) + ' · failed: ' + cnt('failed') + ' · unknown outcome: ' + cnt('unknown') + ' · rows with errors in the file: ' + S.plan.counts.error + '.'));
  add('Download the full report', 'full');
  add('Download failed rows to fix and upload again', 'failed', cnt('failed') + S.plan.counts.error);
  add('Download rows needing attention', 'attention', cnt('unknown') + cnt('created_warn'));
  host.append(box);
}

/* ---------- messages and the go button ---------- */
function renderMsg() {
  const m = $('#msg'); m.className = 'ap-msg' + (S.error ? ' err' : ''); m.textContent = S.error || S.notice || '';
}
function renderGo() {
  const n = todoRows().length, go = $('#btn_go');
  go.disabled = S.running || S.forgetting || !n || !S.project || !signedIn() || !canCreate();
  go.textContent = S.running ? 'Creating…' : n ? 'Create ' + plural(n, 'issue') : 'Create issues';
  $('#btn_stop').hidden = !S.running;
  go.title = !go.disabled ? '' : S.running ? 'Creating the issues…' : !canCreate() ? 'Read-only is on. Untick Read-only in the page header to create issues.' : !signedIn() ? 'Sign in to the Revizto account first.'
    : !S.project ? 'Choose a project first.' : !S.plan ? 'Upload a CSV file first.' : !n ? 'There is nothing left to create.' : '';
  $('#ro_note').hidden = canCreate();
}
function renderAll() {
  renderSelects(); renderSignin(); renderOrigin(); renderTemplateBtn(); renderPreview(); renderMsg(); renderGo();
  const drop = $('#drop'), ok = !!(S.project && S.origin && signedIn());
  drop.classList.toggle('off', !ok); drop.setAttribute('aria-disabled', ok ? 'false' : 'true'); drop.tabIndex = ok ? 0 : -1;
  $('#drop_t').textContent = ok ? 'Drag and drop the filled-in CSV here, or click to browse' : 'Choose the account, project and issue origin first';
  for (const el of document.querySelectorAll('input[name=origin], #o_unit, #o_cam, #o_sep, #o_folder')) el.disabled = S.running;
}

/* ---------- creating ---------- */
const fmtTime = (s) => (s >= 3600 ? Math.floor(s / 3600) + ' h ' + Math.round((s % 3600) / 60) + ' min' : s >= 60 ? Math.round(s / 60) + ' min' : Math.max(1, Math.round(s)) + ' s');
async function go() {
  const proj = curProject(), plan = S.plan;
  if (!plan || !proj) return;
  if (S.forgetting) return;
  const todo = todoRows(); if (!todo.length) return;
  const files = plan.files.length;
  if (!window.confirm('Create ' + plural(todo.length, 'issue') + ' (' + 'issue origin ' + ({none: 'None', '2d': '2D', '3d': '3D'}[S.origin]) + ') in the project "' + proj.title + '"?' + (files ? '\n\n' + plural(files, 'file') + ' from your computer will be uploaded to Revizto.' : '') + '\n\nThese are real issues in Revizto. This cannot be undone from here. Keep this page open until it finishes: closing it stops the run.')) return;
  S.running = true; S.stop = false; S.error = S.notice = ''; renderAll();   /* locked before the request goes out, so a second click or a changed choice cannot interfere */
  let start;
  try { start = await RV.api(BASE + '/run/start', {import: plan.import, skip_created: true}); } catch (e) { S.running = false; renderAll(); return fail(e, 'Could not start'); }
  $('#progress').hidden = false; $('#btn_stop').disabled = false; renderAll();
  window.addEventListener('beforeunload', leaveGuard);
  try { if (navigator.wakeLock) S.wake = await navigator.wakeLock.request('screen'); } catch (e) { S.wake = null; }
  const rows = start.rows, t0 = Date.now(); let done = 0, fails = 0, lastFail = '';
  for (const n of rows) {
    if (S.stop) break;
    $('#bar').style.width = Math.round(100 * done / rows.length) + '%';
    if (done >= 3) $('#eta').textContent = 'About ' + fmtTime(((Date.now() - t0) / done) * (rows.length - done) / 1000) + ' left';
    try {
      const res = await RV.api(BASE + '/create-row', {import: plan.import, row: n});
      S.results[n] = res; done++;
      if (res.state === 'failed' || res.state === 'unknown') {
        fails = res.message === lastFail ? fails + 1 : 1; lastFail = res.message;
        if (fails >= 5) { S.error = 'Paused after ' + plural(fails, 'failure') + ' in a row with the same message: ' + res.message + ' Fix the cause, then press Create again.'; break; }
      } else { fails = 0; lastFail = ''; }
    } catch (e) {
      if (e.auth) { signedOut(S.conn); S.error = 'Your Revizto session ended. Sign in again, then press Create again: rows already created are skipped.'; }
      else S.error = 'Stopped at row ' + n + ': ' + e.message;
      break;
    }
    renderPreview();
  }
  S.running = false; $('#progress').hidden = true; $('#bar').style.width = '0'; $('#eta').textContent = '';
  window.removeEventListener('beforeunload', leaveGuard);
  try { if (S.wake) await S.wake.release(); } catch (e) { /* already released */ } S.wake = null;
  try { await RV.api(BASE + '/run/end', {import: plan.import}); } catch (e) { /* the run is released on its own after a few minutes */ }
  const vals = Object.values(S.results), made = vals.filter((x) => x.state === 'created' || x.state === 'created_warn').length;
  if (!S.error) S.notice = (S.stop ? 'Stopped. ' : 'Done. ') + plural(made, 'issue') + ' created in total' + (vals.some((x) => x.state === 'failed' || x.state === 'unknown' || x.state === 'created_warn') ? '. Some rows need attention: see the table and the downloads below.' : '.');
  renderAll();
}
function leaveGuard(e) { e.preventDefault(); e.returnValue = ''; }

(async function init() {
  try { await RV.ready; S.limits = await RV.api(BASE + '/status'); S.conns = await RV.api('/api/connections'); const st = await RV.api('/api/settings'); $('#o_unit').value = st.unit; $('#o_sep').value = st.separator; $('#o_cam').value = st.cameraHeight; $('#o_folder').value = st.csvFolder; $('#nosave').hidden = st.clientData.saving; }
  catch (e) { if (!e.terms) { S.error = 'Could not reach the local program: ' + e.message; renderMsg(); } return; }
  $('#lim_n').textContent = S.limits.maxIssues.toLocaleString('en-US');
  for (const r of document.querySelectorAll('input[name=origin]')) r.addEventListener('change', () => { S.origin = r.value; invalidate(); });
  const picked = document.querySelector('input[name=origin]:checked'); S.origin = picked ? picked.value : '';   // the browser restores a ticked radio after a reload, without a change event
  const camNote = () => { const m = $('#o_unit').value === 'meters'; $('#cam_note').textContent = 'In ' + (m ? 'meters' : 'feet') + ', the unit chosen in step 3. The camera looks straight down at the issue.'; };
  $('#o_cam').addEventListener('input', invalidate);
  $('#o_unit').addEventListener('change', () => { camNote(); invalidate(); });
  $('#o_folder').addEventListener('input', invalidate);
  $('#btn_tpl').addEventListener('click', downloadTemplate);
  $('#btn_go').addEventListener('click', go);
  $('#btn_stop').addEventListener('click', () => { S.stop = true; $('#btn_stop').disabled = true; $('#msg').textContent = 'Stopping after the current issue finishes…'; });
  const drop = $('#drop'), ok = () => !!(S.project && S.origin && signedIn());
  for (const ev of ['dragenter', 'dragover']) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('over'); });
  for (const ev of ['dragleave', 'drop']) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('over'); });
  drop.addEventListener('drop', (e) => { if (ok() && e.dataTransfer.files[0]) sendFile(e.dataTransfer.files[0]); });
  drop.addEventListener('click', () => { if (ok() && !S.running) $('#file_in').click(); });
  drop.addEventListener('keydown', (e) => { if ((e.key === 'Enter' || e.key === ' ') && ok() && !S.running) { e.preventDefault(); $('#file_in').click(); } });
  $('#file_in').addEventListener('change', (e) => { if (e.target.files[0]) sendFile(e.target.files[0]); e.target.value = ''; });
  window.addEventListener('rv-mode', () => { S.error = ''; renderAll(); });
  camNote(); renderAll();
})();
