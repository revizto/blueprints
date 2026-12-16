var HOSTCFG = (function () {
  var h = (typeof globalThis !== "undefined" && globalThis.CONN_HOST) || {};
  return {
    ns: h.ns || "rvz-conn-",
    appName: h.appName || "This build",
    build: h.build || { stamp: "?", tcsVersion: "1.0" },
    connectors: Array.isArray(h.connectors) ? h.connectors : [],
    tools: Array.isArray(h.tools) ? h.tools : [],
    readOnly: h.readOnly === true,
    argContract: h.argContract || {},
    regionNames: (h.regionNames && typeof h.regionNames === "object") ? h.regionNames : {},
    fallback: (typeof h.fallback === "string" && h.fallback) ? h.fallback : "",
    meaningArgs: Array.isArray(h.meaningArgs) ? h.meaningArgs.filter(function (a) { return typeof a === "string" && a; }) : [],
    hooks: h.hooks || {}
  };
})();
var HOST_W = (typeof window !== "undefined") ? window
  : ((typeof globalThis !== "undefined") ? globalThis : {});
function hostHook(name) {
  var f = HOSTCFG.hooks && HOSTCFG.hooks[name];
  return (typeof f === "function") ? f : null;
}
function fireHook(name, a, b) {
  var f = hostHook(name); if (!f) return;
  try { f(a, b); } catch (e) { try { console.error("[conn] hook " + name + " threw", e); } catch (_) {} }
}
function hasBridge() { return !!(HOST_W.cowork && HOST_W.cowork.callMcpTool); }
function lsGet(k) { try { return HOST_W.localStorage ? HOST_W.localStorage.getItem(k) : null; } catch (e) { return null; } }
function lsSet(k, v) { try { if (HOST_W.localStorage) HOST_W.localStorage.setItem(k, v); } catch (e) {} }
function lsDel(k) { try { if (HOST_W.localStorage) HOST_W.localStorage.removeItem(k); } catch (e) {} }
function lsJSON(k, dflt) { try { var v = JSON.parse(lsGet(k) || "null"); return (v == null) ? dflt : v; } catch (e) { return dflt; } }
function K(base) { return HOSTCFG.ns + base; }
function LS_CONN_KEY() { return K("conns"); }
function LS_DED_KEY() { return K("ded"); }
function LS_STATE_KEY() { return K("connstate"); }
function LS_ACTOR_KEY() { return K("actor"); }
function LS_SHOWARCH_KEY() { return K("showarch"); }
function LICKEY(p) { return K("lic@") + (p || DEDCONN || "none"); }
function PRJKEY(p) { return K("prj@") + (p || DEDCONN || "none"); }
function licVerifyKey(u, p) { return K("licok@") + (p || DEDCONN || "none") + ":" + u; }
function connForLicKey(u) { return K("conn4lic:") + u; }
function TCS_KEYF(p) { return K("tcs@") + (p || DEDCONN || "default"); }
const CONN_STD_VERSION = "1.2.4";
const MCP_MAX_CONC = 5;            
const RL_WAIT_CEIL = 12000;        
const RL_RECOVER_AFTER = 12;       
const CALL_TIMEOUT_MS = 20000;     
const PROBE_TIMEOUT_MS = 12000;    
const VERIFY_TIMEOUT_MS = 15000;   
const MCP_PAGE_MAX = 100;          
const PRJ_PAGE_CAP = 25;           
const PROBE_N = 3;                 
const LIC_FF_MAX = 8;              
const LIC_FANOUT = 4;              
const SWEEP_STALE_MS = 60000;      
const MCP_WRITE_RE = /(update|create|delete|change|add|remove|invite|set|restore|reorder)_/;
const CONN_UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
function connIdOf(p) { var m = String(p || "").match(/^mcp__(.+?)__$/); return m ? m[1] : ""; }
const CONN_NAME_RE = /^[A-Za-z0-9]+(?:[_-][A-Za-z0-9]+)*$/;   /* a host that lists tools by connector name: mcp__Revizto_Sydney_MCP__ */
function isConnPrefix(p) { var id = connIdOf(p); return CONN_UUID_RE.test(id) || CONN_NAME_RE.test(id); }
function loadConns() {
  var a = lsJSON(LS_CONN_KEY(), []);
  if (!Array.isArray(a)) return [];
  var ok = a.filter(function (x) { return typeof x === "string" && isConnPrefix(x); });
  if (ok.length !== a.length) saveConns(ok);  
  return ok;
}
function saveConns(a) { lsSet(LS_CONN_KEY(), JSON.stringify(a || [])); }
function normPrefix(raw) {
  var s = String(raw || "").trim();
  var t = s.match(/^mcp__([A-Za-z0-9]+(?:[_-][A-Za-z0-9]+)*)__/), id = t ? t[1] : s.replace(/\s+/g, "_");
  if (CONN_UUID_RE.test(id)) return "mcp__" + id.toLowerCase() + "__";
  if (CONN_NAME_RE.test(id)) return "mcp__" + id + "__";   /* a whole name first: mcp__Revizto_<uuid>__ is a NAME, not that uuid */
  var m = s.match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i);
  return m ? ("mcp__" + m[0].toLowerCase() + "__") : "";
}
function allConnectors() {
  var out = (HOSTCFG.connectors || []).slice();
  loadConns().forEach(function (p) {
    if (!out.some(function (c) { return c.prefix === p; })) out.push({ prefix: p, env: "prod", origin: "added", missing: [] });
  });
  return out;
}
function connCfg(p) {
  var pf = p || DEDCONN;
  return allConnectors().find(function (c) { return c.prefix === pf; }) || { prefix: pf, env: "prod", origin: "added", missing: [] };
}
function connHas(tool, pfx) {
  var c = connCfg(pfx);
  if (c.missing && c.missing.indexOf(tool) >= 0) return false;
  var d = connDeclaredTools(c.prefix);
  return d ? d.has(tool) : true;   
}
function addUserConn(raw) {
  var p = normPrefix(raw);
  if (!p) return { err: "That isn't a Revizto MCP connection. Enter the connector's name as Claude lists its tools (mcp__<name>__…, e.g. Revizto_Sydney_MCP), or its id." };
  if (allConnectors().some(function (c) { return c.prefix === p; })) return { err: "That connection is already configured." };
  var rt = (typeof window !== "undefined" && window.RVZ_BRIDGE && typeof window.RVZ_BRIDGE.routes === "function") ? window.RVZ_BRIDGE.routes : null;
  if (rt && !rt(p)) return { err: "This page reaches only the Revizto connectors named when it was installed. To add " + connIdOf(p) + ", re-run the install skill with that connector connected." };   /* claude.ai: no install name, no route */
  var a = loadConns(); if (a.indexOf(p) < 0) { a.push(p); saveConns(a); }
  _connNames = null;                                   
  CONNSTATE[p] = { prefix: p, state: "unchecked", env: "prod" };
  return { ok: p };
}
var _hostMeta = null, _connNames = null, _declTools = null;
function setHostMeta(meta) { _hostMeta = meta || null; _connNames = null; _declTools = null; }
function connHostNames() {
  if (_connNames) return _connNames;
  _connNames = {};
  try {
    var meta = _hostMeta || {};
    var tools = meta.mcpTools || meta.mcp_tools || [], names = meta.mcpServerNames || meta.mcp_server_names || [];
    for (var i = 0; i < tools.length && i < names.length; i++) {
      var m = String(tools[i] || "").match(/^(mcp__.+?__)/);
      var nm = String(names[i] || "");
      var looksLikeId = /^(mcp__)?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(__)?$/i.test(nm) || /^[0-9a-f]{12,}$/i.test(nm);
      if (m && nm && !looksLikeId) _connNames[m[1]] = nm;
    }
  } catch (e) {}
  try {
    var n = Object.keys(_connNames).length;
    console.log("[conn] connector names resolved: source=" + (n ? "host-meta" : "fallback") + " count=" + n);
  } catch (e) {}
  return _connNames;
}
function connDeclaredTools(pfx) {
  if (_declTools === null) {
    _declTools = false;
    try {
      var meta = _hostMeta || {};
      var tools = meta.mcpTools || meta.mcp_tools || [];
      if (Array.isArray(tools) && tools.length) {
        var map = {};
        tools.forEach(function (fq) {
          var m = String(fq || "").match(/^(mcp__.+?__)(.+)$/);
          if (m) { (map[m[1]] = map[m[1]] || new Set()).add(m[2]); }
        });
        _declTools = map;
      }
    } catch (e) { _declTools = false; }
  }
  if (!_declTools) return null;
  return _declTools[pfx] || new Set();
}
function connInstalled(pfx) { var d = connDeclaredTools(pfx); return d === null ? true : d.size > 0; }
function shortId(p) { return String(p).replace(/^mcp__/, "").replace(/__$/, "").slice(0, 8) + "…"; }
function connOrder() {
  return allConnectors().map(function (c, i) { return { c: c, i: i }; })
    .sort(function (a, b) {
      var sa = a.c.env === "stage" ? 1 : 0, sb = b.c.env === "stage" ? 1 : 0;
      return sa !== sb ? sa - sb : a.i - b.i;
    }).map(function (x) { return x.c; });
}
const REGION_NAMES = (function () {
  var src = HOSTCFG.regionNames, out = {};
  Object.keys(src || {}).forEach(function (k) {
    if (typeof src[k] === "string" && src[k]) out[k] = src[k];
  });
  return out;
})();
function regionName(c) { return REGION_NAMES[c] || c || "—"; }
function connRegionMix(pfx) {
  var ents = CONNENTS[pfx] || [], by = {};
  ents.forEach(function (l) { var r = l && l.region; if (r) by[r] = (by[r] || 0) + 1; });
  return Object.keys(by).map(function (r) { return { region: r, n: by[r] }; }).sort(function (a, b) { return b.n - a.n; });
}
function connHomeRegion(pfx) {
  var mix = connRegionMix(pfx); if (!mix.length) return "";
  var tot = mix.reduce(function (a, b) { return a + b.n; }, 0);
  return (mix[0].n / tot) >= 0.6 ? mix[0].region : "";
}
function connLabel(pfx) {
  var all = allConnectors(), i = all.findIndex(function (c) { return c.prefix === pfx; });
  var cfg = connCfg(pfx), host = connHostNames()[pfx];
  if (host) {
    var dupe = all.filter(function (c) { return connHostNames()[c.prefix] === host; }).length > 1;
    if (!dupe) return host;
    var hr = connHomeRegion(pfx);
    return host + " (" + (hr ? regionName(hr) : shortId(pfx)) + ")";
  }
  var stg = function (t) { return (cfg.env === "stage" && !/\(stage\)/i.test(t)) ? (t + " (stage)") : t; };
  var hr2 = connHomeRegion(pfx);
  if (hr2) return stg(regionName(hr2));
  var mix = connRegionMix(pfx);
  if (mix.length > 1) return stg("Mixed regions (" + mix.length + ")");
  return stg("Connection " + (i >= 0 ? i + 1 : "?"));
}
const CONTRACT_CAPTURED = "2026-10-24";  
const ARG_CONTRACT = Object.assign({
  list_accounts: [],                       
  list_licenses: ["accountUuid", "include"],
  list_projects: ["licenseUuid", "limit", "page", "include"],
  list_license_members: ["licenseUuid"],
  list_project_members: ["projectUuid", "limit", "page"],
  list_workflows: ["projectUuid"],
  list_sheets: ["projectUuid"],
  list_clash_tests: ["projectUuid", "limit", "page", "include"],
  list_clash_groups: ["projectUuid", "limit", "page", "include", "testUuid", "testRevisionUuid"],
  list_clashes: ["projectUuid", "limit", "page", "include", "testUuid", "testRevisionUuid"],
  get_clash_stats: ["projectUuid", "groupBy", "limit", "clashArea", "clashGroupStatus", "clashItemState",
    "clashLevel", "clashRoom", "clashSpace", "clashTest", "clashZone", "hasLinkedIssue", "isNew"],
  list_stamp_templates: ["projectUuid", "limit", "page"],
  list_issues: ["projectUuid", "limit", "page", "include", "statuses", "assigneeEmail",
    "uuids", "type", "updatedSince", "updatedUntil", "statusCategory", "tags", "sortField", "sortDirection"],
  get_issue: ["projectUuid", "uuid", "id", "include"],
  get_issue_stats: ["projectUuid", "groupBy", "limit", "statusCategory", "statuses", "priority", "tags",
    "updatedSince", "updatedUntil", "matchAny"],
  list_issue_comments: ["projectUuid", "issueUuid", "page", "offset"],
  list_scenes_and_models: ["projectUuid", "nodeFilters", "linearUnit", "angularUnit"],
  list_object_property_definitions: ["projectUuid", "limit", "cursor", "search"],
  list_model_objects: ["projectUuid", "sceneReviztoId", "modelReviztoId", "nodeFilters", "propertyFilters",
    "limit", "cursor", "elementsOnly", "linearUnit", "angularUnit"],
  update_issues: ["projectUuid", "issueUuids", "comment", "assignee", "customStatus",
    "customType", "priority", "deadline", "tags"],
  add_issue_comment: ["projectUuid", "issueUuid", "text", "reporter"]
}, HOSTCFG.argContract || {});   
let CONTRACT_HITS = [];  
let _onContractHit = null;
function onContractHit(fn) { _onContractHit = (typeof fn === "function") ? fn : null; }
function bareTool(name) { return String(name || "").replace(/^mcp__.+?__/, ""); }
function contractCheck(name, args) {
  var bare = bareTool(name);
  var allow = ARG_CONTRACT[bare];
  if (!allow || !args) return args;              
  var out = {}, bad = [], k;
  for (k in args) {
    if (!Object.prototype.hasOwnProperty.call(args, k)) continue;
    if (allow.indexOf(k) >= 0) out[k] = args[k]; else bad.push(k);
  }
  if (!bad.length) return args;
  try {
    console.error("[conn/ARG_CONTRACT] " + bare + ": stripped undeclared argument(s) " + JSON.stringify(bad) +
      " before sending. This is a fault in this build, NOT a connection, account or licence problem. " +
      "Contract captured " + CONTRACT_CAPTURED + "; build " + (HOSTCFG.build && HOSTCFG.build.stamp) + ".");
  } catch (_) {}
  var seen = CONTRACT_HITS.filter(function (h) { return h.tool === bare; })[0];
  if (seen) { bad.forEach(function (b) { if (seen.keys.indexOf(b) < 0) seen.keys.push(b); }); }
  else CONTRACT_HITS.push({ tool: bare, keys: bad.slice() });
  if (_onContractHit) { try { _onContractHit(CONTRACT_HITS.slice()); } catch (_) {} }
  return out;
}
function unknownPropsIn(m) {
  m = String(m || "");
  if (!/Additional object propert|additionalProperties/i.test(m)) return [];
  var i = m.search(/not allowed/i); if (i < 0) return [];
  var tail = m.slice(i), out = [], re = /["'`]([A-Za-z_$][\w$]*)["'`]/g, x;
  while ((x = re.exec(tail))) { if (out.indexOf(x[1]) < 0) out.push(x[1]); }
  return out;
}
const LEARNED_STRIP = Object.create(null);   
function learnedStripFor(tool) { return LEARNED_STRIP[bareTool(tool)] || null; }
function learnStrip(tool, props) {
  var bare = bareTool(tool);
  var rec = LEARNED_STRIP[bare] || (LEARNED_STRIP[bare] = Object.create(null));
  var learned = [];
  (props || []).forEach(function (p) {
    if (MEANING_ARGS.has(p)) return;          
    if (!rec[p]) { rec[p] = 1; learned.push(p); }
  });
  if (learned.length) {
    try { console.warn("[conn/LEARNED_STRIP] " + bare + ": remembering " + JSON.stringify(learned) + " as undeclared; pre-stripped from now on."); } catch (_) {}
  }
  return learned;
}
function learnedStripReset(tool) {
  if (tool == null) { Object.keys(LEARNED_STRIP).forEach(function (k) { delete LEARNED_STRIP[k]; }); return; }
  delete LEARNED_STRIP[bareTool(tool)];
}
function applyLearnedStrip(tool, args) {
  var rec = learnedStripFor(tool);
  if (!rec || !args) return { args: args, stripped: [] };
  var out = {}, stripped = [], k;
  for (k in args) {
    if (!Object.prototype.hasOwnProperty.call(args, k)) continue;
    if (rec[k]) stripped.push(k); else out[k] = args[k];
  }
  return stripped.length ? { args: out, stripped: stripped } : { args: args, stripped: [] };
}
function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
const APP = HOSTCFG.appName;
const FAIL_TEXT = {
  appauth: function () {
    return { k: "appauth", t: "This Revizto account isn’t authorised for MCP yet", d: "Two things cause this, and the first is yours to fix. (1) This organisation account hasn’t been authorised for the connector you signed in with — the Revizto MCP can only reach accounts covered by your most recent authorisation, so an estate spanning several accounts needs each one authorised. Do it in Revizto Workspace → your profile → Active sessions → API, then press Re-check. (2) If it still fails, the Revizto MCP Server app isn’t activated on that account — an owner or admin activates it under Manage account info → Developer portal (standard users see Account info → App integrations). Until one of those is done, this account’s licences can’t be read." };
  },
  rights: function () {
    return { k: "rights", t: "Your licence role can’t read this via the MCP", d: "The Revizto MCP returned “insufficient rights” — your role on this licence doesn’t permit this call. Ask a licence administrator to raise your role." };
  },
  xregion: function () {
    return { k: "xregion", t: "Licence not reachable through this connection", d: "The Revizto MCP returned “direct API access is forbidden” — this licence lives on a different regional instance. Connect that region’s Revizto MCP server to reach it." };
  },
  notfound: function () {
    return { k: "notfound", t: "Not found on this regional instance", d: "The Revizto MCP couldn’t find this entity on this connection — it likely lives on a different regional instance. Connect that region’s Revizto MCP server to reach it." };
  },
  gone: function () {
    return { k: "gone", t: "This Revizto MCP connection is no longer registered", d: "The host returned a malformed response, which is what happens when a connector id has been removed or rebuilt. " + APP + " stops calling it for this session. If the connector was rebuilt, its id changed — add the new id via the Add box, then press Re-check. Connector ids are per-install, so a rebuild always issues new ones. Re-adding the connector now needs OAuth client ID “revizto-mcp” with the client secret left blank, against your region’s URL (https://api.<region>.revizto.com/mcp)." };
  },
  clientargs: function (m, props) {
    var up = props || unknownPropsIn(m || "");
    return {
      k: "clientargs", t: APP + " sent a parameter this server doesn’t accept",
      d: "The Revizto MCP refused this call because it carried " +
        (up.length ? ("a property the tool does not declare (‘" + up.join("’, ‘") + "’)") : "a property the tool does not declare") +
        ". Revizto’s tool schemas reject any argument they do not declare, so the call never reached Revizto. This is a fault in this build — not in your connector, your account or your licence. The connection itself is healthy. Press Reload; if it persists, send Revizto the build stamp shown under About."
    };
  },
  drift: function (m) {
    var p = (String(m || "").match(/`([A-Za-z_][\w]*)`/) || [])[1] || "";
    return {
      k: "drift", t: "This server’s MCP build expects different parameters",
      d: "The Revizto MCP on this connection rejected a read the other connections accept" +
        (p ? " — it requires ‘" + p + "’, which this build does not send" : "") +
        ". MCP server builds differ by instance, so a tool can exist on every server and still take different parameters. Nothing is wrong with your account or your licence. Use the MCP Server control to read from another server."
    };
  },
  noprop: function (m) {
    return { k: "noprop", t: "This project does not carry that property", d: "The Model & Object Properties API rejected a filter because the property is not present in this project’s published models: " + esc(String(m || "").slice(0, 160)) };
  },
  timeout: function () {
    return { k: "timeout", t: "The Revizto MCP didn’t answer in time", d: "The call timed out — the connection may be broken or the region unreachable. Re-check to retry. Nothing is recorded as a verdict from a call that did not answer." };
  },
  ratelimit: function () {
    return { k: "ratelimit", t: "The Revizto MCP is rate-limiting this artifact", d: "Too many calls in a short window. " + APP + " paces requests and retries automatically — wait a moment and press Re-check. If it persists, narrow the sample or reduce how much is read at once." };
  },
  allowlist: function () {
    return { k: "allowlist", t: APP + "’s tools aren’t authorised for this artifact yet", d: "The Revizto MCP is connected, but this artifact’s own tool allowlist doesn’t cover it — connecting the connector and authorising its tools for this artifact are two separate steps. Re-create the artifact with the blueprint-design skill: rebuild it and publish it with its tools declared." };
  },
  nobridge: function () {
    return { k: "nobridge", t: "No MCP bridge in this host", d: "This page is not running inside Cowork, so it cannot reach any connector. " + (HOSTCFG.fallback || "There is nothing to fall back to — every figure is read live.") };
  },
  notool: function () {
    return { k: "notool", t: "This server’s MCP build does not expose that tool", d: "The tool this read needs is not available on this connection yet. Pick a server whose build carries it, or wait for this region to be upgraded. The connection itself is healthy." };
  },
  mopdisabled: function (m) {
    return { k: "mopdisabled", t: "Object properties are switched off for this project", d: "The Revizto MCP server answered, verbatim: “" + esc(String(m || "").trim()) + "”. Nothing is wrong with the connection or with " + APP + ", and despite the wording the scope is <b>per project</b>, not per licence — one licence was observed serving one of its projects and refusing another with this exact sentence. Per the Revizto 5 API documentation, the object-properties methods always return scenes and models, and returning the rest of the object tree requires the project’s <b>Project info → Extended API access → “Enable API access to object properties”</b> checkbox. A project administrator can tick it in the Revizto application, then read again." };
  },
  noextraction: function () {
    return { k: "noextraction", t: "The object-properties extraction hasn’t finished on this project", d: "The server accepted the request but the project’s extraction is not complete, so any figure read now would be partial. Wait for the extraction to finish and read again. Extraction not finished is not the same as switched off." };
  },
  badbody: function () {
    return { k: "badbody", t: "That server returned a response this build couldn’t read", d: "The call succeeded but its body wasn’t valid JSON. This is a fault in this build or in that server’s response, not in your connector — the connection stays usable. Retry; if it persists, send Revizto the build stamp shown under About." };
  },
  schema: function (m) {
    return { k: "schema", t: "The Revizto MCP server sent data that fails its own format check", d: "The server answered, but Claude refused the response because it doesn’t match the format the server itself declares — verbatim: “" + esc(String(m || "").slice(0, 220)) + "”. This is a fault on the Revizto MCP server, not in your account, licence or connector, and reloading won’t change it. " + APP + " reads around it where it can and names anything it could not read." };
  },
  error: function (m) {
    return { k: "error", t: "The Revizto MCP couldn’t serve the request", d: "The call failed" + (m ? " — “" + esc(String(m).slice(0, 160)) + "”" : "") + ". Reload to retry, or check the connector connection." };
  },
  noconn: function () {
    return { k: "noconn", t: "Connect the Revizto MCP Server to enable live project intelligence", d: APP + " reads everything live from your Revizto projects through the Revizto MCP Server — nothing is cached or bundled, so there is nothing to show until a connection exists. Add the Revizto MCP Server connector to Claude (Settings → Connectors), then open the Connections panel and dedicate it. If the connector is already connected, its tools may not be authorised for THIS artifact yet — re-create the artifact with the blueprint-design skill: rebuild it and publish it with its tools declared." };
  },
  nolicGated: function (n) {
    return { k: "nolic", t: "Every account on this server is unavailable through the MCP", d: "The connection answered and your Revizto user belongs to " + n + " account" + (n === 1 ? "" : "s") + " on it, but none of them is currently available through the MCP server, so no licence can be read. Open the Connections panel — each account is listed there with Revizto’s own explanation of what to change." };
  },
  nolicEmpty: function () {
    return { k: "nolic", t: "No licences visible on this connection", d: "The dedicated connection answered, but your Revizto user sees no licences on it. Check you signed in with the right Revizto account, that your organisation has enabled the Revizto MCP server (Manage account info → Developer portal), and that this is the right regional connection — open the Connections panel to switch." };
  },
  readonly: function (tool, gated) {
    if (gated) return { k: "readonly", t: "Writing is switched off, so " + APP + " did not send that change", d: "“" + esc(String(tool || "").slice(0, 80)) + "” would change data in Revizto, and writing is not switched on for this connection in this session. It was refused before it reached the Revizto MCP server. Nothing was sent and nothing on the server changed. The connection is unaffected." };
    return { k: "readonly", t: APP + " is read-only and did not send that request", d: "“" + esc(String(tool || "").slice(0, 80)) + "” is not one of the read tools this build declares, so it was refused before it reached the Revizto MCP server. Nothing was sent and nothing on the server changed. The connection is unaffected." };
  },
  noconsent: function () {
    return { k: "noconsent", t: "Terms not yet accepted for this connection", d: "Nothing has been read. Acceptance is per connection, because each Revizto MCP server is a separate environment and possibly a different organisation account. Accept the Terms for this connection to contact it." };
  }
};
const FAIL_KINDS_CLASSIFIED = ["schema", "appauth", "rights", "xregion", "notfound", "gone", "clientargs", "drift",
  "noprop", "timeout", "ratelimit", "allowlist", "nobridge", "notool", "mopdisabled",
  "noextraction", "badbody", "error"];
const FAIL_KINDS_SYNTHESISED = ["noconn", "nolic", "noconsent", "readonly"];
const FAIL_KINDS = FAIL_KINDS_CLASSIFIED.concat(FAIL_KINDS_SYNTHESISED);
function mcpFailKind(e) {
  var m = String((e && (e.mcpMsg || e.message)) || "");
  if (isSchemaRejection(m)) return FAIL_TEXT.schema(m);
   if (/not authorized to access this account/i.test(m)) return FAIL_TEXT.appauth(m);
   if (/(?:in)?sufficient rights|enough rights/i.test(m)) return FAIL_TEXT.rights(m);
   if (/direct api access is forbidden/i.test(m)) return FAIL_TEXT.xregion(m);
   if (/entity not found/i.test(m)) return FAIL_TEXT.notfound(m);
   if (/Failed to parse SSE/i.test(m)) return FAIL_TEXT.gone(m);
  if (/Additional object propert|additionalProperties/i.test(m)) return FAIL_TEXT.clientargs(m);
   if (/Invalid parameters for tool|Missing required propert/i.test(m)) return FAIL_TEXT.drift(m);
   if (/does not exist in this project/i.test(m)) return FAIL_TEXT.noprop(m);
   if (/timeout|timed out|abort/i.test(m)) return FAIL_TEXT.timeout(m);
   if (/rate limit|429/i.test(m)) return FAIL_TEXT.ratelimit(m);
   if (/not in this artifact'?s? mcp_tools allowlist|allowlist/i.test(m)) return FAIL_TEXT.allowlist(m);
   if (/No MCP bridge/i.test(m)) return FAIL_TEXT.nobridge(m);
   if (/Unknown tool|tool not found|no such tool/i.test(m)) return FAIL_TEXT.notool(m);
   if (/object propert(?:y|ies)\s+extraction is disabled/i.test(m)) return FAIL_TEXT.mopdisabled(m);
   if (/extraction (?:has not|hasn.t) (?:started|run)|extraction is (?:still )?(?:running|in progress)/i.test(m)) return FAIL_TEXT.noextraction(m);
   if (/Unparseable response body/i.test(m)) return FAIL_TEXT.badbody(m);
   return FAIL_TEXT.error(m);
}
const SCHEMA_RE = /Invalid structured output/i;   
function isSchemaRejection(m) { return SCHEMA_RE.test(String(m || "")); }
function schemaPointers(m) {
  var out = [], re = /Property\s+["'`]([^"'`]*)["'`]/g, x; m = String(m || "");
  while ((x = re.exec(m))) { if (out.indexOf(x[1]) < 0) out.push(x[1]); }
  return out;
}
function schemaRowFields(m) {
  return schemaPointers(m).map(function (p) { var x = /^\/entities\/(\d+)(?:\/([^\/]+))?/.exec(p); return x ? { row: +x[1], field: x[2] || "" } : null; })
    .filter(Boolean);
}
function localErr(reason, msg, extra) {
  var e = new Error(msg || reason);
  e.mcpMsg = msg || reason;
  e.connLocal = reason;
  if (extra) Object.assign(e, extra);
  return e;
}
function localFailKind(e) {
  var r = e && e.connLocal;
  if (!r) return null;
  if (r === "gone") return FAIL_TEXT.gone("");
  if (r === "nobridge") return FAIL_TEXT.nobridge("");
  if (r === "timeout") return FAIL_TEXT.timeout("");
  if (r === "badbody") return FAIL_TEXT.badbody("");
  if (r === "noconsent") return FAIL_TEXT.noconsent();
  if (r === "readonly") return FAIL_TEXT.readonly(e.tool || "", e.writeGate === "closed");
  if (r === "meaningargs") {
    var k = FAIL_TEXT.clientargs("", e.fatalArgs || []);
    k.d = e.mcpMsg + " " + k.d;
    k.local = true; k.fatalArgs = (e.fatalArgs || []).slice();
    return k;
  }
  if (r === "contract") { var c = FAIL_TEXT.clientargs("", e.fatalArgs || []); c.local = true; return c; }
  return null;
}
function classifyFailure(e) {
  var lk = localFailKind(e);
  if (lk) { lk.local = true; return lk; }
  return mcpFailKind(e);
}
function noconnErr() { return FAIL_TEXT.noconn(); }
function nolic(meta) {
  var m = meta || {};
  if (m.gated && !m.usable) return FAIL_TEXT.nolicGated(m.gated);
  return FAIL_TEXT.nolicEmpty();
}
const CONN_SELECTABLE = { ready: 1, empty: 1, restricted: 1 };
const CONN_STATE_LABEL = {
  ready: "Connected",
  empty: "Connected · no licences visible",
  restricted: "Connected · licences not readable",
  reauth: "Needs sign-in",
  gone: "No longer registered",
  notauth: "Not authorised for this artifact",
  unreachable: "Unreachable",
  unchecked: "Not checked yet"
};
function stateFromKind(k) {
  var x;
  if (typeof k === "string") x = k;
  else if (k == null) x = "";
  else if (typeof k === "object" && typeof k.k === "string") x = k.k;
  else throw new TypeError("stateFromKind: expected a kind string or a {k:string} classifier result, got " + (Array.isArray(k) ? "array" : typeof k));
  if (x === "gone") return "gone";
  if (x === "allowlist" || x === "nobridge") return "notauth";
  if (x === "appauth" || x === "rights" || x === "drift") return "restricted";
  if (x === "clientargs") return "restricted";
  if (x === "xregion" || x === "notfound") return "restricted";
  if (x === "mopdisabled" || x === "noextraction" || x === "badbody") return "restricted";
  if (x === "schema") return "ready";
  if (x === "notool" || x === "noprop") return "restricted";
  if (x === "noconsent") return "unchecked";
  if (x === "readonly") return "unchecked";
  if (x === "timeout" || x === "ratelimit" || x === "noconn") return "unreachable";
  return "unreachable";
}
function connTier(st) {
  var k = (st && st.state) || "";
  if (k === "ready") return "ok";
  if (k === "empty" || k === "restricted") return "warn";
  if (!k || k === "unchecked") return "";
  return "bad";
}
const DET_KINDS = { rights: 1, appauth: 1, xregion: 1, notfound: 1, allowlist: 1, gone: 1, drift: 1, mopdisabled: 1, notool: 1 };
function isDeterministic(k) { return !!DET_KINDS[(k && k.k) || k]; }
const _CAUSE_RANK = { schema: 5, clientargs: 110, appauth: 100, rights: 90, allowlist: 80, drift: 70, xregion: 60, notfound: 50, gone: 40, nobridge: 30, ratelimit: 20, timeout: 10, error: 0 };
function _causeRank(e) { var k = classifyFailure(e).k; return (_CAUSE_RANK[k] != null ? _CAUSE_RANK[k] : 0); }
const CALL_NO_RETRY = { rights: 1, appauth: 1, xregion: 1, notfound: 1, allowlist: 1, gone: 1, nobridge: 1, drift: 1, clientargs: 1 };
const TCS_VERSION = (HOSTCFG.build && HOSTCFG.build.tcsVersion) || "1.0";
function tcsRecord(p) {
  var r = lsJSON(TCS_KEYF(p), null);
  return (r && typeof r === "object") ? r : null;
}
function tcsAccepted(pfx) {
  var p = pfx || DEDCONN;
  if (!p) return true;                       
  var r = tcsRecord(p);
  return !!(r && r.v === TCS_VERSION);
}
function tcsMakeRecord(name) {
  return { v: TCS_VERSION, name: String(name || "").trim(), at: new Date().toISOString(), ua: (typeof navigator !== "undefined" && navigator.userAgent) || "" };
}
function tcsStore(pfx, rec) {
  if (!pfx) return false;
  lsSet(TCS_KEYF(pfx), JSON.stringify(rec));
  if (rec && rec.name) lsSet(LS_ACTOR_KEY(), rec.name);
  return true;
}
function assertConsent(pfx) {
  if (tcsAccepted(pfx)) return;
  throw localErr("noconsent", "Terms not accepted for " + (pfx || "this connection"));
}
let _mcpInflight = 0; const _mcpQ = [];
let _rlUntil = 0, _rlConc = MCP_MAX_CONC, _rlOk = 0;
function _mcpAcquire() { return new Promise(function (res) { if (_mcpInflight < _rlConc) { _mcpInflight++; res(); } else _mcpQ.push(res); }); }
function _mcpRelease() { _mcpInflight--; while (_mcpQ.length && _mcpInflight < _rlConc) { _mcpInflight++; _mcpQ.shift()(); } }
function _rlHit(att) {  
  var w = Math.min(RL_WAIT_CEIL, 700 * Math.pow(2, att)) + Math.floor(Math.random() * 400);
  _rlUntil = Math.max(_rlUntil, Date.now() + w); _rlOk = 0;
  if (_rlConc > 1) _rlConc--;
  return w;
}
function _rlGood() { if (_rlConc >= MCP_MAX_CONC) { _rlOk = 0; return; } if (++_rlOk >= RL_RECOVER_AFTER) { _rlConc++; _rlOk = 0; } }
function _rlWait() { var d = _rlUntil - Date.now(); return d > 0 ? new Promise(function (r) { setTimeout(r, d); }) : null; }
function mcpPacingState() { return { conc: _rlConc, cooldownMs: Math.max(0, _rlUntil - Date.now()), inflight: _mcpInflight, queued: _mcpQ.length, max: MCP_MAX_CONC, orphaned: _orphanCount(""), held: _heldCount("") }; }
const ORPHAN_MAX = 2;
const ORPHAN_TTL_MS = 200000;
const CACHE_BUST_KEYS = new Set(["_cb"]);
const _hostCalls = new Map();   
function _canon(v) {
  if (Array.isArray(v)) return v.map(_canon);
  if (v && typeof v === "object") {
    var o = {}; Object.keys(v).sort().forEach(function (k) { o[k] = _canon(v[k]); }); return o;
  }
  return v;
}
function _callKey(pfx, tool, args) {
  var a = {}; Object.keys(args || {}).forEach(function (k) { if (!CACHE_BUST_KEYS.has(k)) a[k] = args[k]; });
  var j; try { j = JSON.stringify(_canon(a)); } catch (e) { return ""; }   
  return pfx + "|" + tool + "|" + j;
}
function _orphanCount(pfx) {
  var n = 0;
  _hostCalls.forEach(function (e) { if (e.orphaned && (!pfx || e.pfx === pfx)) n++; });
  return n;
}
function _heldCount(pfx) {
  var n = 0;
  _hostCalls.forEach(function (e) { if (e.held && !e.freed && (!pfx || e.pfx === pfx)) n++; });
  return n;
}
function _hostFree(ent) {
  if (ent.held && !ent.freed) { ent.freed = true; _mcpRelease(); }
}
function _hostDrop(ent) {
  if (ent.ttl) { clearTimeout(ent.ttl); ent.ttl = null; }
  _hostFree(ent);
  if (ent.key && _hostCalls.get(ent.key) === ent) _hostCalls.delete(ent.key);
}
function _hostAbandon(ent) {
  ent.live--;
  if (ent.live > 0 || ent.settled) return "";                     
  if (!ent.key) { ent.orphaned = true; return ""; }               
  if (ent.orphaned || ent.held) return "";                        
  if (_orphanCount(ent.pfx) < ORPHAN_MAX) ent.orphaned = true;    
  else ent.held = true;
  ent.ttl = setTimeout(function () { _hostDrop(ent); }, ORPHAN_TTL_MS);      
  return ent.held ? "held" : "";
}
function _hostCall(pfx, tool, args, isWrite) {
  var key = isWrite ? "" : _callKey(pfx, tool, args);
  var ent = key ? _hostCalls.get(key) : null;
  if (ent) { ent.live++; ent.attached++; return ent; }            
  if (!isWrite && _orphanCount(pfx) >= ORPHAN_MAX)                
    throw localErr("timeout", "Not sent: " + ORPHAN_MAX + " earlier calls to this connection have not answered yet", { orphanCeiling: true });
  ent = { key: key, pfx: pfx, p: null, live: 1, attached: 1, orphaned: false, held: false, freed: false, settled: false, paced: false, ttl: null };
  try { ent.p = Promise.resolve(HOST_W.cowork.callMcpTool(pfx + tool, args || {})); }
  catch (e) { ent.p = Promise.reject(e); }
  ent.p.then(function (r) {
    ent.settled = true;
    if ((ent.orphaned || ent.held) && r && !r.isError) CONN_PROVEN.add(pfx);   
    _hostDrop(ent);                                               
  }, function () { ent.settled = true; _hostDrop(ent); });
  if (key) _hostCalls.set(key, ent);
  return ent;
}
function _paceFirst(ent) { if (ent.paced) return false; ent.paced = true; return true; }
function _perCaller(ent, r) {
  if (!ent || ent.attached < 2 || r == null || typeof r !== "object") return r;
  try { return (typeof structuredClone === "function") ? structuredClone(r) : JSON.parse(JSON.stringify(r)); }
  catch (e) { return JSON.parse(JSON.stringify(r)); }
}
const CONN_GONE = new Set();    
const CONN_PROVEN = new Set();  
function connGoneReset() { CONN_GONE.clear(); }
function prefixOfTool(n) { var m = String(n || "").match(/^(mcp__.+?__)/); return m ? m[1] : ""; }
function _rlKind(m) {
  m = String(m || "");
  if (/rate limit|429/i.test(m)) return "rl";
  if (/Failed to parse SSE/i.test(m)) return "gone";
  if (/ERR_INTERNET_DISCONNECTED|timed out waiting for server|NetworkError/i.test(m)) return "net";
  return "";
}
const MEANING_ARGS = new Set(["nodeFilters", "propertyFilters", "objectFilters", "filters", "cursor",
  "limit", "page", "projectUuid", "licenseUuid", "accountUuid", "sceneReviztoId", "modelReviztoId",
  "elementsOnly", "linearUnit", "angularUnit", "type", "statuses", "issueUuids", "search"]);
HOSTCFG.meaningArgs.forEach(function (a) { MEANING_ARGS.add(a); });
async function bridgeCall(pfx, tool, args, isWrite, tmo) {
  if (!hasBridge()) throw localErr("nobridge", "No MCP bridge in this host");
  if (CONN_GONE.has(pfx)) return { isError: true, connLocal: "gone", content: [{ type: "text", text: "Failed to parse SSE message (connector not registered — skipped)" }] };
  await _mcpAcquire();                                            
  var keepSlot = false;
  try {
    for (var att = 0; ; att++) {
      var w = _rlWait(); if (w) await w;                          
      if (isWrite && !writeDispatchOpen(bareTool(tool), pfx))       
        throw localErr("readonly", APP + ": " + bareTool(tool) + " was withdrawn before it was sent (writing was switched off while it waited)",
          { tool: bareTool(tool), writeGate: "closed", atDispatch: true });
      var ent = _hostCall(pfx, tool, args, isWrite), _rt = null, _gaveUp = false;
      try {
        var r = await Promise.race([
          ent.p,
          new Promise(function (_, rej) { _rt = setTimeout(function () { _gaveUp = true; if (_hostAbandon(ent) === "held") keepSlot = true; rej(localErr("timeout", "timeout")); }, tmo || CALL_TIMEOUT_MS); })
        ]);
      } finally { clearTimeout(_rt); if (!_gaveUp) ent.live--; }
      var first = _paceFirst(ent);                                
      if (r && r.isError) {
        var m = (r.content && r.content[0] && r.content[0].text) || "", k = _rlKind(m);
        if (k === "gone") {
          if (CONN_PROVEN.has(pfx)) { if (!isWrite && att < 2) { if (first) _rlHit(att); continue; } return _perCaller(ent, r); }
          CONN_GONE.add(pfx); return _perCaller(ent, r);
        }
        if (!isWrite && att < 5 && k === "rl") { if (first) _rlHit(att); continue; }
        if (!isWrite && att < 4 && k === "net") {
          await new Promise(function (rs) { setTimeout(rs, Math.min(2500, 300 * Math.pow(2, att)) + Math.random() * 200); });
          continue;
        }
      }
      if (r && !r.isError) { if (first) _rlGood(); CONN_PROVEN.add(pfx); }
      return _perCaller(ent, r);
    }
  } finally { if (!keepSlot) _mcpRelease(); }                     
}
function _unwrap(r) {
  var p = (r && r.structuredContent != null) ? r.structuredContent : null;
  if (p == null) {
    var txt = r && r.content && r.content[0] && r.content[0].text;
    if (typeof txt !== "string") throw localErr("badbody", "Empty response");
    try { p = JSON.parse(txt); }
    catch (e) { throw localErr("badbody", "Unparseable response body: " + txt.slice(0, 120)); }
  }
  if (p && p.structuredContent != null) p = p.structuredContent;
  return p;
}
function writeGateOpen(bare, pfx) {
  var g = hostHook("writeGate");
  if (!g) return false;
  try { return g(bare, pfx) === true; } catch (e) { return false; }
}
function writeDispatchOpen(bare, pfx) {
  var d = hostHook("writeDispatch");
  if (!d) return true;
  try { return d(bare, pfx) === true; } catch (err) { return false; }
}
function readOnlyRefuses(tool, pfx) {
  if (!HOSTCFG.readOnly) return false;
  var bare = bareTool(tool);
  if (HOSTCFG.tools.indexOf(bare) < 0) return true;
  if (!MCP_WRITE_RE.test(bare)) return false;
  return !writeGateOpen(bare, pfx);
}
async function callOn(pfx, tool, args, opt) {
  if (readOnlyRefuses(tool, pfx)) throw localErr("readonly", APP + " is read-only: " + bareTool(tool) + " was refused before the wire",
    { tool: bareTool(tool), writeGate: (HOSTCFG.tools.indexOf(bareTool(tool)) >= 0 && MCP_WRITE_RE.test(bareTool(tool))) ? "closed" : "" });
  const isWrite = MCP_WRITE_RE.test(tool);   
  assertConsent(pfx);
  const declared = contractCheck(tool, Object.assign({}, args || {}));
  const pre = applyLearnedStrip(tool, declared);
  const base = pre.args;
  const ms = (opt && opt.timeout) || CALL_TIMEOUT_MS;
  async function once(a) {
    const r = await bridgeCall(pfx, tool, a, isWrite, ms);
    if (r && r.isError) {
      const m = (r.content && r.content[0] && r.content[0].text) || "tool error";
      const e = r.connLocal ? localErr(r.connLocal, m) : new Error(m);
      e.mcpMsg = m; throw e;
    }
    return _unwrap(r);
  }
  try { return await once(base); }
  catch (e) {
    if (isWrite) throw e;
    if (isSchemaRejection(e.mcpMsg || e.message || "")) throw e;
    const bad = unknownPropsIn(e.mcpMsg || e.message || "");
    if (!bad.length) throw e;
    const fatal = bad.filter(function (p) { return MEANING_ARGS.has(p); });
    if (fatal.length) {
      throw localErr("meaningargs",
        APP + " sent " + fatal.map(function (p) { return "`" + p + "`"; }).join(", ") +
        ", which this server's " + bareTool(tool) + " does not accept. Retrying without it would silently change what was read, so the read was stopped instead.",
        { fatalArgs: fatal });
    }
    learnStrip(tool, bad);
    const clean = Object.assign({}, base);
    bad.forEach(function (p) { delete clean[p]; });
    if (Object.keys(clean).length !== Object.keys(base).length) {
      try { console.warn("[conn] " + bareTool(tool) + ": stripped undeclared " + JSON.stringify(bad) + " and retried"); } catch (_) {}
      return await once(clean);
    }
    throw e;
  }
}
function mcp(tool, args, opt) { return callOn(DEDCONN, tool, args, opt); }
let CONNSTATE = {};    
let CONNENTS = {};     
let CONNPROBED = 0;    
let _connGen = 0;
let CONN_SEEN = lsJSON(LS_STATE_KEY(), {}) || {};
function _connPersistable(x) {
  var k = x && x.kind && x.kind.k;
  return !k || isDeterministic(x.kind);
}
function saveConnState() {
  var o = {};
  Object.keys(CONNSTATE || {}).forEach(function (p) {
    var x = CONNSTATE[p]; if (!x) return;
    var det = _connPersistable(x);
    if (!det && x.state !== "ready" && x.state !== "empty") {
      if (CONN_SEEN && CONN_SEEN[p]) o[p] = CONN_SEEN[p];      
      return;
    }
    o[p] = { state: x.state || "", licCount: x.licCount || 0, regions: x.regions || [], env: x.env || "", kt: det ? ((x.kind && x.kind.k) || "") : "", t: Date.now() };
  });
  lsSet(LS_STATE_KEY(), JSON.stringify(o)); CONN_SEEN = o;
}
let DEDCONN = (function () {
  var a = allConnectors();
  var d = lsGet(LS_DED_KEY());
  if (d && a.some(function (x) { return x.prefix === d; })) return d;
  return "";   
})();
let LIC = (function () { return lsGet(LICKEY(DEDCONN)) || ""; })();
let PRJ = (function () { return lsGet(PRJKEY(DEDCONN)) || ""; })();
let reqSeq = 0;        
let DISC_ERR = null;   
let LICENSES = [];
async function _licMapLimit(items, limit, fn) {
  var out = [], i = 0;
  var n = Math.max(1, Math.min(limit, items.length));
  await Promise.all(Array(n).fill(0).map(async function () {
    while (i < items.length) {
      var idx = i++;
      try { out[idx] = { ok: true, value: await fn(items[idx], idx) }; }
      catch (e) { out[idx] = { ok: false, error: e }; }
    }
  }));
  return out;
}
const LIC_OPTS = {};   
function captureLicOpts(list) { (list || []).forEach(function (l) { if (l && l.uuid && l.licenseOptions) LIC_OPTS[l.uuid] = l.licenseOptions; }); }
async function listLicencesScoped(pfx, meta) {
  meta = meta || {};
  var acc = await callOn(pfx, "list_accounts", {}, { timeout: PROBE_TIMEOUT_MS });
  var rows = (acc && (acc.entities || acc)) || []; if (!Array.isArray(rows)) rows = [];
  var withUuid = rows.filter(function (a) { return a && a.uuid; });
  var usable = withUuid.filter(function (a) { return a.mcpStatus == null || a.mcpStatus === "available"; });
  var gatedList = withUuid.filter(function (a) { return !(a.mcpStatus == null || a.mcpStatus === "available"); })
    .map(function (a) {
      return {
        title: String(a.title || a.uuid || "Untitled account"),
        status: String(a.mcpStatus || ""), reason: String(a.mcpReason || ""),
        message: String(a.mcpMessage || ""), actionUrl: a.mcpActionUrl || ""
      };
    });
  meta.accounts = withUuid.length; meta.accountsRaw = rows.length;
  meta.usable = usable.length; meta.gated = gatedList.length; meta.gatedList = gatedList;
  meta.availMsg = (withUuid.length === rows.length) ? String((acc && acc.mcpAvailability && acc.mcpAvailability.message) || "") : "";
  meta.licSkipped = []; meta.licDupes = 0; meta.licEmpties = 0;
  var out = [], seen = {};
  var res = await _licMapLimit(usable, LIC_FANOUT, async function (a) {
    var r = await callOn(pfx, "list_licenses", { accountUuid: a.uuid, include: ["licenseOptions"] }, { timeout: PROBE_TIMEOUT_MS });
    var ents = (r && (r.entities || r)) || []; if (!Array.isArray(ents)) ents = [];
    captureLicOpts(ents);
    return ents;
  });
  var firstErr = null;
  res.forEach(function (rec, idx) {
    if (!rec) return;
    if (!rec.ok) {
      var k = classifyFailure(rec.error);
      if (!firstErr || _causeRank(rec.error) > _causeRank(firstErr)) firstErr = rec.error;
      meta.licSkipped.push({
        title: (usable[idx] && (usable[idx].title || usable[idx].uuid)) || "?",
        kind: k.k, cause: k.t || "", det: isDeterministic(k)   
      });
      return;
    }
    if (!rec.value.length) meta.licEmpties++;
    rec.value.forEach(function (l) {
      if (!l || !l.uuid) return;
      if (seen[l.uuid]) { meta.licDupes++; return; }
      seen[l.uuid] = 1; out.push(l);
    });
  });
  if (!out.length && usable.length && meta.licSkipped.length >= usable.length) {
    if (firstErr) throw firstErr;
    throw localErr("error", "every usable account refused");
  }
  return { entities: out, count: out.length };
}
async function listLicencesFor(pfx, meta) { return await listLicencesScoped(pfx, meta); }
let LICSTATE = {}, LICQ = [], LICQ_RUN = false, LICQ_SEQ = 0;
function licExpired(l) {
  if (!l || !l.expires) return false;
  var d = String(l.expires).slice(0, 10); if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return false;
  var n = new Date();
  var t = n.getFullYear() + "-" + String(n.getMonth() + 1).padStart(2, "0") + "-" + String(n.getDate()).padStart(2, "0");
  return d < t;
}
function licLastVerified(u, pfx) { return lsJSON(licVerifyKey(u, pfx), null); }
function licRecordVerified(u, ok, kind, pfx) { lsSet(licVerifyKey(u, pfx), JSON.stringify({ ok: !!ok, k: (kind && kind.k) || "", at: Date.now() })); }
function licRank(l, pfx) {
  if (!l) return -1e9;
  var s = 0;
  var prev = licLastVerified(l.uuid, pfx);
  if (prev && prev.ok && (l.role || 0) >= 4 && !licExpired(l)) s += 1000;
  else if (prev && !prev.ok) s -= 500;
  if (licExpired(l)) s -= 200;
  s += (l.role || 0) * 10;
  return s;
}
async function verifyLic(u, seq, pfx) {
  pfx = pfx || DEDCONN;
  if (!tcsAccepted(pfx)) return null;
  var cur = LICSTATE[u];
  if (cur && cur.state !== "checking" && cur.state !== "unknown") return cur;
  try {
    await callOn(pfx, "list_projects", { licenseUuid: u, limit: 1, page: 0 }, { timeout: VERIFY_TIMEOUT_MS });
    if (seq != null && seq !== LICQ_SEQ) return null;
    LICSTATE[u] = { state: "ready", kind: null, at: Date.now() };
    licRecordVerified(u, true, null, pfx);
  } catch (e) {
    if (seq != null && seq !== LICQ_SEQ) return null;
    var k = classifyFailure(e);
    if (k.k === "schema") {
      LICSTATE[u] = { state: "ready", kind: null, at: Date.now(), schema: k };
      licRecordVerified(u, true, null, pfx);
      return LICSTATE[u];
    }
    if (isDeterministic(k)) {
      LICSTATE[u] = { state: "blocked", kind: k, at: Date.now() };
      licRecordVerified(u, false, k, pfx);
    } else {
      LICSTATE[u] = { state: "checking", kind: k, at: Date.now(), nonAnswer: true };
    }
  }
  return LICSTATE[u];
}
async function licVerifyLoop(seq) {
  if (LICQ_RUN) return; LICQ_RUN = true;
  try {
    while (LICQ.length) {
      if (seq != null && seq !== LICQ_SEQ) return;
      var u = LICQ.shift();
      if (!u || !LICSTATE[u] || LICSTATE[u].state !== "checking") continue;
      await verifyLic(u, seq);
      if (seq != null && seq !== LICQ_SEQ) return;
      fireHook("onLicenceStates", LICSTATE);
    }
  } finally {
    LICQ_RUN = false;
    if (LICQ.length && seq === LICQ_SEQ && hasBridge()) licVerifyLoop(seq);
  }
}
function licPrioritiseVisible(pfx) {
  var lics = CONNENTS[pfx || DEDCONN] || [];
  LICQ = lics.filter(function (l) { return (LICSTATE[l.uuid] || {}).state === "checking"; })
    .sort(function (a, b) { return licRank(b, pfx) - licRank(a, pfx); })
    .map(function (l) { return l.uuid; });
  if (!LICQ_RUN && LICQ.length && hasBridge()) licVerifyLoop(LICQ_SEQ);
}
function licStateLabel(l) {
  var st = LICSTATE[l.uuid] || { state: "checking" };
  var exp = licExpired(l) ? ("expired " + String(l.expires).slice(0, 10)) : "";
  if (st.state === "checking") {
    var note = st.nonAnswer ? "didn’t answer — re-checking" : "checking…";
    return { sel: true, grp: "checking", note: exp ? (note + " · " + exp) : note };
  }
  if (st.state === "ready") return { sel: true, grp: "ready", note: exp ? ("expired " + String(l.expires).slice(0, 10) + " · still readable") : "" };
  var k = (st.kind && st.kind.k) || "";
  var why = "Not readable via the MCP Server";
  if (k === "rights") why = "Your role on this licence can’t read it via the MCP";
  else if (k === "appauth") why = "This account isn’t authorised for MCP yet";
  else if (k === "xregion") why = "Lives on a different regional server";
  else if (k === "notfound") why = "Not found on this server";
  else if (k === "drift") why = "This server’s MCP build can’t serve it";
  else if (k === "allowlist") why = "This artifact isn’t authorised to read it";
  return { sel: false, grp: "blocked", note: exp ? (why + " · expired " + String(l.expires).slice(0, 10)) : why };
}
function licResetVerification() {
  LICQ_SEQ++; LICSTATE = {}; LICQ = [];
  fireHook("onLicenceStates", LICSTATE);
}
async function probeConn(pfx) {
  var cfg = connCfg(pfx);
  var out = { prefix: pfx, state: "unreachable", env: cfg.env === "stage" ? "stage" : "production", licCount: 0, regions: [], kind: null, readable: null };
  try {
    var l = await listLicencesFor(pfx, out);
    var ents = (l && (l.entities || l)) || []; if (!Array.isArray(ents)) ents = [];
    CONNENTS[pfx] = ents; out.licCount = ents.length;
    var seen = {}, order = [];
    ents.forEach(function (x) { var r = x && x.region; if (r && !seen[r]) { seen[r] = 1; order.push(r); } });
    out.regions = order; out.state = ents.length ? "ready" : "empty";
  } catch (e) { out.kind = classifyFailure(e); out.state = stateFromKind(out.kind); return out; }
  if (out.state === "ready") {
    var cand = (CONNENTS[pfx] || []).slice().sort(function (a, b) { return licRank(b, pfx) - licRank(a, pfx); }).slice(0, PROBE_N);
    var lastK = null, refused = 0;
    out.readable = false; out.refusedLics = [];
    for (var i = 0; i < cand.length; i++) {
      var lic = cand[i];
      try {
        await callOn(pfx, "list_projects", { licenseUuid: lic.uuid, limit: 1, page: 0 }, { timeout: PROBE_TIMEOUT_MS });
        out.readable = true; out.readableLic = lic.name || ""; out.readableLicUuid = lic.uuid; break;
      } catch (e2) {
        lastK = classifyFailure(e2);
        if (lastK.k === "schema") { out.readable = true; out.readableLic = lic.name || ""; out.readableLicUuid = lic.uuid; out.schemaIssue = true; lastK = null; break; }
        refused++;
        out.probedLic = lic.name || "";
        out.refusedLics.push({ uuid: lic.uuid, name: lic.name || "", kind: lastK });
      }
    }
    out.probedRefused = refused; out.probedTried = cand.length;
    if (!out.readable && lastK) {
      out.kind = lastK;
      out.state = isDeterministic(lastK) ? stateFromKind(lastK) : "ready";
      out.unknownReadability = !isDeterministic(lastK);
    } else if (out.readable && refused) {
      out.partial = refused;   
    }
  }
  try {
    console.log("[conn] " + pfx + " state=" + out.state + " licences=" + out.licCount +
      " accounts=" + (out.accounts == null ? "n/a" : out.accounts) +
      " usable=" + (out.usable == null ? "n/a" : out.usable) +
      " gated=" + (out.gated == null ? "n/a" : out.gated) +
      " refused=" + ((out.licSkipped && out.licSkipped.length) || 0) +
      " empties=" + (out.licEmpties || 0) + " dupes=" + (out.licDupes || 0) +
      (out.kind ? (" cause=" + out.kind.k) : ""));
  } catch (_e) {}
  return out;
}
async function probeConnections() {
  var g = ++_connGen, started = Date.now(), all = connOrder();
  all.forEach(function (c) { if (!CONNSTATE[c.prefix]) CONNSTATE[c.prefix] = { prefix: c.prefix, state: "unchecked", env: c.env }; });
  var list = all.filter(function (c) { return tcsAccepted(c.prefix); });
  if (!list.length) { CONNPROBED = Date.now(); return { outcome: "noconsent", contacted: 0, total: all.length }; }
  var rs = await Promise.all(list.map(function (c) {
    return probeConn(c.prefix).catch(function (e) {
      var k = classifyFailure(e);
      return { prefix: c.prefix, state: stateFromKind(k), kind: k, licCount: 0, regions: [], env: c.env };
    });
  }));
  if (g !== _connGen) return { outcome: "superseded" };
  rs.forEach(function (r) {
    var cur = CONNSTATE[r.prefix];
    if (cur && cur._t && cur._t > started) return;
    r._t = Date.now(); CONNSTATE[r.prefix] = r;
  });
  CONNPROBED = Date.now();
  saveConnState();
  var stOf = function (p) { return CONNSTATE[p]; };
  var ready = list.map(function (c) { return stOf(c.prefix); }).filter(function (x) { return x && x.state === "ready"; });
  var sel = list.map(function (c) { return stOf(c.prefix); }).filter(function (x) { return x && CONN_SELECTABLE[x.state]; });
  var cur = DEDCONN, curSt = cur ? stOf(cur) : null;
  if (cur && curSt && CONN_SELECTABLE[curSt.state]) return { outcome: "current-ok", prefix: cur, state: curSt, ready: ready.length, contacted: list.length, total: all.length };
  if (cur && curSt && !CONN_SELECTABLE[curSt.state]) return { outcome: "current-blocked", prefix: cur, state: curSt, ready: ready.length, contacted: list.length, total: all.length };
  if (ready.length) return { outcome: "auto-ready", prefix: ready[0].prefix, state: ready[0], ready: ready.length, contacted: list.length, total: all.length };
  if (sel.length) return { outcome: "auto-selectable", prefix: sel[0].prefix, state: sel[0], ready: 0, contacted: list.length, total: all.length };
  var worst = list.map(function (c) { return stOf(c.prefix); })
    .filter(function (x) { return x && x.kind; })
    .sort(function (a, b) { return (_CAUSE_RANK[b.kind.k] || 0) - (_CAUSE_RANK[a.kind.k] || 0); })[0];
  return { outcome: worst ? "none-selectable" : "none-answered", state: worst || null, ready: 0, contacted: list.length, total: all.length };
}
async function discoverLicences(seq) {
  DISC_ERR = null;
  var pfx = DEDCONN;
  if (!pfx) { LICENSES = []; DISC_ERR = { k: "noconn", t: "No Revizto MCP connection selected", d: "Open the Connections panel and dedicate a connection." }; return { licences: [], err: DISC_ERR }; }
  if (!tcsAccepted(pfx)) { DISC_ERR = FAIL_TEXT.noconsent(); return { licences: [], err: DISC_ERR }; }
  var ents = null, err = null;
  var dmeta = { accounts: 0, accountsRaw: 0, usable: 0, gated: 0, gatedList: null, licSkipped: null, availMsg: "", licDupes: 0, licEmpties: 0 };
  try {
    var l = await listLicencesFor(pfx, dmeta);
    ents = (l && (l.entities || l)) || []; if (!Array.isArray(ents)) ents = [];
    CONNENTS[pfx] = ents;
  } catch (e) { err = classifyFailure(e); }
  if (seq != null && seq !== reqSeq) return { aborted: true };
  var prev = CONNSTATE[pfx] || { prefix: pfx };
  if (err) {
    CONNSTATE[pfx] = Object.assign({}, prev, dmeta, { _t: Date.now(), state: stateFromKind(err), kind: err, licCount: 0 });
    DISC_ERR = err;
  } else {
    var seen = {}, order = [];
    ents.forEach(function (x) { var r = x && x.region; if (r && !seen[r]) { seen[r] = 1; order.push(r); } });
    CONNSTATE[pfx] = Object.assign({}, prev, dmeta, { _t: Date.now(), state: ents.length ? "ready" : "empty", kind: null, licCount: ents.length, regions: order });
  }
  saveConnState();
  var list = (ents || []).filter(function (x) { return x && x.uuid; });
  list.forEach(function (x) { x._conns = [pfx]; });
  LICENSES = list.sort(function (a, b) { return String(a.name || "").localeCompare(String(b.name || "")); });
  if (!LICENSES.length) {
    var dst = CONNSTATE[pfx] || null;
    var dkind = (dst && dst.kind) || DISC_ERR || null;
    var generic = !dkind || !dkind.k || dkind.k === "error";
    var connected = !!(dst && (dst.state === "ready" || dst.state === "empty"));
    if (!allConnectors().length || !DEDCONN || (!connected && generic)) DISC_ERR = noconnErr();
    else if (!generic) DISC_ERR = dkind;
    else DISC_ERR = nolic(dst || {});
  }
  LICQ_SEQ = (seq != null ? seq : reqSeq);
  var keep = LICSTATE || {};
  LICSTATE = {};
  LICENSES.forEach(function (l) {
    var p = keep[l.uuid];
    LICSTATE[l.uuid] = (p && (p.state === "ready" || p.state === "blocked")) ? p : { state: "checking", kind: null, at: 0 };
  });
  var st = CONNSTATE[pfx];
  if (st && st.readableLicUuid && LICSTATE[st.readableLicUuid] && LICSTATE[st.readableLicUuid].state === "checking")
    LICSTATE[st.readableLicUuid] = { state: "ready", kind: null, at: Date.now() };
  (st && st.refusedLics || []).forEach(function (r) {
    if (!LICSTATE[r.uuid] || LICSTATE[r.uuid].state !== "checking" || !r.kind) return;
    LICSTATE[r.uuid] = isDeterministic(r.kind)
      ? { state: "blocked", kind: r.kind, at: Date.now() }
      : { state: "checking", kind: r.kind, at: Date.now(), nonAnswer: true };   
  });
  if (LICENSES.length && !LICENSES.find(function (x) { return x.uuid === LIC; })) {
    LIC = LICENSES.slice().sort(function (a, b) { return licRank(b, pfx) - licRank(a, pfx); })[0].uuid;
    lsSet(LICKEY(pfx), LIC);
  }
  LICQ = LICENSES.filter(function (l) { return l.uuid !== LIC && (LICSTATE[l.uuid] || {}).state === "checking"; })
    .sort(function (a, b) { return licRank(b, pfx) - licRank(a, pfx); })
    .map(function (l) { return l.uuid; });
  saveConnState();
  return { licences: LICENSES, err: DISC_ERR, meta: dmeta };
}
let PROJECTS_ALL = [], PRJ_TRUNCATED = false, PRJ_TOTAL = null;
let PRJ_UNREADABLE = 0, PRJ_EXTRAS_OFF = [], PRJ_ISO_CAPPED = false;   
let SHOW_ARCHIVED = (lsGet(LS_SHOWARCH_KEY()) === "1");
const PRJ_ISOLATE_MAX = 60;
const PRJ_EXTRA_OFF = Object.create(null);   
function prjExtrasOff(pfx) { return Object.keys(PRJ_EXTRA_OFF[pfx] || {}); }
function prjExtrasReset() { Object.keys(PRJ_EXTRA_OFF).forEach(function (k) { delete PRJ_EXTRA_OFF[k]; }); }
async function listProjectsAll(pfx, licUuid, seq, opts) {
  const want = (opts && opts.include) || ["revision", "lastActive", "has3d"];
  const out = []; let truncated = false, pages = 0, total = null, exact = false;
  const unreadableAt = [], dropped = []; let isoCalls = 0, isoCapped = false;
  async function readPage(limit, page) {
    for (let guard = 0; guard <= want.length; guard++) {
      const off = PRJ_EXTRA_OFF[pfx] || {};
      const inc = want.filter(function (x) { return !off[x]; });
      try {
        const r = await callOn(pfx, "list_projects", { licenseUuid: licUuid, limit: limit, page: page, include: inc });
        if (r && r.error) throw localErr("error", String(r.error));
        return r;
      } catch (e) {
        const m = (e && (e.mcpMsg || e.message)) || "";
        if ((e && e.connLocal) || !isSchemaRejection(m)) throw e;
        const hit = schemaRowFields(m).map(function (x) { return x.field; }).filter(function (f) { return inc.indexOf(f) >= 0; });
        if (!hit.length) throw e;              
        (PRJ_EXTRA_OFF[pfx] = PRJ_EXTRA_OFF[pfx] || Object.create(null));
        hit.forEach(function (f) { PRJ_EXTRA_OFF[pfx][f] = 1; if (dropped.indexOf(f) < 0) dropped.push(f); });
        try { console.warn("[conn/P15] list_projects: " + hit.join(", ") + " rejected by the server's own schema; re-read without it"); } catch (_) {}
      }
    }
    throw localErr("error", "list_projects: every requested extra was rejected and the page still failed");
  }
  function rowsOf(r) { return Array.isArray(r && r.entities) ? r.entities : (Array.isArray(r) ? r : []); }
  function isRowSchema(e) { return !!(e && !e.connLocal && isSchemaRejection(e.mcpMsg || e.message) && schemaRowFields(e.mcpMsg || e.message).length); }
  async function isolate(page) {
    const rows = []; const per = 10, sub = MCP_PAGE_MAX / per;
    for (let j = 0; j < sub; j++) {
      const q = page * sub + j;
      if (++isoCalls > PRJ_ISOLATE_MAX) { isoCapped = true; return { rows: rows, short: false, capped: true }; }
      try {
        const r = await readPage(per, q);
        if (seq != null && seq !== reqSeq) return { abort: true };
        const a = rowsOf(r); if (r && typeof r.count === "number") total = r.count;
        rows.push.apply(rows, a);
        if (a.length < per) return { rows: rows, short: true };
      } catch (e) {
        if (seq != null && seq !== reqSeq) return { abort: true };
        if (!isRowSchema(e)) throw e;
        for (let k = 0; k < per; k++) {
          const idx = q * per + k;
          if (++isoCalls > PRJ_ISOLATE_MAX) { isoCapped = true; return { rows: rows, short: false, capped: true }; }
          try {
            const r1 = await readPage(1, idx);
            if (seq != null && seq !== reqSeq) return { abort: true };
            const a1 = rowsOf(r1); if (r1 && typeof r1.count === "number") total = r1.count;
            if (!a1.length) return { rows: rows, short: true };
            rows.push.apply(rows, a1);
          } catch (e1) {
            if (seq != null && seq !== reqSeq) return { abort: true };
            if (!isRowSchema(e1)) throw e1;
            unreadableAt.push(idx);
          }
        }
      }
    }
    return { rows: rows, short: false };
  }
  for (let page = 0; page < PRJ_PAGE_CAP; page++) {
    let arr, short;
    try {
      const r = await readPage(MCP_PAGE_MAX, page);
      if (seq != null && seq !== reqSeq) return { abort: true };
      arr = rowsOf(r);
      if (r && typeof r.count === "number") total = r.count;
      short = arr.length < MCP_PAGE_MAX;
    } catch (e) {
      if (seq != null && seq !== reqSeq) return { abort: true };
      if (!isRowSchema(e)) throw e;
      const iso = await isolate(page);
      if (iso.abort) return { abort: true };
      arr = iso.rows; short = iso.short;   
    }
    pages++; out.push.apply(out, arr);
    if (short) {
      const held = out.length + unreadableAt.length;
      exact = (total != null && total >= held);
      return { arr: out, pages: pages, truncated: isoCapped || (exact ? (total > held) : false), total: total, exactTotal: exact,
        unreadable: unreadableAt.length, unreadableAt: unreadableAt.slice(), droppedExtras: dropped.slice(), extrasOff: prjExtrasOff(pfx), isolationCapped: isoCapped };
    }
    if (page === PRJ_PAGE_CAP - 1) truncated = true;
  }
  const held2 = out.length + unreadableAt.length;
  exact = (total != null && total >= held2);
  return { arr: out, pages: pages, truncated: isoCapped || (exact ? (total > held2) : truncated), total: total, exactTotal: exact,
    unreadable: unreadableAt.length, unreadableAt: unreadableAt.slice(), droppedExtras: dropped.slice(), extrasOff: prjExtrasOff(pfx), isolationCapped: isoCapped };
}
function prjIsActive(p) { return !!p && p.archived !== true && p.frozen !== true; }
function prjTag(p) { if (!p) return ""; if (p.archived === true) return "Archived"; if (p.frozen === true) return "Frozen"; return ""; }
function setProjects(arr, truncatedFlag, total) { PROJECTS_ALL = arr || []; PRJ_TRUNCATED = !!truncatedFlag; PRJ_TOTAL = (total == null ? null : total); }
 function projVisible() { return SHOW_ARCHIVED ? PROJECTS_ALL.slice() : PROJECTS_ALL.filter(prjIsActive); }
 function projArchivedCount() { return PROJECTS_ALL.filter(function (p) { return !prjIsActive(p); }).length; }
function pickDefaultProject(list) {
  var src = (list || []).filter(prjIsActive);
  if (!src.length) return "";
  return src.slice().sort(function (a, b) { return String(b.lastActive || b.updated || "").localeCompare(String(a.lastActive || a.updated || "")); })[0].uuid;
}
function setShowArchived(v) {
  var jobActive = hostHook("jobActive");
  if (jobActive && jobActive()) {
    var cur = PROJECTS_ALL.filter(function (p) { return p.uuid === PRJ; });
    var willHide = !v && PRJ && (!cur.length || !prjIsActive(cur[0]));
    if (willHide) return { refused: true, reason: "job", title: "Bulk update running", body: "A bulk update is running on an archived project. Pause or stop it before hiding archived projects." };
  }
  SHOW_ARCHIVED = !!v;
  lsSet(LS_SHOWARCH_KEY(), SHOW_ARCHIVED ? "1" : "0");
  var vis = projVisible();
  if (PRJ && !vis.some(function (p) { return p.uuid === PRJ; })) {
    var n = pickDefaultProject(PROJECTS_ALL);
    setProject(n || "");
    return { refused: false, reselected: true, projectUuid: PRJ };
  }
  return { refused: false, reselected: false };
}
function setProject(uuid) {
  PRJ = uuid || "";
  lsSet(PRJKEY(DEDCONN), PRJ);
  fireHook("onProjectChange", PRJ);
}
function setLicence(uuid) {
  LIC = uuid || "";
  lsSet(LICKEY(DEDCONN), LIC);
  resetBelowLicence();
  fireHook("onLicenceChange", LIC);
}
function resetBelowLicence() {
  PROJECTS_ALL = []; PRJ_TRUNCATED = false; PRJ_TOTAL = null; PRJ_UNREADABLE = 0; PRJ_EXTRAS_OFF = []; PRJ_ISO_CAPPED = false;
  _projectsFor = ""; _projectsFailedFor = "";
  fireHook("resetDerived");
}
let _projectsFor = "", _projectsFailedFor = "";
function ensureProjectsForSelectedLicence(licUuid) {
  var lic = licUuid || LIC;
  if (!lic) return null;
  if (_projectsFor === lic) return null;
  if (_projectsFailedFor === lic) return null;
  var st = LICSTATE[lic];
  if (st && st.state === "blocked") return null;    
  if (!hasBridge()) return null;
  if (!tcsAccepted(DEDCONN)) return null;           
  return loadProjects(lic);
}
function projectsRecheck() {
  _projectsFor = ""; _projectsFailedFor = "";
  if (!LIC || !hasBridge() || !tcsAccepted(DEDCONN)) return null;
  var st = LICSTATE[LIC];
  if (st && st.state === "blocked") return null;
  return loadProjects(LIC);
}
async function loadProjects(licUuid) {
  var lic = licUuid || LIC;
  if (!lic) return null;
  var seq = ++reqSeq;
  _projectsFor = lic;
  try {
    var res = await listProjectsAll(DEDCONN, lic, seq);
    if (res.abort) return null;
    if (seq !== reqSeq) return null;
    setProjects(res.arr || [], res.truncated, res.total);
    PRJ_UNREADABLE = res.unreadable || 0; PRJ_EXTRAS_OFF = (res.extrasOff || []).slice(); PRJ_ISO_CAPPED = !!res.isolationCapped;
    var vis = projVisible();
    if (PRJ && !vis.some(function (p) { return p.uuid === PRJ; })) { PRJ = ""; fireHook("onProjectChange", PRJ); }
    fireHook("onProjectsLoaded", { projects: PROJECTS_ALL, truncated: PRJ_TRUNCATED, total: PRJ_TOTAL, pages: res.pages, exactTotal: res.exactTotal, unreadable: PRJ_UNREADABLE, extrasOff: PRJ_EXTRAS_OFF.slice(), isolationCapped: PRJ_ISO_CAPPED });
    return { projects: PROJECTS_ALL, truncated: PRJ_TRUNCATED, total: PRJ_TOTAL, pages: res.pages, exactTotal: res.exactTotal, unreadable: PRJ_UNREADABLE, extrasOff: PRJ_EXTRAS_OFF.slice(), isolationCapped: PRJ_ISO_CAPPED };
  } catch (e) {
    if (seq !== reqSeq) return null;
    if (_projectsFor === lic) _projectsFor = "";
    _projectsFailedFor = lic;
    var k = classifyFailure(e);
    fireHook("onProjectsFailed", k);
    return { err: k };
  }
}
const CONN_FATAL = { appauth: 1, rights: 1, xregion: 1, notfound: 1 };
let LIC_FF_NOTE = "";
async function resolveConn(licUuid, seq) {
  var lic = (LICENSES || []).find(function (l) { return l.uuid === licUuid; });
  if (!lic) return null;
  var cached = lsGet(connForLicKey(licUuid));
  var all = (lic._conns || []).slice();
  var pin = (cached && all.indexOf(cached) >= 0) ? cached : ((all.indexOf(DEDCONN) >= 0) ? DEDCONN : null);
  async function probe(p) {
    try {
      var res = await listProjectsAll(p, licUuid, seq);
      if (res && res.abort) return { abort: true };
      return { ok: true, arr: res.arr, truncated: !!res.truncated, pages: res.pages, total: res.total, unreadable: res.unreadable || 0, extrasOff: res.extrasOff || [], isolationCapped: !!res.isolationCapped };
    } catch (e) {
      if (seq != null && seq !== reqSeq) return { abort: true };
      return { kind: classifyFailure(e) };
    }
  }
  var lastKind = null;
  if (pin) {
    var r = await probe(pin);
    if (r.abort) return null;
    if (r.ok) { lsSet(connForLicKey(licUuid), pin); return { conn: pin, projects: r.arr, truncated: r.truncated, total: r.total, unreadable: r.unreadable, extrasOff: r.extrasOff, isolationCapped: r.isolationCapped }; }
    lastKind = r.kind;
    if (!(r.kind && CONN_FATAL[r.kind.k])) return { hold: true, fail: r.kind };
    lsDel(connForLicKey(licUuid));
  }
  var cands = all.filter(function (p) { return p !== pin; });
  for (var i = 0; i < cands.length; i++) {
    var p2 = cands[i];
    var jobActive = hostHook("jobActive");
    if (jobActive && jobActive() && p2 !== DEDCONN) continue;   
    var rr = await probe(p2);
    if (rr.abort) return null;
    if (rr.ok) { lsSet(connForLicKey(licUuid), p2); return { conn: p2, projects: rr.arr, truncated: rr.truncated, total: rr.total, unreadable: rr.unreadable, extrasOff: rr.extrasOff, isolationCapped: rr.isolationCapped }; }
    lastKind = rr.kind;
  }
  return { fail: lastKind };
}
async function licFallForward(badUuid, seq) {
  LIC_FF_NOTE = "";
  var cands = (LICENSES || []).filter(function (l) { return l && l.uuid && l.uuid !== badUuid && (l._conns || []).length; });
  if (!cands.length) return null;
  cands.sort(function (a, b) { return (b.role || 0) - (a.role || 0); });
  var tried = 0;
  for (var i = 0; i < cands.length && tried < LIC_FF_MAX; i++) {
    var l = cands[i]; tried++;
    var r = await resolveConn(l.uuid, seq);
    if (seq != null && seq !== reqSeq) return null;
    if (r && r.projects) {
      var was = (LICENSES || []).find(function (x) { return x.uuid === badUuid; });
      LIC = l.uuid; lsSet(LICKEY(DEDCONN), LIC);
      LIC_FF_NOTE = "Switched to “" + (l.name || "another licence") + "” — " + ((was && was.name) ? "“" + was.name + "”" : "the previously selected licence") + " cannot be read through the MCP Server.";
      return r;
    }
  }
  return null;
}
function dedicate(pfx, opts) {
  opts = opts || {};
  var cfg = allConnectors().find(function (c) { return c.prefix === pfx; });
  if (!cfg) return { ok: false, reason: "unknown" };
  if (pfx === DEDCONN) return { ok: true, unchanged: true };
  var jobActive = hostHook("jobActive");
  if (jobActive && jobActive()) {
    return { ok: false, reason: "job", title: "Bulk update running", body: "A bulk update is running against the current connection. Pause or stop it before switching connection." };
  }
  var prev = DEDCONN;
  DEDCONN = pfx;
  lsSet(LS_DED_KEY(), pfx);
  fireHook("relockReadOnly", pfx);
  LIC = lsGet(LICKEY(pfx)) || "";
  PRJ = lsGet(PRJKEY(pfx)) || "";
  PROJECTS_ALL = []; PRJ_TRUNCATED = false; PRJ_TOTAL = null; PRJ_UNREADABLE = 0; PRJ_EXTRAS_OFF = []; PRJ_ISO_CAPPED = false;
  _projectsFor = ""; _projectsFailedFor = "";
  LICQ_SEQ++; LICSTATE = {}; LICQ = []; LICENSES = [];
  reqSeq++;
  fireHook("dropStagedJob", prev);
  fireHook("resetDerived");
  DISC_ERR = null; LIC_FF_NOTE = "";
  _connNames = null;
  if (!CONNSTATE[pfx]) CONNSTATE[pfx] = { prefix: pfx, state: "unchecked", env: cfg.env };
  fireHook("onConnectionChange", pfx);
  if (!tcsAccepted(pfx)) return { ok: true, consentRequired: true, prefix: pfx };
  if (!opts.defer && hasBridge()) { try { discoverLicences(reqSeq); } catch (e) {} }
  return { ok: true, prefix: pfx, loaded: !opts.defer };
}
function resetCache() {
  connGoneReset();
  learnedStripReset();
  CONNENTS = {};
  LICSTATE = {}; LICQ = []; LICQ_SEQ++;
  prjExtrasReset();
  PROJECTS_ALL = []; PRJ_TRUNCATED = false; PRJ_TOTAL = null; PRJ_UNREADABLE = 0; PRJ_EXTRAS_OFF = []; PRJ_ISO_CAPPED = false;
  _projectsFor = ""; _projectsFailedFor = "";
  CONNPROBED = 0;
  reqSeq++;
  fireHook("resetDerived");
}
var CONN_CORE = Object.freeze({
  version: CONN_STD_VERSION,
  HOSTCFG: HOSTCFG, hasBridge: hasBridge, setHostMeta: setHostMeta, onContractHit: onContractHit,
  K: K, LICKEY: LICKEY, PRJKEY: PRJKEY, TCS_KEYF: TCS_KEYF, licVerifyKey: licVerifyKey,
  MCP_MAX_CONC: MCP_MAX_CONC, RL_WAIT_CEIL: RL_WAIT_CEIL, RL_RECOVER_AFTER: RL_RECOVER_AFTER,
  CALL_TIMEOUT_MS: CALL_TIMEOUT_MS, PROBE_TIMEOUT_MS: PROBE_TIMEOUT_MS, VERIFY_TIMEOUT_MS: VERIFY_TIMEOUT_MS,
  MCP_PAGE_MAX: MCP_PAGE_MAX, PRJ_PAGE_CAP: PRJ_PAGE_CAP, PROBE_N: PROBE_N, LIC_FF_MAX: LIC_FF_MAX,
  SWEEP_STALE_MS: SWEEP_STALE_MS, MEANING_ARGS: MEANING_ARGS, MCP_WRITE_RE: MCP_WRITE_RE,
  ORPHAN_MAX: ORPHAN_MAX, ORPHAN_TTL_MS: ORPHAN_TTL_MS,
  CONN_UUID_RE: CONN_UUID_RE, CONN_NAME_RE: CONN_NAME_RE, connIdOf: connIdOf, isConnPrefix: isConnPrefix, normPrefix: normPrefix,
  loadConns: loadConns, saveConns: saveConns, addUserConn: addUserConn, allConnectors: allConnectors,
  connCfg: connCfg, connHas: connHas, connInstalled: connInstalled, connDeclaredTools: connDeclaredTools,
  connOrder: connOrder, connLabel: connLabel, connHostNames: connHostNames, connRegionMix: connRegionMix,
  connHomeRegion: connHomeRegion, shortId: shortId,
  REGION_NAMES: REGION_NAMES, regionName: regionName,
  ARG_CONTRACT: ARG_CONTRACT, CONTRACT_CAPTURED: CONTRACT_CAPTURED, contractCheck: contractCheck,
  unknownPropsIn: unknownPropsIn, LEARNED_STRIP: LEARNED_STRIP, learnStrip: learnStrip,
  learnedStripFor: learnedStripFor, learnedStripReset: learnedStripReset, applyLearnedStrip: applyLearnedStrip,
  contractHits: function () { return CONTRACT_HITS.slice(); },
  FAIL_TEXT: FAIL_TEXT, FAIL_KINDS: FAIL_KINDS, FAIL_KINDS_CLASSIFIED: FAIL_KINDS_CLASSIFIED,
  FAIL_KINDS_SYNTHESISED: FAIL_KINDS_SYNTHESISED, mcpFailKind: mcpFailKind, localFailKind: localFailKind,
  classifyFailure: classifyFailure, localErr: localErr, isSchemaRejection: isSchemaRejection,
  schemaPointers: schemaPointers, schemaRowFields: schemaRowFields, noconnErr: noconnErr, nolic: nolic,
  stateFromKind: stateFromKind, CONN_SELECTABLE: CONN_SELECTABLE, CONN_STATE_LABEL: CONN_STATE_LABEL,
  connTier: connTier, DET_KINDS: DET_KINDS, isDeterministic: isDeterministic, CAUSE_RANK: _CAUSE_RANK,
  CALL_NO_RETRY: CALL_NO_RETRY, esc: esc,
  TCS_VERSION: TCS_VERSION, tcsAccepted: tcsAccepted, tcsRecord: tcsRecord, tcsMakeRecord: tcsMakeRecord,
  tcsStore: tcsStore, assertConsent: assertConsent,
  readOnly: HOSTCFG.readOnly, readOnlyRefuses: readOnlyRefuses,
  writeGateOpen: writeGateOpen, writeDispatchOpen: writeDispatchOpen,
  callOn: callOn, mcp: mcp, bridgeCall: bridgeCall, mcpPacingState: mcpPacingState,
  connGoneReset: connGoneReset, prjExtrasReset: prjExtrasReset, prefixOfTool: prefixOfTool, CONN_GONE: CONN_GONE, CONN_PROVEN: CONN_PROVEN,
  listLicencesScoped: listLicencesScoped, listLicencesFor: listLicencesFor, discoverLicences: discoverLicences,
  probeConn: probeConn, probeConnections: probeConnections, verifyLic: verifyLic, licVerifyLoop: licVerifyLoop,
  licPrioritiseVisible: licPrioritiseVisible, licStateLabel: licStateLabel, licResetVerification: licResetVerification,
  licRank: licRank, licExpired: licExpired, licLastVerified: licLastVerified, LIC_OPTS: LIC_OPTS,
  listProjectsAll: listProjectsAll, loadProjects: loadProjects, ensureProjectsForSelectedLicence: ensureProjectsForSelectedLicence,
  projectsRecheck: projectsRecheck,
  prjIsActive: prjIsActive, prjTag: prjTag, projVisible: projVisible, projArchivedCount: projArchivedCount,
  pickDefaultProject: pickDefaultProject, setShowArchived: setShowArchived, setProjects: setProjects,
  PRJ_ISOLATE_MAX: PRJ_ISOLATE_MAX, prjExtrasOff: prjExtrasOff,
  resolveConn: resolveConn, licFallForward: licFallForward, CONN_FATAL: CONN_FATAL,
  dedicate: dedicate, setLicence: setLicence, setProject: setProject, resetBelowLicence: resetBelowLicence,
  resetCache: resetCache, saveConnState: saveConnState,
  state: function () {
    return {
      dedconn: DEDCONN, licence: LIC, project: PRJ, licences: LICENSES, licStates: LICSTATE,
      connState: CONNSTATE, connEnts: CONNENTS, connSeen: CONN_SEEN, probedAt: CONNPROBED,
      projects: PROJECTS_ALL, projectsTruncated: PRJ_TRUNCATED, projectsTotal: PRJ_TOTAL,
      projectsUnreadable: PRJ_UNREADABLE, projectsExtrasOff: PRJ_EXTRAS_OFF.slice(), projectsIsolationCapped: PRJ_ISO_CAPPED,
      showArchived: SHOW_ARCHIVED, discErr: DISC_ERR, ffNote: LIC_FF_NOTE, seq: reqSeq
    };
  }
});
if (typeof globalThis !== "undefined") globalThis.CONN_CORE = CONN_CORE;
