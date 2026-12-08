# Revizto Project Intelligence Carbon Blueprint

Embodied carbon for Revizto, delivered as a Claude artifact.

Read every element's material, volume and level from a Revizto project — the whole model, or the search sets
you choose — and price them against a cited factor library: an A1–A3 figure by material, level, element type
and search set, with the coverage and the assumptions behind it, and an element register to export.
It is a design-stage screening figure, not an EPD-verified assessment.

Reading a project needs the Revizto MCP connector, and is **read-only, always**: this build has no write path
to Revizto. It ships no sample data: every figure comes from a live read of your own project.

**Status:** `v1.0.0`. Version history in [CHANGELOG.md](CHANGELOG.md).

> ### Upgrading? Re-run the install skill.
>
> Updating the plugin does **not** update an artifact you have already deployed — the artifact still
> contains the code it was built from. Re-run the `project-intelligence-carbon` skill (Step 5).

---

# Install

Five steps, per-user, **no Claude admin required**. Step 2 is required: the Carbon Blueprint ships no sample data.

### Prerequisites

- **Claude with artifacts switched on.** The Carbon Blueprint installs as an artifact. Artifacts need **Settings →
  Capabilities → "Create and edit files"** (on Team and Enterprise an owner sets it).
- **A Revizto licence the MCP Server accepts.** Three things must all be true: the
  Revizto MCP Server app is activated on the organisation account, your licence role is Administrator or
  Owner, and that account is authorised for your connector.
- **Object properties for the project you read.** The Carbon Blueprint reads
  each element's properties through Revizto's object-properties extraction, so the extraction for the project's
  current models must have finished, and object properties must not be switched off for that project. If either is
  not true, the Carbon Blueprint says which, in the Revizto MCP server's own words, and reads nothing.
- **(Team/Enterprise only)** your Claude admin allows the Revizto MCP connector domain(s) and `cdn.jsdelivr.net` (Chart.js and Grid.js are loaded from it at run time) under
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

### Step 2 — Connect the Revizto MCP connector (required)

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
Then install **revizto-project-intelligence-carbon**.

The install detail should list **1 skill** at version **1.0.0**.

> **Upgrading?** Remove the old entry before installing the new one, or Claude keeps serving the cached
> version.

### Step 4 — Enable the plugin's skill 🔴

**Check the plugin's skill is switched on** — it can arrive switched off. Open the plugin under **Plugins**
(or **Customize → Skills**; **Directory → Skills** on older layouts) and switch on
**`project-intelligence-carbon`** — this is the install action. Confirm with *"list your available skills"* before continuing.

### Step 5 — Open the Carbon Blueprint

In a Claude task, say:

> Open the Revizto Project Intelligence Carbon Blueprint — follow the `project-intelligence-carbon` skill.

It copies the bundled file, checks it against its manifest and publishes it as an artifact. With the Artifact tool it makes no Revizto calls: the first live read asks you to allow the Revizto tools. On the Cowork
live-artifact path, if you connected Revizto in Step 2, it calls each Revizto read tool once (one account, licence
and project, read-only — see *Your data*) and registers the artifact with them authorised.

If Claude starts *designing* one instead, the skill is not enabled — go back to Step 4.

### Verify

- The Carbon Blueprint opens with the licence and project picker in its context bar. Without a connector it says
  it cannot reach one and shows nothing: it ships no sample data.
- **Live data:** if the Connections panel opens, choose your Revizto connector. The **Terms** gate then opens,
  before anything is read. Accept it and allow the Revizto tools when the artifact asks; then choose a licence and
  project and press **Read materials**.
- The footer reads **build … · Carbon 1.0.0**, and **About** reads **Version 1.0.0**.

### Troubleshooting

