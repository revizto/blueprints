const tcsEsc = esc;
const S = (function () {
  const conn = {projectTitle:"", projectHas3d:null, readAt:null,
                projectsFor:"", projectsFailedFor:""};
  const st = function () {
    try { return CONN_CORE.state(); } catch (e) { return {dedconn:"", licence:"", project:""}; }
  };
  Object.defineProperty(conn, "prefix", {enumerable:true,
    get: function () { return st().dedconn || ""; },
    set: function (v) { if (v && v !== st().dedconn) CONN_CORE.dedicate(v, {defer:true}); }});
  Object.defineProperty(conn, "licenceUuid", {enumerable:true,
    get: function () { return st().licence || ""; },
    set: function (v) { if ((v || "") !== (st().licence || "")) CONN_CORE.setLicence(v || ""); }});
  Object.defineProperty(conn, "projectUuid", {enumerable:true,
    get: function () { return st().project || ""; },
    set: function (v) { if ((v || "") !== (st().project || "")) CONN_CORE.setProject(v || ""); }});
  return {conn:conn, live:null};
})();
function fillLicences() { return CONN_CHROME.renderLicencePicker(); }
function fillProjects() { CONN_CHROME.renderProjectPicker(); }
function currentProject() {
  const el = document.getElementById("selProj");
  const u = (el && el.value) || S.conn.projectUuid || "";
  if (!u) return null;
  return (PROJECTS_ALL || []).find(function (p) { return p && p.uuid === u; }) || null;
}
function syncReadBtn() {
  const p = currentProject(), b = document.getElementById("btnRead");
  if (!b) return;
  b.disabled = !p;
  b.title = !p ? "Choose a project first" : READ_HINT;
}
function syncFootBuild() {
  const fb = document.getElementById("footBuild");
  if (!fb) return;
  fb.textContent = BUILD.stamp;
  const fv = document.getElementById("footVer"); if (fv) fv.textContent = BUILD.version;
}
function starterOnProjectChange() {
  if (typeof readInvalidate === "function") readInvalidate();
  blankData();
  syncReadBtn();
  const p = currentProject();
  if (!p) return;
  if (typeof appOnProjectChange === "function") appOnProjectChange(p);
}
function recheckConnections() {
  prjExtrasReset();   
  connGoneReset();
  licResetVerification();
  return CONN_CHROME.chromeProbeAll().then(function (r) {
    if (r && /^(current-ok|auto-ready|auto-selectable)$/.test(r.outcome)) CONN_CORE.projectsRecheck();
    return r;
  });
}
function shapeErr(tool,field,res,ctx){
  const keys=(res&&typeof res==="object")?Object.keys(res).slice(0,8).join(", "):typeof res;
  const e=new Error("Response shape changed: "+tool+" returned no `"+field+"` collection"+(ctx?" for "+ctx:"")+". Keys seen: "+keys+".");
  e.mcpMsg=e.message; e.ecbShape=true; return e;
}
