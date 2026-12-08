const NONE = '(none)', SEP = ' ⟫ ', MAX_SETS = 8, MAX_PROPS = 8;
const CK = ['c1','c2','c3','c4','c5','c6','c7','c8'];
const $ = (s, r) => (r || document).querySelector(s);
const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const fmtN = (n) => Number(n).toLocaleString('en-US');
const pct1 = (a, b) => (b ? Math.round((1000 * a) / b) / 10 : 0);
const groupBy = (arr, fn) => { const m = new Map(); for (const x of arr) { const k = fn(x); if (!m.has(k)) m.set(k, []); m.get(k).push(x); } return m; };
const TARGET = {v: 90};  /* target in %, kept in this browser */
try { const t = Number(localStorage.getItem('rv_target')); if (t >= 1 && t <= 100) TARGET.v = t; } catch (e) { /* storage blocked: keep 90 */ }
const tgt = () => TARGET.v;
const lvClass = (v) => (v >= tgt() ? '' : v < 50 ? 'lv-bad' : 'lv-low');  /* no colour at or above target */

/* ---------------- state ----------------
   Several projects can be checked together. `entries` are the projects added to the list; each keeps its own account, models, Search Sets, stamp
   and the objects read from it. The account / project / models / Search Sets / stamp fields in the "Add a project" area are the draft of the next entry
   (S.conn, S.project, S.scenes, S.sets, S.defs, S.models, S.ssel, S.stamp). The properties to check (S.psel) and the target are shared by all. */
const S = {conns: [], limits: {linkMax: 5000, maxProjects: 10}, conn: '', accounts: [], licenses: [], projects: [], account: '', license: '', project: '',
  scenes: [], sets: [], defs: [], models: [], ssel: [], psel: [], stamps: null, stamp: '', status: null,
  entries: [], nextId: 1, prev: null, busy: {}, notice: '', error: '', needSignin: false, drill: null};
const curConn = () => S.conns.find((c) => c.id === S.conn) || null;
const connOf = (id) => S.conns.find((c) => c.id === id) || null;
const signedIn = () => { const c = curConn(); return !!(c && c.signedIn); };
const markSignedOut = (id) => { const c = connOf(id === undefined ? S.conn : id); if (c) c.signedIn = false; };
const canCreate = () => !!(RV.session && RV.session.writesAllowed);
const PEND = {}, OPEN = {}, EXP = {};

const api = (path, body) => RV.api(path, body);  /* shared with the other pages: common.js */

/* ---------------- derived helpers ---------------- */
const multi = () => S.entries.length > 1;
const connLabel = (id) => { const c = connOf(id); return c ? (c.accounts && c.accounts.length ? c.accounts.join(', ') : c.regionName) : ''; };
const entLabel = (e) => (S.entries.filter((x) => x.title === e.title).length > 1 ? e.title + ' (' + connLabel(e.conn) + ')' : e.title);  /* the account is added only where two projects share a name */
const modelMap = (e) => { const m = new Map(); for (const s of e.scenes) for (const x of s.models) m.set(x.id, {id: x.id, name: x.name, scene: s.id, sceneName: s.name, synced: x.synced}); return m; };
const modelLabel = (e, id) => {  /* labels are rebuilt only when the scene list changes (the CSV asks for one per row) */
  if (!e._lbl || e._lbl.src !== e.scenes) {
    const all = Array.from(modelMap(e).values()), byName = groupBy(all, (y) => y.name);
    const first = new Map(all.map((y) => [y.id, byName.get(y.name).length > 1 ? y.name + ' · ' + y.sceneName : y.name]));
    const byLabel = groupBy(all, (y) => first.get(y.id));
    e._lbl = {src: e.scenes, map: new Map(all.map((y) => [y.id, byLabel.get(first.get(y.id)).length > 1 ? first.get(y.id) + ' (#' + y.id + ')' : first.get(y.id)]))};  /* same name in same scene name: add the model id so rows never merge */
  }
  return e._lbl.map.has(id) ? e._lbl.map.get(id) : id;
};
const selProps = () => S.psel.map((s) => { const i = s.indexOf(SEP); return {c: s.slice(0, i), n: s.slice(i + SEP.length)}; });
const fieldList = () => { const ps = selProps(), dup = groupBy(ps, (p) => p.n); return ps.map((p, i) => ({k: CK[i], c: p.c, n: p.n, label: dup.get(p.n).length > 1 ? p.c + ' › ' + p.n : p.n})); };
const real = () => S.entries.length > 0 && S.psel.length > 0;
const keyOf = (e) => JSON.stringify([e.conn, e.project, e.models.slice().sort(), S.psel]);
const missLabel = (k) => (k === 'none' ? 'All objects' : k === 'any' ? 'With gaps (missing any property)' : k === 'complete' ? 'Complete' : 'Missing ' + ((fieldList().find((f) => f.k === k) || {}).label || 'property'));
const sumG = (rows) => { const o = {n: 0, full: 0}; for (const k of CK) o[k] = 0; for (const g of rows) { o.n += g.n; o.full += g.full; for (const k of CK) o[k] += g[k] || 0; } return o; };
const grp = (d) => (d ? d.groups.filter((g) => g.kind === 'grp') : []);
const defKey = (d) => d.c + SEP + d.n + SEP + (d.t || '');
/* the properties that can be checked: those that exist, with the same type, in every project of the list (until a project is added: those of the project chosen) */
function availDefs() {
  if (!S.entries.length) return S.defs;
  let keep = null;
  for (const e of S.entries) { const m = new Map(e.defs.map((d) => [defKey(d), d])); keep = keep ? new Map(Array.from(keep).filter(([k]) => m.has(k))) : m; }
  return Array.from(keep.values());
}
/* drop selected properties that are no longer available in every project; returns the names dropped */
function pruneProps() {
  const have = new Set(availDefs().map((d) => d.c + SEP + d.n)), gone = S.psel.filter((s) => !have.has(s));
  if (gone.length) { S.psel = S.psel.filter((s) => have.has(s)); PEND.propsBase = ''; }
  return gone.map((s) => s.slice(s.indexOf(SEP) + SEP.length) + ' (' + s.slice(0, s.indexOf(SEP)) + ')');
}

/* ---------------- loading banner ---------------- */
function renderLoad() {
  const el = $('#loadbar'); el.replaceChildren();
  const items = Object.keys(S.busy).map((k) => S.busy[k]);
  $('#rv').classList.toggle('is-busy', items.length > 0);
  if (!items.length) return;
  el.append(mk('span', 'rv-spin'), mk('span', 'rv-load-t', items.join(' · ')));
  const bar = mk('div', 'rv-load-bar'); bar.append(mk('i')); el.append(bar);
}
const busyRead = () => Object.keys(S.busy).some((k) => /^(objs|scope|drill|refresh)/.test(k));  /* something is being read: the Refresh buttons wait */
const setBusy = (k, text) => { if (text) S.busy[k] = text; else delete S.busy[k]; renderLoad(); syncRefreshButtons(); };
function syncRefreshButtons() { const off = busyRead(); for (const b of document.querySelectorAll('[data-rf]')) b.disabled = off; }

/* ---------------- sign-in ---------------- */
function renderSignin() {
  const el = $('#signin'); el.replaceChildren();
  const c = curConn(), show = !!(c && !c.signedIn);
  el.hidden = !show;
  if (!show) return;
  const b = mk('button', 'rv-btn', 'Sign in to Revizto'); b.type = 'button';
  b.addEventListener('click', async () => {
    const w = window.open('about:blank', '_blank');  /* opened straight from the click so popup blockers allow it; pointed at Revizto below */
    try {
      const r = await api('/api/connections/signin', {id: S.conn}); S.error = '';
      if (w) { w.location.href = r.url; S.signinUrl = ''; } else S.signinUrl = r.url;
      S.notice = 'Finish signing in in the new browser tab. This page continues on its own.'; renderSignin(); renderMsg(); waitForSignin();
    } catch (e) { if (w) w.close(); S.error = e.message; renderMsg(); }
  });
  el.append(b);
  if (S.signinUrl) { const a = mk('a', '', 'Popup blocked? Open the Revizto sign-in page'); a.href = S.signinUrl; a.target = '_blank'; a.rel = 'noopener'; a.style.cssText = 'color:var(--red);margin-left:12px'; el.append(a); }
}
let signinTimer = null;
function waitForSignin() {
  clearInterval(signinTimer); const t0 = Date.now();
  signinTimer = setInterval(async () => {
    try { S.conns = await api('/api/connections'); } catch (e) { return; }
    if (signedIn()) { clearInterval(signinTimer); S.notice = ''; S.error = ''; S.signinUrl = ''; renderAll(); loadAccount(); }
    else if (Date.now() - t0 > 300000) { clearInterval(signinTimer); S.notice = ''; renderMsg(); }
  }, 1500);
}
function handleErr(e, what) {
  if (e.auth) { markSignedOut(); S.error = 'Your Revizto session ended. Sign in again.'; }
  else S.error = (what ? what + ': ' : '') + e.message;
  renderAll();
}

/* ---------------- loading the cascade (for the project being added) ---------------- */
async function loadAccount(keep) {  /* keep: the draft already holds a project (Edit), so only the lists are loaded */
  S.accounts = []; S.hiddenAccounts = 0; S.licenses = []; S.projects = []; S.account = '';
  setBusy('acc'); setBusy('lic');  /* a request still running for the previous account is ignored when it ends, so its "Loading…" must not stay */
  if (!keep) { S.license = S.project = ''; resetDraft(); }
  renderAll();
  if (!signedIn()) return;
  setBusy('acc', 'Loading projects…');
  const conn0 = S.conn;
  try { const r = await api('/api/accounts?connection=' + conn0); if (S.conn !== conn0) return;  /* another account was chosen meanwhile: this answer is stale */ S.accounts = r.accounts; S.hiddenAccounts = r.hidden; S.error = ''; if (S.accounts.length) { S.account = S.accounts[0].uuid;  /* a custom app works on one account, so there is nothing to choose */ setBusy('acc'); renderAll(); return loadLicenses(keep); } }
  catch (e) { if (S.conn === conn0) handleErr(e, 'Accounts'); } finally { if (S.conn === conn0) setBusy('acc'); }
  renderAll();
}
async function loadLicenses(keep) {  /* the licenses of the account, each with its projects: they fill the one Project dropdown */
  S.licenses = []; S.projects = [];
  if (!keep) { S.license = S.project = ''; resetDraft(); }
  renderAll();
  if (!S.account) return;
  const conn = S.conn;
  setBusy('lic', 'Loading licenses and projects…');
  try { const l = await api('/api/license-projects?connection=' + S.conn + '&account=' + S.account); if (S.conn !== conn) return; S.licenses = l; S.projects = l.flatMap((x) => x.projects); }
  catch (e) { if (S.conn === conn) handleErr(e, 'Projects'); } finally { if (S.conn === conn) setBusy('lic'); }
  renderAll();
}
function resetDraft() {  /* forget what was loaded for the project being added (the projects already in the list are untouched) */
  S.stamps = null; S.stamp = ''; S.scenes = []; S.sets = []; S.defs = []; S.models = []; S.ssel = [];
  S.status = null; clearTimeout(statusTimer); setBusy('proj');
  for (const k of ['models', 'sets']) delete PEND[k];
}
async function loadProject() {
  resetDraft(); renderAll();
  if (!S.project) return;
  const project = S.project, conn = S.conn;
  setBusy('proj', 'Loading scenes, models, Search Sets and properties…');
  loadStatus();  /* alongside the lists: has Revizto finished processing the latest project version? */
  loadStamps();
  try { const b = await api('/api/project?connection=' + conn + '&project=' + project); if (S.project !== project) return; S.scenes = b.scenes; S.sets = b.sets; S.defs = b.props; S.error = ''; }
  catch (e) { handleErr(e, 'Project'); } finally { setBusy('proj'); }
  renderAll();
}
async function loadStamps() {  /* the project's stamps, for the optional stamp used when issues are created */
  const project = S.project, conn = S.conn; S.stamps = null; if (!project) return;
  try { const list = await api('/api/stamps?connection=' + conn + '&project=' + project); if (S.project === project) S.stamps = list; }
  catch (e) { if (S.project === project) { S.stamps = []; S.notice = 'Could not load the stamps of this project: ' + e.message; } }
  renderAll();
}

