/* Example view: Issue snapshot. Replace this file with your own reads and renders.

   The page calls these functions from here. Keep their names:
     appRead()               the main action (the button in the context bar)
     appReset()              clear every figure; called on any connection, licence or project change
     appOnProjectChange(p)   optional: a project was chosen (p.uuid, p.title)
     appOnTab(id)            optional: a view was shown (redraw a chart that was hidden)
     appFilterCount()        optional: how many filters are on (shown beside the tabs)
   What the page gives you:
     callOn(prefix, tool, args, {timeout})  one Revizto MCP tool call on the connection the user chose. It refuses
                             before the wire if the Terms are not accepted, the tool is not declared in your config,
                             or an argument is not in its declared list.
     classifyFailure(e)      any failure (the page's own refusals and the server's) -> {k, t, d}: show t and d, never
                             your own guess at the cause
     connMsg(kind, html)     the status line under the context bar ("info", "ok", "warn", "err")
     esc(s)                  escape text for HTML: every value from the server goes through it
     setDataBadge(mode)      "none", "reading", "live", "empty"
     showAnalytics(on)       switch between the setup card and your views
     download(name, text, mime)  save a file (through the viewer's downloads capability on claude.ai)
     S.conn.prefix, currentProject()  the chosen connection and project
   Check abort() after every await: the user can switch project while a call is in flight. */
let READ_SEQ = 0;
const EX = {live: null, status: null, prio: null};
const fmtN = n => (typeof n === "number" ? n : 0).toLocaleString("en-GB");
const pct = (n, d) => d ? Math.round(n * 100 / d) + "%" : "—";
const PRIO_ORDER = ["blocker", "critical", "major", "minor", "trivial", "none"];
const PRIO_LABEL = {blocker: "Blocker", critical: "Critical", major: "Major", minor: "Minor", trivial: "Trivial", none: "No priority"};

function readInvalidate() { READ_SEQ++; }

function appReset() {
  EX.live = null; EX.status = null; EX.prio = null;
  ["exTotal", "exTodo", "exTrack", "exDone"].forEach(id => { const el = document.getElementById(id); if (el) el.textContent = "—"; });
  ["exTodoP", "exTrackP", "exDoneP"].forEach(id => { const el = document.getElementById(id); if (el) el.textContent = ""; });
  const pr = document.getElementById("exPrio"); if (pr) pr.innerHTML = "";
  const tb = document.querySelector("#exTable tbody"); if (tb) tb.innerHTML = "";
  const ld = document.getElementById("ovLead"); if (ld) ld.textContent = "Nothing read yet";
  const ex = document.getElementById("btnExport"); if (ex) ex.disabled = true;
}

function appOnProjectChange(p) {
  connMsg("info", "<b>" + esc(p.title) + "</b> selected. Press <b>" + esc(READ_LABEL) + "</b> to count its issues.");
}

function groupsOf(res, tool) {
  if (!res || !Array.isArray(res.groups)) throw shapeErr(tool, "groups", res);
  return res.groups;
}

async function appRead() {
  const myConn = S.conn.prefix, prj = currentProject(); if (!prj) return;
  const seq = ++READ_SEQ;
  const abort = () => seq !== READ_SEQ || S.conn.prefix !== myConn || (currentProject() || {}).uuid !== prj.uuid;
  const btn = document.getElementById("btnRead"); if (btn) btn.disabled = true;
  appReset(); setDataBadge("reading");
  connMsg("info", "Reading <b>" + esc(prj.title) + "</b>…");
  try {
    const st = await callOn(myConn, "get_issue_stats", {projectUuid: prj.uuid, groupBy: ["statusCategory"]}, {timeout: 60000});
    if (abort()) return;
    const sg = groupsOf(st, "get_issue_stats");
    const pr = await callOn(myConn, "get_issue_stats",
      {projectUuid: prj.uuid, groupBy: ["priority"], statusCategory: ["To do", "Tracking"]}, {timeout: 60000});
    if (abort()) return;
    const pg = groupsOf(pr, "get_issue_stats");
    const byCat = {}; sg.forEach(g => { byCat[(g.fields || {}).statusCategory] = g.count | 0; });
    EX.status = {total: st.total | 0, todo: byCat["To do"] | 0, track: byCat["Tracking"] | 0, done: byCat["Completed"] | 0};
    const byP = {}; pg.forEach(g => { byP[(g.fields || {}).priority] = g.count | 0; });
    EX.prio = {total: pr.total | 0, rows: PRIO_ORDER.filter(k => byP[k]).map(k => ({k, n: byP[k]}))};
    EX.live = {prefix: myConn, project: prj, at: new Date()};
    setDataBadge(EX.status.total ? "live" : "empty"); showAnalytics(true); render();
    connMsg("ok", "Read <b>" + fmtN(EX.status.total) + "</b> issue" + (EX.status.total === 1 ? "" : "s") + " in <b>" + esc(prj.title) + "</b>.");
    const f = document.getElementById("ctxFacts"); if (f) f.textContent = "Read " + EX.live.at.toLocaleTimeString("en-GB");
  } catch (e) {
    if (abort()) return;
    const k = classifyFailure(e);
    connMsg(k.k === "timeout" || k.k === "ratelimit" ? "warn" : "err", "<b>" + esc(k.t) + "</b> — " + k.d);
    setDataBadge("none");
  } finally {
    if (seq === READ_SEQ) syncReadBtn();
  }
}

function render() {
  const s = EX.status, p = EX.prio; if (!s || !p) return;
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  set("exTotal", fmtN(s.total)); set("exTodo", fmtN(s.todo)); set("exTrack", fmtN(s.track)); set("exDone", fmtN(s.done));
  set("exTodoP", pct(s.todo, s.total) + " of all"); set("exTrackP", pct(s.track, s.total) + " of all"); set("exDoneP", pct(s.done, s.total) + " of all");
  set("ovLead", EX.live.project.title + " · live");
  const max = Math.max(1, ...p.rows.map(r => r.n));
  const bars = document.getElementById("exPrio");
  if (bars) bars.innerHTML = p.rows.length
    ? p.rows.map(r => '<div class="cb-hbar"><span class="nm">' + esc(PRIO_LABEL[r.k] || r.k) + '</span><span class="tr"><i style="width:'
        + Math.round(r.n * 100 / max) + '%"></i></span><span class="v num">' + fmtN(r.n) + '</span></div>').join("")
    : '<p class="lead">No open issues.</p>';
  const tb = document.querySelector("#exTable tbody");
  if (tb) tb.innerHTML = p.rows.map(r => '<tr><td>' + esc(PRIO_LABEL[r.k] || r.k) + '</td><td class="num">' + fmtN(r.n)
    + '</td><td class="num ex-share">' + pct(r.n, p.total) + '</td></tr>').join("");
  const ex = document.getElementById("btnExport"); if (ex) ex.disabled = !p.rows.length;
}

function appExport() {
  if (!EX.prio || !EX.live) return;
  const q = s => { s = String(s == null ? "" : s); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const lines = ["# project=" + q(EX.live.project.title), "# read_at=" + EX.live.at.toISOString(), "priority,open_issues"]
    .concat(EX.prio.rows.map(r => q(r.k) + "," + r.n));
  download("open-issues-by-priority.csv", lines.join("\n") + "\n", "text/csv");
}
document.getElementById("btnExport").addEventListener("click", appExport);
