# Revizto Blueprints

Blueprints, Claude plugins and tools for working with Revizto, published by Revizto as a head start for
customers and partners building their own solutions. Licensed under the [Apache License 2.0](LICENSE) and
subject to the [Revizto Open-Source Repository Terms and Conditions](TERMS.md) — read both before you take a copy.

## What's here

| Item | Version | What it does | Revizto MCP connector |
|---|---|---|---|
| [Revizto Project Intelligence Blueprint](mcp-blueprints/revizto-project-intelligence/) | `2.2.0` | Live project intelligence: a six-view Cowork dashboard over your Revizto licences and projects, plus curated Revizto platform skills, the AECO Explorer and the Blueprint design skill. Opens read-only every session; approved writes when you allow them. | Required |
| [Revizto Project Intelligence Matrix](plugins/revizto-pi-matrix/) | `1.0.3` | Clash governance: build clash tests from your project's search sets or the Codifying Coordination v2.0 template and export them for Revizto to import. Live clash data in 04 Health, read-only. | Optional |
| [Revizto JSON Converter Blueprint](plugins/revizto-json-converter/) | `0.1.0` | Convert Search Sets, Clash Tests, and Appearance Templates to readable JSON and back. Standalone local Python tool with synthetic examples and validation. | Not required |
| [Revizto Project Intelligence Carbon Blueprint](mcp-blueprints/revizto-carbon/) | `1.0.0` | Embodied carbon: an A1–A3 screening of a project's materials, read through the Revizto MCP Server and priced against cited factor libraries. Read-only; ships no sample data. | Required |
| [Revizto Project Intelligence Classification Blueprint](mcp-blueprints/revizto-classification/) | `1.0.0` | Classification: map model objects to the codes of your own list (MasterFormat or Uniclass 2015) and export a CSV for Revizto's custom property import. No classification text ships. | Optional |
| [Revizto Project Intelligence Change Tracker](mcp-blueprints/revizto-change-tracker/) | `1.0.0` | Change tracking: compare two Revizto object-property exports and write the changes back with a custom property import. Offline. | Not used |
| [Revizto Project Intelligence Issue Migrator](mcp-blueprints/revizto-issue-migrator/) | `1.0.0` | Issue migration: copy selected issues from one Revizto project to another, filtered with the Issues API's own fields, mapped into the target and read back. Opens read-only; writes only a run you sign off. | Required |
| [Revizto API Examples](plugins/revizto-api-examples/) | `0.2.0` | Experimental local Python tools that call the Revizto REST API from your own computer: Object Data Checker, Issue Creator from Photos and Issue Creator from CSV. | Not used (REST API) |

Each plugin installs on its own. Install any of them.

