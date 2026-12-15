const DS_ICONS = {
  "clash-hard": "Hard clash",
  "clash-clearance": "Clearance clash",
  "clash-tolerance": "Tolerance clash",
  "clash-above": "Directly above",
  "clash-below": "Directly below",
  "clash-self": "Duplicate",
  "clash-inside": "Inside",
  "clash-mixed": "Mixed clash types",
  "check": "Done",
  "warn": "Warning",
  "info": "Information",
  "clock": "Not run recently",
  "none": "None",
  "close": "Close",
  "caret-down": "Expand",
  "caret-right": "Collapse",
  "undo": "Undo",
  "redo": "Redo",
  "settings": "Settings"
};
const DS_ICON_FOR_CLASH = { "H": "clash-hard", "C": "clash-clearance", "T": "clash-tolerance", "A": "clash-above", "B": "clash-below", "I": "clash-inside", "SI": "clash-self", "MIX": "clash-mixed" };
const _dsIconWarned = {};
function dsIconEsc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
function icon(name, label) {
  if (!Object.prototype.hasOwnProperty.call(DS_ICONS, name)) {
    if (!_dsIconWarned[name]) {
      _dsIconWarned[name] = 1;
      try { console.warn("[design-standard] unknown icon: " + name); } catch (e) {}
    }
    return "";
  }
  const lbl = label === true ? DS_ICONS[name] : label;
  if (lbl === undefined || lbl === null || lbl === false || lbl === "")
    return '<span class="ico ico-' + name + '" aria-hidden="true"></span>';
  return '<span class="ico ico-' + name + '" role="img" aria-label="' + dsIconEsc(lbl) + '"></span>';
}