| Symptom | Fix |
|---|---|
| "This viewer cannot run the Revizto connectors for this page" | The request to allow the Revizto tools was declined, or the connector is not connected for you. Allow them from the artifact's Permissions menu, or reconnect (Step 2). |
| "This Revizto MCP connection is no longer registered" | The connector was renamed, re-added or rebuilt since the install, or the install did not record its name. Re-run the skill (Step 5). |
| A project reads, but some elements are unpriced | Their material names are not in the factor library's classes. Map them with a material mapping CSV on **Sources**, or check **Coverage**. |
| "Object properties are switched off for this project" | Object properties are set per project in Revizto, not per licence. Ask your Revizto administrator to switch them on for that project, then read again. Other projects on the same licence may read normally. |
| "The object-properties extraction hasn’t finished on this project" | Revizto is still extracting the project's object properties, so a read now would be partial. Wait for the extraction to finish, then read again. |
| Some projects are listed as unreadable, or the picker says not every project could be checked | The Revizto MCP server's own format check refuses part of its data for those projects. Nothing is wrong with your account, licence or connector, and the projects that are listed read normally. **Re-check all** in the connections panel asks the server again. |
| A licence sits under **Not readable via the MCP Server** | Read the reason beside it. A role problem needs Administrator or Owner on that licence. "This Revizto account isn’t authorised for MCP yet" is fixed in Revizto Workspace → your profile → **Active sessions → API** (Step 2). A licence on another region needs that region's connector. |
| Asking Claude to open it does nothing, or it starts **designing** one | The `project-intelligence-carbon` skill is not enabled (Step 4). It should copy a file, never author one. |
| The install skill stops with "manifest.json is unfilled" or "does not match the manifest" | The package is incomplete or was altered. Remove the plugin, re-sync the marketplace and install again. Do not deploy the file by hand. |
| Marketplace add fails: `github_repo_not_accessible`, or a prompt about the Claude GitHub App | "Sync automatically" was left **on**. Remove the entry and re-add with it off (Step 3). |
| Adding the marketplace says it needs **admin** | You are on the **Organization** tab. Use **Personal** — per-user, no admin. |
| Pasting a file, or pressing Enter on a drop zone, does nothing | Expected. Files come in by drag and drop only: drag the file from Finder or File Explorer onto the dashed box. |

---

# Reference

## The views

| View | What it does |
|---|---|
| Overview | The A1–A3 total, carbon by level and by material, and a summary rail with the biggest hotspots. |
| Breakdown | Carbon by level, material, element type and search set. |
| Register | Every element in scope with its quantity, factor and carbon; exports as CSV. |
| Sources | The factor libraries behind every figure, with their citations; drop in your own library or a material mapping CSV. |
| Assumptions | Concrete detail, haul distance and estimated quantities. |
| Coverage | What is priced, what is estimated and what is missing. |

## Your data

- **Stays on this device.** Nothing is uploaded. Read results are held in memory only: they are not saved, so
  reopening the artifact needs a new read. Your factor libraries, material mappings and assumptions are kept in
  your browser's storage for this artifact.
- **Live reads are read-only and consented.** No Revizto call is made until you accept the Terms, which open
  before anything is read, recorded on-device, per connection. On the Cowork live-artifact path only, the install skill calls
  each read tool once at install (one account, licence and project) so Claude can authorise them; those calls
  read, change nothing, and their results are not stored.
- **Factor libraries are cited, not endorsed.** The bundled libraries and their sources: EPiC Database
  (University of Melbourne, 2019; hybrid LCA coefficients, higher than process-based values and not
  directly comparable with ICE); ICE Database v3.0 (Circular Ecology, 2019) with IStructE *How to Calculate
  Embodied Carbon* (2020) and the UK CARES rebar EPD; ICE v3.0 world-average entries with the worldsteel rebar
  value; Carbon Leadership Forum Material Baselines (2021) with NRMCA, AISC and AWC industry EPDs and EC3 typical
  values. Check each source's own terms before relying on a figure.
- Tools declared at install, per connector: read from `skills/project-intelligence-carbon/assets/manifest.json` →
  `tools.read`. All are reads; none writes.
- **Files it writes are written verbatim.** The element register, the factor-library template and a material mapping keep every cell exactly as the model or your file had it: a cell that begins with `=`, `+`, `-` or `@` is not neutralised. Open them in a spreadsheet application with care — it may read such a cell as a formula.

## Plugin layout

This plugin lives in `mcp-blueprints/revizto-carbon/` of the [Revizto Blueprints](../../README.md) repository.

```
.claude-plugin/plugin.json             plugin manifest
skills/
  project-intelligence-carbon/         install action
    assets/carbon.html                 the Carbon Blueprint (single self-contained file) — Cowork live artifacts
    assets/carbon-claudeai.html        the same release for Claude's Artifact tool, derived by tools/claudeai/port.mjs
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
that must go red on an unescaped control copy, the white form controls, and the carbon logic itself — totals, filters, coverage and the summary rail on a populated test fixture and live-shaped reads (the fixture lives
in the source project's tests and never in a build). They need that project's
fixtures, so they are not part of this repository.

## Licence and terms

This item is licensed under the [Apache License, Version 2.0](LICENSE), except for Revizto's names, logos,
trademarks, service marks and other brand assets (the Excluded Materials, Section 5 of the Terms) and the
third-party components listed in [NOTICE](NOTICE), which keep their own licences. Its use is subject to the
[Revizto Open-Source Repository Terms and Conditions, Version 2.0 — 13 November 2026](TERMS.md).

The Carbon Blueprint embeds the Geist and Geist Mono typefaces (Copyright 2024 The Geist Project Authors), used
under the SIL Open Font License 1.1 — see [OFL.txt](OFL.txt).

Chart.js and Grid.js (MIT) are loaded at run time from `cdn.jsdelivr.net`; the Grid.js theme stylesheet is
inlined in the build. See [NOTICE](NOTICE).
