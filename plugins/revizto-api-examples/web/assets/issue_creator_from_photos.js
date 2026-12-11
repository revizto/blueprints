/* Issue Creator from Photos: choose where, add photos, set the options, create one issue per photo. */
const $ = (s) => document.querySelector(s);
const mk = RV.mk;
const BASE = '/api/issue-creator-from-photos';
const TOKEN = (document.querySelector('meta[name="rv-token"]') || {}).content || '';
const S = {conns: [], conn: '', licenses: [], license: '', projects: [], project: '', stamps: null, stamp: '', photos: [], deps: null, running: false, stop: false, epoch: 0, error: '', notice: '', epsgOk: true};
const curConn = () => S.conns.find((c) => c.id === S.conn) || null;
const signedIn = () => { const c = curConn(); return !!(c && c.signedIn); };
const canCreate = () => !!(RV.session && RV.session.writesAllowed);
const kb = (n) => (n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB');

/* ---------- uploads: the raw file goes to the local program ---------- */
async function upload(file) {
  let r; try { r = await fetch(BASE + '/photo?name=' + encodeURIComponent(file.name), {method: 'POST', headers: {'X-Token': TOKEN, 'Content-Type': 'application/octet-stream'}, body: file}); } catch (e) { throw new Error('Could not reach the local program.'); }
  let d = {}; try { d = await r.json(); } catch (e) { d = {}; }
  if (!r.ok) throw new Error(d.error || ('HTTP ' + r.status));
  return d;
}

/* ---------- selects ---------- */
function fill(sel, placeholder, items, current, onPick, disabled) {
  sel.replaceChildren(new Option(placeholder, ''), ...items.map((i) => new Option(i.label, i.value)));
  sel.value = current || ''; sel.disabled = !!disabled; sel.onchange = () => onPick(sel.value);
}

function renderSelects() {
  RV.fillAccountSelect($('#sel_conn'), S.conns, S.conn, (v) => { S.conn = v; loadLicenses(); });
  RV.projectPicker($('#proj_pick'), {licenses: S.licenses, value: S.project, disabled: !S.conn || !signedIn() || S.loading || S.running, placeholder: !S.conn ? 'Choose a Revizto account first' : S.loading ? 'Loading projects…' : 'Choose a project',
    onPick: (l, p) => { S.license = l.uuid; S.project = p.uuid; loadStamps(); }});
  $('#proj_note').textContent = !S.conn ? 'Choose a Revizto account first' : !signedIn() ? 'Sign in to this account first' : S.loading ? 'Loading projects…' : '';
  $('#stamp_note').textContent = !S.project ? 'Choose a project first' : !S.stamps ? 'Loading stamps…' : '';
  RV.stampPicker($('#stamp_pick'), {stamps: S.stamps, value: S.stamp, disabled: !S.project || S.running, placeholder: !S.project ? 'Choose a project first' : !S.stamps ? 'Loading stamps…' : 'Choose a stamp', onPick: (n) => { S.stamp = n.uuid; renderAll(); }});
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
    try { S.conns = await RV.api('/api/connections'); const st = await RV.api('/api/settings'); $('#o_au').value = $('#o_cu').value = st.unit; $('#o_cam').value = st.cameraHeight; $('#o_epsg').value = st.photoEpsg; } catch (e) { return; }
    if (signedIn()) { clearInterval(signinTimer); S.notice = ''; S.error = ''; loadLicenses(); }
    else if (Date.now() - t0 > 300000) { clearInterval(signinTimer); S.notice = ''; renderMsg(); }
  }, 1500);
}
function signedOut(connId) { const c = S.conns.find((x) => x.id === connId); if (c) c.signedIn = false; }  /* the account the failed request used, not whichever is selected now */
function fail(e, what, connId) {
  if (e.auth) { signedOut(connId || S.conn); if (!connId || connId === S.conn) S.error = 'Your Revizto session ended. Sign in again.'; } else S.error = what + ': ' + e.message;
  renderAll();
}
async function loadLicenses() {
  S.licenses = []; S.projects = []; S.license = S.project = S.stamp = ''; S.stamps = null; S.error = ''; S.loading = false;  /* a request for the previous account is ignored when it ends, so its "Loading…" must not stay */
  renderAll();
  if (!signedIn()) return;
  const conn = S.conn, stale = () => S.conn !== conn;  /* the user may choose another account while this is loading: such answers are dropped */
  S.loading = true; renderAll();
  try {
    const r = await RV.api('/api/accounts?connection=' + conn); if (stale()) return;
    if (!r.accounts.length) { S.loading = false; S.error = 'This Revizto account has no license this app can use.'; return renderAll(); }
    const lic = await RV.api('/api/license-projects?connection=' + conn + '&account=' + r.accounts[0].uuid); if (stale()) return;  /* a custom app works on one account */
    S.licenses = lic; S.projects = lic.flatMap((l) => l.projects);
  } catch (e) { if (stale()) return; S.loading = false; return fail(e, 'Projects'); }
  S.loading = false; renderAll();
}
async function loadStamps() {
  S.stamp = ''; S.stamps = null; renderAll();
  if (!S.project) return;
  const conn = S.conn, project = S.project, stale = () => S.conn !== conn || S.project !== project;  /* answers (and failures) for an earlier choice are dropped */
  try { const list = await RV.api('/api/stamps?connection=' + conn + '&project=' + project); if (stale()) return; S.stamps = list; } catch (e) { if (stale()) return; return fail(e, 'Stamps', conn); }
  renderAll();
}

