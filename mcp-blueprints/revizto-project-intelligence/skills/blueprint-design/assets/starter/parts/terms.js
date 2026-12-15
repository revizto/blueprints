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
        '<span>@@AGREE_TEXT@@</span></label>' +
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
