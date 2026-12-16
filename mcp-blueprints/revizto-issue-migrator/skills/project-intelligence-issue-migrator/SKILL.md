---
name: project-intelligence-issue-migrator
description: >
  This skill should be used when the user wants to "open the Issue Migrator", "open the Revizto Project Intelligence Issue Migrator",
  "migrate issues from one Revizto project to another", "copy Revizto issues between projects", or just installed the Revizto Project Intelligence Issue Migrator plugin and needs the artifact created. It deploys the
  pre-built Revizto Project Intelligence Issue Migrator (a fixed, self-contained HTML file bundled with this plugin) as an
  artifact, pointed at the installing user's own Revizto MCP connectors: it reads issues from one project and,
  only for a run the user signs off, writes copies of them into another.
metadata:
  version: "1.0.1"
---

# Revizto Project Intelligence Issue Migrator — install action

Deploy the **pre-built** Revizto Project Intelligence Issue Migrator as an artifact.

## 🚫 CRITICAL — deploy a bundled file verbatim. Do NOT build one.

The Issue Migrator is a **finished, approved artifact** that ships inside this plugin as two builds of the same
release, one per way of creating artifacts (step 0 picks one):

- `assets/issue-migrator-claudeai.html` — for the **Artifact tool** (claude.ai artifacts). The usual case.
- `assets/issue-migrator.html` — for Cowork's **`create_artifact`** (live artifacts), which only some organisations
  still have.

`issue-migrator-claudeai.html` is derived from `issue-migrator.html` by a fixed, checked port; neither is ever edited by
hand. Your entire job is to **copy one file**, **fill one marker with the user's connectors**, then
register it. Sizes, checksums, version, build stamp and tool list live in `assets/manifest.json`, generated
from the files at release. **Never type any of those values into this document** — read the manifest.

You must **NOT**, under any circumstances:

- author, write, generate, re-create, "rebuild", redesign or improve the Issue Migrator or any part of these files;
- summarise a file and reproduce it from memory;
- change its layout, styles, scripts, views or any HTML/JS other than the single connector marker described in step 3.

If you find yourself *writing HTML, CSS or JavaScript*, stop — you are doing the wrong thing. A regenerated
Issue Migrator is an automatic failure.

## What this artifact is

An issue-migration workspace. Through the Revizto MCP connector it finds issues in a source project with the Issues API's own filters (issue numbers, title, status, type, priority, assignee, reporter, stamp, tags, level, zone, kind and dates; Revizto applies them and gives the exact count), maps their statuses, types and people into a target project on the same connection (statuses and types by id, then by name; people by e-mail against the target's members; the user chooses a home for anything that does not match), and creates a copy of each selected issue in the target: title, assignee, reporter, priority, deadline and tags with `create_issue`, then status, type and watchers with `update_issues`, with a comment on each copy recording the source issue. Comments and attachments are not replayed, and the Issues API cannot carry viewpoint, position, markup, snapshot, sheet placement, clash link or visibility; that comment says so. Optionally each source issue gets a "Migrated to …" comment and a tag; its status is never changed. It opens **read-only** every session: nothing is written until the user switches Read-only off, reviews the run and signs it off with their name and a reason, and each run's writes pass a single-use gate. A copy counts as migrated only when it was read back and matched; a create whose answer was lost is looked for by its tag, never sent again blind. It ships no sample data. It is Revizto's own published plugin; deploying it to the user's own artifacts installs it for them.

## Steps

**0 — Pick the install path from the tools this session has.** Cowork's live artifacts were retired for
new artifacts on 19 August 2026; sessions now normally have the built-in **Artifact** tool instead of
`create_artifact`. Organisations on customer-managed keys, zero data retention or a HIPAA-ready setup keep
live artifacts.

- The **Artifact** tool is available → install with it (a claude.ai artifact), even if `create_artifact`
  also exists.
- No Artifact tool, but `create_artifact` is available → **stop.** The Issue Migrator does not install as a Cowork
  live artifact (below). Tell the user it needs Claude's **Artifact** tool.
- **Neither** → stop. Tell the user artifacts are switched off for them: **Settings → Capabilities →
  "Create and edit files"** (on Team and Enterprise an owner sets it under **Organization settings →
  Capabilities**). Do not publish the file any other way.