/* ---------- photos ---------- */
const ext = (n) => (n.lastIndexOf('.') >= 0 ? n.slice(n.lastIndexOf('.')).toLowerCase() : '');
async function addFiles(files) {
  if (!S.deps || !S.deps.ready) return;
  const list = Array.from(files), allowed = S.deps.extensions, skipped = [], epoch = S.epoch;
  S.error = '';
  for (const f of list) {
    if (epoch !== S.epoch) return;   /* Remove all was pressed meanwhile: the rest of this batch is dropped */
    if (!allowed.includes(ext(f.name))) { skipped.push(f.name); continue; }
    if (S.photos.length >= S.deps.maxPhotos) { S.error = 'At most ' + S.deps.maxPhotos + ' photos can be held at once.'; break; }
    S.notice = 'Reading ' + f.name + '…'; renderMsg();
    try {
      const p = await upload(f);
      if (epoch !== S.epoch) { try { await RV.api(BASE + '/photo/remove', {id: p.id}); } catch (e) { /* already gone */ } return; }   /* stored after Remove all: delete it again instead of listing it */
      S.photos.push(Object.assign(p, {url: URL.createObjectURL(f), state: '', msg: ''}));
    }
    catch (e) { if (epoch !== S.epoch) return; S.error = f.name + ': ' + e.message; }
    renderPhotos();
  }
  if (epoch !== S.epoch) return;
  S.notice = skipped.length ? 'Skipped (not a supported photo type): ' + skipped.join(', ') : ''; renderAll();
}
async function removePhoto(p) {
  try { await RV.api(BASE + '/photo/remove', {id: p.id}); } catch (e) { /* already gone */ }
  if (p.url) URL.revokeObjectURL(p.url);
  S.photos = S.photos.filter((x) => x !== p); renderAll();
}
async function clearPhotos() {
  S.epoch++;   /* uploads still running from before this click are undone when they finish */
  try { await RV.api(BASE + '/photos/clear', {}); } catch (e) { /* nothing held */ }
  for (const p of S.photos) if (p.url) URL.revokeObjectURL(p.url);
  S.photos = []; renderAll();
}
function renderPhotos() {
  const host = $('#photo_list'); host.replaceChildren();
  $('#btn_clear').hidden = false; $('#btn_clear').disabled = S.running;  /* always available, so photos left on the server by a page reload can be cleared; never mid-batch, it would delete the files still waiting to be sent */
  const gps = S.photos.filter((p) => p.lat !== null).length;
  $('#photo_note').textContent = S.photos.length ? S.photos.length + ' photo' + (S.photos.length === 1 ? '' : 's') + ' · ' + gps + ' with GPS' : '';
  if (!S.photos.length) return;
  const t = mk('table', 'pc-table'), head = mk('tr');
  for (const h of ['', 'Photo', 'GPS position', 'Result', '']) head.append(mk('th', '', h));
  t.append(mk('thead')); t.firstChild.append(head);
  const body = mk('tbody');
  for (const p of S.photos) {
    const tr = mk('tr'), th = mk('td', 'pc-thumb'), img = mk('img'); img.alt = ''; img.src = p.url; img.onerror = () => { img.style.visibility = 'hidden'; }; th.append(img);
    const nm = mk('td'); nm.append(mk('div', 'pc-name', p.name), mk('div', 'ap-note', kb(p.size) + ' · ' + p.width + ' × ' + p.height + (p.taken ? ' · ' + p.taken : '')));
    const g = mk('td', p.lat === null ? 'pc-none' : 'pc-gps', p.lat === null ? 'No GPS data: issue without a position' : p.lat.toFixed(6) + ', ' + p.lon.toFixed(6) + (p.alt !== null ? ' · ' + p.alt.toFixed(1) + ' m' : ''));
    const st = mk('td', 'pc-state ' + (p.state === 'ok' ? 'pc-ok' : p.state === 'err' ? 'pc-bad' : ''), p.state === 'wait' ? 'Creating…' : p.msg || '');
    const rm = mk('td'); if (!S.running && p.state !== 'ok') { const b = mk('button', 'pc-rm', 'Remove'); b.type = 'button'; b.addEventListener('click', () => removePhoto(p)); rm.append(b); }
    tr.append(th, nm, g, st, rm); body.append(tr);
  }
  t.append(body); host.append(t);
}

