# Revizto Project Intelligence Change Tracker

Change tracking for Revizto, delivered as a Claude artifact.

Compare two Revizto *Export object properties to CSV* files of the same project — an earlier and a later
one — and see what was added, removed or modified, by category and parameter. Then write the changes back:
the write-back CSV is the later export with every column unchanged, plus a change flag and a version label,
for Revizto's custom property import.

It runs entirely in your browser: **no connector, no Revizto call**.

**Status:** `v1.0.0`. Version history in [CHANGELOG.md](CHANGELOG.md).

> ### Upgrading? Re-run the install skill.
>
> Updating the plugin does **not** update an artifact you have already deployed — the artifact still
> contains the code it was built from. Re-run the `project-intelligence-change-tracker` skill (Step 5).

---

# Install

Five steps, per-user, **no Claude admin required**.

### Prerequisites

- **Claude with artifacts switched on.** The Change Tracker installs as an artifact. Artifacts need **Settings →
  Capabilities → "Create and edit files"** (on Team and Enterprise an owner sets it).

### Step 1 — Check how your Claude creates artifacts

Most Claude accounts now create artifacts with Claude's built-in **Artifact** tool, and the install skills
use it. Nothing to do in this step.

**Only if your organisation still uses Cowork live artifacts** (organisations on customer-managed encryption
keys, zero data retention or a HIPAA-ready setup): nothing changes either: the Change Tracker reads no connector, so it
installs the same way in a cloud or a local session.

### Step 2 — No connector needed

The Change Tracker reads no connector. Nothing to do in this step.

### Step 3 — Install the plugin

**Add the marketplace by URL.** In Claude's sidebar open **Plugins** (named **Customize** until your account gets the new Plugins page) →
**Add** → **Add marketplace** → enter `revizto/blueprints`. If the dialog offers **Sync automatically**, turn it
off. Older Cowork layouts: **Directory → Plugins → Personal → +**, then **Sync**.
Then install **revizto-project-intelligence-change-tracker**.

The install detail should list **1 skill** at version **1.0.0**.

> **Upgrading?** Remove the old entry before installing the new one, or Claude keeps serving the cached
> version.

### Step 4 — Enable the plugin's skill 🔴

**Check the plugin's skill is switched on** — it can arrive switched off. Open the plugin under **Plugins**
(or **Customize → Skills**; **Directory → Skills** on older layouts) and switch on
**`project-intelligence-change-tracker`** — this is the install action. Confirm with *"list your available skills"* before continuing.

### Step 5 — Open the Change Tracker

In a Claude task, say:

> Open the Revizto Project Intelligence Change Tracker — follow the `project-intelligence-change-tracker` skill.

It copies the bundled file, checks it against its manifest and publishes it as an artifact. It makes no Revizto calls, at install or ever.

If Claude starts *designing* one instead, the skill is not enabled — go back to Step 4.

### Verify

- The Change Tracker opens on **Compare** with two drop zones, earlier and later.
- Dropping the first file shows the **Terms** gate; the file is read once you accept.
- The footer reads **build … · Change Tracker 1.0.0**.

### Troubleshooting

| Symptom | Fix |
|---|---|
| The write-back import leaves some columns out | The import writes only properties that already exist in the project. Create **Change Tracker → Changed** and **Change Tracker → Changed In** (or **Change Date**) first, then export again. |
| Many elements show as Modified after a model refresh | Every parameter present in both exports is compared, geometry and type Id/Name included. Check **Changes** for which parameters moved before you import the write-back. |
| Asking Claude to open it does nothing, or it starts **designing** one | The `project-intelligence-change-tracker` skill is not enabled (Step 4). It should copy a file, never author one. |
| The install skill stops with "manifest.json is unfilled" or "does not match the manifest" | The package is incomplete or was altered. Remove the plugin, re-sync the marketplace and install again. Do not deploy the file by hand. |
| Marketplace add fails: `github_repo_not_accessible`, or a prompt about the Claude GitHub App | "Sync automatically" was left **on**. Remove the entry and re-add with it off (Step 3). |
| Adding the marketplace says it needs **admin** | You are on the **Organization** tab. Use **Personal** — per-user, no admin. |
| Pasting a file, or pressing Enter on a drop zone, does nothing | Expected. Files come in by drag and drop only: drag the file from Finder or File Explorer onto the dashed box. |