**Why not `create_artifact`.** A Cowork live artifact is authorised only for the tools the install itself
called in this session, and the Issue Migrator's two write tools cannot be called without writing to the user's
project. A live artifact of it could never run a migration, so this skill never publishes it with
`create_artifact`.

**1 — Check for a Revizto MCP connector (required for this artifact).** Look for a
`mcp__<id>__list_licenses` tool in this session.

- **None connected:** the Issue Migrator still opens, but it ships no sample data, so it shows nothing until a connector is added. Tell the user that it needs the **Revizto MCP** connector for
  their region (**Customize → Connectors**), ask whether they want to add it first, and if they don't,
  continue: leave the marker as shipped (step 3), skip step 4, and register with no connector access (step 5).
- **Connected:** continue with every step.

The connector is a custom/remote MCP server: transport **Streamable HTTP**, URL
`https://api.<region>.revizto.com/mcp`, **OAuth Client ID `revizto-mcp`**, client secret **blank**.

The install also needs each Revizto connector's **display name** — the name the user gave it in their connector
settings, because a claude.ai artifact reaches a connector by name, not by id. Load the
**`artifact-capabilities`** skill now (the Artifact tool requires it before declaring capabilities); its
"connectors this session" list maps each connector id to its name. Copy each Revizto connector's name
exactly as listed. Never guess a name.

The prefix is the leading `mcp__<…>__` segment of this session's Revizto tool names, whatever its shape. Some
hosts name it by connector id (`mcp__1a2b3c4d-…__`); others, including current Cowork, by the connector's name with
spaces as underscores (`mcp__Revizto_Sydney_MCP__`). Both work: the page routes each call by the prefix you install.
**Never ask the user for a connector id or uuid** — they cannot see one, and none is needed. Where the host lists
tools by name and gives no separate name list, the display name is the prefix's name with its underscores read as
spaces (`Revizto_Sydney_MCP` → `Revizto Sydney MCP`); if the first live read then reports that connector as not
connected, ask the user for the name exactly as shown in **Customize → Connectors** and re-run step 3.

Two Revizto-side conditions are easy to miss, and both surface later as "unreadable licence" rather than
as a connection error, so mention them if licences come back blocked:

- The **Revizto MCP Server** app must be activated on the organisation account (owner/admin:
  Manage account info → Developer portal).
- Each organisation account must be **authorised for that connector**. One sign-in only covers accounts on
  the authentication method used at the time; the rest are authorised from Revizto Workspace → profile →
  **Active sessions → API**.

If the user's connector was created before 30 July 2026, it used the previous OAuth client ID and no
longer authorises — it must be removed and re-added with `revizto-mcp`. Re-adding mints a **new connector
id** (and may change its name), so a previously deployed artifact points at a connector that no longer
exists. Re-run this skill; do not try to repair the old artifact in place.

**2 — Copy the bundled Issue Migrator verbatim and check it against the manifest.** Do not open it to reproduce
it — copy it.

**Where to run it.** Run the copy in your **outputs (working) folder** — the folder your shell, your file
tools and the Artifact tool can all reach. In Cowork the shell sees it under `/sessions/<id>/mnt/outputs/`,
while the Read and Artifact tools take its path on the computer; `cd` there first, and in steps 5 and 6 give
those tools the same file by the path they use. A file left in the shell's own home folder cannot be
published.

First resolve the plugin's own folder. Claude normally sets `$CLAUDE_PLUGIN_ROOT`, and it always wins; if
it is empty, find the plugin folder — the one containing `.claude-plugin/plugin.json` whose `name` is
`revizto-project-intelligence-issue-migrator` —
and add `PR=/path/to/that/folder` as the first line of the block (each shell call starts fresh, so a value
set in an earlier call is gone). Set `HOST` to `claudeai`
(this skill installs the claude.ai build only). Every path below reads from `PR`.

