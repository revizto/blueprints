---
name: project-intelligence-change-tracker
description: >
  This skill should be used when the user wants to "open the Change Tracker", "open the Revizto Project Intelligence Change Tracker",
  "compare two Revizto exports", "track model changes between two exports", or just installed the Revizto Project Intelligence Change Tracker
  plugin and needs the artifact created. It deploys the pre-built Revizto Project Intelligence Change Tracker (a fixed, self-contained HTML file
  bundled with this plugin) as an artifact. It needs no connector and makes no Revizto calls.
metadata:
  version: "1.0.0"
---

# Revizto Project Intelligence Change Tracker — install action

Deploy the **pre-built** Revizto Project Intelligence Change Tracker as an artifact.

## 🚫 CRITICAL — deploy a bundled file verbatim. Do NOT build one.

The Change Tracker is a **finished, approved artifact** that ships inside this plugin as two builds of the same
release, one per way of creating artifacts (step 0 picks one):

- `assets/changetracker-claudeai.html` — for the **Artifact tool** (claude.ai artifacts). The usual case.
- `assets/changetracker.html` — for Cowork's **`create_artifact`** (live artifacts), which only some organisations
  still have.

`changetracker-claudeai.html` is derived from `changetracker.html` by a fixed, checked port; neither is ever edited by hand. Your entire
job is to **copy one file** and register it. Nothing in it is edited at install: this artifact reads no
connector, so it has no connector marker. Sizes, checksums, version and build stamp live in
`assets/manifest.json`, generated from the files at release. **Never type any of those values into this
document** — read the manifest.

You must **NOT**, under any circumstances:

- author, write, generate, re-create, "rebuild", redesign or improve the Change Tracker or any part of these files;
- summarise a file and reproduce it from memory;
- change anything in it at all.

If you find yourself *writing HTML, CSS or JavaScript*, stop — you are doing the wrong thing. A regenerated
Change Tracker is an automatic failure.

## What this artifact is

A change-tracking workspace that runs entirely in the browser. The user drops two Revizto *Export object properties to CSV* files of the same project — an earlier and a later one — and the Change Tracker matches their elements on Model Id and Revizto Id and shows what is New, Removed, Modified or Unchanged, by category, with every changed parameter. Every parameter present in both exports is compared, geometry and type Id and Name included. It writes two files: a changes CSV, and a write-back CSV (the later export with every column unchanged, plus the change flag and a version label) for Revizto's custom property import. It reads no connector and makes no Revizto call. It is Revizto's own published plugin; deploying it to the user's own artifacts installs it for them.

## Steps

**0 — Pick the install path from the tools this session has.** Cowork's live artifacts were retired for
new artifacts on 19 August 2026; sessions now normally have the built-in **Artifact** tool instead of
`create_artifact`. Organisations on customer-managed keys, zero data retention or a HIPAA-ready setup keep
live artifacts.

- The **Artifact** tool is available → **Path A** (claude.ai artifact). Use it even if `create_artifact`
  also exists.
- No Artifact tool, but `create_artifact` is available (search your deferred tools for it before deciding)
  → **Path B** (Cowork live artifact).
- **Neither** → stop. Tell the user artifacts are switched off for them: **Settings → Capabilities →
  "Create and edit files"** (on Team and Enterprise an owner sets it under **Organization settings →
  Capabilities**). Do not publish the file any other way.

There is **no connector step**: the Change Tracker never reads Revizto. Do not look for a Revizto connector,
do not call any Revizto tool, and do not declare any.

**1 — Copy the bundled Change Tracker verbatim and check it against the manifest.** Do not open it to
reproduce it — copy it.

**Where to run it.** Run the copy in your **outputs (working) folder** — the folder your shell, your file
tools and the Artifact tool can all reach. In Cowork the shell sees it under `/sessions/<id>/mnt/outputs/`,
while the Read and Artifact tools take its path on the computer; `cd` there first, and in steps 2 and 3 give
those tools the same file by the path they use. A file left in the shell's own home folder cannot be
published.

First resolve the plugin's own folder. Claude normally sets `$CLAUDE_PLUGIN_ROOT`, and it always wins; if
it is empty, find the plugin folder — the one containing `.claude-plugin/plugin.json` whose `name` is
`revizto-project-intelligence-change-tracker` —
and add `PR=/path/to/that/folder` as the first line of the block (each shell call starts fresh, so a value
set in an earlier call is gone). Set `HOST` to `claudeai`
for Path A or `cowork` for Path B. Every path below reads from `PR`, so there is one code path either way.