---

# Reference

## The views

| View | What it does |
|---|---|
| Compare | Drop the earlier and later exports; the summary (New, Modified, Removed, Unchanged, by category) and the write-back appear beneath. |
| Changes | Every changed element with each changed parameter, filterable, and the changes CSV. |

## Your data

- **Every shared parameter is compared.** Every parameter present in both exports is compared, geometry and
  type Id and Name included, so a change to any of them makes the element Modified and the write-back sets
  Changed = yes on it. **Changes** names the parameters that moved.
- **Text compares exactly as written.** A leading or trailing space is a change unless you tick **Ignore spaces at
  the start and end of text values** on Compare. A value filled in one export and empty in the other is a data gap,
  shown but not counted as a change, even when the whole column is empty in one export.
- **Which properties it writes, chosen for you.** The change flag is **Change Tracker → Changed** (or **Model
  Change → Changed**) in the later export. The version label goes to **Change Date**, **Changed In**, **Version**,
  **Revision** or **ChangeID** in that same group; if none is there it writes **Changed In**, which must exist in the
  project before you import. It never writes any other property.
- **Stays on this device.** Both exports are read in your browser and never uploaded.
- **It writes nothing to Revizto.** You apply the write-back file yourself, with Revizto's custom property import,
  into the project the exports came from — IDs are per project.
- **Files it writes are data for Revizto**, written verbatim: a cell that begins with `=`, `+`, `-` or `@` is kept exactly as the model or your file had it, because changing it would change what Revizto imports. Import them into Revizto; do not open them in a spreadsheet application, which may read such a cell as a formula.

## Plugin layout

This plugin lives in `mcp-blueprints/revizto-change-tracker/` of the [Revizto Blueprints](../../README.md) repository.

```
.claude-plugin/plugin.json             plugin manifest
skills/
  project-intelligence-change-tracker/ install action
    assets/changetracker.html          the Change Tracker (single self-contained file) — Cowork live artifacts
    assets/changetracker-claudeai.html the same release for Claude's Artifact tool, derived by tools/claudeai/port.mjs
    assets/manifest.json               size, checksums, version, tools — written by tools/build.mjs
tools/build.mjs                        writes and checks the manifest from the asset (--check in CI)
tools/verify.mjs                       repository gates (asset, public-safe, read-only, version, licence; --selftest)
CHANGELOG.md · CONNECTORS.md · SKILLS-MANIFEST.md · LICENSE · NOTICE · TERMS.md · OFL.txt
```

## How it's tested

CI runs this folder's repository gates on every push: `tools/build.mjs --check` (the manifest describes the
asset), `tools/verify.mjs --selftest` then `tools/verify.mjs` (asset, public-safe, read-only, version and licence
gates, each proven able to fail), and the claude.ai port's own checks (`tools/claudeai/port.mjs --selftest` and
`--check`).

The behavioural suites run before each release in the source project the asset is built from, on the Cowork and
the claude.ai builds: the Terms gate word for word, drag-and-drop routing, output escaping with a taint harness
that must go red on an unescaped control copy, the white form controls, and parity on two real Revizto exports — the same New, Removed, Modified and Unchanged elements and a byte-exact write-back file. They need that project's
fixtures, so they are not part of this repository.

## Licence and terms

This item is licensed under the [Apache License, Version 2.0](LICENSE), except for Revizto's names, logos,
trademarks, service marks and other brand assets (the Excluded Materials, Section 5 of the Terms) and the
third-party components listed in [NOTICE](NOTICE), which keep their own licences. Its use is subject to the
[Revizto Open-Source Repository Terms and Conditions, Version 2.0 — 13 November 2026](TERMS.md).

The Change Tracker embeds the Geist and Geist Mono typefaces (Copyright 2024 The Geist Project Authors), used
under the SIL Open Font License 1.1 — see [OFL.txt](OFL.txt).