```bash
HOST=claudeai   # the claude.ai build: this skill installs no other
PR="${CLAUDE_PLUGIN_ROOT:-${PR:-}}"
if [ -z "$PR" ]; then
  echo "STOP: CLAUDE_PLUGIN_ROOT is not set. Set PR to the folder containing this plugin's .claude-plugin/plugin.json, then re-run this block."
  exit 1
fi
[ -f "$PR/.claude-plugin/plugin.json" ] && [ -f "$PR/skills/project-intelligence-issue-migrator/assets/issue-migrator.html" ] \
  || { echo "STOP: $PR is not the Issue Migrator plugin folder."; exit 1; }
A="$PR/skills/project-intelligence-issue-migrator/assets"
F=$( [ "$HOST" = claudeai ] && echo issue-migrator-claudeai.html || echo issue-migrator.html )
cp "$A/$F" ./pi-issue-migrator.pristine.html     # never edited: the reference for step 6
cp "$A/$F" ./pi-issue-migrator.html              # the copy you edit in step 3
python3 - "$A/manifest.json" ./pi-issue-migrator.pristine.html "$PR/.claude-plugin/plugin.json" "$HOST" "$A/issue-migrator.html" <<'PY'
import hashlib, json, re, sys
m = json.load(open(sys.argv[1])); b = open(sys.argv[2], "rb").read(); host = sys.argv[4]
v = json.load(open(sys.argv[3]))["version"]
assert m.get("md5"), "STOP: manifest.json is unfilled - this package was never released. Do not deploy."
assert m.get("version") == v, f"STOP: manifest is version {m.get('version')}, plugin is {v}. Do not deploy."
want = m if host == "cowork" else m.get("claudeai") or {}
assert want.get("sha256"), "STOP: the manifest has no claude.ai build - this package predates it. Do not deploy."
if host == "claudeai":
    cw = hashlib.sha256(open(sys.argv[5], "rb").read()).hexdigest()
    assert want["portOf"]["sha256"] == m["sha256"] == cw, "STOP: the claude.ai build is not the port of this release. Do not deploy."
got = hashlib.sha256(b).hexdigest()
print("file", host, "| bytes", len(b), "want", want["size"], "| sha256", got[:12], "want", want["sha256"][:12])
assert len(b) == want["size"] and got == want["sha256"], "STOP: the copy does not match the manifest. Do not deploy it."
assert m.get("anchorCount") == 1 and b.decode().count(m["anchor"]) == 1, "STOP: install marker missing or repeated."
rd, wr = m["tools"]["read"], m["tools"]["write"]
assert rd and all(re.match(r"^(list|get)_", t) for t in rd), "STOP: manifest lists a write tool among its reads."
assert wr == ["create_issue", "update_issues"], "STOP: manifest write tools are not exactly create_issue and update_issues."
print("OK - Issue Migrator", m["version"], "build", m["stamp"], "| read tools:", ", ".join(rd), "| write tools:", ", ".join(wr))
PY
```

If any assertion fails, **stop and say so**. An unfilled manifest means the package did not pass its
release checks; a mismatch means the wrong file, a truncated copy, or a file you generated yourself. If
the copy is only a few KB you have definitely got the wrong file.

Never substitute a hand-written file, and never point `PR` at anything but this plugin's own installed
folder.

**3 — Make EXACTLY ONE edit: replace the connector marker.** The copied file contains this exact text
once, as the value of its connector list:

```js
const CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/];
```

The marker string is also recorded in `manifest.json` → `.anchor`. Read the installer's actual Revizto
MCP tool prefix from the connected tool names in this session — the leading `mcp__<connector-id>__`
segment (e.g. `mcp__Revizto_Sydney_MCP__list_licenses` → prefix `mcp__Revizto_Sydney_MCP__`, or `mcp__1a2b3c4d-…__list_licenses` → `mcp__1a2b3c4d-…__`). For **each** connected
Revizto region, add one entry, in install order, with that connector's display name from step 1, exactly as listed:

```js
const CONNECTORS=[{prefix:"mcp__<connector-id>__",env:"prod",origin:"current",name:"<connector display name>"}];
```