/* ---------------- Revizto's processing status for the project's properties ---------------- */
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let statusTimer = null;
const fmtWhen = (iso) => { const d = new Date(iso); return isNaN(d) ? '' : d.toLocaleString([], {dateStyle: 'medium', timeStyle: 'short'}); };
function statusView(s) {  /* the text and colour of the status line */
  if (!s) return null;
  if (s.state === 'unavailable') return {cls: 'warn', html: ['Could not check whether Revizto has finished processing the project data (' + s.message + ').']};
  const rev = s.revision_ui ? ['Project data: ', ['b', 'revision ' + s.revision_ui]] : ['Project data'];
  const pr = (a, b) => (a === null || a === undefined ? '' : 'scenes and models ' + a + '%') + (b === null || b === undefined ? '' : (a === null || a === undefined ? '' : ', ') + 'objects ' + b + '%');
  if (s.state === 'ready') return {cls: 'ok', html: rev.concat([' · up to date' + (s.completed_at ? ', processed ' + fmtWhen(s.completed_at) : '') + '.'])};
  if (s.state === 'updating') return {cls: 'busy', html: rev.concat([' · Revizto is still processing ' + (s.interrupted ? 'a newer project version (the update restarted)' : 'this version') + (pr(s.scenes_progress, s.tree_progress) ? ' (' + pr(s.scenes_progress, s.tree_progress) + ')' : '') + '. Data read now may be out of date.'])};
  if (s.state === 'error') return {cls: 'warn', html: rev.concat([' · Revizto reported errors while processing it, so the data may be inaccurate.'])};
  return {cls: '', html: rev.concat([' · no completed update of the object properties yet. Check that "Enable API access to object properties" is on for this project.'])};
}
function paintStatus() {
  const el = $('#pstat'); if (!el) return;
  const v = S.project ? statusView(S.status) : null;
  el.hidden = !v; el.className = 'rv-pstat' + (v && v.cls ? ' ' + v.cls : ''); el.replaceChildren();
  if (v) for (const p of v.html) el.append(Array.isArray(p) ? mk(p[0], '', p[1]) : document.createTextNode(p));
}
async function loadStatus(opts) {  /* asks Revizto about the project being added; while it is still updating, asks again every 5 seconds unless opts.poll is false */
  const project = S.project, conn = S.conn; if (!project) return null;
  clearTimeout(statusTimer);
  try { const s = await api('/api/status?connection=' + conn + '&project=' + project); if (S.project !== project) return null; S.status = s; }
  catch (e) { if (S.project !== project) return null; S.status = e.auth ? null : {state: 'unavailable', message: e.message}; }
  paintStatus();
  if (!(opts && opts.poll === false) && S.status && S.status.state === 'updating') statusTimer = setTimeout(() => loadStatus(), 5000);
  return S.status;
}
async function entryStatus(e) {  /* the same for a project already in the list (no polling: Refresh Project Data waits when needed) */
  try { e.status = await api('/api/status?connection=' + e.conn + '&project=' + e.project); } catch (err) { e.status = err.auth ? null : {state: 'unavailable', message: err.message}; }
  return e.status;
}

/* ---------------- background jobs: at most two read at a time, so a long list of projects does not flood Revizto ---------------- */
const JOBQ = {queue: [], running: 0, max: 2};
const jobLabel = (e, kind) => (multi() ? entLabel(e) + ': ' : '') + (kind === 'objs' ? 'every object in the models' : 'the objects in the Search Sets');
function pump() { while (JOBQ.running < JOBQ.max && JOBQ.queue.length) runJob(JOBQ.queue.shift()); }
function finishJob(job) { if (job.started && !job.ended) { job.ended = true; JOBQ.running--; pump(); } }
function cancelJob(e, kind) {
  const j = e.jobs[kind]; if (!j) return;
  clearInterval(j.timer); delete e.jobs[kind]; setBusy(kind + ':' + e.id);
  if (j.id) api('/api/object-data-checker/job/cancel', {id: j.id}).catch(() => {});
  const i = JOBQ.queue.indexOf(j); if (i >= 0) JOBQ.queue.splice(i, 1);
  finishJob(j);
}
function cancelEntryJobs(e) { cancelJob(e, 'objs'); cancelJob(e, 'scope'); }
function cancelAllJobs() { for (const e of S.entries) cancelEntryJobs(e); setBusy('drill'); }
function jobParams(e, kind) {
  const mm = modelMap(e);
  return {kind, connection: e.conn, project: e.project, props: selProps(), models: e.models.filter((id) => mm.has(id)).map((id) => ({scene: mm.get(id).scene, model: id})), sets: e.ssel};
}
function startJob(e, kind, key) {
  cancelJob(e, kind);
  e[kind + 'Key'] = key; if (!S.keepStale) e[kind] = null;  /* keepStale: Refresh Project Data keeps showing the previous results until the new read arrives */
  const job = {e, kind, id: null, timer: null, started: false, ended: false};
  e.jobs[kind] = job; JOBQ.queue.push(job);
  setBusy(kind + ':' + e.id, 'Waiting to read ' + jobLabel(e, kind) + '…');
  pump();
}
function jobFailed(e, kind, err) {
  e[kind + 'Key'] = ''; e.error = err.message || 'Reading failed.';
  if (err.auth) markSignedOut(e.conn);
  if (S.cmp) S.cmp = null;
  renderAll();
}
async function runJob(job) {
  const {e, kind} = job; job.started = true; JOBQ.running++;
  const label = jobLabel(e, kind), tag = kind + ':' + e.id;
  setBusy(tag, 'Reading ' + label + '…');
  try { job.id = (await api('/api/object-data-checker/job/start', jobParams(e, kind))).id; }
  catch (err) { finishJob(job); if (e.jobs[kind] === job) { delete e.jobs[kind]; setBusy(tag); jobFailed(e, kind, err); } return; }
  if (e.jobs[kind] !== job) { api('/api/object-data-checker/job/cancel', {id: job.id}).catch(() => {}); return; }  /* cancelled while it was starting */
  job.timer = setInterval(async () => {
    let r; try { r = await api('/api/object-data-checker/job?id=' + job.id); } catch (err) { clearInterval(job.timer); finishJob(job); if (e.jobs[kind] === job) { delete e.jobs[kind]; setBusy(tag); jobFailed(e, kind, err); } return; }
    if (e.jobs[kind] !== job) { clearInterval(job.timer); return; }
    if (r.state === 'running') { const p = r.progress; setBusy(tag, 'Reading ' + label + ': ' + fmtN(p.objects) + ' objects read' + (p.total ? ' (' + p.done + ' of ' + p.total + ' steps done)' : '') + '…'); return; }
    clearInterval(job.timer); finishJob(job); delete e.jobs[kind]; setBusy(tag);
    if (r.state === 'done') { e[kind] = r.result; e.error = ''; S.updatedAt = Date.now(); if (kind === 'objs' && S.cmp && S.entries.every((x) => !x.jobs.objs && (x.objs || x.error))) refreshReport(tallyAll()); }  /* only when every project's new read has finished (the old results are kept while they run) */
    else if (r.state === 'error') jobFailed(e, kind, r.error || {message: 'Reading failed.'});
    renderAll();
  }, 700);
}
function refresh(keepDrill) {  /* keepDrill: leave an open object list in place (used by Refresh data) */
  if (!keepDrill) S.cmp = null;  /* a change of selection is not a Refresh data read: drop its pending comparison */
  if (!real()) { cancelAllJobs(); for (const e of S.entries) { e.objs = e.scope = null; e.objsKey = e.scopeKey = ''; } S.drill = null; return renderAll(); }
  const dropDrill = () => { if (!keepDrill) S.drill = null; };
  for (const e of S.entries) {
    const ok = keyOf(e), sk = ok + JSON.stringify(e.ssel);
    if (e.objsKey !== ok) { if (!S.keepStale) e.scope = null; e.scopeKey = ''; cancelJob(e, 'scope'); dropDrill(); e.error = ''; startJob(e, 'objs', ok); }
    if (e.ssel.length) { if (e.scopeKey !== sk) { dropDrill(); startJob(e, 'scope', sk); } }
    else if (e.scopeKey) { cancelJob(e, 'scope'); e.scope = null; e.scopeKey = ''; dropDrill(); }
  }
  renderAll();
}
/* Refresh Project Data: for every project in the list, first make sure Revizto has finished processing the latest project version (reading earlier returns old
   data), then reload the model, Search Set and property lists so that anything new appears, keep what the user has selected (a selection whose item no longer
   exists is dropped and reported), and read the objects again for exactly those selections. New items are NOT selected for the user. The account and project lists are left alone. */