/* ---------- dependencies ---------- */
function renderDeps() {
  const el = $('#deps'), d = S.deps; el.replaceChildren();
  const show = !!(d && !d.ready); el.hidden = !show;
  const ready = !!(d && d.ready);
  const drop = $('#drop'); drop.classList.toggle('off', !ready); drop.setAttribute('aria-disabled', ready ? 'false' : 'true'); drop.tabIndex = ready ? 0 : -1;
  $('#drop_t').textContent = ready ? 'Drag and drop photos here, or click to browse' : 'Adding photos is switched off until the setup at the top of this page is done';
  if (!show) return;
  el.append(mk('h2', '', 'Setup needed first: ' + d.missing.join(' and ') + (d.missing.length > 1 ? ' are' : ' is') + ' not installed'));
  el.append(mk('p', '', 'Until then you cannot add photos. This tool reads photo files and converts GPS positions to map coordinates, and it needs ' + d.missing.join(' and ') + ' for that. Nothing is installed automatically. Copy the command below, then close this program. On Windows, open Command Prompt (not PowerShell: click the address bar in File Explorer, type cmd and press Enter). On macOS or Linux, open Terminal. Paste and run the command, then start the program again:'));
  el.append(mk('code', '', d.install));
  el.append(mk('p', 'ap-note', 'Python in use: ' + d.python + ' · If your IT team controls software installs, ask them first.'));
}

