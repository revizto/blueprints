/* Settings page: the connected Revizto accounts (connect, sign in, test, update the Client Secret, remove) and the preferences.
   The Client Secret is sent to the program once and never shown again. */
(async function () {
  const {mk, api} = RV, $ = (s) => document.querySelector(s);
  try { await RV.ready; } catch (e) { return; }
  const F = {region: $('#f_region'), id: $('#f_id'), secret: $('#f_secret')};
  let conns = [], regions = [], editing = null, poll = null;
  const say = (text, kind) => { const m = $('#msg'); m.textContent = text || ''; m.className = 'ap-msg' + (kind ? ' ' + kind : ''); if (text) m.scrollIntoView({block: 'nearest'}); };

  try { regions = await api('/api/regions'); for (const r of regions) F.region.append(new Option(r.name, r.id)); } catch (e) { say(e.message, 'err'); }

  async function load() {
    try { conns = await api('/api/connections'); } catch (e) { say(e.message, 'err'); return; }
    draw();
    for (const c of conns) if (c.signedIn && !c.accounts.length && !learning.has(c.id) && !tried.has(c.id)) { tried.add(c.id); learn(c); }
  }
  const tried = new Set();   /* each signed-in account without a known name is looked up once per page visit */
  const title = (c) => (c.accounts && c.accounts.length ? c.accounts.join(', ') : 'Revizto account (name shown after you sign in)');

  /* the Client Secret is the only thing worth changing on a saved account: region and Client ID belong to the custom app */
  function secretForm(c) {
    const box = mk('form', 'cn-edit'); box.autocomplete = 'off'; box.noValidate = true;
    const f = mk('div', 'ap-field cn-narrow'), l = mk('label', 'ap-lbl', 'New Client Secret'), secret = mk('input', 'ap-in');
    secret.id = 'e_secret'; l.htmlFor = secret.id; secret.type = 'password'; secret.autocomplete = 'new-password'; secret.spellcheck = false; f.append(l, secret);
    f.style.maxWidth = '420px';
    const hint = mk('p', 'ap-note', 'Use this if the secret was renewed in the Developer Portal. You will need to sign in again.');
    const row = mk('div', 'ap-row'), save = mk('button', 'ap-btn', 'Save Client Secret'), cancel = mk('button', 'ap-btn alt', 'Cancel');
    save.type = 'submit'; cancel.type = 'button'; row.append(save, cancel); box.append(f, hint, row);
    cancel.addEventListener('click', () => { editing = null; say(''); draw(); });
    box.addEventListener('submit', async (ev) => {
      ev.preventDefault(); say(''); save.disabled = true;
      try { await api('/api/connections/secret', {id: c.id, client_secret: secret.value}); editing = null; say('Client Secret saved. Sign in again to use the account.', 'ok'); await load(); }
      catch (e) { say(e.message, 'err'); save.disabled = false; }
    });
    setTimeout(() => secret.focus(), 0);
    return box;
  }

  function draw() {
    const host = $('#list'); host.replaceChildren();
    if (!conns.length) { host.append(mk('p', 'ap-note', 'No Revizto account is connected yet. Connect one below.')); return; }
    let region = null;
    for (const c of conns.slice().sort((a, b) => a.regionName.localeCompare(b.regionName))) {   /* grouped by region */
      if (c.regionName !== region) { region = c.regionName; host.append(mk('h3', 'cn-region', region)); }
      const row = mk('div', 'cn-item'), info = mk('div'), h = mk('h4', '', title(c));
      const meta = mk('p', 'cn-meta'), cid = mk('span', 'cn-line');
      cid.append(mk('span', 'cn-k', 'Client ID'), mk('code', '', c.client_id)); meta.append(cid);
      if (c.signedIn && c.email) { const who = mk('span', 'cn-line'); who.append(mk('span', 'cn-k', 'Signed in as'), mk('span', '', c.email)); meta.append(who); }
      const state = mk('span', 'cn-pill' + (c.signedIn ? ' on' : ''), learning.has(c.id) ? 'Looking up account…' : c.signedIn ? 'Signed in' : 'Not signed in');
      const head = mk('div', 'cn-head'); head.append(h, state);
      info.append(head, meta); info.className = 'cn-info';
      const acts = mk('div', 'cn-acts'), result = mk('p', 'ap-note cn-result');
      const btn = (text, alt, fn) => { const b = mk('button', 'ap-btn cn-btn' + (alt ? ' alt' : ''), text); b.type = 'button'; b.addEventListener('click', () => fn(b, result)); return b; };
      if (!c.signedIn) acts.append(btn('Sign in', false, (b) => signIn(c, b)));
      else acts.append(btn('Sign out', true, async () => { try { await api('/api/connections/signout', {id: c.id}); } catch (e) { say(e.message, 'err'); } load(); }));
      acts.append(btn('Update Client Secret', true, () => { editing = c.id; draw(); }));
      const rm = btn('Remove', true, async () => {
        if (!window.confirm('Remove this Revizto account (' + title(c) + ') from this program? Its Client ID and Client Secret are deleted from this computer. The custom app stays in the Developer Portal.')) return;
        try { await api('/api/connections/delete', {id: c.id}); if (editing === c.id) editing = null; say('Revizto account removed.', 'ok'); } catch (e) { say(e.message, 'err'); }
        load();
      });
      rm.classList.add('danger'); acts.append(rm);
      row.append(info, acts, result);
      if (editing === c.id) row.append(secretForm(c));
      host.append(row);
    }
  }

  /* After sign-in the program learns the account name and the signed-in email itself; this page just waits for it. */
  function waitForSignIn(id) {
    clearInterval(poll); const t0 = Date.now();
    poll = setInterval(async () => {
      try { conns = await api('/api/connections'); } catch (e) { return; }
      const now = conns.find((x) => x.id === id);
      if (!now || now.signedIn || Date.now() - t0 > 300000) { clearInterval(poll); if (now && now.signedIn) await learn(now); else draw(); }
    }, 1500);
  }
  /* Ask Revizto who signed in and which account the custom app is authorized for. Runs by itself after every sign-in,
     and once for an account that is already signed in but whose name is not known yet. */
  const learning = new Set();
  async function learn(c) {
    if (learning.has(c.id)) return;
    learning.add(c.id); draw();
    say('Looking up the Revizto account…', 'ok');
    try {
      const r = await api('/api/connections/test', {id: c.id});
      if (r.accounts.length) say('');   /* the list below shows the result */
      else say('Signed in as ' + r.email + ', but this custom app is not authorized for any account yet. Authorize it in Revizto Workspace, then sign in again.', 'err');
    } catch (e) { say(e.message, 'err'); }
    learning.delete(c.id); await load();
  }
  async function openSignIn(id, w) {
    const r = await api('/api/connections/signin', {id});
    if (!w) throw new Error('Your browser blocked the sign-in tab. Allow pop-ups for this page, then press Sign in.');
    w.location.href = r.url;
    say('Finish signing in in the new browser tab. This page updates on its own.', 'ok');
    waitForSignIn(id);
  }
  async function signIn(c, b) {
    const w = window.open('about:blank', '_blank');  /* opened straight from the click so popup blockers allow it; pointed at Revizto below */
    b.disabled = true;
    try { await openSignIn(c.id, w); } catch (e) { if (w) w.close(); say(e.message, 'err'); b.disabled = false; }
  }

  $('#form').addEventListener('submit', async (ev) => {
    ev.preventDefault(); say('');
    const w = window.open('about:blank', '_blank');  /* see signIn */
    $('#f_save').disabled = true;
    try {
      const c = await api('/api/connections', {region: F.region.value, client_id: F.id.value, client_secret: F.secret.value});
      $('#form').reset(); await load();
      await openSignIn(c.id, w);
    } catch (e) { if (w) w.close(); say(e.message, 'err'); }
    $('#f_save').disabled = false;
  });

  /* where accounts and project data are saved */
  function drawSaving(st) {
    const el = $('#cd_state'); el.replaceChildren();
    if (!st.supported) el.append('Saving accounts is not offered on this system. Your accounts and project data are kept in memory only and are gone when the program stops.');
    else if (st.saving) { el.append('Saved in '); el.append(mk('code', '', st.folder)); el.append(st.encrypted ? '. Client Secrets are encrypted for your Windows user, so a copy of the files does not work on another computer or for another user.' : '.'); }
    else el.append(st.mode === 'none' ? 'Not saved. Your accounts and project data are kept in memory only and are gone when the program stops.' : 'No choice made yet.');
    if (st.locked) el.append(' ' + st.locked + ' saved account' + (st.locked === 1 ? ' could not be opened here (it was saved by another Windows user or on another computer). Connect it again.' : 's could not be opened here (saved by another Windows user or on another computer). Connect them again.'));
    const n = $('#cd_notice'); n.hidden = !st.notice; n.textContent = st.notice || '';
    $('#cd_change').hidden = !st.supported; $('#cd_stop').hidden = !st.saving; $('#cd_forget').hidden = !st.saving;
    $('#p_dir').disabled = !st.saving; $('#p_dir_off').hidden = st.saving;
  }
  async function refreshSaving() { try { const st = await api('/api/client-data'); RV.session.clientData = st; drawSaving(st); } catch (e) { say(e.message, 'err'); } }
  $('#cd_change').addEventListener('click', async () => {
    say(''); let r; try { r = await RV.chooseClientData(true); } catch (e) { say(e.message, 'err'); return; }
    if (!r) return;
    say((r.warnings || []).join(' ') || 'Saved.', r.warnings && r.warnings.length ? 'err' : 'ok');
    await refreshSaving(); await load(); const s = await api('/api/settings'); $('#p_dir').value = s.csvFolder;
  });
  $('#cd_stop').addEventListener('click', async () => {
    if (!window.confirm('Stop saving your accounts and project data? What is saved is deleted from this computer, and you will connect your accounts again each time you start the program. Your accounts stay usable until you close the program.')) return;
    try { await api('/api/client-data', {mode: 'none'}); say('Your accounts are no longer saved.', 'ok'); } catch (e) { say(e.message, 'err'); }
    await refreshSaving(); const s = await api('/api/settings'); $('#p_dir').value = s.csvFolder;
  });
  $('#cd_forget').addEventListener('click', async () => {
    if (!window.confirm('Forget every saved account, the progress of CSV imports, the last Object Data Checker session and the Pictures and Attachments Folder default? They are deleted from this computer and cannot be restored. The custom apps stay in the Developer Portal.')) return;
    try { await api('/api/client-data/forget', {}); say('Saved accounts and project data deleted.', 'ok'); } catch (e) { say(e.message, 'err'); }
    await refreshSaving(); await load(); $('#p_dir').value = '';
  });

  /* preferences */
  try { const s = await api('/api/settings'); $('#p_port').value = s.port; $('#p_open').checked = s.openBrowser; $('#p_unit').value = s.unit; $('#p_sep').value = s.separator; $('#p_cam').value = s.cameraHeight; $('#p_epsg').value = s.photoEpsg; $('#p_dir').value = s.csvFolder; $('#p_folder').textContent = s.dataFolder; drawSaving(s.clientData); } catch (e) { say(e.message, 'err'); }
  $('#prefs').addEventListener('submit', async (ev) => {
    ev.preventDefault(); say('');
    try { const s = await api('/api/settings', {port: $('#p_port').value, openBrowser: $('#p_open').checked, unit: $('#p_unit').value, separator: $('#p_sep').value, cameraHeight: $('#p_cam').value, photoEpsg: $('#p_epsg').value, csvFolder: $('#p_dir').value}); $('#p_port').value = s.port; say('Preferences saved. The port and browser options apply the next time you start the program; the tool defaults apply the next time you open a tool page.', 'ok'); }
    catch (e) { say(e.message, 'err'); }
  });
  load();
})();
