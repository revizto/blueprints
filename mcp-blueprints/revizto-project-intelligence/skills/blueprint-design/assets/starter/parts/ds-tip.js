var TIP_SEL = "[data-proof-i],[data-tip]";
var _proofFloat = null, _activeIcon = null, _touchTip = false, _touchTipT = 0;
function _tipText(icon) {
  var d = icon.dataset || {};
  return d.proofDef != null ? d.proofDef : (d.tip != null ? d.tip : "");
}
function _tipIsControl(el) {
  return !!(el.closest && el.closest("button,a[href],input,select,textarea,summary,label")) &&
    !el.hasAttribute("data-proof-i");
}
function _ensureFloat() {
  if (_proofFloat) return _proofFloat;                 
  _proofFloat = document.getElementById("proofFloat");
  if (!_proofFloat) {
    _proofFloat = document.createElement("div");
    _proofFloat.id = "proofFloat";
    _proofFloat.setAttribute("role", "tooltip");
    _proofFloat.className = "proof-tip";
    _proofFloat.hidden = true;
    document.body.appendChild(_proofFloat);
  }
  return _proofFloat;
}
function _positionTip(icon) {
  var f = _proofFloat, M = 8, GAP = 8;
  var r = icon.getBoundingClientRect();
  var t = f.getBoundingClientRect();                   
  var top = r.top - t.height - GAP;                    
  if (top < M) top = r.bottom + GAP;                   
  var left = r.left + r.width / 2 - t.width / 2;       
  left = Math.max(M, Math.min(left, innerWidth - t.width - M));            
  if (top + t.height > innerHeight - M) top = Math.max(M, innerHeight - t.height - M); 
  f.style.left = left + "px"; f.style.top = top + "px";
}
function showTip(icon) {
  if (!icon || !icon.dataset) return;
  var f = _ensureFloat();
  if (_activeIcon && _activeIcon !== icon) {
    _activeIcon.setAttribute("aria-expanded", "false");
    _activeIcon.removeAttribute("aria-describedby");
  }
  f.textContent = _tipText(icon);
  icon.setAttribute("aria-describedby", "proofFloat");
  f.hidden = false;                                    
  _positionTip(icon);
  icon.setAttribute("aria-expanded", "true");
  _activeIcon = icon;
}
function hideTip() {
  if (_proofFloat) _proofFloat.hidden = true;
  if (_activeIcon) {
    _activeIcon.removeAttribute("aria-describedby");
    _activeIcon.setAttribute("aria-expanded", "false");
  }
  _activeIcon = null;
}
function _isOverTipOrIcon(node) {
  if (!node) return false;
  return (_activeIcon && _activeIcon.contains(node)) || (_proofFloat && _proofFloat.contains(node));
}
function _reflow() {
  if (!_activeIcon || !_proofFloat || _proofFloat.hidden) return;
  if (_activeIcon.isConnected === false) { hideTip(); return; }
  var r = _activeIcon.getBoundingClientRect();
  if (r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) { hideTip(); return; }
  _positionTip(_activeIcon);
}
function dsBuildLabel(b) {
  if (!b || !b.stamp) return "";
  return (b.version ? "v" + b.version + " · " : "") + "build " + b.stamp;
}
function dsFillBuild(doc, b) {
  if (!doc || !doc.querySelectorAll) return 0;
  var els = doc.querySelectorAll("[data-ds-build]"), lab = dsBuildLabel(b), i;
  for (i = 0; i < els.length; i++) { els[i].textContent = lab; els[i].hidden = !lab; }
  return els.length;
}
function dsTipInstall(doc, win) {
  if (!doc || typeof doc.addEventListener !== "function" || !win || typeof win.addEventListener !== "function") return false;
  if (doc.__dsTipInstalled) return false;
  doc.__dsTipInstalled = true;
  doc.addEventListener("touchstart", function () {
    _touchTip = true; clearTimeout(_touchTipT);
    _touchTipT = setTimeout(function () { _touchTip = false; }, 700);
  }, { passive: true, capture: true });
  doc.addEventListener("click", function (e) {
    if (_activeIcon && _activeIcon.isConnected === false) hideTip();                 
    var i = e.target.closest && e.target.closest(TIP_SEL);
    if (!i) return;
    if (_tipIsControl(i)) return;                                                   
    if (i.hasAttribute("data-proof-i")) { e.preventDefault(); e.stopPropagation(); } 
    var open = i.getAttribute("aria-expanded") === "true";
    if (open) hideTip(); else showTip(i);
  }, true);
  doc.addEventListener("mouseover", function (e) {
    if (_touchTip) return;
    var i = e.target.closest && e.target.closest(TIP_SEL); if (!i) return;
    if (i !== _activeIcon) showTip(i);
  });
  doc.addEventListener("mouseout", function (e) {
    if (!_activeIcon) return;
    var from = e.target.closest && e.target.closest(TIP_SEL);
    var overFloat = _proofFloat && _proofFloat.contains(e.target);
    if (!from && !overFloat) return;                   
    var to = e.relatedTarget; if (_isOverTipOrIcon(to)) return; 
    hideTip();
  });
  doc.addEventListener("focusin", function (e) {
    if (_touchTip) return;
    var i = e.target.closest && e.target.closest(TIP_SEL); if (!i) return;
    showTip(i);
  });
  doc.addEventListener("focusout", function (e) {
    var i = e.target.closest && e.target.closest(TIP_SEL); if (!i) return;
    var to = e.relatedTarget; if (_isOverTipOrIcon(to)) return;
    hideTip();
  });
  win.addEventListener("scroll", _reflow, true);
  win.addEventListener("resize", _reflow);
  doc.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    if (_proofFloat && !_proofFloat.hidden) { e.preventDefault(); e.stopImmediatePropagation(); hideTip(); return; }
  }, true);
  return true;
}
if (typeof document !== "undefined" && typeof window !== "undefined") {
  dsTipInstall(document, window);
  if (typeof BUILD !== "undefined") dsFillBuild(document, BUILD);
}
if (typeof module !== "undefined" && module.exports) {
  module.exports = { showTip: showTip, hideTip: hideTip, dsTipInstall: dsTipInstall,
    dsBuildLabel: dsBuildLabel, dsFillBuild: dsFillBuild, TIP_SEL: TIP_SEL };
}