/* ---------- options and the go button ---------- */
function num(id, label) { const v = Number($(id).value); if ($(id).value.trim() === '' || !Number.isFinite(v)) throw new Error(label + ' must be a number.'); return v; }
function options() {
  return {adjust: {x: num('#o_ax', 'Adjustment X'), y: num('#o_ay', 'Adjustment Y'), z: num('#o_az', 'Adjustment Z'), units: $('#o_au').value},
          camera: {offset: num('#o_cam', 'Camera height'), units: $('#o_cu').value}, epsg: $('#o_epsg').value.trim()};
}
let epsgTimer = null;
function checkEpsg() {
  clearTimeout(epsgTimer);
  const el = $('#epsg_name'), v = $('#o_epsg').value.trim();
  if (!v) { el.textContent = 'Leave empty for the UTM zone of each photo.'; el.className = 'ap-note'; S.epsgOk = true; return renderGo(); }
  if (!/^[0-9]{3,6}$/.test(v)) { el.textContent = 'Enter the number only, for example 32636.'; el.className = 'ap-note pc-bad'; S.epsgOk = false; return renderGo(); }
  epsgTimer = setTimeout(async () => {
    try { const r = await RV.api(BASE + '/epsg?code=' + v); if ($('#o_epsg').value.trim() === v) { el.textContent = 'EPSG:' + r.code + ' · ' + r.name + (r.auto ? ' · the UTM zone of each photo is used' : ''); el.className = 'ap-note pc-ok'; S.epsgOk = true; } }
    catch (e) { if ($('#o_epsg').value.trim() === v) { el.textContent = e.message; el.className = 'ap-note pc-bad'; S.epsgOk = false; } }
    renderGo();
  }, 350);
}
function renderMsg() {
  const m = $('#msg'); m.className = 'ap-msg' + (S.error ? ' err' : ''); m.textContent = S.error || S.notice || '';
}
function renderGo() {
  const n = S.photos.filter((p) => p.state !== 'ok').length, go = $('#btn_go');
  go.disabled = S.running || !n || !S.stamp || !S.project || !signedIn() || !canCreate() || !S.epsgOk;
  go.textContent = S.running ? 'Creating…' : n ? 'Create ' + n + ' issue' + (n === 1 ? '' : 's') : 'Create issues';
  $('#btn_stop').hidden = !S.running;
  /* hovering the disabled button says why it is disabled (the first thing still missing) */
  go.title = !go.disabled ? '' : S.running ? 'Creating the issues…' : !canCreate() ? 'Read-only is on. Untick Read-only in the page header to create issues.' : !signedIn() ? 'Sign in to the Revizto account first.'
    : !S.project ? 'Choose a project first.' : !S.stamp ? 'Choose a stamp first.' : !S.epsgOk ? 'The EPSG code is not valid. Fix it or leave the coordinate system on Automatic.' : !n ? 'Add photos first.' : '';
  $('#ro_note').hidden = canCreate();  /* Read-only is on: the notice sits beside the button it disables */
}
function renderAll() { renderDeps(); renderSelects(); renderSignin(); renderPhotos(); renderMsg(); renderGo(); }

