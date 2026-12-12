var CONN_CHROME_VERSION = "1.2.0";
function chromeHost() { return (typeof globalThis !== "undefined" && globalThis.CONN_HOST) || {}; }
var _coreWarned = false;
function CORE() {
  var c = (typeof globalThis !== "undefined" && globalThis.CONN_CORE) || null;
  if (!c && !_coreWarned) {
    _coreWarned = true;
    try { console.error("[conn/chrome] CONN_CORE is not loaded. conn-core.js must be loaded before conn-chrome.js; every decision this file renders comes from it."); } catch (e) {}
  }
  return c;
}
function chromeDoc() { return (typeof document !== "undefined") ? document : null; }
var _domWarned = Object.create(null);
var _domMissing = Object.create(null);
function chromeDom() { return chromeHost().dom || {}; }
function domId(name) {
  var id = chromeDom()[name];
  return (typeof id === "string" && id) ? id : "";
}
function domEl(name) {
  var d = chromeDoc(); if (!d) return null;
  var id = domId(name);
  if (!id) {
    _domMissing[name] = 1;
    if (!_domWarned[name]) {
      _domWarned[name] = 1;
      try { console.warn("[conn/chrome] CONN_HOST.dom." + name + " is not declared — that surface is not rendered. This is a host configuration gap, not a connection problem."); } catch (e) {}
    }
    return null;
  }
  var el = d.getElementById(id);
  if (!el) {
    _domMissing[name] = 1;
    if (!_domWarned[name]) {
      _domWarned[name] = 1;
      try { console.warn("[conn/chrome] CONN_HOST.dom." + name + ' = "' + id + '" but no element with that id is in the document.'); } catch (e) {}
    }
  }
  return el;
}
function missingDom() { return Object.keys(_domMissing); }
function domElOptional(name) {
  var d = chromeDoc(); if (!d) return null;
  var id = domId(name);
  return id ? d.getElementById(id) : null;
}
var _uidN = 0;
function uid(base) { _uidN++; return "conn-" + base + "-" + _uidN; }
function cesc(s) {
  var c = CORE();
  if (c && c.esc) return c.esc(s);
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (ch) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
  });
}
function failHtml(d) {
  var plain = String(d == null ? "" : d).replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&");
  return cesc(plain).replace(/&lt;b&gt;([^&<>]{1,80}?)&lt;\/b&gt;/g, "<b>$1</b>");
}
var REQUIRED_TOKENS = ["--ink", "--muted", "--line", "--surface", "--ok", "--warn", "--error", "--focus"];
var OPTIONAL_TOKENS = ["--surface-2", "--brand-red", "--fs-1", "--radius"];
function auditDesignTokens(root) {
  var d = chromeDoc(); if (!d || typeof getComputedStyle !== "function") return REQUIRED_TOKENS.slice();
  var el = root || d.documentElement;
  var cs = getComputedStyle(el), missing = [];
  REQUIRED_TOKENS.forEach(function (t) {
    if (!String(cs.getPropertyValue(t) || "").trim()) missing.push(t);
  });
  if (missing.length) {
    try { console.warn("[conn/chrome] design tokens not defined by the host: " + missing.join(", ") + ". Connection states will render without their semantic colour."); } catch (e) {}
  }
  return missing;
}
var _styleEl = null;
function chromeInjectsShell() {
  var ch = chromeHost().chrome;
  return !(ch && ch.injectShell === false);
}
function chromeLayered() {
  var ch = chromeHost().chrome;
  return !!(ch && ch.layer === true);
}
function ensureChromeStyles() {
  var d = chromeDoc(); if (!d || _styleEl) return _styleEl;
  if (!chromeInjectsShell()) return null;
  var s = d.createElement("style");
  var css = [
    ".conn-ctl{min-height:44px;min-width:44px;display:inline-flex;align-items:center;gap:8px;box-sizing:border-box}",
    ".conn-ctl:focus-visible,.crow:focus-within,.conn-x:focus-visible{outline:2px solid var(--focus);outline-offset:2px}",
    ".cdot{width:10px;height:10px;border-radius:50%;background:var(--muted);flex:0 0 auto}",
    ".cdot.ok{background:var(--ok)}.cdot.warn{background:var(--warn)}.cdot.bad{background:var(--error)}",
    ".cglyph{font:600 11px/1 ui-monospace,monospace;color:var(--muted)}",
    ".cglyph.ok{color:var(--ok)}.cglyph.warn{color:var(--warn)}.cglyph.bad{color:var(--error)}",
    ".connpanel{display:flex;flex-direction:column;gap:2px;max-height:52vh;overflow:auto;margin:8px 0 12px}",
    ".cgroup{border-top:1px solid var(--line)}",
    ".cgroup.sel{background:var(--surface-2,var(--surface))}",
    ".crow{display:flex;align-items:flex-start;gap:10px;padding:10px 8px;min-height:44px;cursor:pointer}",
    ".crow.off{cursor:not-allowed;opacity:.72}",
    ".cmain{display:flex;flex-direction:column;gap:2px;flex:1 1 auto;min-width:0}",
    ".cttl{color:var(--ink);font-weight:600}",
    ".cmeta,.creason{color:var(--muted);font-size:var(--fs-1,12px)}",
    ".creason{color:var(--warn)}",
    ".crow.off .creason{color:var(--error)}",
    ".ccount{color:var(--muted);font-size:var(--fs-1,12px);white-space:nowrap}",
    ".cbadge{border:1px solid var(--line);border-radius:999px;padding:1px 7px;font-size:var(--fs-1,12px);color:var(--muted)}",
    ".cbadge.warnb{color:var(--warn);border-color:var(--warn)}",
    ".cdedi{color:var(--ok);font-size:var(--fs-1,12px)}",
    ".cdisc{padding:0 8px 8px 34px}",
    ".cdisc>summary{cursor:pointer;min-height:44px;display:flex;align-items:center;color:var(--muted);font-size:var(--fs-1,12px)}",
    ".cdisc-body{color:var(--ink);font-size:var(--fs-1,12px)}",
    ".cpanel-add{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:8px 0}",
    ".cpanel-add input{min-height:44px;flex:1 1 220px;min-width:0;padding:0 8px;border:1px solid var(--line);border-radius:var(--radius,8px);font:inherit;color:var(--ink);background:var(--surface)}",
    ".connmsg{display:block;padding:8px 10px;border-left:3px solid var(--line);color:var(--ink)}",
    ".connmsg.ok{border-left-color:var(--ok)}",
    ".connmsg.info{border-left-color:var(--muted)}",
    ".connmsg.warn{border-left-color:var(--warn)}",
    ".connmsg.err{border-left-color:var(--error)}",
    ".conn-quote{white-space:pre-wrap;word-break:break-word;margin:6px 0;padding:8px;border:1px solid var(--line);border-radius:var(--radius,6px);font:12px/1.5 ui-monospace,monospace;color:var(--ink);background:var(--surface-2,var(--surface))}",
    ".conn-prov-h{font-size:var(--fs-1,12px);color:var(--muted);text-transform:none;margin-top:8px}",
    ".conn-prov ul{margin:4px 0 0 18px;padding:0}",
    ".conn-prov li{margin:2px 0}",
    ".conn-unknown{color:var(--muted);font-size:var(--fs-1,12px);margin-top:6px}",
    ".conn-cbanner{position:fixed;left:0;right:0;top:0;z-index:99999;background:var(--error);color:var(--surface);font:500 12px/1.5 ui-sans-serif,system-ui,sans-serif;padding:8px 52px 8px 14px;border-bottom:1px solid var(--line)}",
    ".conn-x{position:absolute;right:6px;top:2px;min-width:44px;min-height:44px;background:none;border:0;color:inherit;font-size:18px;line-height:1;cursor:pointer}",
    ".tcs-scrim{position:fixed;inset:0;z-index:99998;display:flex;align-items:center;justify-content:center;padding:16px}",
    ".tcs-scrim::before{content:'';position:absolute;inset:0;background:var(--ink);opacity:.55}",
    ".tcs-card{position:relative;background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:var(--radius,10px);max-width:720px;width:100%;max-height:88vh;display:flex;flex-direction:column}",
    ".tcs-body{overflow:auto;padding:16px}",
    ".tcs-foot{border-top:1px solid var(--line);padding:12px 16px}",
    ".tcs-fields label{display:flex;flex-direction:column;gap:4px;font-size:var(--fs-1,12px);color:var(--muted)}",
    ".tcs-fields input{min-height:44px;padding:0 8px;border:1px solid var(--line);border-radius:var(--radius,8px);font:inherit;color:var(--ink);background:var(--surface)}",
    ".tcs-input-bad{border-color:var(--error)}",
    ".tcs-agree{display:flex;gap:10px;align-items:flex-start;margin:10px 0;min-height:44px}",
    ".tcs-agree input{min-width:20px;min-height:20px;margin-top:2px}",
    ".tcs-actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap}",
    ".tcs-accept{min-height:44px;padding:0 16px;border:0;border-radius:var(--radius,8px);background:var(--brand-red,var(--ink));color:var(--surface);font:inherit;font-weight:600;cursor:pointer}",
    ".tcs-done{min-height:44px;padding:0 16px;border:1px solid var(--line);border-radius:var(--radius,8px);background:var(--surface);color:var(--ink);font:inherit;cursor:pointer}",
    ".tcs-note{color:var(--muted);font-size:var(--fs-1,12px)}",
    ".tcs-req{color:var(--warn)}",
    ".tcs-warn{color:var(--error);font-size:var(--fs-1,12px)}",
    ".tcs-rec{display:flex;gap:8px;align-items:center;color:var(--ok);font-size:var(--fs-1,12px);margin-bottom:8px}",
    ".tcs-rec svg{width:16px;height:16px;flex:0 0 auto}"
  ].join("\n");
  s.textContent = chromeLayered() ? ("@layer conn-chrome{\n" + css + "\n}") : css;
  (chromeDoc().head || chromeDoc().documentElement).appendChild(s);
  _styleEl = s;
  return s;
}
var HOST_META_FALLBACK_ID = "cowork-artifact-meta";
function readHostMeta() {
  var d = chromeDoc(); if (!d) return null;
  var id = domId("hostMeta") || HOST_META_FALLBACK_ID;
  var el = d.getElementById(id);
  if (!el) return null;
  try {
    var raw = el.textContent || el.innerHTML || "{}";
    var meta = JSON.parse(raw);
    return (meta && typeof meta === "object") ? meta : null;
  } catch (e) {
    try { console.warn("[conn/chrome] #" + id + " is present but not valid JSON; connector names and declared tools cannot be read. Treating as unknown, not as absent.", e); } catch (_) {}
    return null;
  }
}
function wireHostMeta() {
  var c = CORE(); if (!c) return null;
  var meta = readHostMeta();
  c.setHostMeta(meta);
  return meta;
}
var _bannerEl = null, _bannerTxt = null;
function contractBanner(hits) {
  var d = chromeDoc(); if (!d) return null;
  hits = hits || (CORE() ? CORE().contractHits() : []);
  if (!hits || !hits.length) return null;
  ensureChromeStyles();
  if (!_bannerEl || !_bannerEl.isConnected) {
    var host = domElOptional("contractBanner");   
    _bannerEl = d.createElement("div");
    _bannerEl.className = "conn-cbanner";
    _bannerEl.setAttribute("role", "alert");
    _bannerTxt = d.createElement("span");
    _bannerEl.appendChild(_bannerTxt);
    var x = d.createElement("button");
    x.type = "button";
    x.className = "conn-x";
    x.textContent = "×";
    x.setAttribute("aria-label", "Dismiss this build-fault notice");
    x.onclick = function () { if (_bannerEl) _bannerEl.remove(); };
    _bannerEl.appendChild(x);
    (host || d.body || d.documentElement).appendChild(_bannerEl);
  }
  var stamp = (chromeHost().build && chromeHost().build.stamp) || "?";
  var parts = hits.map(function (h) { return h.tool + " -> " + h.keys.join(", "); });
  if (_bannerTxt) {
    _bannerTxt.textContent = "This build sent " + (hits.length === 1 ? "an argument" : "arguments") +
      " the Revizto MCP does not accept, and removed " + (hits.length === 1 ? "it" : "them") +
      " before sending: " + parts.join(" · ") +
      ". Your connection, account and licence are fine — this is a fault in build " + stamp +
      ". Please report it to Revizto with that build stamp.";
  }
  return _bannerEl;
}
function registerContractBanner() {
  var c = CORE(); if (!c) return false;
  c.onContractHit(contractBanner);
  var seen = c.contractHits();
  if (seen && seen.length) contractBanner(seen);
  return true;
}
var _modalReturn = null;
var _connPanelOpen = false;   
function modalFocusable() {
  var card = domEl("modalCard"); if (!card) return [];
  return Array.prototype.slice.call(card.querySelectorAll('button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"])'))
    .filter(function (e) { return !e.disabled && e.offsetParent !== null; });
}
function modalOpen(html) {
  var d = chromeDoc(); if (!d) return null;
  ensureChromeStyles();
  var m = domEl("modalRoot"), card = domEl("modalCard");
  if (!m || !card) return null;
  _modalReturn = d.activeElement;
  card.innerHTML = html;
  m.hidden = false;
  var f = modalFocusable();
  if (f.length) setTimeout(function () { try { f[0].focus(); } catch (e) {} }, 10);
  return m;
}
function closeConfirm() {
  _connPanelOpen = false;
  var m = domEl("modalRoot"); if (m) m.hidden = true;
  var r = _modalReturn; _modalReturn = null;
  if (r && r.focus) { try { r.focus(); } catch (e) {} }
}
function showModalMsg(title, body) {
  var m = modalOpen('<div class="confirm-h">' + cesc(title) + '</div>' +
    '<div class="confirm-sum">' + body + '</div>' +
    '<div class="confirm-actions"><button class="btn conn-ctl" type="button" data-conn-close="1">Close</button></div>');
  if (!m) return null;
  var card = domEl("modalCard");
  var b = card && card.querySelector('[data-conn-close="1"]');
  if (b) b.onclick = closeConfirm;
  m.onclick = function (e) { if (e.target === m) closeConfirm(); };
  return m;
}
var TCS_GATE = false, _tcsReturn = null, _tcsBuilt = null;
function tcsFmtWhen(iso) {
  try {
    var d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso || "");
    return d.toLocaleString(undefined, { year: "numeric", month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit" }) +
      " · " + d.toISOString().slice(0, 16).replace("T", " ") + " UTC";
  } catch (e) { return String(iso || ""); }
}
function tcsParts() {
  var host = domElOptional("tcsScrim");
  if (host) {
    return {
      scrim: host,
      card: domEl("tcsCard") || host.querySelector(".tcs-card"),
      body: domEl("tcsBody") || host.querySelector(".tcs-body"),
      foot: domEl("tcsFoot") || host.querySelector(".tcs-foot"),
      summ: domEl("tcsSumm"),
      cfg: domEl("tcsCfgNote"),
      built: false
    };
  }
  var b = tcsBuildShell();
  return b ? { scrim: b.scrim, card: b.card, body: b.body, foot: b.foot, summ: b.summ, cfg: b.cfg, built: true } : null;
}
function tcsBuildShell() {
  var d = chromeDoc(); if (!d) return null;
  if (_tcsBuilt && _tcsBuilt.scrim && _tcsBuilt.scrim.isConnected) return _tcsBuilt;
  ensureChromeStyles();
  var scrim = d.createElement("div");
  scrim.className = "tcs-scrim";
  scrim.hidden = true;
  scrim.setAttribute("role", "dialog");
  scrim.setAttribute("aria-modal", "true");
  scrim.setAttribute("aria-label", "Terms and conditions for this Revizto MCP connection");
  var card = d.createElement("div"); card.className = "tcs-card";
  var summ = d.createElement("div"); summ.className = "tcs-summ"; summ.hidden = true;
  var body = d.createElement("div"); body.className = "tcs-body";
  var cfg = d.createElement("div"); cfg.className = "tcs-cfg";
  var foot = d.createElement("div"); foot.className = "tcs-foot";
  body.appendChild(cfg);
  card.appendChild(summ); card.appendChild(body); card.appendChild(foot);
  scrim.appendChild(card);
  (d.body || d.documentElement).appendChild(scrim);
  _tcsBuilt = { scrim: scrim, card: card, body: body, foot: foot, summ: summ, cfg: cfg };
  return _tcsBuilt;
}
function tcsFocusable() {
  var p = tcsParts(); if (!p || !p.card) return [];
  return Array.prototype.slice.call(p.card.querySelectorAll('button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"])'))
    .filter(function (e) { return !e.disabled && !e.hidden && e.offsetParent !== null; });
}
function tcsInert(on) {
  var d = chromeDoc(); if (!d || !d.body) return;
  var p = tcsParts(), keep = p && p.scrim;
  Array.prototype.forEach.call(d.body.children, function (el) {
    if (el === keep || el.tagName === "SCRIPT" || el === _bannerEl) return;
    if (on) { el.setAttribute("aria-hidden", "true"); try { el.inert = true; } catch (e) {} }
    else { el.removeAttribute("aria-hidden"); try { el.inert = false; } catch (e) {} }
  });
}
function tcsFillCfgNote() {
  var p = tcsParts(); if (!p || !p.cfg) return;
  var c = CORE(); if (!c) return;
  var pfx = c.state().dedconn;
  var host = chromeHost();
  var tools = (host.tools || []).slice().sort();
  p.cfg.innerHTML =
    '<p class="tcs-note">On accepting, ' + cesc(host.appName || "this build") + ' will contact <b>' +
    cesc(pfx ? (c.connLabel(pfx) || pfx) : "the connection you dedicate") +
    '</b> and nothing else. Acceptance is recorded on this device, for this connection, at Terms version ' +
    cesc(c.TCS_VERSION) + '.</p>' +
    (tools.length
      ? '<p class="tcs-note">The reads it is able to make are limited to the tools this artifact declares: <span class="mono">' +
        tools.map(cesc).join("</span>, <span class=\"mono\">") + '</span>. Nothing else can be called, and no write tool is declared unless it appears in that list.</p>'
      : '<p class="tcs-note">This artifact declares no tool list, so what it can call cannot be stated here from configuration alone.</p>');
}
function tcsRenderFoot(gate) {
  var p = tcsParts(); if (!p || !p.foot) return;
  var c = CORE(); if (!c) return;
  var pfx = c.state().dedconn;
  var rec = c.tcsRecord(pfx);
  var seal = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>';
  if (gate) {
    var prior = "";
    try { prior = (typeof localStorage !== "undefined" && localStorage.getItem(c.K("actor"))) || ""; } catch (e) {}
    var stamp = (chromeHost().build && chromeHost().build.stamp) || "—";
    var idName = cesc(domId("tcsName") || uid("tcs-name"));
    var idWarn = cesc(domId("tcsWarn") || uid("tcs-warn"));
    p.foot.innerHTML =
      '<div class="tcs-fields"><label for="' + idName + '">Your name <span class="tcs-req">· required to sign</span>' +
        '<input type="text" id="' + idName + '" data-conn-tcs="name" autocomplete="name" value="' + cesc(prior) +
        '" placeholder="Full name" aria-describedby="' + idWarn + '"></label></div>' +
      '<label class="tcs-agree"><input type="checkbox" data-conn-tcs="chk" aria-describedby="' + idWarn + '">' +
        '<span>I have read and agree to these Terms and Conditions. I understand this is an experimental demonstration and that access to and use of it is conditional on my acceptance.</span></label>' +
      '<div class="tcs-actions"><button class="tcs-accept conn-ctl" data-conn-tcs="accept" type="button">Agree and continue</button>' +
        '<span class="tcs-note">v' + cesc(c.TCS_VERSION) + ' · Build ' + cesc(stamp) +
        ' · covers <b>' + cesc((pfx && c.connLabel(pfx)) || "the selected server") + '</b> · recorded on this device</span></div>' +
      '<p class="tcs-warn" id="' + idWarn + '" data-conn-tcs="warn" role="alert" hidden></p>';
    var chk = p.foot.querySelector('[data-conn-tcs="chk"]'),
        nm = p.foot.querySelector('[data-conn-tcs="name"]'),
        acc = p.foot.querySelector('[data-conn-tcs="accept"]'),
        warn = p.foot.querySelector('[data-conn-tcs="warn"]');
    function clearWarn() {
      if (warn) { warn.hidden = true; warn.textContent = ""; }
      if (nm) nm.classList.remove("tcs-input-bad");
    }
    if (chk) chk.addEventListener("change", clearWarn);
    if (nm) nm.addEventListener("input", clearWarn);
    if (acc) acc.addEventListener("click", tcsAccept);
  } else {
    var html = "";
    if (rec) {
      html += '<div class="tcs-rec">' + seal + '<span>Accepted by ' + cesc(rec.name || "—") + ' on ' +
        cesc(tcsFmtWhen(rec.at)) + ' · v' + cesc(rec.v || "") + ' · ' + cesc((pfx && c.connLabel(pfx)) || "") + '</span></div>';
    }
    html += '<div class="tcs-actions"><button class="tcs-done conn-ctl" data-conn-tcs="ok" type="button">Close</button></div>';
    p.foot.innerHTML = html;
    var ok = p.foot.querySelector('[data-conn-tcs="ok"]');
    if (ok) ok.addEventListener("click", closeTcs);
  }
}
function openTcs(gate) {
  var p = tcsParts(); if (!p || !p.scrim) return false;
  var d = chromeDoc();
  TCS_GATE = !!gate;
  p.scrim.classList.toggle("tcs-scrim--gate", !!gate);
  if (p.summ) p.summ.hidden = !gate;
  _tcsReturn = d ? d.activeElement : null;
  if (p.built && p.body && !p.body.getAttribute("data-conn-filled")) {
    var terms = chromeHost().termsHtml;
    var intro = d.createElement("div");
    intro.innerHTML = terms || (
      '<h2>Terms and conditions</h2>' +
      '<p>' + cesc(chromeHost().appName || "This build") + ' is an experimental demonstration. It reads live data from the Revizto MCP Server you dedicate, on your behalf, using your own authorisation. Nothing is cached or bundled and nothing is sent anywhere else.</p>' +
      '<p>It is provided as-is, with no warranty and no service commitment. Do not rely on any figure it shows for a contractual, safety or financial decision without verifying it in Revizto.</p>' +
      '<p>Acceptance is recorded in this browser only, against this connection and this Terms version.</p>');
    p.body.insertBefore(intro, p.cfg || null);
    p.body.setAttribute("data-conn-filled", "1");
  }
  tcsRenderFoot(TCS_GATE);
  tcsFillCfgNote();
  p.scrim.hidden = false;
  if (d && d.body) d.body.style.overflow = "hidden";
  tcsInert(true);
  if (p.body) p.body.scrollTop = 0;
  var f = tcsFocusable();
  if (f.length) setTimeout(function () { try { f[0].focus(); } catch (e) {} }, 20);
  return true;
}
function closeTcs() {
  if (TCS_GATE) return false;   
  var p = tcsParts();
  if (p && p.scrim) p.scrim.hidden = true;
  var d = chromeDoc();
  if (d && d.body) d.body.style.overflow = "";
  tcsInert(false);
  var r = _tcsReturn; _tcsReturn = null;
  if (r && r.focus) { try { r.focus(); } catch (e) {} }
  return true;
}
function tcsAccept() {
  var c = CORE(); if (!c) return false;
  var p = tcsParts(); if (!p || !p.foot) return false;
  var nmEl = p.foot.querySelector('[data-conn-tcs="name"]'),
      chk = p.foot.querySelector('[data-conn-tcs="chk"]'),
      warn = p.foot.querySelector('[data-conn-tcs="warn"]');
  var nm = (nmEl && nmEl.value) || "";
  function warnMsg(m, f) {
    if (warn) { warn.textContent = m; warn.hidden = false; }
    if (f) { if (f === nmEl && nmEl) nmEl.classList.add("tcs-input-bad"); try { f.focus(); } catch (e) {} }
  }
  if (!nm.trim()) { warnMsg("Add your name to sign the agreement.", nmEl); return false; }
  if (!chk || !chk.checked) { warnMsg("Tick the box to confirm you agree to the Terms.", chk); return false; }
  var pfx = c.state().dedconn;
  if (!pfx) { warnMsg("Dedicate a connection before accepting — the acceptance is recorded against one connection.", nmEl); return false; }
  c.tcsStore(pfx, c.tcsMakeRecord(nm.trim()));
  TCS_GATE = false;
  if (p.scrim) p.scrim.hidden = true;
  var d = chromeDoc();
  if (d && d.body) d.body.style.overflow = "";
  tcsInert(false);
  tcsPostAccept();
  return true;
}
function tcsPostAccept() {
  var c = CORE(); if (!c) return;
  renderConnHealth();
  if (c.hasBridge()) {
    chromeProbeAll().then(function () {
      return c.discoverLicences(c.state().seq);
    }).then(function () {
      renderLicencePicker();
      renderConnHealth();
    }).catch(function (e) {
      renderFailure(e, { where: "after accepting the Terms" });
    });
  }
  var after = chromeHost().hooks && chromeHost().hooks.afterConsent;
  if (typeof after === "function") { try { after(); } catch (e) {} }
}
var _tcsKeyInstalled = false;
function installTcsKeyTrap() {
  var d = chromeDoc(); if (!d || _tcsKeyInstalled) return false;
  _tcsKeyInstalled = true;
  d.addEventListener("keydown", function (e) {
    var p = tcsParts();
    if (!p || !p.scrim || p.scrim.hidden) return;
    if (e.key === "Escape") { e.preventDefault(); if (!TCS_GATE) closeTcs(); return; }
    if (e.key === "Tab") {
      var f = tcsFocusable(); if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && d.activeElement === first) { e.preventDefault(); try { last.focus(); } catch (x) {} }
      else if (!e.shiftKey && d.activeElement === last) { e.preventDefault(); try { first.focus(); } catch (x) {} }
    }
  }, true);
  return true;
}
function connMsg(cls, html) {
  var el = domEl("connMsg"); if (!el) return null;
  ensureChromeStyles();
  el.className = "connmsg " + (cls || "info");
  el.innerHTML = html;
  return el;
}
var REMEDIES = {
  appauth: {
    r: ["Authorise this organisation account for the connector you signed in with: Revizto Workspace, your profile, Active sessions, API — then press Re-check.",
        "If it still refuses, have an owner or admin activate the Revizto MCP Server app on that account under Manage account info, Developer portal (standard users see Account info, App integrations).",
        "If you hold licences under several organisation accounts, each one needs its own authorisation."],
    cannot: "This says nothing about your role on the licences that account holds, or about whether the connector itself is healthy — other accounts on the same connection may be serving fine."
  },
  rights: {
    r: ["Ask a licence administrator to raise your role on this licence.",
        "Or select a licence where your role already permits the read — the picker shows which ones are readable."],
    cannot: "This is a statement about your role on one licence. It does not establish anything about the other licences on this connection, or about the connection itself."
  },
  xregion: {
    r: ["Connect that region's Revizto MCP server and dedicate it.",
        "Or pick a licence that is served by the connection you are on."],
    cannot: "The server that answered cannot say which region does hold this entity, only that it is not this one."
  },
  notfound: {
    r: ["Connect the region that holds this entity and dedicate it.",
        "Check the identifier is still current — an entity deleted in Revizto reports the same way as one on another instance."],
    cannot: "Not found on this instance and does not exist are indistinguishable from here. The server cannot tell you which it is."
  },
  gone: {
    r: ["Add the connector's new id via the Add box, then press Re-check — a rebuilt connector always issues a new id.",
        "Re-add the connector in Claude with OAuth client id revizto-mcp, client secret blank, against your region's URL.",
        "If the connector is still registered, this may have been a one-off transport blip; Re-check asks again."],
    cannot: "The host returns the same signature for a de-registered connector and for a malformed response on a healthy one. Only a successful call afterwards separates them."
  },
  clientargs: {
    r: ["Press Reload — the offending argument is stripped and remembered, so the next call is clean.",
        "Send Revizto the build stamp shown under About; this is a defect in this build.",
        "Nothing needs changing on your connector, your account or your licence."],
    cannot: "This says nothing about your entitlements. The call never reached Revizto's data layer — it was refused at the schema."
  },
  drift: {
    r: ["Use the MCP Server control to read from another server.",
        "Ask Revizto when this instance's MCP build will be brought in line."],
    cannot: "A parameter difference between instances does not tell us which build this server is running, or whether other tools on it are affected."
  },
  noprop: {
    r: ["Check the property exists in this project's published models.",
        "Publish or re-publish the models that should carry it, then read again."],
    cannot: "The server reports only that this project does not carry the property. Whether another project under the same licence carries it is a separate question."
  },
  timeout: {
    r: ["Press Re-check to ask again.",
        "If it repeats on one connection only, that region may be unreachable from here.",
        "If several connections time out together, look at the network before the connectors."],
    cannot: "Nothing is recorded as a verdict from a call that did not answer. This establishes nothing about the connection, the account or the licence."
  },
  ratelimit: {
    r: ["Wait a moment and press Re-check — the client is already pacing itself and will recover.",
        "Narrow the sample or reduce how much is read at once."],
    cannot: "A rate limit is a statement about call volume, not about entitlement. Nothing here says the read would have failed."
  },
  allowlist: {
    r: ["Republish this page with the blueprint-design skill, declaring its tools.",
        "Connecting a connector and authorising its tools for an artifact are two separate steps — the first is done."],
    cannot: "The connector is reachable. This says nothing about what it would return once its tools are authorised here."
  },
  nobridge: {
    r: ["Open this artifact inside Cowork.",
        "There is nothing to fall back to — every figure is read live."],
    cannot: "Outside the host there is no connector to ask, so no statement about any connection can be made at all."
  },
  notool: {
    r: ["Pick a server whose build carries the tool.",
        "Or wait for this region to be upgraded."],
    cannot: "The connection is healthy. A missing tool on one instance says nothing about your licences or your rights."
  },
  mopdisabled: {
    r: ["A project administrator ticks Project info, Extended API access, Enable API access to object properties — then read again.",
        "The scope is PER PROJECT despite the server's wording; another project on the same licence may already have it on."],
    cannot: "The server names the licence, but the setting is on the project. This message cannot tell you which other projects are switched on."
  },
  noextraction: {
    r: ["Wait for the project's extraction to finish, then read again.",
        "Check in Revizto that the models have been published."],
    cannot: "Extraction not finished is not the same as switched off, and this message does not distinguish how much of the project is already extracted."
  },
  badbody: {
    r: ["Retry — the connection stays usable and is not blacklisted.",
        "If it persists, send Revizto the build stamp shown under About."],
    cannot: "The call succeeded and the body was unreadable, so nothing about the data itself was learned."
  },
  error: {
    r: ["Reload to retry.",
        "Open the Connections panel and press Re-check.",
        "If it persists on one connection only, try another server."],
    cannot: "This message did not match any known Revizto refusal, so its cause has not been established. It is quoted above exactly as received rather than interpreted."
  },
  noconn: {
    r: ["Add the Revizto MCP Server connector in Claude, Settings, Connectors.",
        "Open the Connections panel and dedicate it.",
        "If it is already connected, its tools may not be authorised for this artifact yet — republish it with the blueprint-design skill, declaring its tools."],
    cannot: "With no connection there is nothing to ask, so nothing about your Revizto estate can be stated."
  },
  nolic: {
    r: ["Check you signed in with the right Revizto account.",
        "Open the Connections panel — each account is listed there with Revizto's own explanation.",
        "Check this is the right regional connection."],
    cannot: "The connection answered. Whether licences exist on another regional instance cannot be determined from this one."
  },
  noconsent: {
    r: ["Accept the Terms for this connection.",
        "Acceptance is per connection, because each Revizto MCP server is a separate environment and possibly a different organisation account."],
    cannot: "Nothing has been read, so nothing about this connection has been learned."
  }
};
function provenanceHtml(kind, raw, ctx) {
  var k = (kind && kind.k) || "error";
  var rem = REMEDIES[k] || REMEDIES.error;
  var c = CORE();
  if (k === "nobridge" && c && c.HOSTCFG && c.HOSTCFG.fallback) rem = { r: [rem.r[0], c.HOSTCFG.fallback], cannot: rem.cannot };
  var det = c ? c.isDeterministic(kind) : false;
  var local = !!(kind && kind.local);
  var out = '<div class="conn-prov">';
  if (raw && String(raw).trim()) {
    out += '<div class="conn-prov-h">' + (local
      ? (cesc(chromeHost().appName || "This build") + " stopped the call and said, verbatim:")
      : "The Revizto MCP server answered, verbatim:") + '</div>' +
      '<pre class="conn-quote">' + cesc(String(raw).trim()) + '</pre>';
  } else {
    out += '<div class="conn-prov-h">No server message: ' + (local
      ? "this call was refused by this build before it reached the wire."
      : "nothing was contacted, so there is no server response to quote.") + '</div>';
  }
  out += '<div class="conn-prov-h">What can be done, in order of likelihood:</div><ul>' +
    rem.r.map(function (x) { return "<li>" + cesc(x) + "</li>"; }).join("") + "</ul>";
  out += '<div class="conn-unknown"><b>What this does not establish:</b> ' + cesc(rem.cannot) +
    (det ? " This refusal is deterministic, so it is recorded as state."
         : " This is not a deterministic refusal, so nothing is recorded as a verdict and it will be asked again.") +
    (ctx && ctx.where ? " Context: " + cesc(ctx.where) + "." : "") +
    '</div></div>';
  return out;
}
function renderFailure(err, ctx) {
  var c = CORE(); if (!c) return null;
  var kind = (err && err.k) ? err : c.classifyFailure(err);
  var raw = (err && (err.mcpMsg || (err.message !== kind.t ? err.message : ""))) || "";
  var cls = c.isDeterministic(kind) ? "err" : "warn";
  connMsg(cls, "<b>" + cesc(kind.t) + "</b> — " + failHtml(kind.d) + provenanceHtml(kind, raw, ctx));
  return kind;
}
function reportConn(st) {
  var c = CORE(); if (!c) return;
  var k = st && st.kind;
  if (!k) { connMsg("info", "Not checked yet. Nothing has been contacted, so nothing is known about this connection."); return; }
  var det = c.isDeterministic(k);
  connMsg(st.state === "ready" ? "ok" : (det ? "err" : "warn"),
    "<b>" + cesc(k.t) + "</b> — " + failHtml(k.d) +
    '<div class="conn-unknown"><b>' + cesc(c.connLabel(st.prefix)) + "</b> · " +
    cesc(c.CONN_STATE_LABEL[st.state] || st.state) + " · " +
    (det ? "deterministic — recorded as state" : "probe did not answer — not a verdict") + "</div>" +
    provenanceHtml(k, (k && k.raw) || "", { where: "probing " + c.connLabel(st.prefix) }));
}
var TIER_GLYPH = { ok: "✓", warn: "!", bad: "×", "": "?" };
function tierGlyph(tier) { return TIER_GLYPH[tier || ""] || "?"; }
function renderConnHealth() {
  var c = CORE(); if (!c) return;
  ensureChromeStyles();
  var live = c.hasBridge();
  var card = domEl("connCard");
  if (card) {
    card.setAttribute("data-conn-bridge", live ? "1" : "0");
    if (chromeHost().hideWhenNoBridge) card.hidden = !live;
  }
  var btn = domEl("connBtn"), txt = domEl("connBtnTxt"), dot = domEl("connDot"), info = domEl("connI");
  var all = c.allConnectors(), n = all.length;
  var s = c.state();
  if (!n) {
    if (txt) txt.textContent = "No connection";
    if (dot) { dot.className = "cdot"; dot.setAttribute("role", "img"); dot.setAttribute("aria-label", "No Revizto MCP connection is configured"); }
    if (btn) {
      btn.setAttribute("aria-label", "Revizto MCP connections — none configured. Opens the connections panel.");
      btn.title = "No Revizto MCP connection is configured in this build. Open the Connections panel to add one by connector id.";
    }
    if (info) info.setAttribute("data-proof-def", "No Revizto MCP connection is configured in this build. Open the Connections panel to add one by connector id.");
    renderPacePill();
    return;
  }
  var st = s.connState[s.dedconn] || null;
  var tier = c.connTier(st);
  var label = s.dedconn ? (c.connLabel(s.dedconn) || "Choose a server") : "Choose a server";
  var stateLabel = (st && c.CONN_STATE_LABEL[st.state]) || c.CONN_STATE_LABEL.unchecked;
  if (txt) txt.textContent = label;
  if (dot) {
    dot.className = "cdot " + tier;
    dot.setAttribute("role", "img");
    dot.setAttribute("aria-label", label + " — " + stateLabel);
    dot.setAttribute("data-glyph", tierGlyph(tier));
  }
  var ready = 0;
  all.forEach(function (x) { var e = s.connState[x.prefix]; if (e && e.state === "ready") ready++; });
  var long = "Step 1 of three: MCP Server, then Licence, then Project. Each Revizto MCP server is its own " +
    "connection and " + (chromeHost().appName || "this build") + " reads from exactly ONE of them — every licence and project " +
    "you see comes from it, nothing is merged across servers and nothing is auto-selected. Currently reading from: " +
    label + " (" + stateLabel + "). " + ready + " of " + n + " configured servers are ready. " +
    (live ? "" : "This page is not running inside Cowork, so no connector can be reached from here. ") +
    "Click to switch server, re-check, or add one.";
  if (btn) {
    btn.title = long;
    btn.setAttribute("aria-label", "Revizto MCP server: " + label + ", " + stateLabel + ". Opens the connections panel.");
    if (!btn.classList.contains("conn-ctl")) btn.classList.add("conn-ctl");
  }
  if (info) info.setAttribute("data-proof-def", long);
  renderPacePill();
}
function renderPacePill() {
  var c = CORE(); if (!c) return "";
  var pp = domEl("pacePill");
  var ps = c.mcpPacingState();
  var text = "";
  if (ps.cooldownMs > 0) {
    text = "Rate-limited — pacing " + ps.conc + "/" + ps.max + " concurrent, " +
      Math.ceil(ps.cooldownMs / 1000) + "s cooldown" +
      (ps.queued ? ", " + ps.queued + " call" + (ps.queued === 1 ? "" : "s") + " waiting" : "");
  } else if (ps.conc < ps.max) {
    text = "Pacing " + ps.conc + "/" + ps.max + " concurrent after a rate limit" +
      (ps.queued ? ", " + ps.queued + " waiting" : "");
  }
  if (ps.orphaned) {
    text += (text ? "; " : "") + ps.orphaned + " earlier call" + (ps.orphaned === 1 ? "" : "s") +
      " still unanswered — not re-sent";
  }
  if (pp) {
    if (pp.textContent !== text) pp.textContent = text;
    pp.hidden = !text;
    pp.setAttribute("role", "status");
    pp.setAttribute("aria-live", "polite");
  }
  return text;
}
var _paceTimer = null;
function startPacePolling(ms) {
  if (_paceTimer || typeof setInterval !== "function") return false;
  _paceTimer = setInterval(function () {
    var c = CORE(); if (!c) return;
    var ps = c.mcpPacingState();
    renderPacePill();
    if (!ps.queued && !ps.inflight && !ps.orphaned && ps.cooldownMs <= 0 && ps.conc >= ps.max) stopPacePolling();
  }, ms || 1000);
  return true;
}
function stopPacePolling() {
  if (_paceTimer) { clearInterval(_paceTimer); _paceTimer = null; }
  renderPacePill();
  return true;
}
function connMissingTools(pfx) {
  var c = CORE(); if (!c) return [];
  var want = chromeHost().tools || [];
  if (!want.length) return [];
  return want.filter(function (t) { return !c.connHas(t, pfx); });
}
function _connGroupAccounts(list, fallbackMsg) {
  var by = {}, order = [];
  (list || []).forEach(function (g) {
    var m = g.message || g.cause || fallbackMsg;
    if (!by[m]) { by[m] = []; order.push(m); }
    by[m].push(g.title);
  });
  return order.map(function (m) { return "<br>" + cesc(by[m].join(", ")) + " — " + cesc(m); }).join("");
}
var _connDiscOpen = new Set();   
function connDisclosureHtml(st, pfx) {
  if (!st) return "";
  var skip = st.licSkipped || [], gatedList = st.gatedList || [];
  var refused = skip.filter(function (g) { return g.det; });
  var noAnswer = skip.filter(function (g) { return !g.det; });
  var nGat = gatedList.length;
  if (!refused.length && !noAnswer.length && !nGat) return "";
  var tot = st.accounts || (refused.length + noAnswer.length + nGat);
  var sum = [];
  if (nGat) sum.push(nGat + " of " + tot + " account" + (tot === 1 ? "" : "s") + " unavailable");
  if (refused.length) sum.push(refused.length + " refused the read");
  if (noAnswer.length) sum.push(noAnswer.length + " did not answer");
  var body = [];
  if (refused.length) {
    body.push("<p><b>" + refused.length + " account" + (refused.length === 1 ? "" : "s") +
      " refused the licence read.</b>" + _connGroupAccounts(refused, "The Revizto MCP refused this account.") + "</p>");
  }
  if (noAnswer.length) {
    body.push("<p><b>" + noAnswer.length + " account" + (noAnswer.length === 1 ? "" : "s") +
      " did not answer.</b>" + _connGroupAccounts(noAnswer, "The probe did not complete — this is not a verdict about the account.") +
      " Press Re-check to ask again. Nothing has been recorded against " + (noAnswer.length === 1 ? "it" : "them") + ".</p>");
  }
  if (nGat) {
    body.push("<p><b>" + nGat + " of " + tot + " account" + (tot === 1 ? "" : "s") + " on this server " +
      (nGat === 1 ? "is" : "are") + " not available through the MCP.</b>" +
      _connGroupAccounts(gatedList, "This account is not available through the MCP server.") + "</p>");
  }
  var hid = refused.length + noAnswer.length + nGat;
  body.push("<p>Licence" + (hid === 1 ? "" : "s") + " held by " + (hid === 1 ? "that account" : "those accounts") + " " +
    (hid === 1 ? "is" : "are") + " not shown for this server." + (st.availMsg ? " " + cesc(st.availMsg) : "") + "</p>");
  var open = _connDiscOpen.has(pfx);
  return '<details class="cdisc" data-pfx="' + cesc(pfx) + '"' + (open ? " open" : "") + ">" +
    "<summary>" + cesc(sum.join(" · ")) + "</summary>" +
    '<div class="cdisc-body">' + body.join("") + "</div></details>";
}
function connRowHtml(cfg) {
  var c = CORE();
  var s = c.state();
  var pfx = cfg.prefix;
  var st = s.connState[pfx] || null;
  var state = (st && st.state) || "";
  var sel = (pfx === s.dedconn);
  var can = !state || state === "unchecked" || !!c.CONN_SELECTABLE[state];
  var cls = "crow" + (sel ? " sel" : "") + (can ? " pick" : " off");
  var bits = [];
  var env = (st && st.env) ? st.env : (cfg.env === "stage" ? "stage" : "");
  if (env && env !== "production") bits.push(cesc(env));
  var mix = c.connRegionMix(pfx), home = c.connHomeRegion(pfx);
  var labelCarriesRegion = !c.connHostNames()[pfx] && !!home;
  var srvRegion = home || (mix.length === 1 ? mix[0].region : "");
  if (srvRegion && !labelCarriesRegion) bits.push(cesc(c.regionName(srvRegion)));
  var odd = srvRegion ? mix.filter(function (x) { return x.region !== srvRegion; }).reduce(function (a, b) { return a + b.n; }, 0) : 0;
  var seen = s.connSeen[pfx];
  var meta = bits.length ? bits.join(" · ") : "";
  if (!st || state === "unchecked") {
    meta = meta || (seen && seen.state
      ? ("last seen " + (c.CONN_STATE_LABEL[seen.state] || seen.state))
      : (c.CONN_STATE_LABEL.unchecked.toLowerCase()));
  }
  if (!c.tcsAccepted(pfx)) meta = (meta ? meta + " · " : "") + "terms not accepted — not contacted";
  var cnt = (st && state === "ready") ? (st.licCount + " licence" + (st.licCount === 1 ? "" : "s")) : "";
  var reason = "";
  if (state && state !== "ready") {
    reason = (c.CONN_STATE_LABEL[state] || state);
    if (st && st.kind && st.kind.d) reason += " — " + st.kind.d;
    else if (state === "empty") reason += " — you are signed in, but this instance shows no licences for your account.";
    else if (state === "unchecked") reason += " — nothing has been contacted, so nothing is known about it yet.";
    else if (state === "reauth") reason += " — this connection needs signing in again before it can be read.";
  }
  if (st && st.partial) {
    reason = (reason ? reason + " " : "") + st.partial + " of " + st.probedTried +
      " sampled licences are not readable by this connector.";
  }
  if (st && st.unknownReadability) {
    reason = (reason ? reason + " " : "") +
      "The readability sample did not answer, so whether its licences can be read has not been established — it is re-checked rather than greyed out.";
  }
  if (odd) {
    reason = (reason ? reason + " " : "") + odd + " licence" + (odd === 1 ? "" : "s") +
      " report a different region in the API than the server that serves them — known Revizto metadata " +
      "inconsistency on the oldest licence records, not a data-residency statement.";
  }
  var badges = "";
  if (cfg.env === "stage") badges += ' <span class="cbadge">private stage</span>';
  if (!c.connInstalled(pfx)) {
    badges += ' <span class="cbadge warnb">not installed in this host</span>';
  } else {
    var gaps = connMissingTools(pfx);
    if (gaps.length) {
      badges += ' <span class="cbadge warnb">' + gaps.length + " of " + (chromeHost().tools || []).length +
        " tools not on this build</span>";
      reason = (reason ? reason + " " : "") + "This server's MCP build does not expose " +
        gaps.slice(0, 4).map(cesc).join(", ") + (gaps.length > 4 ? " and " + (gaps.length - 4) + " more" : "") +
        ". The connection itself is healthy.";
    }
  }
  if (sel) badges += ' <span class="cdedi">Dedicated</span>';
  var tier = c.connTier(st);
  return '<div class="cgroup' + (sel ? " sel" : "") + (can ? "" : " off") + '" data-pfx="' + cesc(pfx) + '">' +
    '<label class="' + cls + '" title="' + cesc(pfx) + '">' +
    '<input type="radio" name="cpick" value="' + cesc(pfx) + '"' + (sel ? " checked" : "") + (can ? "" : " disabled") +
      ' aria-label="' + cesc(c.connLabel(pfx) + " — " + (c.CONN_STATE_LABEL[state || "unchecked"] || state)) + '">' +
    '<span class="cglyph ' + tier + '" aria-hidden="true">' + tierGlyph(tier) + "</span>" +
    '<span class="cmain"><span class="cttl">' + cesc(c.connLabel(pfx)) + badges + "</span>" +
    '<span class="cmeta">' + meta + "</span>" +
    (reason ? '<span class="creason">' + failHtml(reason) + "</span>" : "") +
    "</span>" +
    (cnt ? '<span class="ccount">' + cnt + "</span>" : "") +
    "</label>" + connDisclosureHtml(st, pfx) + "</div>";
}
function connAddHtml() {
  return '<div class="cpanel-add">' +
    '<input data-conn-add="input" type="text" placeholder="add connector id / mcp__…__" ' +
    'aria-label="Add a Revizto MCP connection by connector id">' +
    '<button class="btn conn-ctl" data-conn-add="btn" type="button">Add</button>' +
    '<span data-conn-add="msg" role="status" aria-live="polite"></span></div>';
}
function connPanelHtml() {
  var c = CORE(); if (!c) return "";
  var all = c.allConnectors();
  if (!all.length) {
    return '<div class="confirm-h">Revizto MCP servers</div>' +
      '<div class="confirm-sum">No connection is configured in this build. Add one by connector id — you can find it in Cowork under the Revizto MCP connector. A connection added here is remembered on this device, but its tools only return data once they have been authorised for this artifact (re-create it through the install skill).</div>' +
      connAddHtml() +
      '<div class="confirm-actions"><button class="btn conn-ctl" type="button" data-conn-panel="close">Close</button></div>';
  }
  var rows = c.connOrder().map(connRowHtml).join("");
  var s = c.state();
  return '<div class="confirm-h">Revizto MCP servers</div>' +
    '<div class="confirm-sum">Each Revizto MCP server is its own connection. ' + cesc(chromeHost().appName || "This build") +
    ' reads from <b>one server at a time</b> — every licence and project you see comes from it, and nothing is merged ' +
    'across servers. Names are the ones you gave the connectors in Claude. Your choice is remembered and <b>is never ' +
    'changed for you</b>. Greyed servers cannot be selected; the reason is shown against each.</div>' +
    '<div class="connpanel"' + (domId("connPanelList") ? ' id="' + cesc(domId("connPanelList")) + '"' : "") +
    ' data-conn-panel="list" role="radiogroup" ' +
    'aria-label="Choose the Revizto MCP server to read from">' + rows + "</div>" +
    (s.probedAt
      ? '<div class="cmeta" data-conn-panel="stamp">Last checked ' + cesc(new Date(s.probedAt).toLocaleTimeString()) +
        ". Servers other than the dedicated one are re-checked only while this panel is open.</div>"
      : '<div class="cmeta" data-conn-panel="stamp">Not checked yet this session. Press Re-check all to contact every consented server.</div>') +
    connAddHtml() +
    '<div class="confirm-actions"><button class="btn conn-ctl" type="button" data-conn-panel="recheck">Re-check all</button>' +
    '<button class="btn pri conn-ctl" type="button" data-conn-panel="close">Done</button></div>';
}
function _connDiscWire() {
  var card = domEl("modalCard"); if (!card) return;
  Array.prototype.forEach.call(card.querySelectorAll("details.cdisc"), function (d) {
    d.addEventListener("toggle", function () {
      var p = d.getAttribute("data-pfx") || "";
      if (d.open) _connDiscOpen.add(p); else _connDiscOpen.delete(p);
    });
  });
  try {
    var g = card.querySelector(".cgroup.sel");
    if (g && g.scrollIntoView) g.scrollIntoView({ block: "nearest" });
  } catch (e) {}
}
async function openConnPanel() {
  var c = CORE(); if (!c) return null;
  var m = modalOpen(connPanelHtml());
  if (!m) return null;
  _connPanelOpen = true;
  function card() { return domEl("modalCard"); }
  function wire() {
    var k = card(); if (!k) return;
    var cl = k.querySelector('[data-conn-panel="close"]');
    if (cl) cl.onclick = function () { _connPanelOpen = false; _connDiscOpen.clear(); closeConfirm(); };
    var rc = k.querySelector('[data-conn-panel="recheck"]');
    if (rc) rc.onclick = async function () {
      if (rc._b) return;
      rc._b = true; rc.textContent = "Re-checking…"; rc.setAttribute("aria-busy", "true");
      c.prjExtrasReset(); c.connGoneReset();   
      var sw = await chromeProbeAll();
      if (sw && /^(current-ok|auto-ready|auto-selectable)$/.test(sw.outcome) && typeof c.projectsRecheck === "function") c.projectsRecheck();
      if (!_connPanelOpen) return;
      repaint();
    };
    var ab = k.querySelector('[data-conn-add="btn"]'),
        ai = k.querySelector('[data-conn-add="input"]'),
        am = k.querySelector('[data-conn-add="msg"]');
    if (ab && ai) ab.onclick = function () {
      var r = c.addUserConn(ai.value);
      if (am) {
        am.className = r.ok ? "cmeta" : "creason";
        am.textContent = r.ok ? "Added — dedicate it to accept its terms and check it." : (r.err || "");
      }
      if (r.ok) { ai.value = ""; if (_connPanelOpen) repaint(); }
    };
    if (ai) ai.addEventListener("keydown", function (e) { if (e.key === "Enter" && ab) ab.click(); });
    Array.prototype.forEach.call(k.querySelectorAll('input[name="cpick"]'), function (r) {
      r.onchange = function () {
        if (!r.checked) return;
        var p = r.value;
        if (p === c.state().dedconn) return;
        var res = chromeDedicate(p);
        if (res && res.ok) { _connPanelOpen = false; if (!res.consentRequired) closeConfirm(); }
        else { _connPanelOpen = false; }
      };
    });
    _connDiscWire();
  }
  function repaint() {
    var mod = domEl("modalRoot"), k = card();
    if (!mod || mod.hidden || !k) return;
    if (!_connPanelOpen || !k.querySelector('[data-conn-panel="list"],[data-conn-add="input"]')) return;
    k.innerHTML = connPanelHtml();
    wire();
    renderConnHealth();
    try { var f = modalFocusable(); if (f.length) f[0].focus({ preventScroll: true }); } catch (e) {}
  }
  wire();
  m.onclick = function (e) { if (e.target === m) { _connPanelOpen = false; closeConfirm(); } };
  var s = c.state();
  if (!s.probedAt || Date.now() - s.probedAt > c.SWEEP_STALE_MS) {
    await chromeProbeAll();
    if (_connPanelOpen) repaint();
  }
  return m;
}
function wireConnButton() {
  var btn = domEl("connBtn"); if (!btn) return false;
  btn.onclick = function () { openConnPanel(); };
  if (!btn.getAttribute("aria-haspopup")) btn.setAttribute("aria-haspopup", "dialog");
  if (!btn.classList.contains("conn-ctl")) btn.classList.add("conn-ctl");
  return true;
}
async function chromeProbeAll() {
  var c = CORE(); if (!c) return null;
  var res = await c.probeConnections();
  renderConnHealth();
  var o = res && res.outcome;
  if (o === "noconsent") {                                        
    connMsg("warn", "<b>Nothing has been contacted.</b> Accept the Terms for a connection before it is contacted — acceptance is per connection. " +
      cesc(String(res.total)) + " server" + (res.total === 1 ? " is" : "s are") + " configured and none has been consented.");
  } else if (o === "superseded") {                                 
    return res;
  } else if (o === "current-ok") {                                 
    connMsg("ok", "<b>" + cesc(c.connLabel(res.prefix)) + "</b> — " + cesc(c.CONN_STATE_LABEL[res.state.state] || res.state.state) +
      ". " + res.ready + " of " + res.total + " configured server" + (res.total === 1 ? "" : "s") + " ready; " +
      res.contacted + " contacted.");
  } else if (o === "current-blocked") {                            
    reportConn(res.state);
  } else if (o === "auto-ready" || o === "auto-selectable") {      
    connMsg(o === "auto-ready" ? "ok" : "warn",
      "<b>No server was dedicated, so " + cesc(c.connLabel(res.prefix)) + " was selected</b> — " +
      cesc(c.CONN_STATE_LABEL[res.state.state] || res.state.state) +
      ". This is announced rather than silent; open the Connections panel to choose a different one.");
  } else if (o === "none-selectable") {                            
    reportConn(res.state);
  } else if (o === "none-answered") {                              
    connMsg("warn", "<b>No configured server answered.</b> " + res.contacted + " of " + res.total +
      " were contacted and none returned a classifiable response, so nothing has been established about any of them. Press Re-check all to ask again." +
      provenanceHtml({ k: "timeout" }, "", { where: "a full connection sweep" }));
  } else {
    connMsg("info", "The connection sweep returned an outcome this build does not render: " + cesc(String(o)) +
      ". That is a gap in this build, not a fault in your connection.");
  }
  renderPacePill();
  return res;
}
function chromeDedicate(pfx, opts) {
  var c = CORE(); if (!c) return null;
  var res = c.dedicate(pfx, opts);
  if (!res.ok) {
    if (res.reason === "job") showModalMsg(res.title || "Bulk update running", cesc(res.body || ""));
    else if (res.reason === "unknown") showModalMsg("Unknown connection", "That connector id is not configured in this build. Add it in the Connections panel first.");
    else showModalMsg("Connection not changed", cesc(String(res.reason || "refused")));
    return res;
  }
  if (res.unchanged) return res;               
  renderConnHealth();
  resetPickers();
  if (res.consentRequired) {                   
    connMsg("warn", "<b>Terms acceptance required for this connection.</b> Nothing has been read. Acceptance is per connection, because each Revizto MCP server is a separate environment and possibly a different organisation account.");
    openTcs(true);
    return res;
  }
  connMsg("info", "Reading licences from " + cesc(c.connLabel(pfx)) + "…");
  setTimeout(function () { renderLicencePicker(); renderConnHealth(); }, 0);
  return res;
}
function licOptionHtml(l, selectedUuid) {
  var c = CORE();
  var s = c.licStateLabel(l);
  return "<option value='" + cesc(l.uuid) + "'" + (l.uuid === selectedUuid ? " selected" : "") +
    (s.sel ? "" : " disabled") + ">" + cesc(l.name || l.uuid) + (s.note ? cesc(" — " + s.note) : "") + "</option>";
}
function licGroupHtml(label, items, selectedUuid) {
  if (!items.length) return "";
  return "<optgroup label='" + cesc(label) + "'>" +
    items.map(function (l) { return licOptionHtml(l, selectedUuid); }).join("") + "</optgroup>";
}
function renderLicencePicker() {
  var c = CORE(); if (!c) return;
  var el = domEl("selLic"); if (!el) return;
  var wrap = domEl("licWrap");
  var s = c.state();
  var lics = s.licences || [];
  var st = s.connState[s.dedconn] || null;
  if (!lics.length) {
    el.innerHTML = "<option value=''>—</option>";
    el.disabled = true;
    if (wrap) wrap.hidden = false;   
    if (s.discErr) renderFailure(s.discErr, { where: "reading licences from " + c.connLabel(s.dedconn) });
    else if (st && st.kind) reportConn(st);
    return;
  }
  var d = chromeDoc();
  if (d && d.activeElement === el) {
    el.onblur = function () { el.onblur = null; renderLicencePicker(); };
    return;
  }
  var ready = [], checking = [], blocked = [];
  lics.forEach(function (l) {
    var g = c.licStateLabel(l).grp;
    (g === "ready" ? ready : g === "blocked" ? blocked : checking).push(l);
  });
  var byName = function (a) {
    return a.slice().sort(function (x, y) { return String(x.name || "").localeCompare(String(y.name || "")); });
  };
  el.innerHTML = "<option value=''>Choose a licence…</option>" +
    licGroupHtml("Readable", byName(ready), s.licence) +
    licGroupHtml("Checking…", byName(checking), s.licence) +
    licGroupHtml("Not readable via the MCP Server", byName(blocked), s.licence);
  el.disabled = false;
  if (!el.getAttribute("aria-label")) el.setAttribute("aria-label", "Revizto licence to read from");
  if (wrap) wrap.hidden = false;
  el.onmousedown = el.onfocus = function () { try { c.licPrioritiseVisible(); } catch (e) {} };
  el.onchange = function () { chromeSetLicence(el.value); };
  if (blocked.length || checking.length) {
    connMsg(blocked.length && !ready.length ? "warn" : "info",
      "<b>" + ready.length + " of " + lics.length + " licence" + (lics.length === 1 ? "" : "s") + " readable</b>" +
      (checking.length ? " · " + checking.length + " still being checked" : "") +
      (blocked.length ? " · " + blocked.length + " not readable through this server, each listed with its verified reason" : "") +
      ". Blocked licences stay visible so the whole estate is accounted for.");
  }
  if (st && st.state === "restricted" && st.kind) reportConn(st);
  c.licPrioritiseVisible();
  var p = c.ensureProjectsForSelectedLicence();
  if (p && p.then) p.then(function (r) { renderProjectPicker(r); });
}
function chromeSetLicence(uuid) {
  var c = CORE(); if (!c) return;
  var job = chromeHost().hooks && chromeHost().hooks.jobActive;
  if (typeof job === "function" && job()) {
    showModalMsg("Bulk update running", "A bulk update is running. Pause or stop it before switching licence.");
    var el = domEl("selLic"); if (el) el.value = c.state().licence;
    return;
  }
  c.setLicence(uuid);
  resetProjectPicker();
  renderLicencePicker();
  connMsg("info", "Reading projects…");
  var p = c.loadProjects(uuid);
  if (p && p.then) p.then(function (r) { renderProjectPicker(r); });
}
function chromeRecheckLicences() {
  var c = CORE(); if (!c) return;
  c.licResetVerification();
  renderLicencePicker();
  connMsg("info", "Re-checking which licences are readable. Verdicts already established this session have been discarded; nothing is being guessed.");
}
var _lastProjLoad = null;
function projOptionHtml(p, selectedUuid) {
  var c = CORE();
  var tag = c.prjTag(p);
  var no3d = (p.has3d === false) ? " · no 3D" : "";
  return "<option value='" + cesc(p.uuid) + "'" + (p.uuid === selectedUuid ? " selected" : "") + ">" +
    cesc(p.title || p.name || p.uuid) + (tag ? " · " + tag : "") + no3d + "</option>";
}
function resetProjectPicker() {
  var el = domEl("selProj");
  if (el) { el.innerHTML = "<option value=''>—</option>"; el.disabled = true; }
  var lb = domEl("prjArchLbl"); if (lb) lb.hidden = true;
  var tr = domEl("prjTrunc"); if (tr) { tr.hidden = true; tr.textContent = ""; }
  _lastProjLoad = null;
}
function resetPickers() {
  var el = domEl("selLic");
  if (el) { el.innerHTML = "<option value=''>—</option>"; el.disabled = true; }
  resetProjectPicker();
}
function prjEmptyCopy(o) {
  o = o || {}; var n = function (x) { return Number(x).toLocaleString(); };
  var u = o.unreadable | 0, a = o.archived | 0, cap = !!o.capped, notes = [];
  if (a) notes.push(n(a) + " archived or frozen project" + (a === 1 ? "" : "s") + " — tick Include archived to select one.");
  if (u) notes.push(n(u) + " project" + (u === 1 ? "" : "s") + " in this licence can’t be read — the Revizto MCP server’s data for " + (u === 1 ? "it" : "them") + " fails its own format check (a server fault, not your access).");
  if (cap) notes.push("Not every project in this licence could be checked: the Revizto MCP server’s data fails its own format check on many of them, so the rest were not checked (a server fault, not your access).");
  var what = a ? "No active projects" : ((u || cap) ? "No readable projects" : "No projects");
  return { label: a ? "No active projects — tick Include archived" : (cap ? "No readable projects found before the limit" : (u ? "No readable projects" : "No projects in this licence")),
    head: what + (cap ? " found before the check limit" : " in this licence"), notes: notes };
}
function renderProjectPicker(loadResult) {
  var c = CORE(); if (!c) return;
  if (loadResult && loadResult.err) { renderFailure(loadResult.err, { where: "reading projects" }); return; }
  if (loadResult) _lastProjLoad = loadResult;
  var el = domEl("selProj"); if (!el) return;
  var s = c.state();
  var vis = c.projVisible(), arch = c.projArchivedCount(), all = s.projects || [];
  var unread = (_lastProjLoad && _lastProjLoad.unreadable) || s.projectsUnreadable || 0;
  var unreadNote = unread ? (unread + " project" + (unread === 1 ? "" : "s") + " in this licence can’t be read — the Revizto MCP server’s data for " + (unread === 1 ? "it" : "them") + " fails its own format check (a server fault, not your access)") : "";
  var capped = !!((_lastProjLoad && _lastProjLoad.isolationCapped) || s.projectsIsolationCapped);
  if (!all.length || !vis.length) {
    var ec = prjEmptyCopy({ unreadable: unread, capped: capped, archived: all.length ? arch : 0 });
    el.innerHTML = "<option value=''>" + cesc(ec.label) + "</option>";
    el.disabled = true;
    if (ec.notes.length) connMsg("warn", "<b>" + cesc(ec.head) + ".</b> " + cesc(ec.notes.join(" ")));
    renderArchivedToggle(arch);
    renderTruncation();
    return;
  }
  var d = chromeDoc();
  if (d && d.activeElement === el) { el.onblur = function () { el.onblur = null; renderProjectPicker(); }; return; }
  el.innerHTML = "<option value=''>Choose a project…</option>" +
    vis.slice().sort(function (a, b) { return String(a.title || "").localeCompare(String(b.title || "")); })
      .map(function (p) { return projOptionHtml(p, s.project); }).join("");
  el.disabled = false;
  if (!el.getAttribute("aria-label")) el.setAttribute("aria-label", "Revizto project to read");
  el.onchange = function () { c.setProject(el.value); renderTruncation(); };
  renderArchivedToggle(arch);
  renderTruncation();
  var n3d = vis.filter(function (p) { return p.has3d !== false; }).length;
  connMsg("ok", vis.length + " active project" + (vis.length === 1 ? "" : "s") +
    (n3d !== vis.length ? " · " + n3d + " with 3D models" : "") +
    (arch ? " · " + arch + " archived or frozen, hidden" : "") +
    ((_lastProjLoad && _lastProjLoad.pages > 1) ? " · " + _lastProjLoad.pages + " pages read" : "") +
    (unread ? " · " + cesc(unreadNote) : "") +
    ". Choose one.");
}
function renderArchivedToggle(arch) {
  var c = CORE(); if (!c) return;
  var tg = domEl("prjArchTgl"), lb = domEl("prjArchLbl");
  var s = c.state();
  if (tg) {
    tg.checked = !!s.showArchived;
    if (!tg.getAttribute("aria-label")) tg.setAttribute("aria-label", "Include archived and frozen projects in the project list");
    tg.onchange = function () { chromeSetShowArchived(tg.checked); };
  }
  if (lb) {
    lb.hidden = !arch;
    var sp = lb.querySelector("span") || lb;
    sp.textContent = "Include archived (" + arch + ")";
  }
}
function chromeSetShowArchived(v) {
  var c = CORE(); if (!c) return null;
  var res = c.setShowArchived(v);
  var tg = domEl("prjArchTgl");
  if (res.refused) {
    if (tg) tg.checked = !v;
    showModalMsg(res.title || "Not changed", cesc(res.body || ""));
    return res;
  }
  renderProjectPicker();
  if (res.reselected) {
    connMsg("warn", "The selected project is no longer visible under this setting, so the selection moved to the most recently active active project. Nothing was read from the previous one.");
  }
  return res;
}
function renderTruncation() {
  var c = CORE(); if (!c) return "";
  var s = c.state();
  var tr = domEl("prjTrunc");
  var text = "";
  if (s.projectsIsolationCapped) {
    var held = (s.projects || []).length;
    text = "Not every project in this licence could be checked: the Revizto MCP server’s data fails its own format check on many of them, so " +
      (held ? held.toLocaleString() + " are listed and the rest were not checked" : "none could be read before the check limit") + ". This is a server fault, not your access.";
  } else if (s.projectsTruncated) {
    var exact = _lastProjLoad && _lastProjLoad.exactTotal && s.projectsTotal != null;
    text = exact
      ? ("Showing the first " + (s.projects || []).length.toLocaleString() + " of " +
         Number(s.projectsTotal).toLocaleString() + " projects on this licence. The rest are not in this list.")
      : ("Showing the first " + (s.projects || []).length.toLocaleString() +
         " projects on this licence. The server did not give a total this build can rely on, so whether more exist cannot be determined from here.");
  }
  if (tr) {
    tr.textContent = text;
    tr.hidden = !text;
    tr.setAttribute("role", "status");
  }
  return text;
}
function onLicenceStates() { renderLicencePicker(); }
function onProjectsLoaded(info) { renderProjectPicker(info); }
function onProjectsFailed(kind) { renderFailure(kind, { where: "reading projects" }); }
function connChromeInit(opts) {
  opts = opts || {};
  var c = CORE(); if (!c) return { ok: false, reason: "core-missing" };
  ensureChromeStyles();
  var missingTokens = auditDesignTokens();
  wireHostMeta();
  registerContractBanner();
  installTcsKeyTrap();
  wireConnButton();
  renderConnHealth();
  startPacePolling();
  var s = c.state();
  if (!c.hasBridge()) {
    renderFailure(c.localErr("nobridge", "No MCP bridge in this host"), { where: "at start-up" });
    return { ok: true, bridge: false, missingTokens: missingTokens, missingDom: missingDom() };
  }
  if (!s.dedconn) {
    renderFailure({ k: "noconn", t: c.noconnErr().t, d: c.noconnErr().d }, { where: "at start-up" });
    if (opts.openPanelWhenUndedicated !== false) openConnPanel();
    return { ok: true, bridge: true, dedicated: false, missingTokens: missingTokens, missingDom: missingDom() };
  }
  if (!c.tcsAccepted(s.dedconn)) {
    connMsg("warn", "<b>Accept the terms to load your live project data.</b> Nothing is shown until then — this build has no bundled or sample data to fall back on.");
    openTcs(true);
    return { ok: true, bridge: true, dedicated: true, consentRequired: true, missingTokens: missingTokens, missingDom: missingDom() };
  }
  connMsg("info", "Reading licences from " + cesc(c.connLabel(s.dedconn)) + "…");
  c.discoverLicences(c.state().seq).then(function (r) {
    renderConnHealth();
    if (r && r.err && !(r.licences || []).length) renderFailure(r.err, { where: "reading licences" });
    renderLicencePicker();
  }).catch(function (e) {
    renderFailure(e, { where: "reading licences at start-up" });
  });
  return { ok: true, bridge: true, dedicated: true, consentRequired: false, missingTokens: missingTokens, missingDom: missingDom() };
}
function connChromeRenderAll() {
  renderConnHealth();
  renderLicencePicker();
  renderProjectPicker();
  contractBanner();
}
var CONN_CHROME = Object.freeze({
  version: CONN_CHROME_VERSION,
  domId: domId, domEl: domEl, domElOptional: domElOptional, uid: uid, missingDom: missingDom, auditDesignTokens: auditDesignTokens,
  ensureChromeStyles: ensureChromeStyles, chromeInjectsShell: chromeInjectsShell, chromeLayered: chromeLayered, readHostMeta: readHostMeta, wireHostMeta: wireHostMeta,
  contractBanner: contractBanner, registerContractBanner: registerContractBanner,
  modalOpen: modalOpen, closeConfirm: closeConfirm, modalFocusable: modalFocusable, showModalMsg: showModalMsg,
  openTcs: openTcs, closeTcs: closeTcs, tcsAccept: tcsAccept, tcsPostAccept: tcsPostAccept,
  tcsRenderFoot: tcsRenderFoot, tcsFillCfgNote: tcsFillCfgNote, tcsFocusable: tcsFocusable,
  tcsInert: tcsInert, tcsFmtWhen: tcsFmtWhen, tcsParts: tcsParts, installTcsKeyTrap: installTcsKeyTrap,
  isGateOpen: function () { return TCS_GATE; },
  renderConnHealth: renderConnHealth, renderPacePill: renderPacePill,
  startPacePolling: startPacePolling, stopPacePolling: stopPacePolling, tierGlyph: tierGlyph,
  connPanelHtml: connPanelHtml, connAddHtml: connAddHtml, connRowHtml: connRowHtml,
  connDisclosureHtml: connDisclosureHtml, connMissingTools: connMissingTools,
  openConnPanel: openConnPanel, wireConnButton: wireConnButton,
  chromeProbeAll: chromeProbeAll, chromeDedicate: chromeDedicate,
  renderLicencePicker: renderLicencePicker, chromeSetLicence: chromeSetLicence,
  chromeRecheckLicences: chromeRecheckLicences,
  renderProjectPicker: renderProjectPicker, renderArchivedToggle: renderArchivedToggle,
  chromeSetShowArchived: chromeSetShowArchived, renderTruncation: renderTruncation,
  resetPickers: resetPickers, resetProjectPicker: resetProjectPicker,
  connMsg: connMsg, renderFailure: renderFailure, reportConn: reportConn,
  provenanceHtml: provenanceHtml, REMEDIES: REMEDIES, failHtml: failHtml,
  onLicenceStates: onLicenceStates, onProjectsLoaded: onProjectsLoaded, onProjectsFailed: onProjectsFailed,
  init: connChromeInit, renderAll: connChromeRenderAll
});
if (typeof globalThis !== "undefined") globalThis.CONN_CHROME = CONN_CHROME;