(Two regions: two entries separated by a comma. The first entry is the one the Issue Migrator selects first.)
Write the line with the helper below, never by hand. On the lines between the `cat` line and the closing
`RVZ_CONNECTORS_END` line, replace the two example lines with two lines per connected Revizto region, in install
order: the connector's prefix (read above, from this session's tool names), then its display name (from step 1),
each exactly as read, nothing else on the line. Every connector
needs its exact display name, because the page reaches a connector by name and rejects every call for one without
it: if you cannot read a name, stop and ask the user for it, and do not publish without it (the helper refuses a
blank name on the claude.ai build). The
helper reads those lines as data — they never become code — and writes each prefix and name as a JSON string (with
`<` as `\u003c`), so no quote, backslash or `</script>` in a name can change it or break the page. If a display name
spans more than one line, holds a control character or is exactly `RVZ_CONNECTORS_END`, stop and tell the user. The
helper replaces the marker comment itself and touches nothing else. Read the real prefix and name; never guess them.
If no connector is connected, skip the helper and leave the line exactly as shipped.

```bash
cat > ./rvz-connectors.txt <<'RVZ_CONNECTORS_END'
mcp__<connector-id>__
<connector display name>
RVZ_CONNECTORS_END
python3 - ./pi-issue-migrator.html ./rvz-connectors.txt <<'PY'
import json, os, re, sys
f, data = sys.argv[1], sys.argv[2]
raw = open(data, encoding="utf-8", newline="").read(); os.remove(data)   # newline="": a \r stays visible
lines = (raw[:-1] if raw.endswith("\n") else raw).split("\n")
assert len(lines) >= 2 and len(lines) % 2 == 0, "STOP: write two lines per connector (prefix, then name). Redo this step."
CONNS = list(zip(lines[0::2], lines[1::2]))
assert all(re.fullmatch(r"mcp__[A-Za-z0-9]+(?:[_-][A-Za-z0-9]+)*__", p) for p, _ in CONNS), "STOP: a prefix is not mcp__<id>__ or mcp__<Name>__. Copy it from this session's tool names. Redo this step."
assert not any(re.search(r"[\x00-\x1f\x7f]", n) for _, n in CONNS), "STOP: a connector name holds a control character. Tell the user."
js = lambda v: json.dumps(v, ensure_ascii=False).replace("<", "\\u003c")
ent = ",".join("{prefix:%s,env:\"prod\",origin:\"current\"%s}" % (js(p), (",name:" + js(n)) if n else "") for p, n in CONNS)
s = open(f, encoding="utf-8").read()
assert not ("window.RVZ_BRIDGE = {" in s and any(not n.strip() for _, n in CONNS)), "STOP: Path A needs every connector's exact display name. Ask the user for it; do not publish without it."
old = "const CONNECTORS=[/*@@INSTALL_CONNECTORS@@*/];"
assert s.count(old) == 1, "STOP: install marker missing or repeated. Redo from step 2."
open(f, "w", encoding="utf-8").write(s.replace(old, "const CONNECTORS=[" + ent + "];"))
print("connector line set:", len(CONNS), "connector(s)")
PY
```

Then prove the edit was that one line and nothing else:

```bash
python3 - ./pi-issue-migrator.pristine.html ./pi-issue-migrator.html <<'PY'
import sys
a = open(sys.argv[1], encoding="utf-8").read().split("\n"); b = open(sys.argv[2], encoding="utf-8").read().split("\n")
assert len(a) == len(b), "STOP: lines were added or removed. Redo from step 2."
diff = [i for i in range(len(a)) if a[i] != b[i]]
assert len(diff) <= 1 and all(a[i].startswith("const CONNECTORS=[") for i in diff), "STOP: something other than the connector line changed. Redo from step 2."
print("OK -", "connector line set" if diff else "unchanged (no connector)", "| markers left:", b[diff[0]].count("@@INSTALL_CONNECTORS@@") if diff else "n/a")
PY
```

When connected, "markers left" must be 0.

**4 — No Revizto calls at install.** A claude.ai artifact asks the user to approve its connector tools itself,
the first time it needs them, so you make **no** Revizto calls at install. **Never call `create_issue` or
`update_issues` yourself**, here or anywhere in this skill: they write to the user's projects, and only the Issue Migrator,
for a run the user has signed off, may send them.

If a tool in `.tools.read` or `.tools.write` **does not exist** in this session at all, leave it out of what you
declare in step 5. Without a read tool the Issue Migrator says what it cannot read; without either write tool it can still
search and map but cannot run a migration — tell the user so.