const REFRESH_TIP = 'Check that Revizto has finished processing the latest version of each project, reload the model, Search Set and property lists, and read the objects again. Your selections stay as they are.';
const REFRESH_WAIT_MS = 10 * 60 * 1000;  /* longest Refresh waits for Revizto to finish processing */
let refreshSeq = 0;
const tallyAll = () => {  /* objects, complete objects, filled property values over every project; null until all are read */
  if (S.entries.some((e) => !e.objs)) return null;
  const t = sumG(S.entries.flatMap((e) => grp(e.objs)));
  return {n: t.n, full: t.full, filled: fieldList().reduce((s, f) => s + (t[f.k] || 0), 0)};
};
function refreshReport(after) {  /* the message shown when a Refresh data read finishes */
  const c = S.cmp; S.cmp = null; if (!c || !after) return;
  const b = c.before, at = new Date().toLocaleTimeString([], {hour: '2-digit', minute: '2-digit', second: '2-digit'});
  const same = b.n === after.n && b.full === after.full && b.filled === after.filled;
  const msg = (c.prefix ? c.prefix + ' ' : '') + 'Objects read again at ' + at + '. ' + (same
    ? 'Revizto returned exactly the same data as the previous read (' + fmtN(after.n) + ' objects, ' + fmtN(after.full) + ' complete, ' + fmtN(after.filled) + ' property values filled in).'
    : 'Complete objects: ' + fmtN(b.full) + ' → ' + fmtN(after.full) + ' of ' + fmtN(after.n) + '. Property values filled in: ' + fmtN(b.filled) + ' → ' + fmtN(after.filled) + '.');
  S.notice = msg; renderMsg(); setTimeout(() => { if (S.notice === msg) { S.notice = ''; renderMsg(); } }, 20000);
}
async function refreshData() {
  if (!real() || busyRead()) return;
  const seq = ++refreshSeq, t0 = Date.now(), gone = () => seq !== refreshSeq, list = S.entries.slice();
  setBusy('refresh', 'Checking Revizto…'); renderAll();
  const notes = []; let lost = 0;  /* lost: selected items that no longer exist */
  try {
    for (const e of list) {
      if (!S.entries.includes(e)) continue;
      const who = list.length > 1 ? entLabel(e) + ': ' : '', pre = list.length > 1 ? entLabel(e) + ' · ' : '';
      /* 1. Has Revizto finished processing the latest project version? If not, wait for it: anything read now would be old data. */
      let st = await entryStatus(e);
      while (st && st.state === 'updating' && Date.now() - t0 < REFRESH_WAIT_MS) {
        const p = [st.scenes_progress === null || st.scenes_progress === undefined ? '' : 'scenes and models ' + st.scenes_progress + '%', st.tree_progress === null || st.tree_progress === undefined ? '' : 'objects ' + st.tree_progress + '%'].filter(Boolean).join(', ');
        setBusy('refresh', pre + 'Waiting for Revizto to finish processing' + (st.revision_ui ? ' revision ' + st.revision_ui : ' the project data') + (p ? ' (' + p + ')' : '') + '…');
        await sleep(4000); if (gone()) return;
        st = await entryStatus(e); if (gone()) return;
      }
      if (st && st.state === 'updating') notes.push(who + 'Revizto is still processing the project data, so what was read may not include the latest changes yet. Refresh again in a moment.');
      else if (st && st.state === 'error') notes.push(who + 'Revizto reported errors while processing the project data, so it may be inaccurate.');
      /* 2. Reload the model, Search Set and property lists. */
      setBusy('refresh', pre + 'Reloading the model, Search Set and property lists…');
      const bundle = await api('/api/project?connection=' + e.conn + '&project=' + e.project);
      if (gone()) return;
      const oldModels = new Set(modelMap(e).keys()), oldSets = new Set(e.sets.filter((s) => s.role !== 2).map((s) => s.uuid)), oldProps = new Set(e.defs.map(defKey));
      e.scenes = bundle.scenes; e.sets = bundle.sets; e.defs = bundle.props;
      const newModels = new Set(modelMap(e).keys()), newSets = new Set(e.sets.filter((s) => s.role !== 2).map((s) => s.uuid)), newProps = new Set(e.defs.map(defKey));
      const keep = (sel, have) => sel.filter((x) => have.has(x)), before = e.models.length + e.ssel.length;
      lost += before - keep(e.models, newModels).length - keep(e.ssel, newSets).length;
      e.models = keep(e.models, newModels); e.ssel = keep(e.ssel, newSets);
      if (before !== e.models.length + e.ssel.length) notes.push(who + plural(before - e.models.length - e.ssel.length, 'selected model or Search Set', 'selected models or Search Sets') + ' no longer exist in Revizto and ' + (before - e.models.length - e.ssel.length === 1 ? 'was' : 'were') + ' removed from your selection.');
      const news = [[[...newModels].filter((x) => !oldModels.has(x)).length, 'model'], [[...newSets].filter((x) => !oldSets.has(x)).length, 'Search Set'], [[...newProps].filter((x) => !oldProps.has(x)).length, 'property']]
        .filter(([n]) => n).map(([n, w]) => n + ' new ' + (w === 'property' ? (n === 1 ? 'property' : 'properties') : (n === 1 ? w : w + 's')));
      if (news.length) notes.push(who + 'New: ' + news.join(', ') + '. Add them to your selection to include them.');
    }
    const dropped = pruneProps(); lost += dropped.length;
    if (dropped.length) notes.push(plural(dropped.length, 'selected property', 'selected properties') + ' no longer exist' + (dropped.length === 1 ? 's' : '') + ' in every project and ' + (dropped.length === 1 ? 'was' : 'were') + ' removed: ' + dropped.join(', ') + '.');
    notes.unshift(notes.some((n) => /New:/.test(n)) ? 'Refreshed.' : 'Refreshed. Nothing new in the dropdowns.');
    S.error = '';
  } catch (e) { setBusy('refresh'); return handleErr(e, 'Refresh'); } finally { setBusy('refresh'); }
  const msg = notes.join(' '); S.notice = msg; setTimeout(() => { if (S.notice === msg) { S.notice = ''; renderMsg(); } }, 12000);
  /* remember what the last read found, so the message can say whether Revizto returned anything different this time */
  const before = tallyAll(); S.cmp = before ? {before, prefix: msg} : null;
  for (const e of S.entries) { e.objsKey = ''; e.scopeKey = ''; }  /* forces every read to run again, with the kept selections */
  S.keepStale = !lost;  /* the old charts and tables stay on screen (dimmed) until the new read arrives; not if the selection itself changed */
  try { refresh(true); } finally { S.keepStale = false; }
  if (S.drill) fetchDrill();
}
function refreshBar() {
  const bar = mk('div', 'rv-refresh'), b = mk('button', 'rv-btn alt', 'Refresh Project Data'); b.type = 'button';
  b.title = REFRESH_TIP;
  b.dataset.rf = '1'; b.disabled = busyRead(); b.addEventListener('click', refreshData);
  bar.append(mk('span', 'rv-note', S.updatedAt ? 'Objects last read ' + new Date(S.updatedAt).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'}) : ''), b);
  return bar;
}

/* ---------------- the list of projects ---------------- */
const stampInfoOf = () => { const s = (S.stamps || []).find((x) => x.uuid === S.stamp); return s ? {uuid: s.uuid, abbr: s.abbr, title: s.title, color: typeof s.color === 'number' ? s.color : null} : null; };
function persist() {  /* remember the list for the next run: identifiers and names only, no data and no secrets */
  api('/api/object-data-checker/session', {projects: S.entries.map((e) => ({conn: e.conn, project: e.project, projectId: e.projectId, title: e.title, license: e.license, models: e.models, ssel: e.ssel, stamp: e.stamp, stampInfo: e.stampInfo}))}).catch(() => {});
}
function newEntry(p) {
  return Object.assign({id: 'p' + (S.nextId++), objs: null, scope: null, objsKey: '', scopeKey: '', jobs: {}, error: '', status: null, stamp: '', stampInfo: null, license: '', projectId: null}, p);
}
function addEntry() {
  if (!S.project || !S.models.length) return;
  if (S.entries.length >= S.limits.maxProjects) { S.error = 'At most ' + S.limits.maxProjects + ' projects can be checked together.'; return renderAll(); }
  if (S.entries.some((e) => e.conn === S.conn && e.project === S.project)) { S.error = 'This project is already in the list. Use Edit on it to change its models, Search Sets or stamp.'; return renderAll(); }
  if (S.entries.length) {  /* the properties checked must exist in every project: tell the user what a new project would take away */
    const have = new Set(S.defs.map(defKey)), lostP = availDefs().filter((d) => !have.has(defKey(d))), gone = new Set(lostP.map((d) => d.c + SEP + d.n)), hit = S.psel.filter((s) => gone.has(s));
    if (hit.length && !window.confirm('This project does not have these properties you are checking, so they will be removed from the check:\n\n' + hit.map((s) => '• ' + s.replace(SEP, ' › ')).join('\n') + '\n\nAdd the project anyway?')) return;
  }
  const proj = S.projects.find((p) => p.uuid === S.project), lic = S.licenses.find((l) => l.uuid === S.license);
  const e = newEntry({conn: S.conn, project: S.project, projectId: proj ? proj.id : null, title: proj ? proj.title : '(project)', license: lic ? lic.title : '', scenes: S.scenes, sets: S.sets, defs: S.defs,
    models: S.models.slice(), ssel: S.ssel.slice(), stamp: S.stamp, stampInfo: stampInfoOf(), status: S.status});
  S.entries.push(e); S.error = ''; S.drill = null;
  S.project = S.license = ''; resetDraft();
  const dropped = pruneProps(); if (dropped.length) S.notice = 'Removed from the check because this project does not have them (or has a different type): ' + dropped.join(', ') + '.';
  persist(); refresh();
}
async function editEntry(e) {  /* take the project back into the "Add a project" area; adding it again puts it back in the list */
  if (S.project && !window.confirm('Replace what you have chosen in the "Add a project" area with ' + e.title + '?')) return;
  const sameConn = S.conn === e.conn;
  cancelEntryJobs(e); S.entries = S.entries.filter((x) => x !== e); S.drill = null;
  S.conn = e.conn; S.project = e.project; S.license = '';
  S.scenes = e.scenes; S.sets = e.sets; S.defs = e.defs; S.models = e.models.slice(); S.ssel = e.ssel.slice(); S.stamp = e.stamp; S.status = e.status; S.stamps = null; delete PEND.models; delete PEND.sets;
  persist(); refresh(); renderAll();
  if (!sameConn || !S.licenses.length) await loadAccount(true);
  const lic = S.licenses.find((l) => l.projects.some((p) => p.uuid === e.project)); if (lic) S.license = lic.uuid;
  loadStamps(); renderAll();
}
function removeEntry(e) {
  cancelEntryJobs(e); S.entries = S.entries.filter((x) => x !== e); S.drill = null;
  const dropped = pruneProps(); S.notice = dropped.length ? 'Removed from the check: ' + dropped.join(', ') + '.' : '';
  persist(); refresh();
}
async function loadPrevious() {
  if (S.loadingPrev) return;  /* a second click while the first is still loading would add every project twice */
  S.loadingPrev = true; renderAdded();
  try { await loadPreviousRun(); } finally { S.loadingPrev = false; renderAdded(); }
}
async function loadPreviousRun() {
  const list = (S.prev || []).filter((p) => !S.entries.some((e) => e.conn === p.conn && e.project === p.project)), notes = [];
  for (const p of list) {
    if (S.entries.some((e) => e.conn === p.conn && e.project === p.project)) continue;  /* also guards a project saved twice, or added by hand meanwhile */
    if (S.entries.length >= S.limits.maxProjects) { notes.push('The list is full (' + S.limits.maxProjects + ' projects).'); break; }
    const c = connOf(p.conn);
    if (!c) { notes.push('"' + p.title + '": its Revizto account is no longer connected.'); continue; }
    if (!c.signedIn) { notes.push('"' + p.title + '": sign in to ' + connLabel(p.conn) + ' first (choose it in "Revizto Account" below), then load again.'); continue; }
    setBusy('prev', 'Loading ' + p.title + '…');
    try {
      const b = await api('/api/project?connection=' + p.conn + '&project=' + p.project);
      const mm = new Set(b.scenes.flatMap((s) => s.models.map((m) => m.id))), sets = new Set(b.sets.filter((s) => s.role !== 2).map((s) => s.uuid));
      const models = p.models.filter((id) => mm.has(id)), ssel = p.ssel.filter((id) => sets.has(id));
      if (!models.length) { notes.push('"' + p.title + '": the models you chose no longer exist, so it was skipped.'); continue; }
      if (S.entries.length) {  /* only properties present in every project stay checkable */
        const have = new Set(b.props.map(defKey)), gone = new Set(availDefs().filter((d) => !have.has(defKey(d))).map((d) => d.c + SEP + d.n));
        if (S.psel.some((s) => gone.has(s))) notes.push('"' + p.title + '": some properties you check are not in this project, so they were removed from the check.');
      }
      const e = newEntry({conn: p.conn, project: p.project, projectId: p.projectId, title: p.title, license: p.license, scenes: b.scenes, sets: b.sets, defs: b.props, models, ssel, stamp: p.stamp, stampInfo: p.stampInfo});
      S.entries.push(e); pruneProps(); entryStatus(e).then(() => renderAdded());
    } catch (err) { notes.push('"' + p.title + '": ' + err.message); }
  }
  setBusy('prev'); S.drill = null; persist();
  S.notice = notes.join(' ') || ''; refresh();
}
const prevLeft = () => (S.prev || []).filter((p, i, a) => !S.entries.some((e) => e.conn === p.conn && e.project === p.project) && a.findIndex((x) => x.conn === p.conn && x.project === p.project) === i);
function statusShort(s) {
  if (!s) return null;
  if (s.state === 'ready') return {cls: 'ok', text: 'up to date' + (s.revision_ui ? ' (revision ' + s.revision_ui + ')' : '')};
  if (s.state === 'updating') return {cls: 'warn', text: 'Revizto is still processing it, so data may be out of date'};
  if (s.state === 'error') return {cls: 'warn', text: 'Revizto reported processing errors'};
  if (s.state === 'unavailable') return {cls: 'warn', text: 'processing status unavailable'};
  return null;
}
function renderAdded() {
  const host = $('#added'); host.replaceChildren();
  const list = mk('div', 'rv-plist');
  for (const e of S.entries) {
    const it = mk('div', 'rv-pitem' + (e.error ? ' bad' : '')); it.dataset.pid = e.id;
    const nm = mk('div', 'nm', e.title), sub = mk('div', 'sub');
    sub.append(mk('span', '', connLabel(e.conn) + (e.license ? ' · ' + e.license : '')), mk('span', '', plural(e.models.length, 'model', 'models')), mk('span', '', e.ssel.length ? plural(e.ssel.length, 'Search Set', 'Search Sets') : 'no Search Sets'));
    if (e.stampInfo) { const sp = mk('span'); sp.append(RV.stampPill(e.stampInfo.abbr, e.stampInfo.color), document.createTextNode(' ' + e.stampInfo.title)); sub.append(sp); } else sub.append(mk('span', '', 'no stamp'));
    const sv = statusShort(e.status); if (sv) sub.append(mk('span', sv.cls === 'warn' ? 'rv-warnt' : '', sv.text));
    if (e.error) sub.append(mk('span', 'rv-warnt', 'Could not be read: ' + e.error + ' It is left out of the results.'));
    const act = mk('div', 'act'), ed = mk('button', 'rv-pbtn', 'Edit'), rm = mk('button', 'rv-pbtn', 'Remove'); ed.type = rm.type = 'button';
    ed.addEventListener('click', () => editEntry(e)); rm.addEventListener('click', () => removeEntry(e)); act.append(ed, rm);
    it.append(nm, sub, act); list.append(it);
  }
  if (S.entries.length) host.append(list);
  const left = prevLeft();
  if (left.length && S.prev) {
    const row = mk('div', 'rv-row2'), b = mk('button', 'rv-btn alt', 'Load last session\'s projects (' + left.length + ')'); b.type = 'button'; b.disabled = !!S.busy.prev || !!S.loadingPrev;
    b.addEventListener('click', loadPrevious); row.append(b, mk('span', 'rv-note', left.map((p) => p.title).join(', ')));
    if (S.entries.length) row.style.marginTop = '10px';
    host.append(row);
  }
  $('#add_h').textContent = S.entries.length ? 'Add another project' : 'Add a project';
  const add = $('#btn_add'), full = S.entries.length >= S.limits.maxProjects, ready = !!S.project && S.models.length > 0 && !S.busy.proj;
  add.disabled = !ready || full;
  $('#add_note').textContent = full ? 'The list is full (' + S.limits.maxProjects + ' projects).' : !S.project ? '' : !S.models.length ? 'Choose the models to check, then add the project.' : S.entries.length ? 'Properties you check must exist in every project of the list.' : '';
}

/* ---------------- controls ---------------- */
function renderSelects() {
  RV.fillAccountSelect($('#sel_conn'), S.conns, S.conn, (v) => { S.conn = v; loadAccount(); });
  RV.projectPicker($('#proj_pick'), {licenses: S.licenses, value: S.project, disabled: !S.account || !!S.busy.lic || !!S.busy.acc,
    placeholder: !S.account ? (S.busy.acc ? 'Loading projects…' : 'Choose a Revizto account first') : S.busy.lic ? 'Loading projects…' : 'Choose a project',
    onPick: (l, p) => { S.license = l.uuid; S.project = p.uuid; loadProject(); }});
  RV.stampPicker($('#stamp_pick'), {stamps: S.stamps, value: S.stamp, disabled: !S.project, allowNone: true,
    placeholder: !S.project ? 'Choose a project first' : !S.stamps ? 'Loading stamps…' : 'No stamp chosen', onPick: (n) => { S.stamp = n ? n.uuid : ''; renderAll(); }});
}
const shell = (el, key, label, disabled, build) => {
  el.replaceChildren();
  const btn = mk('button', 'rv-ms-btn'); if (label instanceof Node) btn.append(label); else btn.textContent = label;
  btn.type = 'button'; btn.disabled = !!disabled; btn.setAttribute('aria-haspopup', 'true');
  const panel = mk('div', 'rv-ms-panel'); panel.hidden = !OPEN[key] || !!disabled; btn.setAttribute('aria-expanded', panel.hidden ? 'false' : 'true');
  btn.addEventListener('click', () => { const was = !!OPEN[key]; OPEN[key] = !was; if (was) commit(key); panel.hidden = !OPEN[key]; btn.setAttribute('aria-expanded', panel.hidden ? 'false' : 'true'); });
  if (!disabled) build(panel);
  el.append(btn, panel);
};
const sameSet = (a, b) => JSON.stringify(a.slice().sort()) === JSON.stringify(b.slice().sort());
function commit(key) {
  /* the models and Search Sets chosen here belong to the project being added; only the properties change what is read */
  if (key === 'models' && PEND.models) { const a = Array.from(PEND.models); if (!sameSet(a, S.models)) { S.models = a; renderAll(); } }
  if (key === 'sets' && PEND.sets) { const a = PEND.sets.slice(0, MAX_SETS); if (JSON.stringify(a) !== JSON.stringify(S.ssel)) { S.ssel = a; renderAll(); } }
  if (key === 'props' && PEND.props) { const a = PEND.props.slice(0, MAX_PROPS); if (JSON.stringify(a) !== JSON.stringify(S.psel)) { S.psel = a; refresh(); } }
}
const checkRow = (labelText, checked, indeterminate, disabled, onChange, count) => {
  const row = mk('div', 'rv-row'), lab = document.createElement('label'), cb = document.createElement('input');
  cb.type = 'checkbox'; cb.checked = checked; cb.indeterminate = indeterminate; cb.disabled = disabled; cb.addEventListener('change', onChange);
  lab.append(cb, mk('span', 't', labelText)); if (count !== undefined) lab.append(mk('span', 'c', count));
  row.append(lab); return {row, lab};
};
document.addEventListener('keydown', (e) => {  /* Esc closes an open picker, like clicking outside it */
  if (e.key !== 'Escape') return;
  const open = Object.keys(OPEN).filter((k) => OPEN[k]); if (!open.length) return;
  for (const k of open) { OPEN[k] = false; commit(k); }
  for (const pn of document.querySelectorAll('.rv-ms-panel')) pn.hidden = true;
  for (const bt of document.querySelectorAll('.rv-ms-btn')) bt.setAttribute('aria-expanded', 'false');
});
document.addEventListener('click', (e) => {
  if (e.target.closest && e.target.closest('.rv-ms-panel, .rv-ms-btn')) return;
  for (const k of Object.keys(OPEN)) if (OPEN[k]) { OPEN[k] = false; commit(k); }
  for (const pn of document.querySelectorAll('.rv-ms-panel')) pn.hidden = true;
});
const footer = (panel, key, hint, onAll, onClear, redraw) => {
  const foot = mk('div', 'rv-ms-foot'), box = mk('span'); box.style.cssText = 'display:flex;gap:12px;align-items:center';
  if (onAll) { const a = mk('button', '', 'Select all'); a.type = 'button'; a.addEventListener('click', onAll); box.append(a); }
  const c = mk('button', '', 'Clear'); c.type = 'button'; c.addEventListener('click', onClear); box.append(c);
  const ap = mk('button', 'rv-apply', 'Apply'); ap.type = 'button'; ap.addEventListener('click', () => { commit(key); OPEN[key] = false; panel.hidden = true; redraw(); });
  box.append(ap); foot.append(mk('span', '', hint), box); panel.append(foot);
};
function renderModelsPicker() {
  const el = $('#ms_models'), ok = !!S.project, models = []; for (const s of S.scenes) for (const m of s.models) models.push(Object.assign({scene: s.id}, m));
  if (!PEND.models || PEND.modelsBase !== JSON.stringify(S.models)) { PEND.modelsBase = JSON.stringify(S.models); PEND.models = new Set(S.models); }
  const sel = PEND.models, n = models.filter((m) => sel.has(m.id)).length;
  const label = !ok ? 'Choose a project first' : S.busy.proj ? 'Loading scenes and models…' : !models.length ? 'No models found' : n === models.length ? 'All ' + models.length + ' models' : n ? n + ' of ' + models.length + ' models' : 'Choose models';
  const redraw = () => renderModelsPicker();
  shell(el, 'models', label, !ok || !models.length, (panel) => {
    for (const sc of S.scenes.slice().sort((a, b) => a.name.localeCompare(b.name))) {
      const kids = sc.models.slice().sort((a, b) => a.name.localeCompare(b.name)); if (!kids.length) continue;
      const c = kids.filter((m) => sel.has(m.id)).length;
      const {row} = checkRow(sc.name, c === kids.length, c > 0 && c < kids.length, false, () => { if (c === kids.length) kids.forEach((m) => sel.delete(m.id)); else kids.forEach((m) => sel.add(m.id)); redraw(); }, kids.length + (kids.length === 1 ? ' model' : ' models'));
      row.style.fontWeight = '500'; panel.append(row);
      const box = mk('div', 'rv-kids');
      for (const m of kids) { const r = checkRow(m.name, sel.has(m.id), false, false, () => { if (sel.has(m.id)) sel.delete(m.id); else sel.add(m.id); redraw(); }, m.synced ? 'synced ' + m.synced : undefined); box.append(r.row); }
      panel.append(box);
    }
    footer(panel, 'models', 'Every object in these models is read', () => { models.forEach((m) => sel.add(m.id)); redraw(); }, () => { sel.clear(); redraw(); }, redraw);
  });
}
function renderSetsPicker() {
  const el = $('#ms_sets'), ok = !!S.project, rows = S.sets;
  if (PEND.setsBase !== JSON.stringify(S.ssel)) { PEND.setsBase = JSON.stringify(S.ssel); PEND.sets = S.ssel.slice(); }
  const sel = new Set(PEND.sets), kids = groupBy(rows, (r) => r.parent || '');
  for (const l of kids.values()) l.sort((a, b) => (b.role === 2) - (a.role === 2) || a.title.localeCompare(b.title));
  const leaves = (id) => (kids.get(id) || []).flatMap((c) => (c.role === 2 ? leaves(c.uuid) : [c.uuid]));
  const nSets = rows.filter((r) => r.role !== 2).length;
  const label = !ok ? 'Choose a project first' : S.busy.proj ? 'Loading Search Sets…' : !nSets ? 'No Search Sets found' : sel.size ? sel.size + (sel.size === 1 ? ' Search Set' : ' Search Sets') : 'None: show all objects';
  const set = (arr) => { PEND.sets = arr.slice(0, MAX_SETS); renderSetsPicker(); };
  shell(el, 'sets', label, !ok || !nSets, (panel) => {
    const draw = (parent, host) => { for (const n of (kids.get(parent) || [])) {
      if (n.role === 2) {
        const ls = leaves(n.uuid), c = ls.filter((u) => sel.has(u)).length;
        const {row} = checkRow(n.title, ls.length > 0 && c === ls.length, c > 0 && c < ls.length, !ls.length, () => { const s = new Set(sel); if (c === ls.length) ls.forEach((u) => s.delete(u)); else ls.forEach((u) => s.add(u)); set(Array.from(s)); }, ls.length + '');
        const chev = mk('button', 'rv-chev', EXP['ss' + n.uuid] ? '▼' : '▶'); chev.type = 'button'; chev.setAttribute('aria-label', (EXP['ss' + n.uuid] ? 'Collapse ' : 'Expand ') + n.title);
        const sub = mk('div', 'rv-kids'); sub.hidden = !EXP['ss' + n.uuid];
        chev.addEventListener('click', () => { EXP['ss' + n.uuid] = !EXP['ss' + n.uuid]; sub.hidden = !EXP['ss' + n.uuid]; chev.textContent = EXP['ss' + n.uuid] ? '▼' : '▶'; });
        row.prepend(chev); row.style.fontWeight = '500'; host.append(row, sub); draw(n.uuid, sub);
      } else host.append(checkRow(n.title, sel.has(n.uuid), false, !sel.has(n.uuid) && sel.size >= MAX_SETS, () => { const s = new Set(sel); if (s.has(n.uuid)) s.delete(n.uuid); else s.add(n.uuid); set(Array.from(s)); }).row);
    } };
    draw('', panel);
    footer(panel, 'sets', 'Up to ' + MAX_SETS + ' Search Sets', null, () => set([]), () => renderSetsPicker());
  });
}
function renderPropsPicker() {
  const defs = availDefs(), ok = S.entries.length > 0 || !!S.project, el = $('#ms_props');
  if (PEND.propsBase !== JSON.stringify(S.psel)) { PEND.propsBase = JSON.stringify(S.psel); PEND.props = S.psel.slice(); }
  const sel = new Set(PEND.props), q = (PEND.propQ || '').trim().toLowerCase(), key = (d) => d.c + SEP + d.n;
  const cats = Array.from(groupBy(defs, (d) => d.c), ([c, rows]) => ({c, rows: rows.slice().sort((x, y) => x.n.localeCompare(y.n)), custom: rows.some((r) => r.custom)})).sort((x, y) => (y.custom - x.custom) || x.c.localeCompare(y.c));
  const label = !ok ? 'Choose a project first' : (S.busy.proj && !S.entries.length) ? 'Loading properties…' : !defs.length ? 'No properties found' : sel.size ? sel.size + (sel.size === 1 ? ' property' : ' properties') : 'Choose properties';
  $('#props_note').textContent = S.entries.length > 1 ? fmtN(defs.length) + ' properties exist, with the same type, in all ' + S.entries.length + ' projects.' : '';
  const set = (arr) => { PEND.props = arr.slice(0, MAX_PROPS); renderPropsPicker(); };
  shell(el, 'props', label, !ok || !defs.length, (panel) => {
    const search = document.createElement('input'); search.type = 'search'; search.className = 'rv-search'; search.placeholder = 'Search categories and properties'; search.value = PEND.propQ || ''; search.setAttribute('aria-label', 'Search properties');
    search.addEventListener('input', () => { PEND.propQ = search.value; PEND.propFocus = true; renderPropsPicker(); });
    panel.append(search); if (PEND.propFocus) { PEND.propFocus = false; setTimeout(() => { search.focus(); search.setSelectionRange(search.value.length, search.value.length); }, 0); }
    if (sel.size) {
      const box = mk('div', 'rv-selbox'); box.append(mk('div', 'rv-lbl', 'Selected (' + sel.size + ' of ' + MAX_PROPS + ')'));
      for (const s of PEND.props) { const i = s.indexOf(SEP); box.append(checkRow(s.slice(i + SEP.length) + ' · ' + s.slice(0, i), true, false, false, () => { set(PEND.props.filter((x) => x !== s)); }).row); }
      panel.append(box);
    }
    let shown = 0;
    for (const c of cats) {
      const hit = !q || c.c.toLowerCase().includes(q), rows = hit ? c.rows : c.rows.filter((r) => r.n.toLowerCase().includes(q));
      if (!rows.length) continue; if (++shown > 80) { panel.append(mk('p', 'rv-note', 'More categories match. Type more to narrow the list.')); break; }
      const n = c.rows.filter((r) => sel.has(key(r))).length, open = !!q || EXP['pc' + c.c];
      const {row} = checkRow(c.c, n === c.rows.length, n > 0 && n < c.rows.length, false, () => { const s = new Set(sel); if (n === c.rows.length) c.rows.forEach((r) => s.delete(key(r))); else c.rows.forEach((r) => { if (s.size < MAX_PROPS) s.add(key(r)); }); set(Array.from(s)); }, c.rows.length + (c.custom ? ' · custom' : ''));
      const chev = mk('button', 'rv-chev', open ? '▼' : '▶'); chev.type = 'button'; chev.setAttribute('aria-label', (open ? 'Collapse ' : 'Expand ') + c.c);
      const sub = mk('div', 'rv-kids'); sub.hidden = !open;
      chev.addEventListener('click', () => { EXP['pc' + c.c] = !EXP['pc' + c.c]; sub.hidden = !EXP['pc' + c.c] && !q; chev.textContent = sub.hidden ? '▶' : '▼'; });
      row.prepend(chev); row.style.fontWeight = '500'; panel.append(row, sub);
      for (const r of rows) sub.append(checkRow(r.n, sel.has(key(r)), false, !sel.has(key(r)) && sel.size >= MAX_PROPS, () => { const s = new Set(sel); if (s.has(key(r))) s.delete(key(r)); else s.add(key(r)); set(Array.from(s)); }).row);
    }
    if (!shown) panel.append(mk('p', 'rv-note', 'No matching properties.'));
    footer(panel, 'props', 'Up to ' + MAX_PROPS + ' properties', null, () => set([]), () => renderPropsPicker());
  });
}

/* ---------------- messages ---------------- */
function renderMsg() {
  const el = $('#msg'); el.classList.toggle('rv-err', !!S.error);
  let m = S.error || S.notice;
  if (!m) {
    const bad = S.entries.filter((e) => e.error);
    if (!S.loaded) m = 'Starting…';
    else if (bad.length) m = bad.length === 1 ? entLabel(bad[0]) + ' could not be read and is left out of the results: ' + bad[0].error : plural(bad.length, 'project', 'projects') + ' could not be read and are left out of the results. See the list of projects.';
    else if (S.entries.length) {
      if (!S.psel.length) m = 'Choose the properties to check and press Apply. An object is complete when it has a value for all of them.';
      else if (!S.entries.some((e) => e.ssel.length)) m = 'Showing every object in the models you chose. Add Search Sets to a project to check only the objects that matter.';
    }
    else if (!S.conns.length) m = 'Connect a Revizto account first: choose "Connect a Revizto account…" in the list above.';
    else if (!S.conn) m = 'Choose a Revizto account to begin.';
    else if (!signedIn()) m = 'Sign in to this Revizto account to begin.';
    else if (!S.account) m = S.busy.acc ? 'Loading projects…' : 'This Revizto account is not authorized for the custom app yet. Authorize it in Revizto Workspace, then choose the account again.';
    else if (!S.project) m = 'Choose a project.';
    else if (!S.models.length) m = 'Choose one or more models. Then press Add project.';
    else m = 'Press Add project to include it in the check.';
  }
  el.textContent = m;
}

/* ---------------- results ---------------- */
const tipFor = (container) => {
  container.style.position = 'relative';
  const t = mk('div', 'rv-tip'); t.hidden = true; container.appendChild(t);
  return (el, text) => {
    el.addEventListener('mousemove', (e) => { const b = container.getBoundingClientRect(); t.textContent = text; t.hidden = false; t.style.left = Math.max(0, Math.min(e.clientX - b.left + 12, b.width - 220)) + 'px'; t.style.top = (e.clientY - b.top + 14) + 'px'; });
    el.addEventListener('mouseleave', () => { t.hidden = true; });
  };
};
const plural = (n, one, many) => fmtN(n) + ' ' + (n === 1 ? one : many);
const pctTxt = (v) => (Math.round(v * 10) / 10).toFixed(1) + '%';
const markAt = (host, label) => { const m = mk('i', 'rv-mark'); m.style.left = 'calc(' + tgt() + '% - 1px)'; if (label) m.append(mk('span', '', label)); host.append(m); return m; };
const legend = () => { const k = mk('div', 'rv-key'); const s = (cls, txt) => { const x = mk('span'), b = mk('b', cls); x.append(b, txt); return x; };
  k.append(s('', 'At or above target'), s('lv-low', 'Below target'), s('lv-bad', 'Under 50%')); return k; };
const active = (key) => !!(S.drill && S.drill.spec.key === key);
const VIEW = {tab: '', group: 'model', sort: 'worst', q: ''};

function renderResults() {
  const host = $('#results'); host.replaceChildren();
  if (!real()) return;
  const live = S.entries.filter((e) => !e.error);   /* a project that could not be read is left out of the score */
  if (!live.length) return;
  const sets = S.entries.some((e) => e.ssel.length), scope = sets ? 'in' : 'all';
  const usesSets = (e) => e.ssel.length > 0;
  const loadingObjs = live.some((e) => !e.objs), srcLoading = live.some((e) => (usesSets(e) ? !e.scope : !e.objs));
  const dec = (e, g) => Object.assign({pid: e.id, project: entLabel(e), model: modelLabel(e, g.model_id)}, g);
  const objG = live.flatMap((e) => grp(e.objs).map((g) => dec(e, g))), srcG = live.flatMap((e) => grp(usesSets(e) ? e.scope : e.objs).map((g) => dec(e, g)));
  const o = {sets, scope, loadingObjs, srcLoading, objG, srcG, tObjs: sumG(objG), tSrc: sumG(srcG), live};
  o.units = srcLoading ? [] : unitRows(o, multi() ? 'project' : sets ? 'set' : 'model');
  const sec = mk('div', 'rv-view');
  sec.append(refreshBar(), heroCard(o), gapsCard(o), detailCard(o));
  host.append(sec);
}

/* rows for the "Where are the gaps?" panel, worst first */
function unitRows(o, tab) {
  let rows;
  if (tab === 'project') rows = o.live.map((e) => { const t = sumG(o.srcG.filter((g) => g.pid === e.id)); return {id: e.id, pid: e.id, title: entLabel(e), n: t.n, ok: t.full, kind: 'project'}; });
  else if (tab === 'set') rows = o.live.filter((e) => e.scope).flatMap((e) => Array.from(groupBy(e.scope.sets || [], (g) => g.set_uuid), ([id, r]) => { const t = sumG(r), s = e.sets.find((x) => x.uuid === id), nm = s ? s.title : id; return {id, pid: e.id, title: multi() ? entLabel(e) + ' › ' + nm : nm, name: nm, n: t.n, ok: t.full, kind: 'set'}; }));
  else if (tab === 'model') rows = Array.from(groupBy(o.srcG, (g) => g.pid + KEYSEP + g.model_id), ([id, r]) => { const t = sumG(r), f = r[0]; return {id, pid: f.pid, mid: f.model_id, title: multi() ? f.project + ' › ' + f.model : f.model, name: f.model, project: f.project, n: t.n, ok: t.full, kind: 'model'}; });
  else rows = fieldList().map((f) => ({id: f.k, title: f.label, n: o.tSrc.n, ok: o.tSrc[f.k], kind: 'prop'}));
  for (const r of rows) r.pct = pct1(r.ok, r.n);
  return rows.sort((a, b) => a.pct - b.pct || b.n - a.n);
}
const KEYSEP = '\u0001';  /* joins ids into one Map key; a control character cannot appear in a name */
const unitWord = (o, n) => (multi() ? (n === 1 ? 'project' : 'projects') : o.sets ? (n === 1 ? 'Search Set' : 'Search Sets') : (n === 1 ? 'model' : 'models'));
const totalSets = () => S.entries.reduce((s, e) => s + e.ssel.length, 0), totalModels = () => S.entries.reduce((s, e) => s + e.models.length, 0);

/* level 1: the verdict */
function heroCard(o) {
  const c = mk('section', 'rv-card rv-hero'); c.setAttribute('aria-label', 'Completeness');
  c.append(mk('p', 'rv-eyebrow', multi() ? 'Completeness · all ' + S.entries.length + ' projects' : 'Completeness'));
  const t = o.tSrc, FL = fieldList();
  if (o.srcLoading) { const s = mk('div', 'rv-skel'); s.style.minHeight = '120px'; c.append(s); return c; }
  const pct = pct1(t.full, t.n), ok = pct >= tgt(), gaps = t.n - t.full;
  const below = o.units.filter((u) => u.pct < tgt()).length;
  const row = mk('div', 'rv-hero-row'), stat = mk('div', 'rv-stat', pctTxt(pct)); stat.append(mk('small', '', 'complete'));
  stat.title = 'Complete means the object has a value for all ' + plural(FL.length, 'property', 'properties') + ' you are checking.' + (multi() ? ' The score counts every object in every project, so a larger project weighs more.' : '');
  const vd = mk('div', 'rv-verdict'), badge = mk('span', 'rv-badge' + (ok ? '' : ' is-low'), ok ? 'Target met' : 'Below target');
  const gapTxt = ok ? (pct - tgt()).toFixed(1) + ' points above' : (tgt() - pct).toFixed(1) + ' points below';
  vd.append(badge, mk('span', 'rv-note', 'Target ' + tgt() + '%, ' + gapTxt + ' · ' + fmtN(below) + ' of ' + fmtN(o.units.length) + ' ' + unitWord(o, o.units.length) + ' below target'));
  row.append(stat, vd); c.append(row);

  const bar = mk('div', 'rv-stack');
  const seg = (cls, n, label, spec) => { const b = mk('button', cls); b.type = 'button'; b.style.width = (t.n ? (100 * n) / t.n : 0) + '%'; b.title = label + '. Click to list them.'; b.setAttribute('aria-label', 'List ' + label); b.addEventListener('click', () => openDrill(spec)); return b; };
  if (t.full) bar.append(seg('ok', t.full, plural(t.full, 'complete object', 'complete objects'), {label: 'Complete objects', miss: 'complete', scope: o.scope, key: 'hero:ok'}));
  if (gaps) bar.append(seg('gap' + (ok ? '' : ' is-low'), gaps, plural(gaps, 'object with gaps', 'objects with gaps'), {label: 'Objects with gaps', miss: 'any', scope: o.scope, key: 'hero:gap'}));
  markAt(bar, 'Target ' + tgt() + '%'); bar.style.marginTop = '16px'; c.append(bar);

  const links = mk('div', 'rv-hero-links');
  const lk = (sw, text, spec) => { const s = mk('span'), i = mk('i'); i.style.background = sw; const b = mk('button', 'rv-linkbtn', text); b.type = 'button'; b.addEventListener('click', () => openDrill(spec)); s.append(i, b); return s; };
  links.append(lk('var(--conc)', plural(t.full, 'complete', 'complete'), {label: 'Complete objects', miss: 'complete', scope: o.scope, key: 'hero:ok'}),
    lk(ok ? 'var(--teal-light)' : 'var(--red-strong)', plural(gaps, 'object with gaps', 'objects with gaps') + ' →', {label: 'Objects with gaps', miss: 'any', scope: o.scope, key: 'hero:gap'}));
  c.append(links);

  const meta = mk('div', 'rv-meta');
  if (o.sets) {
    const out = Math.max(0, o.tObjs.n - t.n), s1 = mk('span'), setTxt = plural(totalSets(), 'Search Set', 'Search Sets');
    if (o.loadingObjs) s1.textContent = fmtN(t.n) + ' objects in ' + setTxt;
    else {
      s1.append(fmtN(t.n) + ' of ' + fmtN(o.tObjs.n) + ' objects are in the ' + setTxt + ' · ');
      const b = mk('button', 'rv-linkbtn', 'See the ' + fmtN(out) + ' outside them'); b.type = 'button'; b.addEventListener('click', () => openDrill({label: 'Outside the Search Sets', miss: 'none', scope: 'out', key: 'hero:out'})); s1.append(b);
    }
    meta.append(s1);
    if (!o.loadingObjs) { const pm = pct1(o.tObjs.full, o.tObjs.n); meta.append(mk('span', '', (pct >= pm ? 'Up' : 'Down') + ' from ' + pctTxt(pm) + ' without Search Sets')); }
  } else meta.append(mk('span', '', fmtN(t.n) + ' objects in ' + plural(totalModels(), 'model', 'models') + (multi() ? ' of ' + S.entries.length + ' projects' : '') + ' · no Search Sets'));
  meta.append(mk('span', '', 'Complete = has a value for all ' + plural(FL.length, 'property', 'properties') + ' you are checking'));
  c.append(meta);
  return c;
}

/* level 2: where are the gaps */
function gapsCard(o) {
  const c = mk('section', 'rv-card'), head = mk('div', 'rv-head'), tabs = mk('div', 'rv-tabs');
  const opts = (multi() ? [['project', 'By Project']] : []).concat(o.sets ? [['set', 'By Search Set']] : [], [['prop', 'By Property'], ['model', 'By Model']]);
  if (!opts.some(([k]) => k === VIEW.tab)) VIEW.tab = opts[0][0];
  tabs.setAttribute('role', 'tablist'); tabs.setAttribute('aria-label', 'Group the gaps');
  for (const [k, l] of opts) { const b = mk('button', '', l); b.type = 'button'; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', VIEW.tab === k ? 'true' : 'false'); b.addEventListener('click', () => { VIEW.tab = k; renderResults(); }); tabs.append(b); }
  head.append(mk('h2', '', 'Where are the gaps?'), tabs); c.append(head);
  if (o.srcLoading) { c.append(mk('div', 'rv-skel')); return c; }
  const rows = unitRows(o, VIEW.tab), list = mk('div', 'rv-bars'), tip = tipFor(list);
  if (!rows.length) list.append(mk('p', 'rv-note', 'No objects to show.'));
  for (const x of rows) {
    const low = x.pct < tgt(), key = 'gap:' + x.kind + ':' + x.id;
    const projChip = multi() && x.kind !== 'project' && x.kind !== 'prop' ? [['Project', (S.entries.find((e) => e.id === x.pid) ? entLabel(S.entries.find((e) => e.id === x.pid)) : '')]] : [];
    const spec = x.kind === 'project' ? {label: x.title, chips: [['Project', x.title]], sel: [{pid: x.pid}], miss: 'any', scope: o.scope, key}
      : x.kind === 'set' ? {label: x.name, chips: projChip.concat([['Search Set', x.name]]), sel: [{pid: x.pid, sets: [x.id]}], miss: 'any', scope: 'in', key}
      : x.kind === 'model' ? {label: x.name, chips: projChip.concat([['Model', x.name]]), sel: [{pid: x.pid, models: [x.mid]}], miss: 'any', scope: o.scope, key}
      : {label: x.title, miss: x.id, scope: o.scope, key};
    const b = mk('button', 'rv-bar' + (active(key) ? ' is-active' : '')); b.type = 'button';
    b.setAttribute('aria-label', 'List ' + (x.kind === 'prop' ? 'objects missing ' : 'objects with gaps in ') + x.title);
    b.addEventListener('click', () => openDrill(spec));
    const nm = mk('div', 'n'); nm.append(mk('b', '', x.title), mk('small', '', x.kind === 'prop' ? 'Property' : plural(x.n, 'object', 'objects')));
    const tr = mk('div', 'tr'), fill = mk('i', low ? 'is-low' : ''); fill.style.width = Math.max(1, x.pct) + '%'; tr.append(fill); markAt(tr);
    const v = mk('div', 'v'), miss = x.n - x.ok; v.append(mk('b', low ? 'is-low' : '', pctTxt(x.pct)), mk('small', '', fmtN(miss) + ' missing '));
    v.lastChild.append(mk('span', 'go', '→'));
    b.append(nm, tr, v);
    tip(b, x.kind === 'prop' ? x.title + ': ' + fmtN(x.ok) + ' of ' + fmtN(x.n) + ' objects have a value. Click to list the ' + fmtN(miss) + ' without one.'
      : x.title + ': ' + fmtN(x.ok) + ' of ' + fmtN(x.n) + ' objects are complete. Click to list the ' + fmtN(miss) + ' with gaps.');
    list.append(b);
  }
  c.append(list);
  if (VIEW.tab === 'prop') {
    const gaps = o.tSrc.n - o.tSrc.full, sum = rows.reduce((s, r) => s + (r.n - r.ok), 0);
    if (sum > gaps) { const n = mk('p', 'rv-note', 'One object can miss several properties, so the missing counts add up to ' + fmtN(sum) + ', more than the ' + fmtN(gaps) + ' objects with gaps.'); n.style.marginTop = '10px'; c.append(n); }
  }
  return c;
}

/* level 3: detail table */
const groupKeys = () => (VIEW.group === 'model' ? (multi() ? ['project', 'model', 'category', 'family', 'type'] : ['model', 'category', 'family', 'type']) : ['category', 'family', 'type']);
const LEVEL_LBL = {project: 'Project', model: 'Model', category: 'Category', family: 'Family', type: 'Type'};
const byView = (a, b) => (VIEW.sort === 'name' ? a.label.localeCompare(b.label) : VIEW.sort === 'size' ? b.t.n - a.t.n : pct1(a.t.full, a.t.n) - pct1(b.t.full, b.t.n) || b.t.n - a.t.n);
const nest = (groups, keys, i, path, fixed) => Array.from(groupBy(groups, (g) => (keys[i] === 'project' ? g.project : g[keys[i]]) || '(none)'), ([label, rows]) => {
  const f = rows[0], pth = path + '|' + label, fx = Object.assign({}, fixed);
  if (keys[i] === 'project') fx.projectName = label; else if (keys[i] === 'model') fx.modelName = label; else fx[keys[i]] = f[keys[i]];
  fx[keys[i]] = keys[i] === 'project' ? f.pid : keys[i] === 'model' ? f.model_id : f[keys[i]];
  const sel = Array.from(groupBy(rows, (r) => r.pid), ([pid, rs]) => ({pid, models: Array.from(new Set(rs.map((r) => r.model_id)))}));  /* the projects and models behind this row */
  return {label, path: pth, key: keys[i], depth: i, t: sumG(rows), fx, sel, kids: i + 1 < keys.length ? nest(rows, keys, i + 1, pth, fx) : []};
}).sort(byView);
const maskOf = (x) => {
  if (!('category' in x) || !x.category) return '*';
  if (!('family' in x)) return x.category + ': *';
  if (!('type' in x)) return x.family ? x.category + ': ' + x.family + ': *' : x.category + ': *';
  if (x.type) return x.category + ': ' + x.family + ': ' + x.type;
  return x.family ? x.category + ': ' + x.family : x.category;  /* a plain type such as "Wall" has no family and no type: its full name is just the category */
};
const nodeChips = (n) => { const out = []; if ('projectName' in n.fx) out.push(['Project', n.fx.projectName]); if ('modelName' in n.fx) out.push(['Model', n.fx.modelName]); for (const k of ['category', 'family', 'type']) if (k in n.fx) out.push([LEVEL_LBL[k], n.fx[k] || '(none)']); return out; };

function detailCard(o) {
  const c = mk('section', 'rv-card'), head = mk('div', 'rv-head');
  head.append(mk('h2', '', 'Detail'));
  c.append(head);
  if (o.srcLoading) { c.append(mk('div', 'rv-skel')); return c; }
  const tools = mk('div', 'rv-tools');
  const q = document.createElement('input'); q.type = 'search'; q.className = 'rv-search'; q.placeholder = 'Find a project, category, family or type'; q.value = VIEW.q; q.setAttribute('aria-label', 'Find in the table');
  const gsel = document.createElement('select'); gsel.className = 'dash-select'; gsel.setAttribute('aria-label', 'Group by');
  gsel.append(new Option((multi() ? 'Project › ' : '') + 'Model › Category › Family › Type', 'model'), new Option('Category › Family › Type', 'category')); gsel.value = VIEW.group;
  const ssel = document.createElement('select'); ssel.className = 'dash-select'; ssel.setAttribute('aria-label', 'Sort');
  ssel.append(new Option('Worst first', 'worst'), new Option('Most objects first', 'size'), new Option('A to Z', 'name')); ssel.value = VIEW.sort;
  const ex = mk('button', 'rv-plain', 'Expand all'), co = mk('button', 'rv-plain', 'Collapse all'); ex.type = co.type = 'button';
  tools.append(q, gsel, ssel, ex, co, legend()); c.append(tools);
  const host = mk('div'); c.append(host);
  const draw = () => drawTree(host, o.srcG, o.scope);
  q.addEventListener('input', () => { VIEW.q = q.value; draw(); });
  gsel.addEventListener('change', () => { VIEW.group = gsel.value; draw(); });
  ssel.addEventListener('change', () => { VIEW.sort = ssel.value; draw(); });
  ex.addEventListener('click', () => { TREE.all.forEach((p) => { EXP[p] = true; }); draw(); });
  co.addEventListener('click', () => { TREE.all.forEach((p) => { EXP[p] = false; }); draw(); });
  draw();
  return c;
}
const TREE = {all: []};
function drawTree(host, groups, scope) {
  host.replaceChildren();
  if (!groups.length) { host.append(mk('p', 'rv-note', 'No objects to show.')); return; }
  const keys = groupKeys(), roots = nest(groups, keys, 0, VIEW.group + keys.length, {}), FL = fieldList(), q = VIEW.q.trim().toLowerCase();
  TREE.all = []; const walk = (ns) => ns.forEach((n) => { if (n.kids.length) { TREE.all.push(n.path); walk(n.kids); } }); walk(roots);
  const hit = (n) => !q || n.label.toLowerCase().includes(q) || n.kids.some(hit);
  const wrap = mk('div', 'rv-tablewrap'), table = mk('table', 'rv-table rv-treetbl'), head = document.createElement('thead'), hr = document.createElement('tr');
  for (const [l, cl] of [[keys.map((k) => LEVEL_LBL[k]).join(' › '), ''], ['Objects', 'num']].concat(FL.map((f) => [f.label, 'num'])).concat([['All complete', 'num']])) hr.append(mk('th', cl, l));
  head.append(hr);
  const body = document.createElement('tbody');
  const open = (n, miss, key) => openDrill({label: n.label, chips: nodeChips(n), sel: n.sel, mask: maskOf(n.fx), miss, scope, key});
  const cell = (n, have, miss, what) => {
    const v = pct1(have, n.t.n), td = mk('td', 'cell ' + lvClass(v)), b = mk('button', '', pctTxt(v)), key = 'tree:' + n.path + ':' + miss; b.type = 'button';
    b.title = fmtN(have) + ' of ' + fmtN(n.t.n) + ' ' + what + '. Click to list the ' + fmtN(n.t.n - have) + (miss === 'any' ? ' with gaps.' : ' without a value.');
    b.setAttribute('aria-label', 'List objects in ' + n.label + (miss === 'any' ? ' with gaps' : ' ' + missLabel(miss).toLowerCase()));
    if (n.t.n - have) b.addEventListener('click', () => open(n, miss, key)); else b.disabled = true;
    td.append(b); return td;
  };
  const render = (ns) => { for (const n of ns) {
    if (!hit(n)) continue;
    const expanded = q ? n.kids.some(hit) : !!EXP[n.path];
    const tr = document.createElement('tr'); if (S.drill && String(S.drill.spec.key || '').startsWith('tree:' + n.path + ':')) tr.className = 'is-active';
    const first = mk('td'), wc = mk('div', 'rv-tn'); wc.style.paddingLeft = n.depth * 20 + 'px';
    if (n.kids.length) { const b = mk('button', 'rv-chev', expanded ? '▼' : '▶'); b.type = 'button'; b.setAttribute('aria-expanded', expanded ? 'true' : 'false'); b.setAttribute('aria-label', (expanded ? 'Collapse ' : 'Expand ') + n.label); b.addEventListener('click', () => { EXP[n.path] = !expanded; drawTree(host, groups, scope); }); wc.append(b); } else wc.append(mk('span', 'rv-chev'));
    const nb = mk('button', 'rv-linkbtn', n.label); nb.type = 'button'; nb.title = 'List the objects with gaps in ' + n.label; nb.addEventListener('click', () => open(n, 'any', 'tree:' + n.path + ':any')); wc.append(nb);
    if (n.depth === 0 || q) wc.append(mk('span', 'rv-lvl', LEVEL_LBL[n.key])); first.append(wc);
    const cnt = mk('td', 'num'), cb = mk('button', 'rv-linkbtn', fmtN(n.t.n)); cb.type = 'button'; cb.title = 'List all ' + fmtN(n.t.n) + ' objects'; cb.addEventListener('click', () => open(n, 'none', 'tree:' + n.path + ':none')); cnt.append(cb); tr.append(first, cnt);
    for (const f of FL) tr.append(cell(n, n.t[f.k], f.k, 'have ' + f.label));
    tr.append(cell(n, n.t.full, 'any', 'are complete')); body.append(tr);
    if (n.kids.length && expanded) render(n.kids);
  } };
  render(roots);
  if (!body.children.length) { host.append(mk('p', 'rv-note', 'Nothing matches "' + VIEW.q + '".')); return; }
  table.append(head, body); wrap.append(table); host.append(wrap);
}

/* ---------------- drill-down (side panel) ---------------- */
const SORT = {col: '', dir: 1};
/* The projects (and their models / Search Sets) behind an object list. spec.sel is null for "every project", else [{pid, models?, sets?}].
   Search Set scope: a project without Search Sets counts every object as "in scope"; it has nothing "outside". */
function drillTargets(d) {
  const live = S.entries.filter((e) => !e.error), out = [];
  for (const t of (d.spec.sel || live.map((e) => ({pid: e.id})))) {
    const e = live.find((x) => x.id === t.pid); if (!e) continue;
    const mm = modelMap(e), models = (t.models && t.models.length ? t.models : e.models).filter((id) => mm.has(id));
    let scope = d.spec.scope; const sets = t.sets || e.ssel;
    if (scope === 'in' && !sets.length) scope = 'all';
    if (scope === 'out' && !e.ssel.length) continue;
    if (models.length) out.push({e, models, sets, scope});
  }
  return out;
}
function openDrill(spec) {
  SORT.col = ''; SORT.dir = 1;
  const prevFocus = document.activeElement;
  S.drill = {spec: Object.assign({miss: 'none', mask: '*', scope: 'all', chips: [], sel: null}, spec), limit: 100, rows: [], parts: [], truncated: false, loading: true, error: '', focus: true, back: prevFocus, seq: 0};
  fetchDrill(); renderResults(); renderDrill();
}
function closeDrill() {
  const d = S.drill; if (!d) return; S.drill = null; setBusy('drill'); renderDrill(); renderResults();
  if (d.back && document.body.contains(d.back)) d.back.focus();
}
for (const b of document.querySelectorAll('[data-dlg]')) b.addEventListener('click', () => { const d = document.getElementById(b.dataset.dlg); if (d && d.showModal) d.showModal(); });
for (const b of document.querySelectorAll('.rv-dlg [data-close]')) b.addEventListener('click', () => b.closest('dialog').close());
for (const d of document.querySelectorAll('.rv-dlg')) d.addEventListener('click', (e) => { if (e.target === d) d.close(); });  /* click outside closes */
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && S.drill && !document.querySelector('dialog[open]') && !Object.keys(OPEN).some((k) => OPEN[k])) closeDrill(); });
const drillBody = (d, t, extra) => { const mm = modelMap(t.e); return Object.assign({connection: t.e.conn, project: t.e.project, props: selProps(), models: t.models.map((id) => ({scene: mm.get(id).scene, model: id})), sets: t.sets, miss: d.spec.miss, mask: d.spec.mask, scope: t.scope, limit: d.limit}, extra); };
const decorate = (e, rows) => { const mm = modelMap(e); return rows.map((r) => { const m = mm.get(r.model_id); return Object.assign({pid: e.id, project: entLabel(e), model: modelLabel(e, r.model_id), scene_id: m ? m.scene : '', scene: m ? m.sceneName : ''}, r); }); };
async function fetchDrill() {
  const d = S.drill; if (!d) return; const seq = ++d.seq; d.loading = true; setBusy('drill', 'Loading objects…'); renderDrill();
  const targets = drillTargets(d);
  const res = await Promise.all(targets.map((t) => api('/api/object-data-checker/drill', drillBody(d, t)).then((r) => ({t, r}), (err) => ({t, err}))));
  if (S.drill !== d || d.seq !== seq) { if (!S.drill) setBusy('drill'); return; }  /* closed or superseded meanwhile: do not leave the loading state (and the greyed-out Refresh button) behind */
  const errs = [];
  d.parts = res.filter((x) => x.r).map((x) => ({e: x.t.e, t: x.t, rows: decorate(x.t.e, x.r.rows), truncated: x.r.truncated}));
  for (const x of res) if (x.err) { if (x.err.auth) markSignedOut(x.t.e.conn); errs.push((multi() ? entLabel(x.t.e) + ': ' : '') + x.err.message); }
  d.rows = d.parts.flatMap((p) => p.rows); d.truncated = d.parts.some((p) => p.truncated); d.error = errs.join(' ');
  d.loading = false; setBusy('drill'); renderDrill();
}
async function fullParts(d) {  /* every matching object of every project (the table shows only the first rows of each) */
  return Promise.all(d.parts.map(async (p) => {
    if (!p.truncated) return {e: p.e, rows: p.rows, capped: false};
    const r = await api('/api/object-data-checker/drill', drillBody(d, p.t, {full: true}));
    return {e: p.e, rows: decorate(p.e, r.rows), capped: !!r.truncated};
  }));
}