async function go() {
  let o; try { o = options(); } catch (e) { S.error = e.message; return renderMsg(); }
  const todo = S.photos.filter((p) => p.state !== 'ok'), stamp = (S.stamps || []).find((s) => s.uuid === S.stamp), proj = S.projects.find((p) => p.uuid === S.project);
  if (!todo.length || !stamp || !proj) return;
  const dest = {connection: S.conn, project: S.project, project_id: proj.id, stamp: S.stamp};  /* what the user confirmed: every request of the batch uses exactly this, whatever the pickers show later */
  const fname = $('#o_fname').checked, title = $('#o_title').value.trim();
  if (!fname && !title) { S.error = 'Enter an issue title, or tick the box to use each photo\'s file name.'; return renderMsg(); }
  const noGps = todo.filter((p) => p.lat === null).length;
  if (!window.confirm('Create ' + todo.length + ' issue' + (todo.length === 1 ? '' : 's') + ' in the project "' + proj.title + '" with the stamp ' + stamp.abbr + ' (' + stamp.title + ')?' + (noGps ? '\n\n' + noGps + ' of the photos have no GPS data and will not be placed in the 3D view.' : '') + '\n\nThese are real issues in Revizto. This cannot be undone from here.')) return;
  S.running = true; S.stop = false; S.error = S.notice = ''; $('#progress').hidden = false; $('#btn_stop').disabled = false; renderAll();
  let done = 0;
  for (const p of todo) {
    if (S.stop) break;
    p.state = 'wait'; p.msg = ''; renderPhotos();
    try {
      const r = await RV.api(BASE + '/create', Object.assign({}, dest, {photo: p.id, title: fname ? p.name.replace(/\.[^.]*$/, '') : title}, o));
      p.state = 'ok'; p.msg = (r.positioned ? 'Created and placed (EPSG:' + r.epsg + ')' : 'Created, no position') + (r.warnings.length ? '. ' + r.warnings.join(' ') : '');
      done++;
    } catch (e) {
      p.state = 'err'; p.msg = e.message; S.error = 'Stopped at ' + p.name + ': ' + e.message + ' Check the project in Revizto before trying this photo again.';
      if (e.auth) signedOut(dest.connection);   /* the account the batch used, even if another one is selected now */
      break;
    }
    $('#bar').style.width = Math.round(100 * (S.photos.filter((x) => x.state === 'ok').length) / S.photos.length) + '%';
    renderPhotos();
  }
  S.running = false; $('#progress').hidden = true; $('#bar').style.width = '0';
  if (!S.error) S.notice = S.stop ? 'Stopped. ' + done + ' issue' + (done === 1 ? '' : 's') + ' created; the rest are still in the list.' : 'Done: ' + done + ' issue' + (done === 1 ? '' : 's') + ' created.';
  renderAll();
}

(async function init() {
  try { await RV.ready; S.deps = await RV.api(BASE + '/status'); S.conns = await RV.api('/api/connections'); const st = await RV.api('/api/settings'); $('#o_au').value = $('#o_cu').value = st.unit; $('#o_cam').value = st.cameraHeight; $('#o_epsg').value = st.photoEpsg; }
  catch (e) { if (!e.terms) { S.error = 'Could not reach the local program: ' + e.message; renderMsg(); } return; }
  $('#file_in').addEventListener('change', (e) => { addFiles(e.target.files); e.target.value = ''; });
  $('#btn_clear').addEventListener('click', clearPhotos);
  $('#btn_go').addEventListener('click', go);
  $('#btn_stop').addEventListener('click', () => { S.stop = true; $('#btn_stop').disabled = true; });
  $('#o_epsg').addEventListener('input', checkEpsg);
  if ($('#o_epsg').value) checkEpsg();   // the default from Settings
  /* with "use the file name" ticked the title box is cleared and greyed out; the text typed earlier comes back when it is unticked */
  let typed = 'Imported Photo';
  const syncTitle = () => {
    const t = $('#o_title'), on = $('#o_fname').checked;
    if (on) { if (!t.disabled) typed = t.value || typed; t.value = ''; t.disabled = true; t.placeholder = 'Each photo\'s file name is used'; }
    else { t.disabled = false; t.value = typed; t.placeholder = ''; }
  };
  $('#o_title').addEventListener('input', () => { typed = $('#o_title').value; });
  $('#o_fname').addEventListener('change', syncTitle); syncTitle();
  const drop = $('#drop');
  for (const ev of ['dragenter', 'dragover']) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('over'); });
  for (const ev of ['dragleave', 'drop']) drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('over'); });
  drop.addEventListener('drop', (e) => addFiles(e.dataTransfer.files));
  const browse = () => { if (S.deps && S.deps.ready) $('#file_in').click(); };  /* the whole zone opens the file picker */
  drop.addEventListener('click', browse);
  drop.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); browse(); } });
  $('#file_in').accept = (S.deps.extensions || []).join(',');
  window.addEventListener('rv-mode', () => { S.error = ''; $('#msg').textContent = ''; renderAll(); });
  renderAll();
})();
