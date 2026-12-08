# Revizto Project Intelligence Classification Blueprint

Classification for Revizto, delivered as a Claude artifact.

Map a project's model objects — by Revit category, family and type — to the codes of the classification system
you use, MasterFormat or Uniclass 2015 (the two systems it reads), then export a CSV keyed on Revizto IDs that Revizto's custom
property import writes back to the model.

**No classification text ships in this plugin.** You bring your own `code,title` list as a CSV: MasterFormat from
your licensed edition (MasterFormat is CSI and CSC's), or Uniclass, published by NBS and free to download from
NBS (save its table as CSV; the Title column is found by its header). With a MasterFormat list, recommended
section numbers (numbers only) fill in for each Revit category; with a Uniclass 2015 list you choose the codes. A code
that is not in your list is shown as "not in your list" and never exported. No codes ship: nothing maps until
you bring your list.

Objects come from a Revizto *Export object properties to CSV* file (no connector needed — the recommended
route) or from a live read through the Revizto MCP connector (optional, **read-only**). It ships no sample data.
This build has no write path to Revizto.

**Status:** `v1.0.0`. Version history in [CHANGELOG.md](CHANGELOG.md).

> ### Upgrading? Re-run the install skill.
>
> Updating the plugin does **not** update an artifact you have already deployed — the artifact still
> contains the code it was built from. Re-run the `project-intelligence-classification` skill (Step 5).

---

# Install

Five steps, per-user, **no Claude admin required**. Without Step 2 everything works from an export CSV.

### Prerequisites

- **Claude with artifacts switched on.** The Classification Blueprint installs as an artifact. Artifacts need **Settings →
  Capabilities → "Create and edit files"** (on Team and Enterprise an owner sets it).
- **For live data only:** a Revizto licence the MCP Server accepts. Three things must all be true: the
  Revizto MCP Server app is activated on the organisation account, your licence role is Administrator or
  Owner, and that account is authorised for your connector.
- **For live data only:** object properties must be available for the project you read. The Classification Blueprint reads
  each element's properties through Revizto's object-properties extraction, so the extraction for the project's
  current models must have finished, and object properties must not be switched off for that project. If either is
  not true, the Classification Blueprint says which, in the Revizto MCP server's own words, and reads nothing.
- **(Team/Enterprise only, live data)** your Claude admin allows the Revizto MCP connector domain(s) under
  **Admin settings → Capabilities**.

### Step 1 — Check how your Claude creates artifacts

Most Claude accounts now create artifacts with Claude's built-in **Artifact** tool, and the install skills
use it. Nothing to do in this step.

**Only if your organisation still uses Cowork live artifacts** (organisations on customer-managed encryption
keys, zero data retention or a HIPAA-ready setup): reading live data then needs the artifact's own tool
allowlist, which only the install skill fills, and only when it runs **locally** — in a cloud session the
artifact opens but cannot read Revizto. Use the run-location control at the top-right of the Claude
window → **"On your computer"**. To make it the default: **Settings → Cowork → turn off "Run new tasks in
the cloud."** The skill tells you which way it is installing.

### Step 2 — Connect the Revizto MCP connector (optional — the live-read source)

Skip this step if you will bring objects in from an export CSV.

Add the **Revizto MCP** connector for your region as a custom connector under **Plugins → Connectors** (**Customize → Connectors** on older layouts) →
**Add** → **Add custom connector**,
then sign in with your Revizto account and approve the tool access it requests. One connector per region.
If your organisation manages your Claude account, an owner must add the connector once from
**Organization settings → Connectors** before members can add it.

| Field | Value |
|---|---|
| Type / transport | Streamable HTTP (remote MCP server) |
| URL | `https://api.<region>.revizto.com/mcp` |
| Sign-in method | OAuth → **Your own OAuth client** |
| OAuth Client ID | `revizto-mcp` |
| OAuth Client Secret | leave blank |

Regions: `virginia` (North America), `canada`, `ireland` (Europe), `london` (UK), `frankfurt` (UAE,
hosted in Germany), `saopaulo` (South America), `singapore` (SE Asia), `sydney` (ANZ), `tokyo` (Japan),
`ksa` (KSA Premium), `zurich` (Switzerland).

> **If you belong to several Revizto organisation accounts**, one connector sign-in authorises only the
> accounts covered by that sign-in. Authorise the rest from Revizto Workspace → your profile → **Active
> sessions → API**.

If you already added this connector for another Revizto plugin, the same connector serves this one — do not
add a second one.

### Step 3 — Install the plugin

**Add the marketplace by URL.** In Claude's sidebar open **Plugins** (named **Customize** until your account gets the new Plugins page) →
**Add** → **Add marketplace** → enter `revizto/blueprints`. If the dialog offers **Sync automatically**, turn it
off. Older Cowork layouts: **Directory → Plugins → Personal → +**, then **Sync**.
Then install **revizto-project-intelligence-classification**.

The install detail should list **1 skill** at version **1.0.0**.

> **Upgrading?** Remove the old entry before installing the new one, or Claude keeps serving the cached
> version.

### Step 4 — Enable the plugin's skill 🔴

**Check the plugin's skill is switched on** — it can arrive switched off. Open the plugin under **Plugins**
(or **Customize → Skills**; **Directory → Skills** on older layouts) and switch on
**`project-intelligence-classification`** — this is the install action. Confirm with *"list your available skills"* before continuing.

### Step 5 — Open the Classification Blueprint

In a Claude task, say:

> Open the Revizto Project Intelligence Classification Blueprint — follow the `project-intelligence-classification` skill.

It copies the bundled file, checks it against its manifest and publishes it as an artifact. With the Artifact tool it makes no Revizto calls: the first live read asks you to allow the Revizto tools. On the Cowork
live-artifact path, if you connected Revizto in Step 2, it calls each Revizto read tool once (one account, licence
and project, read-only) and registers the artifact with them authorised.

If Claude starts *designing* one instead, the skill is not enabled — go back to Step 4.

### Verify

- The Classification Blueprint opens on **Source**: drop an export CSV or read live.
- The **Terms** gate appears before the first file or live read. Accept it, and the read runs.
- The footer reads **build … · Classification 1.0.0**, and **About** reads **Version 1.0.0**.

### Troubleshooting

| Symptom | Fix |
|---|---|
| A category shows "not in your list" | Your list does not contain that code. Choose a code from your list on **Map**; it is never exported until your list has it. |
| With a Uniclass 2015 list every category starts unmapped | Expected: the recommended codes are MasterFormat section numbers and fill in only with a MasterFormat list. Choose codes on **Map**, or load a saved mapping profile. |
| An OmniClass or Uniformat list is refused | Expected: the Classification Blueprint reads MasterFormat and Uniclass 2015 lists, and refuses lists in recognisable OmniClass or Uniformat forms (such as 23-13 11 11 or B2010). Write a MasterFormat level 4 code as 08 11 13.13. |
| Export from a live read says the IDs are not yet proven | Expected in 1.0.0. Use an *Export object properties to CSV* source for an import you rely on. |
| "Object properties are switched off for this project" | Object properties are set per project in Revizto, not per licence. Ask your Revizto administrator to switch them on for that project, then read again. Other projects on the same licence may read normally. |
| "The object-properties extraction hasn’t finished on this project" | Revizto is still extracting the project's object properties, so a read now would be partial. Wait for the extraction to finish, then read again. |
| Some projects are listed as unreadable, or the picker says not every project could be checked | The Revizto MCP server's own format check refuses part of its data for those projects. Nothing is wrong with your account, licence or connector, and the projects that are listed read normally. **Re-check all** in the connections panel asks the server again. |
| A licence sits under **Not readable via the MCP Server** | Read the reason beside it. A role problem needs Administrator or Owner on that licence. "This Revizto account isn’t authorised for MCP yet" is fixed in Revizto Workspace → your profile → **Active sessions → API** (Step 2). A licence on another region needs that region's connector. |
| Asking Claude to open it does nothing, or it starts **designing** one | The `project-intelligence-classification` skill is not enabled (Step 4). It should copy a file, never author one. |
| The install skill stops with "manifest.json is unfilled" or "does not match the manifest" | The package is incomplete or was altered. Remove the plugin, re-sync the marketplace and install again. Do not deploy the file by hand. |
| Marketplace add fails: `github_repo_not_accessible`, or a prompt about the Claude GitHub App | "Sync automatically" was left **on**. Remove the entry and re-add with it off (Step 3). |
| Adding the marketplace says it needs **admin** | You are on the **Organization** tab. Use **Personal** — per-user, no admin. |
| Pasting a file, or pressing Enter on a drop zone, does nothing | Expected. Files come in by drag and drop only: drag the file from Finder or File Explorer onto the dashed box. |

---

# Reference

## The views

| View | What it does |
|---|---|
| Source | Bring in the objects to classify: an export CSV (recommended) or a live read. |
| Codes | Drop your own `code,title` list (MasterFormat or Uniclass 2015). |
| Map | A code per Revit category (recommended section numbers with a MasterFormat list), then ordered Family/Type rules; first match wins; per-type overrides beat both. |
| Export | Preview and download the CSV for Revizto's custom property import, with the import checklist. |

## Your data

- **Stays on this device.** Your list and mappings live in your browser's storage for this artifact.
  Nothing is uploaded. A mapping profile you download carries codes only, never titles.
- **Live reads are read-only and consented.** No Revizto call is made until you accept the Terms, recorded
  on-device.
- **Which IDs to import.** An export-CSV source round-trips each object's Revizto ID cell exactly as Revizto
  wrote it. A live-read source writes the export's own convention (`Revizto→Revizto Id` as `<id>`); until
  Revizto has confirmed an import of a live-read file, the Export view marks those IDs as not yet proven.
- **Before importing**, create the custom properties in Revizto (by default group **Classification** with text
  properties **Classification Code** and **Classification Title**): the import writes only properties that
  already exist.
- **Files it writes are data for Revizto**, written verbatim: a cell that begins with `=`, `+`, `-` or `@` is kept exactly as the model or your file had it, because changing it would change what Revizto imports. Import them into Revizto; do not open them in a spreadsheet application, which may read such a cell as a formula.

## Accessibility

- **Files come in by drag and drop only.** Cowork closes any file dialog an artifact opens, and the claude.ai
  viewer gives the page no paste, so a dropped file is the one route both hosts support. Someone who cannot drag a
  file needs another person, or an assistive tool that can drag, to bring in the export CSV, the code list and a saved mapping profile.
- **Everything after that works from the keyboard**: the column confirmation, mapping, rules, per-type overrides and
  the export. Reading through the Revizto MCP (on Source) brings in objects without a file; the code list still needs one.

## Plugin layout

This plugin lives in `mcp-blueprints/revizto-classification/` of the [Revizto Blueprints](../../README.md) repository.

```
.claude-plugin/plugin.json             plugin manifest
skills/
  project-intelligence-classification/ install action
    assets/classification.html         the Classification Blueprint (single self-contained file) — Cowork live artifacts
    assets/classification-claudeai.html the same release for Claude's Artifact tool, derived by tools/claudeai/port.mjs
    assets/manifest.json               size, checksums, version, tools — written by tools/build.mjs
tools/build.mjs                        writes and checks the manifest from the asset (--check in CI)
tools/verify.mjs                       repository gates (asset, public-safe, read-only, version, licence; --selftest)
CHANGELOG.md · CONNECTORS.md · SKILLS-MANIFEST.md · LICENSE · NOTICE · TERMS.md · OFL.txt
```

## How it's tested

CI runs this folder's repository gates on every push: `tools/build.mjs --check` (the manifest describes the
asset), `tools/verify.mjs --selftest` then `tools/verify.mjs` (asset, public-safe, read-only, version and licence
gates, each proven able to fail), and the claude.ai port's own checks (`tools/claudeai/port.mjs --selftest` and
`--check`, and `tools/claudeai/shim.test.mjs` for the connector shim), and `tools/projects/list-projects.test.mjs`,
which runs this page's own project-list read against a scripted server that refuses data the way the Revizto MCP
server can, and checks every empty-state message and every Re-check path, each check proven to fail on its defect.

The behavioural suites run before each release in the source project the asset is built from, on the Cowork and
the claude.ai builds: the Terms gate word for word, drag-and-drop routing, output escaping with a taint harness
that must go red on an unescaped control copy, the white form controls, and the mapping and export on a real Revizto export — ID cells kept verbatim, rows for mapped objects only — MasterFormat and Uniclass 2015 list shapes, lists in recognisable OmniClass and Uniformat forms refused, and a check that no MasterFormat title appears in the build. They need that project's
fixtures, so they are not part of this repository.

## Licence and terms

This item is licensed under the [Apache License, Version 2.0](LICENSE), except for Revizto's names, logos,
trademarks, service marks and other brand assets (the Excluded Materials, Section 5 of the Terms) and the
third-party components listed in [NOTICE](NOTICE), which keep their own licences. Its use is subject to the
[Revizto Open-Source Repository Terms and Conditions, Version 2.0 — 13 November 2026](TERMS.md).

The Classification Blueprint embeds the Geist and Geist Mono typefaces (Copyright 2024 The Geist Project Authors), used
under the SIL Open Font License 1.1 — see [OFL.txt](OFL.txt).