The **JSON Converter Blueprint** runs separately through Python.
[Download converter 0.1.0 (ZIP)](https://github.com/revizto/blueprints/releases/download/revizto-json-converter-v0.1.0/revizto-json-converter-0.1.0.zip)
and follow its
[own setup instructions](plugins/revizto-json-converter/README.md#install-and-check);
the Claude installation steps below apply to the Claude plugins only.

The **API Examples** also run separately through Python, on your own computer against the Revizto REST API; follow
their [own setup instructions](plugins/revizto-api-examples/README.md#install-and-check).

---

# Install

Five steps, per user, **no Claude admin required**. Every plugin comes from the same marketplace; each
step says where they differ. Each plugin's own README has the full detail, verification and
troubleshooting: [Blueprint](mcp-blueprints/revizto-project-intelligence/README.md) ·
[Matrix](plugins/revizto-pi-matrix/README.md) ·
[Carbon](mcp-blueprints/revizto-carbon/README.md) ·
[Classification](mcp-blueprints/revizto-classification/README.md) ·
[Change Tracker](mcp-blueprints/revizto-change-tracker/README.md) ·
[Issue Migrator](mcp-blueprints/revizto-issue-migrator/README.md).

### Prerequisites

- **Claude with artifacts switched on.** Every plugin installs as an artifact. Artifacts need **Settings →
  Capabilities → "Create and edit files"** (on Team and Enterprise an owner sets it).
- **For live Revizto data** (always for the Blueprint, Carbon and the Issue Migrator; optional for the Matrix and Classification; never
  needed for the Change Tracker or the JSON Converter): a Revizto licence the
  MCP Server accepts. Three things must all be true: the **Revizto MCP Server** app is activated on the
  organisation account, your licence role is **Administrator or Owner**, and that account is authorised
  for your connector.
- **(Team/Enterprise only)** your Claude admin allows the Revizto MCP connector domain(s) — and, for the
  Blueprint and the Carbon Blueprint, `cdn.jsdelivr.net` — under **Admin settings → Capabilities**.

### Step 1 — Check how your Claude creates artifacts

Most Claude accounts now create artifacts with Claude's built-in **Artifact** tool, and the install skills
use it. The task can then run anywhere, and the first time a plugin reads live data the artifact asks you
to **allow its Revizto tools**. Nothing to do in this step.

**Only if your organisation still uses Cowork live artifacts** (organisations on customer-managed encryption
keys, zero data retention or a HIPAA-ready setup): reading live data then needs the artifact's own tool
allowlist, which only the install skill fills, and only when it runs **locally** — in a cloud session the
artifact opens but cannot read Revizto. Use the run-location control at the top-right of the Claude
window → **"On your computer"** (the header then shows a laptop icon). To make it the default:
**Settings → Cowork → turn off "Run new tasks in the cloud."** The skill tells you which way it is
installing. The Issue Migrator is the exception: it installs with the Artifact tool only, because a live artifact
can use only the tools its install has called, and calling its write tools at install would write to Revizto.

### Step 2 — Connect the Revizto MCP connector

**Blueprint: required. Matrix: only for live data** — skip this step if you only want the Matrix to
author and export clash tests.

- **Carbon Blueprint:** required; it ships no sample data and reads each project's materials live.
- **Classification Blueprint:** only for its live-read source; the export-CSV route needs no connector.
- **Change Tracker:** not used — it compares two exported files.
- **Issue Migrator:** required; it reads issues from one project and writes copies into another, on the same connection.

Add the **Revizto MCP** connector for your region as a custom connector under **Plugins → Connectors** (**Customize → Connectors** on older layouts) →
**Add** → **Add custom connector**,
then sign in with your Revizto account and approve the tool access it requests. One connector per region
serves every plugin. If your organisation manages your Claude account, an owner must add the connector once
from **Organization settings → Connectors** before members can add it.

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
> sessions → API**. This is the most common reason a licence shows as unreadable.

Confirm before continuing — ask Claude: *"Check my Revizto MCP connection. Which Revizto account and
region can you access?"*

### Step 3 — Add the marketplace and install

In Claude's sidebar open **Plugins** (named **Customize** until your account gets the new Plugins page) →
**Add** → **Add marketplace** → enter `revizto/blueprints`. If the dialog offers **Sync automatically**, turn it
off. Older Cowork layouts: **Directory → Plugins → Personal → +**, then **Sync**.
Then install any of them:

| Plugin | Install | The install detail should list |
|---|---|---|
| Blueprint | **revizto-project-intelligence** | 5 skills at version 2.2.0 |
| Matrix | **revizto-project-intelligence-matrix** | 1 skill at version 1.0.3 |
| Carbon | **revizto-project-intelligence-carbon** | 1 skill at version 1.0.0 |
| Classification | **revizto-project-intelligence-classification** | 1 skill at version 1.0.0 |
| Change Tracker | **revizto-project-intelligence-change-tracker** | 1 skill at version 1.0.0 |
| Issue Migrator | **revizto-project-intelligence-issue-migrator** | 1 skill at version 1.0.0 |

> **Added this marketplace before the rename?** It was previously published as `revizto/project-intelligence-blueprint`.
> Remove that marketplace and add `revizto/blueprints` instead. The Blueprint now lives in
> `mcp-blueprints/revizto-project-intelligence/`. Remove an old plugin entry before installing the new
> one, or Claude keeps serving the cached version.

### Step 4 — Enable the install skills 🔴

**Check each plugin's skills are switched on.** They can arrive switched off, and the install action is
one of them. Open each plugin under **Plugins** (or **Customize → Skills**; **Directory → Skills** on older
layouts) and switch on:

- Blueprint: **`project-intelligence-dashboard`** — required. Optionally `skill-aeco-innovation-revizto`
  and `skill-aeco-innovation-revizto-api` (Revizto platform and API reference), and `aeco-explorer` (AECO roles,
  lifecycle and Revizto feature knowledge, and a builder for your own AECO Explorer).
- Matrix: **`project-intelligence-matrix`** — required.
- Carbon: **`project-intelligence-carbon`** — required.
- Classification: **`project-intelligence-classification`** — required.
- Change Tracker: **`project-intelligence-change-tracker`** — required.
- Issue Migrator: **`project-intelligence-issue-migrator`** — required.

Confirm with *"list your available skills"* before continuing.

### Step 5 — Open them

In a Claude task, say:

- *Open the Revizto Project Intelligence Blueprint — follow the `project-intelligence-dashboard` skill.*
- *Open the Revizto Project Intelligence Matrix — follow the `project-intelligence-matrix` skill.*
- *Open the Revizto Project Intelligence Carbon Blueprint — follow the `project-intelligence-carbon` skill.*
- *Open the Revizto Project Intelligence Classification Blueprint — follow the `project-intelligence-classification` skill.*
- *Open the Revizto Project Intelligence Change Tracker — follow the `project-intelligence-change-tracker` skill.*
- *Open the Revizto Project Intelligence Issue Migrator — follow the `project-intelligence-issue-migrator` skill.*

Each skill copies its bundled file, checks it against its manifest and publishes it as an artifact. With
the Artifact tool it makes no Revizto calls: the artifact asks you to allow its Revizto tools the first time
it reads live data. On the Cowork live-artifact path it calls your Revizto read tools once (when a connector
is connected) and registers the artifact with them authorised. If Claude starts *designing* a dashboard or matrix instead,
the skill is not enabled — go back to Step 4.

Then verify each one against its own README:
[Blueprint → Verify](mcp-blueprints/revizto-project-intelligence/README.md#verify) ·
[Matrix → Verify](plugins/revizto-pi-matrix/README.md#verify) ·
[Carbon → Verify](mcp-blueprints/revizto-carbon/README.md#verify) ·
[Classification → Verify](mcp-blueprints/revizto-classification/README.md#verify) ·
[Change Tracker → Verify](mcp-blueprints/revizto-change-tracker/README.md#verify) ·
[Issue Migrator → Verify](mcp-blueprints/revizto-issue-migrator/README.md#verify).

**Upgrading any plugin?** Updating the plugin does not update an artifact you have already opened —
re-run its install skill (Step 5).

---

# Repository

| Folder | What goes here |
|---|---|
| [`mcp-blueprints/`](mcp-blueprints/) | Items that need a live **Revizto MCP Server** connection to do their job, plus the Change Tracker, which completes the Project Intelligence Blueprints from Revizto's own exports. |
| [`plugins/`](plugins/) | Everything else — Claude plugins that work without the MCP server (and may use it optionally), and standalone tools. |

**The rule for a new addition:** if a customer needs a live Revizto MCP Server connection for it to do its
job, it goes in `mcp-blueprints/`; otherwise in `plugins/`. The one exception is the Change Tracker, which completes the Project Intelligence Blueprints from Revizto's own exports
and so sits with them in `mcp-blueprints/`. The marketplace file,
[`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json), says how each plugin installs and can
point into either folder. Standalone tools have no marketplace entry.

Each plugin carries its own changelog, connector notes and a byte-identical copy of the root licence,
because Claude installs a plugin from its own folder. Release tags name the plugin: the Blueprint keeps its
`vX.Y.Z` tags; the others are tagged `matrix-vX.Y.Z`, `carbon-vX.Y.Z`, `classification-vX.Y.Z`,
`change-tracker-vX.Y.Z`, `issue-migrator-vX.Y.Z` and `revizto-json-converter-vX.Y.Z`. Repository-level changes are in
[CHANGELOG.md](CHANGELOG.md).

## Licence

Unless an item's own documentation says otherwise, the content of this repository is licensed under the
[Apache License, Version 2.0](LICENSE), except for Revizto's names, logos, trademarks, service marks and other
brand assets (the Excluded Materials, Section 5 of the Terms) and the third-party components listed in
[NOTICE](NOTICE), which keep their own licences. Use of the
repository content is also subject to the
[Revizto Open-Source Repository Terms and Conditions, Version 2.0 — 13 November 2026](TERMS.md). [NOTICE](NOTICE)
lists the copyright holder and the third-party components. Each plugin folder carries identical copies of
`LICENSE`, `NOTICE` and `TERMS.md`, because Claude installs a plugin from its own folder.

**History.** Until this change the repository was published under the Revizto Custom Licence
(`LICENSE.md`), and before that under the MIT License.

**Contributing.** Contributions are welcome by pull request; Section 12 of the Terms covers how they are
licensed. The repository accepts signed-off commits only (`git commit -s`).

## History

This repository was previously published as `revizto/project-intelligence-blueprint`.