/* ---------------- create Revizto issues from the listed objects: one issue per project, each with that project's stamp ---------------- */
function toggleIssue(d) {
  if (d.issue && d.issue.open) { d.issue.open = false; return renderDrill(); }
  d.issue = Object.assign(d.issue || {title: defaultIssueTitle(d), touched: false, busy: false, msgs: [], err: ''}, {open: true, err: ''});
  renderDrill();
}
const defaultIssueTitle = (d) => { const base = d.spec.label || 'Objects', m = d.spec.miss; return (m && m !== 'none' ? missLabel(m) + ': ' + base : base).slice(0, 255); };  /* the same title for every project */
const countTxt = (d) => (d.truncated ? fmtN(d.rows.length) + '+' : fmtN(d.rows.length));
const involved = (d) => d.parts.filter((p) => p.rows.length);
function goToProjectList() { closeDrill(); const el = $('#controls'); if (el) { el.scrollIntoView({behavior: calm() ? 'auto' : 'smooth', block: 'start'}); } }
const calm = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
function issuePanel(d) {
  const iss = d.issue, box = mk('div', 'rv-selbox rv-issue'), parts = involved(d), noStamp = parts.filter((p) => !p.e.stamp);
  box.append(mk('h3', '', 'Create issues in Revizto'));
  box.append(mk('p', 'rv-note', 'Creates ' + (parts.length > 1 ? 'one issue in each of the ' + parts.length + ' projects below' : 'one issue') + ', with the stamp chosen for the project, and links ' + (d.truncated ? 'every matching object, not only those shown' : plural(d.rows.length, 'object', 'objects')) + ' to it (at most ' + fmtN(S.limits.linkMax) + ' per issue). The stamp\'s defaults (type, assignee, priority, tags, watchers, deadline) are applied. You confirm before anything is created.'));
  const ul = mk('ul', 'rv-iplist');
  for (const p of parts) {
    const li = mk('li'); li.append(mk('b', '', entLabel(p.e)), document.createTextNode(' · ' + plural(p.rows.length, 'object', 'objects') + (p.truncated ? '+' : '') + ' · '));
    if (p.e.stampInfo) { li.append(RV.stampPill(p.e.stampInfo.abbr, p.e.stampInfo.color), document.createTextNode(' ' + p.e.stampInfo.title)); } else li.append(mk('span', 'rv-warnt', 'no stamp chosen'));
    ul.append(li);
  }
  box.append(ul);
  if (noStamp.length) {
    const w = mk('div', 'rv-msg rv-err'); w.append(document.createTextNode((noStamp.length === 1 ? 'The project ' : 'These projects ') + noStamp.map((p) => '"' + entLabel(p.e) + '"').join(', ') + ' ' + (noStamp.length === 1 ? 'has' : 'have') + ' no stamp. Go back to the list of projects and choose a stamp for ' + (noStamp.length === 1 ? 'it' : 'each') + ' (press Edit on the project, pick the stamp, then add the project again). Projects are not skipped.'));
    const gb = mk('button', 'rv-btn alt', 'Go to the project list'); gb.type = 'button'; gb.style.marginLeft = '12px'; gb.addEventListener('click', goToProjectList); w.append(gb); box.append(w);
  }
  const f1 = mk('div', 'rv-field'), l1 = mk('label', 'rv-lbl', 'Issue Title' + (parts.length > 1 ? ' (the same for every project)' : '')), ti = document.createElement('input');
  if (!iss.touched) iss.title = defaultIssueTitle(d);  /* follows the "Show" menu until the user types their own title */
  l1.htmlFor = ti.id = 'iss_title'; ti.type = 'text'; ti.className = 'rv-search'; ti.maxLength = 255; ti.value = iss.title; ti.disabled = iss.busy;
  ti.addEventListener('input', () => { iss.title = ti.value; iss.touched = true; }); f1.append(l1, ti); box.append(f1);
  const at = mk('label', 'rv-attach'), cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = iss.attach !== false; cb.disabled = iss.busy;
  cb.addEventListener('change', () => { iss.attach = cb.checked; }); at.append(cb, mk('span', '', 'Attach the project\'s object list to its issue as a CSV file (the same file as Download CSV)')); box.append(at);
  const go = mk('button', 'rv-exp', iss.busy ? 'Creating…' : 'Create ' + (parts.length > 1 ? parts.length + ' issues' : 'issue') + ' with ' + countTxt(d) + (d.rows.length === 1 && !d.truncated ? ' object' : ' objects')); go.type = 'button'; go.disabled = iss.busy || !parts.length || noStamp.length > 0; go.style.alignSelf = 'flex-start';
  go.addEventListener('click', () => createIssues(d)); box.append(go);
  if (iss.err) box.append(mk('p', 'rv-msg rv-err', iss.err));
  for (const m of iss.msgs) box.append(mk('p', 'rv-msg' + (m.ok ? '' : ' rv-err'), m.text));
  return box;
}
/* The text comment posted on a new issue, just before the CSV attachment. */
function issueCommentText(d, e, n, withCsv) {
  const FL = fieldList(), m = d.spec.miss, named = FL.find((f) => f.k === m), lines = [];
  lines.push('Finding: ' + (named ? 'Missing Property Value (' + named.label + ')'
    : m === 'any' ? (FL.length === 1 ? 'Missing Property Value' : 'Missing Property Values') + ' (' + FL.map((f) => f.label).join(', ') + ')'
    : 'Objects selected in the Object Data Checker'));
  lines.push('Objects: ' + plural(n, 'object', 'objects') + ' linked to this issue');
  const st = e.status;  /* the project data line is left out when Revizto's processing status is not known */
  if (st && st.revision_ui) {
    const w = st.completed_at ? new Date(st.completed_at) : null, when = w && !isNaN(w) ? w.getDate() + ' ' + w.toLocaleString('en-US', {month: 'short'}) + ' ' + w.getFullYear() + ', ' + w.toLocaleTimeString('en-US', {hour: 'numeric', minute: '2-digit'}) : '';
    lines.push('Project data: revision ' + st.revision_ui + (st.state === 'ready' && when ? ', processed ' + when : st.state === 'updating' ? ' (Revizto was still processing it)' : ''));
  }
  lines.push('');
  if (withCsv) {
    lines.push('How to resolve:');
    lines.push('- In the Revizto application: open the objects linked to this issue and fill in the property. You can update many objects at once, but they all get the same value.');
    lines.push('- With the attached CSV (' + CSV_NAME + '): fill in the values, using a different value for each object if needed, then import the file with the Revizto Scheduler.');
  } else lines.push('How to resolve: open the objects linked to this issue in the Revizto application and fill in the property. You can update many objects at once, but they all get the same value.');
  return lines.join('\n');
}
async function createIssues(d) {
  const iss = d.issue; if (!iss || iss.busy) return;
  iss.err = ''; iss.msgs = [];
  const title = iss.title.trim(), parts = involved(d);
  if (!title) { iss.err = 'Enter a title for the issue.'; return renderDrill(); }
  if (parts.some((p) => !p.e.stamp)) { iss.err = 'Choose a stamp for every project first.'; return renderDrill(); }
  iss.busy = true; renderDrill();
  let jobs;
  try {
    const full = await fullParts(d);
    jobs = full.filter((p) => p.rows.length).map((p) => ({e: p.e, rows: p.rows, ids: Array.from(new Set(p.rows.map((x) => x.object_id)))}));  /* Revizto IDs stay strings: they are larger than JavaScript can hold exactly */
    if (!jobs.length) throw new Error('There are no objects to link.');
    for (const j of jobs) if (j.ids.length > S.limits.linkMax) throw new Error((multi() ? '"' + entLabel(j.e) + '": ' : '') + 'an issue can be linked to at most ' + fmtN(S.limits.linkMax) + ' objects here, and ' + fmtN(j.ids.length) + ' match. Narrow the selection.');
    const attach = iss.attach !== false;
    if (!window.confirm('Create ' + (jobs.length === 1 ? 'the Revizto issue' : jobs.length + ' Revizto issues, one per project,') + ' "' + title + '"?\n\n' + jobs.map((j) => '• ' + entLabel(j.e) + ': stamp ' + j.e.stampInfo.abbr + ', ' + plural(j.ids.length, 'object', 'objects') + ' linked').join('\n') + '\n\n' + (attach ? 'Each issue gets a comment and its object list attached as a CSV file.' : 'Each issue gets a comment.') + '\nThis creates real issues. They cannot be undone from here.')) { iss.busy = false; return renderDrill(); }
    for (const j of jobs) {  /* one at a time; a failure is reported and never retried (a retry could create a second issue) */
      const label = multi() ? entLabel(j.e) + ': ' : '';
      try {
        const body = {connection: j.e.conn, project: j.e.project, project_id: j.e.projectId, title, stamp: j.e.stamp, object_ids: j.ids, comment_text: issueCommentText(d, j.e, j.ids.length, attach)};
        if (attach) body.csv = '﻿' + csvText(j.rows);  /* byte for byte what Download CSV saves: a byte-order mark, then the same text */
        const r = await api('/api/object-data-checker/issue/create', body);
        iss.msgs.push({ok: true, text: label + 'Issue created' + (r.id ? ' (ID ' + r.id + ')' : '') + ' and linked to ' + plural(r.linked, 'object', 'objects') + (r.commented && r.attached ? ', with a comment and the object list attached as ' + CSV_NAME : r.attached ? ', with the object list attached as ' + CSV_NAME : r.commented ? ', with a comment' : '') + '. Open the project in Revizto to see it.' + (r.warnings && r.warnings.length ? ' Note: ' + r.warnings.join(' ') : '')});
      } catch (e) { if (e.auth) markSignedOut(j.e.conn); iss.msgs.push({ok: false, text: label + 'No issue was created: ' + e.message}); }
      if (S.drill === d) renderDrill();
    }
  } catch (e) { iss.err = e.message; }
  iss.busy = false; if (S.drill === d) renderDrill();
}

