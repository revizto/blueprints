/* Shared by every page: calling the local program, the page header, and the Terms gate.
   Pages wait for `RV.ready` (it resolves once the Terms are accepted) before they load any data. */
(function () {
  const meta = document.querySelector('meta[name="rv-token"]');
  const TOKEN = meta ? meta.content : '';
  const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  const RV = {mk, session: null, tools: []};
  let gateOpen = null;

  async function api(path, body) {
    const opt = {headers: {'X-Token': TOKEN}};
    if (body !== undefined) { opt.method = 'POST'; opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
    let r; try { r = await fetch(path, opt); } catch (e) { throw new Error('Could not reach the local program. Is it still running? Start it again, then reload this page.'); }
    let data = {}; try { data = await r.json(); } catch (e) { data = {error: 'Unexpected response'}; }
    if (r.status === 403 && data.terms) { showGate(); const e = new Error(data.error); e.terms = true; throw e; }
    if (r.status === 403) { const e = new Error('This page is out of date, probably because the program was restarted. Reload this page.'); e.auth = false; throw e; }
    if (!r.ok) { const e = new Error(data.error || ('HTTP ' + r.status)); e.auth = !!data.auth; throw e; }
    return data;
  }
  RV.api = api;

  /* ---------- Terms gate ---------- */
  function showGate(terms, onDone) {
    if (gateOpen) return gateOpen;
    gateOpen = new Promise(async (resolve) => {
      let t = terms; if (!t) { try { t = await api('/api/terms'); } catch (e) {  /* the Terms cannot be shown, so nothing works: say why instead of leaving a silent page */
        gateOpen = null; const w = mk('div', 'tcs'), b = mk('div', 'tcs-box'), hd = mk('div', 'tcs-head'); w.setAttribute('role', 'alertdialog');
        hd.append(mk('h2', '', 'The Terms and Conditions cannot be shown'), mk('p', 'ap-msg err', e.message || 'Unknown error.')); b.append(hd); w.append(b); document.body.append(w); return resolve(); } }
      const review = !!onDone;  /* opened from the Terms link: read only */
      let release = () => {}, done = () => { gateOpen = null; resolve(); };
      const wrap = mk('div', 'tcs'); wrap.setAttribute('role', 'dialog'); wrap.setAttribute('aria-modal', 'true'); wrap.setAttribute('aria-labelledby', 'tcs_h');
      const box = mk('div', 'tcs-box'), head = mk('div', 'tcs-head');
      const h = mk('h2', '', review ? 'Terms and Conditions' : 'Before you start: Terms and Conditions'); h.id = 'tcs_h';
      head.append(h, mk('p', 'ap-note', t.app + ' ' + t.appVersion + ' · ' + t.version));
      const chips = mk('div', 'tcs-chips'); for (const c of t.chips) chips.append(mk('span', 'tcs-chip', c)); head.append(chips);
      const body = mk('div', 'tcs-body'); body.innerHTML = t.html;  /* escaped on the server */
      const foot = mk('div', 'tcs-foot');
      const link = mk('a', 'tcs-link', 'Revizto API Terms and Conditions (revizto.com/legal/api-terms)'); link.href = t.apiTermsUrl; link.target = '_blank'; link.rel = 'noopener noreferrer';
      foot.append(link);
      if (review) {
        if (t.record) foot.append(mk('p', 'ap-note', 'Accepted by ' + t.record.name + ' on ' + t.record.at + ' (' + t.record.version + ').'));
        const close = mk('button', 'ap-btn alt tcs-close', 'Close'); close.type = 'button'; close.addEventListener('click', () => done());
        foot.append(close);
      } else {
        const lab = mk('label', 'tcs-agree'), cb = mk('input'); cb.type = 'checkbox'; lab.append(cb, mk('span', '', t.agreeText));
        const f = mk('div', 'ap-field'), l = mk('label', 'ap-lbl', 'Your name'), nm = mk('input', 'ap-in'); nm.id = 'tcs_name'; nm.autocomplete = 'name'; nm.maxLength = 120; l.htmlFor = 'tcs_name'; f.append(l, nm);
        const msg = mk('p', 'ap-msg'), go = mk('button', 'ap-btn', 'Agree and continue'); go.type = 'button'; go.disabled = true;
        const check = () => { go.disabled = !(cb.checked && nm.value.trim().length >= 2); };
        cb.addEventListener('change', check); nm.addEventListener('input', check);
        go.addEventListener('click', async () => {
          go.disabled = true; msg.className = 'ap-msg'; msg.textContent = '';
          try { await api('/api/terms/accept', {agree: true, name: nm.value}); done(); }
          catch (e) { msg.className = 'ap-msg err'; msg.textContent = e.message; check(); }
        });
        foot.append(f, lab, msg, go);
      }
      box.append(head, body, foot); wrap.append(box); document.body.append(wrap);
      /* a real modal: the rest of the page cannot be reached by keyboard or screen reader while the Terms are open, and Tab stays inside the box */
      const before = document.activeElement, hidden = [];
      for (const el of Array.from(document.body.children)) if (el !== wrap && !el.inert) { el.inert = true; hidden.push(el); }
      release = () => { for (const el of hidden) el.inert = false; if (before && before.focus && document.contains(before)) before.focus(); };
      done = () => { wrap.remove(); release(); gateOpen = null; resolve(); };
      wrap.addEventListener('keydown', (e) => {
        if (e.key !== 'Tab') return;
        const f = Array.from(wrap.querySelectorAll('a[href],button,input,select,textarea')).filter((x) => !x.disabled && x.offsetParent !== null);
        if (!f.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); } else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      });
      (review ? foot.querySelector('button') : box.querySelector('input[type=text],input.ap-in')).focus();
    });
    return gateOpen;
  }

  /* ---------- header ----------
     The Read-only checkbox stays in view (it tells you at a glance whether changes are possible); everything else is in the Menu. */
  function renderNav() {
    const nav = document.getElementById('nav'); if (!nav) return;
    nav.replaceChildren();

    /* Read-only checkbox: ticked (teal) is the safe default; unticking it asks first, because some tools can then change data in Revizto */
    const mode = mk('label', 'ap-mode');
    mode.innerHTML = '<input type="checkbox"><svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="7" width="10" height="7" rx="1.5"/><path d="M5.5 7V5a2.5 2.5 0 0 1 5 0v2"/></svg><span>Read-only</span>';
    const cb = mode.querySelector('input');
    const paint = () => { const ro = !(RV.session && RV.session.writesAllowed); cb.checked = ro; mode.classList.toggle('off', !ro); mode.title = ro ? 'Read-only: the tools only read your Revizto data. Untick to allow changes.' : 'Read-only is off: some tools can change your Revizto data. Tick to go back to read-only.'; };
    cb.addEventListener('change', async () => {
      const wantWrite = !cb.checked;
      if (wantWrite && !window.confirm('Turning off Read-only lets some tools make changes to the existing data in your Revizto projects: they can add, modify or delete things.\n\nTurn off Read-only until you close the program? Each change still asks you to confirm first.')) { cb.checked = true; return; }
      try { const r = await api('/api/session/writes', {allowed: wantWrite}); RV.session.writesAllowed = r.writesAllowed; window.dispatchEvent(new CustomEvent('rv-mode')); } catch (e) { window.alert(e.message); }
      paint();
    });
    paint(); nav.append(mode);

    /* Menu: Home, Tools (a sub-list), Settings, Terms, Quit */
    const here = location.pathname, wrap = mk('div', 'ap-menu'), btn = mk('button', 'ap-menu-btn'), panel = mk('div', 'ap-menu-panel');
    btn.type = 'button'; btn.setAttribute('aria-haspopup', 'true'); btn.setAttribute('aria-expanded', 'false');
    btn.innerHTML = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M2 4h12M2 8h12M2 12h12"/></svg><span>Menu</span>';
    panel.hidden = true; panel.setAttribute('role', 'menu');
    const close = () => { panel.hidden = true; btn.setAttribute('aria-expanded', 'false'); const s = panel.querySelector('.ap-sub'); if (s) s.hidden = true; };
    const open = () => { panel.hidden = false; btn.setAttribute('aria-expanded', 'true'); };
    btn.addEventListener('click', (e) => { e.stopPropagation(); if (panel.hidden) open(); else close(); });
    document.addEventListener('click', (e) => { if (!wrap.contains(e.target)) close(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !panel.hidden) { close(); btn.focus(); } });
    const link = (href, text, parent) => { const a = mk('a', 'ap-mi', text); a.href = href; a.setAttribute('role', 'menuitem'); if (href === here) a.setAttribute('aria-current', 'page'); (parent || panel).append(a); return a; };
    const action = (text, fn) => { const b = mk('button', 'ap-mi', text); b.type = 'button'; b.setAttribute('role', 'menuitem'); b.addEventListener('click', () => { close(); fn(); }); panel.append(b); return b; };

    link('/', 'Home');
    const tools = RV.tools || [], onTool = tools.some((t) => t.path === here);
    const tb = mk('button', 'ap-mi ap-mi-group', 'Tools'); tb.type = 'button'; tb.setAttribute('aria-expanded', String(onTool));
    /* the tool list is a fly-out beside the Tools item: to the right when there is room, otherwise to the left */
    const grp = mk('div', 'ap-grp'), sub = mk('div', 'ap-sub'); sub.hidden = true; sub.setAttribute('role', 'group');
    for (const t of tools) link(t.path, t.title, sub);
    if (!tools.length) sub.append(mk('span', 'ap-mi ap-note', 'No tools yet'));
    const place = () => { sub.classList.remove('left'); if (window.matchMedia('(max-width: 640px)').matches) return;  /* narrow screens stack the list inside the menu (app.css) */ if (!sub.hidden &&sub.getBoundingClientRect().right > document.documentElement.clientWidth - 8) sub.classList.add('left'); };
    const showSub = (on) => { sub.hidden = !on; tb.setAttribute('aria-expanded', String(on)); if (on) place(); };
    tb.addEventListener('click', () => showSub(true));  /* hovering also opens it, so a click must not toggle it shut again */
    grp.addEventListener('mouseenter', () => { if (!panel.hidden) showSub(true); });
    grp.addEventListener('mouseleave', () => showSub(false));
    grp.append(tb, sub); panel.append(grp);
    link('/settings', 'Settings');
    panel.append(mk('hr', 'ap-sep'));
    const openTerms = async () => { try { showGate(await api('/api/terms'), true); } catch (e) { /* gate shows itself */ } };
    action('Terms', openTerms);
    action('Quit', async () => {
      if (!window.confirm('Stop ' + RV.session.app + '? Your saved Revizto accounts stay; you will sign in again next time.')) return;
      try { await api('/api/quit', {}); } catch (e) { /* already stopped */ }
      document.body.replaceChildren(mk('p', 'ap-lead', 'Stopped. You can close this tab. Run revizto_api_examples.py again to start it.'));
    });
    wrap.append(btn, panel); nav.append(wrap);
    const ot = document.getElementById('open-terms'); if (ot) ot.addEventListener('click', openTerms);
  }

  /* ---------- the "Revizto Account" dropdown every tool uses ----------
     Saved accounts grouped by region, then "Connect another Revizto account…", which opens Settings. */
  const CONNECT = '__connect__';
  RV.accountLabel = (c) => (c.accounts && c.accounts.length ? c.accounts.join(', ') : 'Account name shown after sign-in (Client ID ' + c.client_id.slice(0, 8) + '…)') + (c.signedIn ? '' : ' · sign in needed');
  RV.fillAccountSelect = function (sel, conns, current, onPick) {
    sel.replaceChildren(new Option(conns.length ? 'Choose a Revizto account' : 'No Revizto account connected yet', ''));
    const byRegion = new Map();
    for (const c of conns) { if (!byRegion.has(c.regionName)) byRegion.set(c.regionName, []); byRegion.get(c.regionName).push(c); }
    for (const [region, list] of byRegion) {
      const g = document.createElement('optgroup'); g.label = region;
      for (const c of list) { const o = new Option(RV.accountLabel(c), c.id); if (!c.signedIn) o.className = 'rv-opt-signin'; g.append(o); }
      sel.append(g);
    }
    const sep = new Option('────────────', ''); sep.disabled = true; sep.className = 'rv-opt-sep';
    const add = new Option((conns.length ? 'Connect another Revizto account…' : 'Connect a Revizto account…'), CONNECT); add.className = 'rv-opt-connect';
    if (conns.length) sel.append(sep);
    sel.append(add);
    sel.value = current || '';
    sel.onchange = () => { if (sel.value === CONNECT) { location.href = '/settings'; return; } onPick(sel.value); };
  };

  /* ---------- the "Project" dropdown every tool uses ----------
     One dropdown holding a tree: licenses, and the projects under each. `o` = {licenses: [{uuid, title, projects: [{uuid, id, title}], error?}],
     value: the chosen project's uuid, disabled, placeholder, onPick(license, project)}. Call it again to redraw; it remembers what is open. */
  RV.projectPicker = function (host, o) {
    const st = host._pk || (host._pk = {open: false, q: '', exp: {}, focus: false});
    if (!host._pkBound) {
      host._pkBound = true;
      /* composedPath, not contains(): the click redraws the picker, so the clicked button is already out of the page when this runs */
      document.addEventListener('click', (e) => { if (st.open && !e.composedPath().includes(host)) { st.open = false; host._redraw(); } });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && st.open) { st.open = false; host._redraw(); } });
    }
    host._redraw = () => RV.projectPicker(host, o);
    host.classList.add('ap-pk'); host.replaceChildren();
    const lics = o.licenses || [], q = st.q.trim().toLowerCase();
    let chosen = null, chosenLic = null;
    for (const l of lics) for (const p of l.projects || []) if (p.uuid === o.value) { chosen = p; chosenLic = l; }
    const btn = mk('button', 'ap-pk-btn'); btn.type = 'button'; btn.disabled = !!o.disabled; btn.setAttribute('aria-haspopup', 'true'); btn.setAttribute('aria-expanded', String(st.open && !o.disabled));
    if (chosen) { btn.append(mk('span', 't', chosen.title)); if (lics.length > 1) btn.append(mk('span', 'ap-pk-lic', chosenLic.title)); }
    else btn.append(mk('span', 't ap-pk-ph', o.placeholder || 'Choose a project'));
    btn.addEventListener('click', () => { st.open = !st.open; st.focus = st.open; host._redraw(); });
    host.append(btn);
    if (!st.open || o.disabled) return;
    const panel = mk('div', 'ap-pk-panel'), search = mk('input', 'ap-pk-search'); search.type = 'search'; search.placeholder = 'Search licenses and projects'; search.value = st.q; search.setAttribute('aria-label', 'Search licenses and projects');
    search.addEventListener('input', () => { st.q = search.value; st.focus = true; host._redraw(); });
    panel.append(search);
    let shown = 0;
    for (const l of lics) {
      const licHit = !!q && l.title.toLowerCase().includes(q), ps = (l.projects || []).filter((p) => !q || licHit || p.title.toLowerCase().includes(q));
      if (q && !licHit && !ps.length) continue;
      shown++;
      const dflt = lics.length === 1 || (chosenLic && chosenLic.uuid === l.uuid), open = !!q || (st.exp[l.uuid] === undefined ? dflt : st.exp[l.uuid]);
      const row = mk('div', 'ap-pk-row ap-pk-lic-row'), chev = mk('button', 'ap-pk-chev', open ? '▼' : '▶'), kids = mk('div', 'ap-pk-kids'); kids.hidden = !open;
      chev.type = 'button'; chev.setAttribute('aria-label', (open ? 'Collapse ' : 'Expand ') + l.title);
      const toggle = () => { const now = st.exp[l.uuid] === undefined ? dflt : st.exp[l.uuid]; st.exp[l.uuid] = !now; kids.hidden = !st.exp[l.uuid] && !q; chev.textContent = kids.hidden ? '▶' : '▼'; };
      chev.addEventListener('click', toggle);
      const name = mk('span', 't', l.title); name.addEventListener('click', toggle);
      row.append(chev, name, mk('span', 'c', String((l.projects || []).length)));
      panel.append(row, kids);
      if (l.error) kids.append(mk('p', 'ap-note', 'Could not read the projects: ' + l.error));
      else if (!ps.length) kids.append(mk('p', 'ap-note', 'No projects in this license.'));
      for (const p of ps) {
        const r = mk('div', 'ap-pk-row' + (p.uuid === o.value ? ' sel' : '')), b = mk('button', 'ap-pk-leaf', p.title); b.type = 'button';
        b.addEventListener('click', () => { st.open = false; st.q = ''; host._redraw(); o.onPick(l, p); });
        r.append(b); kids.append(r);
      }
    }
    if (!shown) panel.append(mk('p', 'ap-note', q ? 'No matching projects.' : 'This account has no licenses.'));
    host.append(panel);
    if (st.focus) { st.focus = false; search.focus(); search.setSelectionRange(search.value.length, search.value.length); }
  };

  /* ---------- the "Stamp" dropdown every tool uses ----------
     A tree of stamp categories (folders) and stamps. `o` = {stamps: the list from /api/stamps, value: the chosen stamp's uuid, disabled, placeholder, onPick(stamp)}. */
  const STAMP_COLORS = {1: ['#E5202E', '#E5202E'], 2: ['#F28A1E', '#D9700A'], 3: ['#F5C518', '#A67C00'], 4: ['#8CCB3A', '#4F8F00'], 5: ['#1F9D45', '#1F9D45'],
    6: ['#19C6D1', '#0A8F99'], 7: ['#1F2BD6', '#1F2BD6'], 8: ['#8E3FC4', '#8E3FC4'], 9: ['#E83FD0', '#C21FAB'], 10: ['#1A1A1A', '#1A1A1A']};
  RV.stampPill = function (abbr, color) {  /* the rounded, outlined shape Revizto draws around a stamp's abbreviation */
    const p = mk('span', 'ap-stamp', abbr || '–'), c = STAMP_COLORS[color];
    if (c) { p.style.borderColor = c[0]; p.style.color = c[1]; }
    return p;
  };
  RV.stampPicker = function (host, o) {
    const st = host._sp || (host._sp = {open: false, q: '', exp: {}, focus: false});
    if (!host._spBound) {
      host._spBound = true;
      document.addEventListener('click', (e) => { if (st.open && !e.composedPath().includes(host)) { st.open = false; host._redraw(); } });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && st.open) { st.open = false; host._redraw(); } });
    }
    host._redraw = () => RV.stampPicker(host, o);
    host.classList.add('ap-pk'); host.replaceChildren();
    const list = o.stamps || [], kids = new Map();
    for (const s of list) { const k = s.parent || ''; if (!kids.has(k)) kids.set(k, []); kids.get(k).push(s); }
    for (const l of kids.values()) l.sort((a, b) => (b.role === 2) - (a.role === 2) || a.title.localeCompare(b.title));
    const sel = list.find((s) => s.uuid === o.value), q = st.q.trim().toLowerCase(), off = !!o.disabled || !o.stamps;
    const btn = mk('button', 'ap-pk-btn'); btn.type = 'button'; btn.disabled = off; btn.setAttribute('aria-haspopup', 'true'); btn.setAttribute('aria-expanded', String(st.open && !off));
    if (sel) btn.append(RV.stampPill(sel.abbr, sel.color), mk('span', 't', sel.title));
    else btn.append(mk('span', 't ap-pk-ph', o.placeholder || 'Choose a stamp (optional)'));
    btn.addEventListener('click', () => { st.open = !st.open; st.focus = st.open; host._redraw(); });
    host.append(btn);
    if (!st.open || off) return;
    const panel = mk('div', 'ap-pk-panel'), search = mk('input', 'ap-pk-search'); search.type = 'search'; search.placeholder = 'Search stamps'; search.value = st.q; search.setAttribute('aria-label', 'Search stamps');
    search.addEventListener('input', () => { st.q = search.value; st.focus = true; host._redraw(); });
    panel.append(search);
    const hit = (n) => !!q && (n.title.toLowerCase().includes(q) || (n.role !== 2 && n.abbr.toLowerCase().includes(q)));
    const vis = (n, forced) => !q || forced || hit(n) || (n.role === 2 && (kids.get(n.uuid) || []).some((c) => vis(c, forced || hit(n))));
    const leaves = (id) => (kids.get(id) || []).flatMap((c) => (c.role === 2 ? leaves(c.uuid) : [c]));
    let shown = 0;
    if (o.allowNone) {
      const r = mk('div', 'ap-pk-row' + (o.value ? '' : ' sel')), b = mk('button', 'ap-pk-leaf', 'No stamp'); b.type = 'button';
      b.addEventListener('click', () => { st.open = false; st.q = ''; host._redraw(); o.onPick(null); }); r.append(b); panel.append(r);
    }
    const draw = (parent, el, forced) => {
      for (const n of (kids.get(parent) || [])) {
        if (!vis(n, forced)) continue; shown++;
        if (n.role === 2) {
          const open = !!q || !!st.exp[n.uuid], row = mk('div', 'ap-pk-row ap-pk-lic-row'), chev = mk('button', 'ap-pk-chev', open ? '▼' : '▶'), sub = mk('div', 'ap-pk-kids'); sub.hidden = !open;
          chev.type = 'button'; chev.setAttribute('aria-label', (open ? 'Collapse ' : 'Expand ') + n.title);
          const toggle = () => { st.exp[n.uuid] = !st.exp[n.uuid]; sub.hidden = !st.exp[n.uuid] && !q; chev.textContent = sub.hidden ? '▶' : '▼'; };
          chev.addEventListener('click', toggle);
          const name = mk('span', 't', n.title); name.addEventListener('click', toggle);
          row.append(chev, name, mk('span', 'c', String(leaves(n.uuid).length))); el.append(row, sub); draw(n.uuid, sub, forced || hit(n));
        } else {
          const row = mk('div', 'ap-pk-row' + (n.uuid === o.value ? ' sel' : '')), pick = mk('button', 'ap-pk-leaf ap-st-leaf'); pick.type = 'button'; pick.disabled = !n.abbr;
          pick.addEventListener('click', () => { st.open = false; st.q = ''; host._redraw(); o.onPick(n); });
          pick.append(RV.stampPill(n.abbr, n.color), mk('span', 't', n.title + (n.abbr ? '' : '  (no stamp abbreviation)'))); row.append(pick); el.append(row);
        }
      }
    };
    draw('', panel, false);
    if (!shown) panel.append(mk('p', 'ap-note', q ? 'No matching stamps.' : 'This project has no stamp templates.'));
    host.append(panel);
    if (st.focus) { st.focus = false; search.focus(); search.setSelectionRange(search.value.length, search.value.length); }
  };

  /* ---------- where accounts and project data are saved (asked once after the Terms, changeable in Settings) ---------- */
  function chooseClientData(st, cancelable) {
    return new Promise((resolve) => {
      const wrap = mk('div', 'tcs'); wrap.setAttribute('role', 'dialog'); wrap.setAttribute('aria-modal', 'true'); wrap.setAttribute('aria-labelledby', 'cd_h');
      const box = mk('div', 'tcs-box'), head = mk('div', 'tcs-head'), body = mk('div', 'tcs-body'), foot = mk('div', 'tcs-foot');
      const h = mk('h2', '', cancelable ? 'Where to save your accounts' : 'Save your Revizto account details on this computer?'); h.id = 'cd_h';
      head.append(h);
      body.className = 'tcs-body cd-body';
      const p1 = mk('p', '', 'The program can remember your connected Revizto accounts, so you do not have to connect them every time you start it. For each account it keeps the Client ID and Client Secret of the custom app you created for that account in the Revizto Developer Portal. '
        + (st.encrypted ? 'The Client Secrets are encrypted as soon as they are saved, and only your Windows user can open them.' : 'Anyone who can open the saved files can read the Client Secrets.'));
      const p2 = mk('p'); p2.append(mk('strong', '', 'Your Revizto email and password are never saved.'), document.createTextNode(' You sign in on Revizto\u2019s own page, and the program never sees your password. The email you signed in with is kept in memory only.'));
      const p3 = mk('p', '', 'The program can also remember what the tools need to pick up where you left off, such as the projects you last worked with.');
      const p4 = mk('p', '', 'If you choose to save your account details, they are saved in a separate folder, never inside the program folder.');
      const p5 = mk('p', '', 'Your other preferences, which are not related to project data (such as the port, display units and CSV separator), and your acceptance of the Terms are always saved in this folder:');
      const p6 = mk('p'); p6.append(mk('code', '', st.preferencesFolder));
      body.append(p1, p2, p3, p4, p5, p6, mk('h3', '', 'Do you want to save your Revizto account details?'));
      const opts = [
        ['standard', 'Yes, in the standard folder (recommended)', st.standardFolder],
        ['custom', 'Yes, in a folder I choose', 'It must be outside the program folder. Avoid folders that sync to the cloud.'],
        ['none', 'No, keep them in memory only', 'You will connect your Revizto accounts again each time you start the program.']];
      const radios = {};
      let first = st.mode === 'unset' ? 'standard' : st.mode;
      for (const [v, label, note] of opts) {
        const lab = mk('label', 'tcs-agree cd-opt'), r = mk('input'); r.type = 'radio'; r.name = 'cd_mode'; r.value = v; r.checked = v === first; radios[v] = r;
        const t = mk('span'); t.append(mk('strong', '', label), mk('br'), v === 'standard' ? mk('code', '', note) : document.createTextNode(note)); lab.append(r, t); body.append(lab);
      }
      const pf = mk('div', 'ap-field cd-folder'), pl = mk('label', 'ap-lbl', 'Folder'), path = mk('input', 'ap-in'); path.id = 'cd_path'; pl.htmlFor = 'cd_path'; path.spellcheck = false; path.autocomplete = 'off';
      path.placeholder = 'For example D:\\Revizto\\Client data'; if (st.mode === 'custom') path.value = st.folder; pf.append(pl, path); body.append(pf);
      const sync = () => { pf.style.display = radios.custom.checked ? '' : 'none'; }; for (const r of Object.values(radios)) r.addEventListener('change', () => { sync(); msg.textContent = ''; msg.className = 'ap-msg'; }); sync();      const msg = mk('p', 'ap-msg'), go = mk('button', 'ap-btn', cancelable ? 'Save' : 'Continue'); go.type = 'button';
      foot.append(msg);
      let cancel = null; if (cancelable) { cancel = mk('button', 'ap-btn alt', 'Cancel'); cancel.type = 'button'; }
      foot.append(go); if (cancel) foot.append(cancel);
      box.append(head, body, foot); wrap.append(box); document.body.append(wrap);
      const hidden = []; for (const el of Array.from(document.body.children)) if (el !== wrap && !el.inert) { el.inert = true; hidden.push(el); }
      const close = (v) => { wrap.remove(); for (const el of hidden) el.inert = false; resolve(v); };
      if (cancel) cancel.addEventListener('click', () => close(null));
      go.addEventListener('click', async () => {
        const mode = Object.keys(radios).find((k) => radios[k].checked);
        go.disabled = true; msg.className = 'ap-msg'; msg.textContent = '';
        try { const r = await api('/api/client-data', {mode, path: path.value}); close(r); }
        catch (e) { msg.className = 'ap-msg err'; msg.textContent = e.message; go.disabled = false; }
      });
      wrap.addEventListener('keydown', (e) => {
        if (e.key !== 'Tab') return;
        const f = Array.from(wrap.querySelectorAll('button,input')).filter((x) => !x.disabled && x.offsetParent !== null);
        if (!f.length) return;
        const a = f[0], z = f[f.length - 1];
        if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
      });
      radios[first].focus();
    });
  }
  RV.chooseClientData = (cancelable) => api('/api/client-data').then((st) => chooseClientData(st, !!cancelable));

  RV.ready = (async function init() {
    try { RV.session = await api('/api/session'); RV.tools = await api('/api/tools'); } catch (e) { const m = document.getElementById('msg'); if (m) m.textContent = e.message; throw e; }
    renderNav();
    if (!RV.session.termsAccepted) await showGate();
    if (RV.session.clientData && RV.session.clientData.needsChoice) {   /* asked once, the first time; the answer is remembered */
      const r = await RV.chooseClientData(false); if (r) RV.session.clientData = r;
    }
  })();
  RV.ready.catch(() => {});
  window.RV = RV;
})();