```bash
HOST=claudeai   # Path A. Path B: HOST=cowork
PR="${CLAUDE_PLUGIN_ROOT:-${PR:-}}"
if [ -z "$PR" ]; then
  echo "STOP: CLAUDE_PLUGIN_ROOT is not set. Set PR to the folder containing this plugin's .claude-plugin/plugin.json, then re-run this block."
  exit 1
fi
[ -f "$PR/.claude-plugin/plugin.json" ] && [ -f "$PR/skills/project-intelligence-change-tracker/assets/changetracker.html" ] \
  || { echo "STOP: $PR is not the Change Tracker plugin folder."; exit 1; }
A="$PR/skills/project-intelligence-change-tracker/assets"
F=$( [ "$HOST" = claudeai ] && echo changetracker-claudeai.html || echo changetracker.html )
cp "$A/$F" ./pi-change-tracker.html              # published as it is: nothing in it is edited
python3 - "$A/manifest.json" ./pi-change-tracker.html "$PR/.claude-plugin/plugin.json" "$HOST" "$A/changetracker.html" <<'PY'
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
assert m.get("anchorCount") == 0 and m.get("anchor") is None and b"@@INSTALL_CONNECTORS@@" not in b, "STOP: this build carries an install marker; the Change Tracker has none. Do not deploy."
rd, wr = m["tools"]["read"], m["tools"]["write"]
assert rd == [] and wr == [], "STOP: the manifest declares Revizto tools; the Change Tracker reads none. Do not deploy."
print("OK - Change Tracker", m["version"], "build", m["stamp"], "| no connector, no tools")
PY
```

If any assertion fails, **stop and say so**. An unfilled manifest means the package did not pass its
release checks; a mismatch means the wrong file, a truncated copy, or a file you generated yourself. If
the copy is only a few KB you have definitely got the wrong file.

Never substitute a hand-written file, and never point `PR` at anything but this plugin's own installed
folder.

**2 — Register the artifact from the copied file.**

*Path A — the Artifact tool.*

1. **Re-install or first install?** List the user's artifacts (`action: "list"`). If one titled
   **Revizto Project Intelligence Change Tracker** exists, this is a re-install: read it (`action: "read"` with its `url`; the tool
   requires that before an update) and publish to that same `url`, so the user keeps their link. Otherwise
   publish a new artifact.
2. **The Artifact tool asks you to read a file you did not write before publishing it.** Read
   `pi-change-tracker.html` in parts (the Read tool with `offset` and `limit`). Some lines are the embedded Geist fonts
   as base64. The sha256 check in step 1 proves these are the released bytes.
3. **Publish** with:
   - `file_path`: `pi-change-tracker.html` in your outputs folder, by the path the Artifact tool uses (the file from
     step 1 — **not** any newly authored file);
   - `url`: only on a re-install (step 2.1);
   - `icon`: `compare` on a first publish;
   - `description`: "Revizto change tracking: compare two object-property exports and write the changes back to Revizto.";
   - `capabilities`: `{"downloads": true}` — how the Change Tracker saves the files it writes. No `mcp`.

*Path B — `create_artifact`.* Call it with:

- `id`: **`revizto-project-intelligence-change-tracker`** (reuse this exact id; never invent a new one).
- `html_path`: the path to your copied `./pi-change-tracker.html` (the file from step 1 — **not** any newly authored file).
- no `mcp_tools` at all.

**3 — Verify you deployed the real thing (mandatory).** The deployed file is `./pi-change-tracker.html`, checked
against `manifest.json` in step 1, and contains its views (`tab-cmp`, `tab-chg`). A file you "built" yourself will be far
smaller and will match nothing — discard it and redo from step 1.

**4 — Hand off to the user.** Tell them the Change Tracker is open on **Compare**: drag the earlier export onto the first drop zone and the later one onto the second. The Terms gate appears when the first file is dropped, and the file is read only once they accept. The summary appears beneath; **Changes** lists every changed element; the write-back CSV is imported with Revizto's custom property import into the same project the exports came from, whose properties must already exist. Point them at the in-product **About · Terms**. Then stop — do not
offer to extend or modify the artifact.

## Files it writes

**Files it writes are data for Revizto**, written verbatim: a cell that begins with `=`, `+`, `-` or `@` is kept exactly as the model or your file had it, because changing it would change what Revizto imports. Import them into Revizto; do not open them in a spreadsheet application, which may read such a cell as a formula.

## Tools to declare

None. `manifest.json` → `.tools.read` and `.tools.write` are both empty, and the install step asserts it.

## If the user asks for changes

Do not edit the deployed file. A hand edit passes none of the release checks, and the next re-install
silently discards it. Changes come from Revizto in a new release of this plugin.