/* ---------------- CSV ---------------- */
/* CSV in the layout of Revizto's own "Export object properties to CSV": quotes only where needed, IDs in angle brackets, headers as Category→Property. */
const csvCell = (v) => { const s = String(v === undefined || v === null ? '' : v); return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
const CSV_NAME = 'revizto-objects.csv';  /* the file name of Download CSV (one project) and of the file attached to a new issue */
const wrapId = (v) => '<' + v + '>';
const itemType = (r) => (r.item_type !== undefined ? r.item_type : [r.category, r.family, r.type].filter(Boolean).join(': '));
function csvText(rows) {  /* the first four columns are always the same, then the properties the user chose, in the order they were chosen (no byte-order mark: the caller adds it) */
  const FL = fieldList(), fixed = ['Revizto→Revizto Id', 'Revizto→Model Id', 'Item→Name', 'Item→Type'];
  const head = fixed.concat(FL.map((f) => f.c + '→' + f.n));
  const lines = [head.map(csvCell).join(',')].concat(rows.map((r) => [wrapId(r.object_id), wrapId(r.model_id), r.name, itemType(r)].concat(FL.map((f) => r[f.k])).map(csvCell).join(',')));
  return lines.join('\r\n') + '\r\n';
}
/* A ZIP file written here (stored, not compressed: CSV files are small enough), so several projects download as one file. */
const CRC_TABLE = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
const crc32 = (b) => { let c = 0xFFFFFFFF; for (let i = 0; i < b.length; i++) c = CRC_TABLE[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
function zipBlob(files) {  /* files: [{name, data: Uint8Array}] */
  const enc = new TextEncoder(), parts = [], central = [], now = new Date();
  const time = (now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1), date = ((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate();
  let offset = 0;
  for (const f of files) {
    const nm = enc.encode(f.name), crc = crc32(f.data), sz = f.data.length;
    const lh = new DataView(new ArrayBuffer(30));
    lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true); lh.setUint16(6, 0x0800, true); lh.setUint16(8, 0, true); lh.setUint16(10, time, true); lh.setUint16(12, date, true);
    lh.setUint32(14, crc, true); lh.setUint32(18, sz, true); lh.setUint32(22, sz, true); lh.setUint16(26, nm.length, true); lh.setUint16(28, 0, true);
    parts.push(new Uint8Array(lh.buffer), nm, f.data);
    const ch = new DataView(new ArrayBuffer(46));
    ch.setUint32(0, 0x02014b50, true); ch.setUint16(4, 20, true); ch.setUint16(6, 20, true); ch.setUint16(8, 0x0800, true); ch.setUint16(10, 0, true); ch.setUint16(12, time, true); ch.setUint16(14, date, true);
    ch.setUint32(16, crc, true); ch.setUint32(20, sz, true); ch.setUint32(24, sz, true); ch.setUint16(28, nm.length, true); ch.setUint16(30, 0, true); ch.setUint16(32, 0, true); ch.setUint16(34, 0, true); ch.setUint16(36, 0, true); ch.setUint32(38, 0, true); ch.setUint32(42, offset, true);
    central.push(new Uint8Array(ch.buffer), nm);
    offset += 30 + nm.length + sz;
  }
  const csize = central.reduce((s, a) => s + a.length, 0), eo = new DataView(new ArrayBuffer(22));
  eo.setUint32(0, 0x06054b50, true); eo.setUint16(4, 0, true); eo.setUint16(6, 0, true); eo.setUint16(8, files.length, true); eo.setUint16(10, files.length, true); eo.setUint32(12, csize, true); eo.setUint32(16, offset, true); eo.setUint16(20, 0, true);
  return new Blob(parts.concat(central, [new Uint8Array(eo.buffer)]), {type: 'application/zip'});
}
const safeName = (s) => (String(s).replace(/[\\/:*?"<>|\u0000-\u001f]+/g, '_').replace(/\s+/g, ' ').trim().replace(/^\.+/, '') || 'project').slice(0, 80);
function saveBlob(blob, name) {
  const url = URL.createObjectURL(blob), a = document.createElement('a'); a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 2000);
}
function downloadCsvFiles(full) {  /* full: [{e, rows}]; one project: one CSV; several: a ZIP with one CSV per project */
  const list = full.filter((p) => p.rows.length), enc = new TextEncoder();
  if (list.length === 1) return saveBlob(new Blob(['﻿' + csvText(list[0].rows)], {type: 'text/csv;charset=utf-8'}), CSV_NAME);
  const used = new Set(), files = list.map((p) => { let base = safeName(entLabel(p.e)), n = base, i = 2; while (used.has(n.toLowerCase())) n = base + ' (' + i++ + ')'; used.add(n.toLowerCase()); return {name: n + '.csv', data: enc.encode('﻿' + csvText(p.rows))}; });
  saveBlob(zipBlob(files), 'revizto-objects.zip');
}
/* Object list columns: the selected properties first (the one being drilled into leads), then Project (several projects only), Object ID, Object, Type, Family, Category, Model ID, Model, Scene ID, Scene. */
function drillCols(d) {
  const FL = fieldList(), lead = FL.filter((f) => f.k === d.spec.miss), rest = FL.filter((f) => f.k !== d.spec.miss);
  return lead.concat(rest).map((f) => [f.k, f.label]).concat(multi() ? [['project', 'Project']] : [], [['object_id', 'Object ID'], ['name', 'Object'], ['type', 'Type'], ['family', 'Family'], ['category', 'Category'], ['model_id', 'Model ID'], ['model', 'Model'], ['scene_id', 'Scene ID'], ['scene', 'Scene']]);
}
const COLW = {prop: 130, project: 190, object_id: 168, name: 220, type: 220, family: 170, category: 150, model_id: 168, model: 200, scene_id: 130, scene: 180};  /* fixed column widths (px) */
const ID_COLS = new Set(['object_id', 'model_id', 'scene_id']);
function drillTable(d, cols, PK) {
  const data = d.rows.slice();
  if (SORT.col) data.sort((p, q) => String(p[SORT.col]).localeCompare(String(q[SORT.col]), undefined, {numeric: true}) * SORT.dir);
  const widths = cols.map(([k]) => (PK.has(k) ? COLW.prop : COLW[k] || 150)), total = widths.reduce((a, w) => a + w, 0);
  const table = mk('table', 'rv-table rv-dtable'), colg = document.createElement('colgroup'), thead = document.createElement('thead'), hr = document.createElement('tr'), tb = document.createElement('tbody');
  table.style.width = total + 'px';
  for (const w of widths) { const c = document.createElement('col'); c.style.width = w + 'px'; colg.append(c); }
  cols.forEach(([k, l]) => {
    const th = mk('th'), sb = mk('button', 'rv-linkbtn', l + (SORT.col === k ? (SORT.dir > 0 ? ' ▲' : ' ▼') : '')); sb.type = 'button'; sb.title = 'Sort by ' + l;
    sb.addEventListener('click', () => { if (SORT.col === k) SORT.dir *= -1; else { SORT.col = k; SORT.dir = 1; } renderDrill(); });
    th.append(sb); hr.append(th);
  });
  thead.append(hr);
  for (const r of data) {
    const tr = document.createElement('tr');
    cols.forEach(([k]) => {
      const v = r[k] === undefined || r[k] === null ? '' : String(r[k]), miss = PK.has(k) && !v.trim();
      const td = mk('td', miss ? 'miss' : ID_COLS.has(k) ? 'id' : '', miss ? 'Missing' : (v === '' ? '–' : v)); if (!miss && v !== '') td.title = v;
      tr.append(td);
    });
    tb.append(tr);
  }
  table.append(colg, thead, tb); return table;
}
/* Drag the left edge of the object panel to make it wider or narrower (the dashboard beside it follows); the width is remembered in this browser. */
const DRAWER = {min: 420, key: 'rv_drawer'};
const drawerMax = () => Math.max(DRAWER.min, window.innerWidth >= 1240 ? window.innerWidth - 480 : window.innerWidth);
function setDrawerW(w, save) {
  w = Math.round(Math.min(drawerMax(), Math.max(DRAWER.min, w)));
  document.documentElement.style.setProperty('--drawer', w + 'px');  /* defined on :root, so the panel (outside #rv) and the page margin both follow */
  if (save) { try { localStorage.setItem(DRAWER.key, String(w)); } catch (e) { /* not saved */ } }
  return w;
}
function drawerGrip(panel) {
  const grip = mk('div', 'rv-grip'); grip.tabIndex = 0; grip.setAttribute('role', 'separator'); grip.setAttribute('aria-orientation', 'vertical'); grip.setAttribute('aria-label', 'Resize the object panel. Drag, or use the left and right arrow keys.'); grip.title = 'Drag to resize';
  grip.addEventListener('pointerdown', (e) => {
    e.preventDefault(); grip.setPointerCapture(e.pointerId); grip.classList.add('on'); document.body.classList.add('rv-resizing');
    const move = (ev) => setDrawerW(window.innerWidth - ev.clientX, false);
    const up = (ev) => { grip.classList.remove('on'); document.body.classList.remove('rv-resizing'); grip.removeEventListener('pointermove', move); grip.removeEventListener('pointerup', up); grip.removeEventListener('pointercancel', up); setDrawerW(window.innerWidth - ev.clientX, true); };
    grip.addEventListener('pointermove', move); grip.addEventListener('pointerup', up); grip.addEventListener('pointercancel', up);
  });
  grip.addEventListener('keydown', (e) => { if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return; e.preventDefault(); setDrawerW(panel.getBoundingClientRect().width + (e.key === 'ArrowLeft' ? 24 : -24), true); });
  return grip;
}
window.addEventListener('resize', () => { try { const w = Number(localStorage.getItem(DRAWER.key)); if (w) setDrawerW(w, false); } catch (e) { /* default width */ } });
function renderDrill() {
  const host = $('#drill'); host.replaceChildren(); const d = S.drill;
  document.body.classList.toggle('rv-drawer-open', !!d);
  if (!d) return;
  const FL = fieldList(), cols = drillCols(d), PK = new Set(FL.map((f) => f.k));
  const scrim = mk('div', 'rv-scrim'); scrim.addEventListener('click', closeDrill);
  const panel = mk('aside', 'rv-drawer'); panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-labelledby', 'drill_h'); panel.append(drawerGrip(panel));

  const head = mk('div', 'rv-drawer-h'), box = mk('div', 'rv-titlebox'), h = mk('h2', '', 'Objects'); h.id = 'drill_h'; h.tabIndex = -1;
  const chips = mk('div', 'rv-chips'), chip = (k, v) => { const c = mk('span', 'rv-chip'); c.append(mk('em', '', k), v); chips.append(c); };
  const sc = d.spec.scope; if (sc === 'in') { if (!d.spec.chips.some(([k]) => k === 'Search Set')) chip('Scope', 'In the Search Sets'); } else if (sc === 'out') chip('Scope', 'Outside the Search Sets'); else chip('Scope', 'All objects in the models');
  for (const [k, v] of d.spec.chips) chip(k, v);
  if (!d.spec.chips.length && d.spec.label && !/^(Complete objects|Objects with gaps|Outside the Search Sets)$/.test(d.spec.label) && !FL.some((f) => f.k === d.spec.miss)) chip('Selection', d.spec.label);
  box.append(h, chips);
  const x = mk('button', 'rv-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close the object list'); x.addEventListener('click', closeDrill);
  head.append(box, x); panel.append(head);

  const tools = mk('div', 'rv-drawer-tools');
  const mode = document.createElement('select'); mode.className = 'dash-select'; mode.setAttribute('aria-label', 'Show');
  for (const k of ['any', 'none', 'complete'].concat(FL.map((f) => f.k))) mode.append(new Option(k === 'none' ? 'All objects' : missLabel(k), k)); mode.value = d.spec.miss;
  mode.addEventListener('change', () => { d.spec.miss = mode.value; d.limit = 100; SORT.col = ''; fetchDrill(); });
  const mkIssue = mk('button', 'rv-btn', d.loading ? 'Create issue' : 'Create issue (' + countTxt(d) + ')'); mkIssue.type = 'button'; mkIssue.disabled = d.loading || !d.rows.length || !canCreate(); if (!canCreate()) mkIssue.title = 'Read-only is on: untick "Read-only" in the page header first.'; mkIssue.setAttribute('aria-expanded', d.issue && d.issue.open ? 'true' : 'false'); mkIssue.addEventListener('click', () => toggleIssue(d));
  const nFiles = involved(d).length;
  const exp = mk('button', 'rv-btn alt', nFiles > 1 ? 'Download CSV (ZIP)' : 'Download CSV'); exp.type = 'button'; exp.disabled = d.loading || !d.rows.length;
  if (nFiles > 1) exp.title = 'One CSV file per project, in one ZIP file';
  exp.addEventListener('click', async () => {
    let full = d.parts.map((p) => ({e: p.e, rows: p.rows}));
    if (d.truncated) {  /* the table shows only the first rows: fetch every matching object for the file */
      exp.disabled = true; exp.textContent = 'Preparing CSV…'; setBusy('csv', 'Preparing the full CSV…');
      try { const f = await fullParts(d); full = f; const capped = f.filter((p) => p.capped); if (capped.length) S.notice = 'The CSV was capped for ' + capped.map((p) => entLabel(p.e)).join(', ') + '. Narrow the selection to export the rest.'; }
      catch (e) { S.error = e.message; full = null; }
      setBusy('csv'); exp.disabled = false; exp.textContent = nFiles > 1 ? 'Download CSV (ZIP)' : 'Download CSV'; renderMsg();
      if (!full) return;
    }
    downloadCsvFiles(full);
  });
  tools.append(mode, mkIssue, exp); panel.append(tools);
  if (!canCreate()) { const ro = mk('div', 'ap-ro', 'Read-only mode is on. Untick Read-only in the header to create live issues.'); ro.style.margin = '0 20px 10px'; panel.append(ro); }  /* beside the button it disables */

  const b = mk('div', 'rv-drawer-b');
  if (d.issue && d.issue.open) b.append(issuePanel(d));
  const st = mk('p', 'rv-note'); st.textContent = d.loading ? 'Loading the objects…' : (d.error ? 'Some objects could not be read: ' + d.error + (d.rows.length ? ' ' : '') : '') + (!d.rows.length ? (d.error ? '' : 'No objects match.') : (d.truncated ? 'Showing the first ' + fmtN(d.rows.length) + ' objects' + (nFiles > 1 ? ' (up to ' + d.limit + ' per project)' : '') + '.' : plural(d.rows.length, 'object.', 'objects.')) + ' Missing values are shaded.'); b.append(st);
  if (d.loading && !d.rows.length) b.append(mk('div', 'rv-skel'));
  if (d.rows.length) {
    const tbl = drillTable(d, cols, PK); if (d.loading) tbl.classList.add('rv-stale'); b.append(tbl);  /* the previous rows stay (dimmed) while the new ones load */
    if (d.truncated && d.limit < 500) { const more = mk('button', 'rv-btn alt', 'Load 100 more'); more.type = 'button'; more.style.marginTop = '12px'; more.addEventListener('click', () => { d.limit = Math.min(500, d.limit + 100); fetchDrill(); }); b.append(more); }
    else if (d.truncated) { const n = mk('p', 'rv-note', 'Showing the first 500 objects' + (nFiles > 1 ? ' of each project' : '') + '. Download CSV includes every matching object.'); n.style.marginTop = '12px'; b.append(n); }
  }
  panel.append(b); host.append(scrim, panel);
  if (d.focus) { d.focus = false; h.focus({preventScroll: true}); }
}

/* ---------------- start ---------------- */
function renderAll() { paintStatus(); renderSelects(); renderModelsPicker(); renderSetsPicker(); renderPropsPicker(); renderSignin(); renderAdded(); renderMsg(); renderResults(); renderDrill(); renderLoad(); }
window.addEventListener('rv-mode', () => renderDrill());
(async function init() {
  try { await RV.ready; S.conns = await api('/api/connections'); S.limits = Object.assign(S.limits, await api('/api/object-data-checker/limits')); } catch (e) { if (!e.terms) $('#msg').textContent = 'Could not reach the local program: ' + e.message; return; }
  try { S.prev = (await api('/api/object-data-checker/session')).projects || []; } catch (e) { S.prev = []; }  /* last run's list: offered, never loaded on its own */
  const ti = $('#target'); ti.value = tgt();
  ti.addEventListener('change', () => { const v = Math.round(Number(ti.value)); if (!(v >= 1 && v <= 100)) { ti.value = tgt(); return; } TARGET.v = v; ti.value = v; try { localStorage.setItem('rv_target', String(v)); } catch (e) { /* not saved */ } renderResults(); });
  $('#btn_add').addEventListener('click', addEntry);
  try { const w = Number(localStorage.getItem(DRAWER.key)); if (w) setDrawerW(w, false); } catch (e) { /* default width */ }
  S.loaded = true;  /* no account is pre-selected: the user chooses */
  renderAll(); await loadAccount();
})();