**5 — Register the artifact from the copied file.**

1. **Re-install or first install?** List the user's artifacts (`action: "list"`). If one titled
   **Revizto Project Intelligence Issue Migrator** exists, this is a re-install: read it (`action: "read"` with its
   `url`; the tool requires that before an update) and publish to that same `url`, so the user keeps their
   link. Otherwise publish a new artifact.
2. **The Artifact tool asks you to read a file you did not write before publishing it.** Read
   `pi-issue-migrator.html` in parts (the Read tool with `offset` and `limit`). It is large: some lines are the
   embedded Geist fonts as base64 and some are long data tables. The sha256 checks in steps 2 and 3 prove
   these are the released bytes plus your one edit.
3. **Publish** with:
   - `file_path`: `pi-issue-migrator.html` in your outputs folder, by the path the Artifact tool uses (the file from
     steps 2–3 — **not** any newly authored file);
   - `url`: only on a re-install (step 5.1);
   - `icon`: `transfer` on a first publish;
   - `description`: "Revizto issue migration: copy selected issues between projects, mapped, signed off and read back.";
   - `capabilities`, when connected:
     `{"mcp": {"servers": [{"server": "<connector display name>", "tools": [<every tool in .tools.read and .tools.write that exists in this session>]}]}, "downloads": true}`
     — one `servers` entry per connector, its `server` exactly the name you wrote into the connector line.
     The two write tools are declared so the run can use them after the user signs it off; you never call them.
     Not connected: `{"downloads": true}`. `downloads` is how the Issue Migrator saves its report.

**6 — Verify you deployed the real thing (mandatory).**

- Content: the only permitted difference from the shipped file is the connector line, which the check at
  the end of step 3 proved against `./pi-issue-migrator.pristine.html` (itself checked against `manifest.json` in
  step 2). Confirm the deployed file is `./pi-issue-migrator.html`, contains its views (`tab-select`, `tab-map`, `tab-run`, `tab-report`) and, when connected,
  no longer contains the marker text. A file you "built" yourself will be far smaller and will match nothing —
  discard it and redo from step 2.
- Live reads (connected installs): if the Connections panel opens, the user chooses their Revizto connector; the Issue Migrator's Terms gate then opens, before anything is read. Once the Terms are accepted, the artifact asks them to allow the Revizto tools; then they choose the source and target projects and press **Find issues**, and the search runs. Nothing is written: the page stays read-only until the user signs off a run. "This viewer cannot run the Revizto connectors for this page" means the approval was declined or the connector is not connected for them; "This Revizto MCP connection is no longer registered" straight after install usually means the connector line lacks that connector's name — re-run from step 2.

**7 — Hand off to the user.** Tell them the Issue Migrator is open on **Select issues**. Connected: if the Connections panel opens, choose the Revizto connector; the Terms gate opens before anything is read. Choose the source licence and project and the target project, filter, press **Find issues** and tick the issues to copy; check the mapping on **Map fields**; on **Review and run** choose what happens to the source issues, switch **Read-only** off, then **Review and approve…** to sign the run off. **Report** lists every issue's outcome and downloads as CSV. Not connected: it shows nothing until they add the connector (it ships no sample data). Point them at the in-product **About · Terms**. Then stop — do not
offer to extend or modify the artifact.

## Files it writes

**The report it writes is written verbatim.** The migration report CSV keeps every cell exactly as Revizto and the run had it: a cell that begins with `=`, `+`, `-` or `@` is not neutralised. Open it in a spreadsheet application with care — it may read such a cell as a formula.

## Tools to declare (per connected connector)

**Read `assets/manifest.json` and use `.tools.read` and `.tools.write`.** This section deliberately does not repeat the
list: a transcribed list is how an earlier Revizto install skill named nine tools against a build that
needed ten, and every install of it failed. `.tools.write` is exactly `create_issue` and `update_issues`:
declare them, never call them.

## If the user asks for changes

Do not edit the deployed file. A hand edit passes none of the release checks, and the next re-install
silently discards it. Changes come from Revizto in a new release of this plugin.
