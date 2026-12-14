# Changelog — repository

Repository-level changes: layout, licence, additions and removals. Each item keeps its own changelog in its
folder — [Blueprint](mcp-blueprints/revizto-project-intelligence/CHANGELOG.md) ·
[Matrix](plugins/revizto-pi-matrix/CHANGELOG.md) ·
[JSON Converter](plugins/revizto-json-converter/CHANGELOG.md) ·
[Carbon](mcp-blueprints/revizto-carbon/CHANGELOG.md) ·
[Classification](mcp-blueprints/revizto-classification/CHANGELOG.md) ·
[Change Tracker](mcp-blueprints/revizto-change-tracker/CHANGELOG.md) ·
[Issue Migrator](mcp-blueprints/revizto-issue-migrator/CHANGELOG.md) ·
[API Examples](plugins/revizto-api-examples/CHANGELOG.md).

## 13 December 2026 — Blueprint 2.2.0: the Blueprint design skill

- **`blueprint-design`** joins the Blueprint plugin (`mcp-blueprints/revizto-project-intelligence/skills/blueprint-design/`):
  the Blueprints' design language, and a builder for an organisation's own read-only, Revizto-MCP-connected Blueprint
  page in its own brand. It is generated from Revizto's design-standard, conn-standard and the shipped Blueprint and
  Carbon sources; its approved parts are checked byte for byte on every build.
- **Tests:** CI builds the skill's example page, so every guard runs (and each proves it can fail first), and checks its
  vendored claude.ai `controls.css` is the repository's.

## 11 December 2026 — new blueprint: Issue Migrator 1.0.0

- **Revizto Project Intelligence Issue Migrator 1.0.0** (`mcp-blueprints/revizto-issue-migrator/`): copy selected
  issues from one Revizto project to another over the Revizto MCP Server, filtered with the Issues API's own fields,
  mapped into the target and read back. It is the first item here that writes as its main job: it opens read-only
  every session and writes only a run the user signs off, through a single-use write gate.
- **Gates for an item that writes.** Its `tools/verify.mjs` requires the manifest's write tools to be exactly
  `create_issue` and `update_issues`, and runs the write boundary of both shipped files against a stub bridge (no
  pattern match stands in for it): each of thirteen authorisation bypasses put back into a file, the write-gate hook
  replaced with `return true` among them, must turn that file's gate red. Its install skill uses Claude's Artifact tool only and never calls a write tool.
- **Tests:** CI runs `mcp-blueprints/revizto-issue-migrator/tools/write-gate.test.mjs` (the write boundary cut from both
  shipped files and run against a stub bridge, including a write withdrawn while it waits to be sent, each bypass
  proven to fail), `tools/claudeai/shim.test.mjs` with the
  migrator added (each declared write forwarded once, also on a timeout, a 429, a refusal or a declined consent;
  every other write tool on the Revizto surface refused; six shim defects put back, each proven to fail), `tools/projects/list-projects.test.mjs`
  and `tools/claudeai/install-helper.test.py` for it, and
  `tools/claudeai/port.mjs` derives its claude.ai build. `NOTICE` lists it with the items that embed Geist; the copies
  in every folder, and the JSON Converter's and API Examples' manifest hashes, follow.

## 11 December 2026 — API Examples 0.2.0: Issue Creator from CSV

- **Revizto API Examples 0.2.0** adds **Issue Creator from CSV**: create many issues from a filled-in CSV template, with the issue origin
  None, 2D (on a sheet) or 3D, including stamp defaults, status, pictures and file attachments. Every row is checked before anything is sent.
- **Settings** now lets you choose the default unit (meters or feet), CSV separator, camera height, the coordinate system (EPSG code) for photos,
  and the Pictures and Attachments Folder for CSV files.
- **Issue Creator from Photos** now places issues with Revizto's own X, Y, Z coordinates, with the camera above the issue.
- **Your data is no longer kept inside the program folder.** Preferences and the Terms record are saved in your standard per-user folder; connected accounts and other client data
  are saved only if you agree the first time, with the Client Secret encrypted on Windows.
- The README tables list API Examples as `0.2.0`, and the repository check expects that version.
- Details are in the [API Examples changelog](plugins/revizto-api-examples/CHANGELOG.md).

## 9 December 2026 — install steps follow Claude's new Plugins page; API Examples listed

- **Install steps** in the README and every plugin README now follow Claude's current layout: **Plugins** in the
  sidebar (formerly **Customize**) → **Add** → **Add marketplace** for the marketplace, the plugin's own page for its
  skills, and **Add custom connector** with sign-in method *Your own OAuth client* for the Revizto MCP connector. The
  older Cowork paths (**Directory → Plugins → Personal**, **Directory → Skills**) are kept as fallbacks.
- **Revizto API Examples 0.1.0** (added 8 December) is listed in the README with the other items, and the release-tag
  names for every item are written down.

## 2 December 2026 — Blueprint 2.0.1 and Matrix 1.0.2 (fix for the Revizto MCP server's output-format check)

- **Blueprint 2.0.1** and **Matrix 1.0.2**: on the Ireland (EU) region the project list could fail with "Invalid structured
  output for tool 'list_projects'". The Revizto MCP server's newer build declares a format its own data does not always
  meet (some IDs are in an older form), and Claude refuses the whole response. Both now read around it: the projects
  list, any project the server cannot describe is counted and named rather than hiding the rest, and the cause is
  reported as the server's, not the customer's. Details in each item's CHANGELOG.
- **Tests:** `tools/projects/list-projects.test.mjs` runs each shipped page's own project-list read against a scripted
  server that refuses the way the Revizto MCP server does (a refused extra, a refused row, page-length and grand-total
  `count`, the isolation limit, a refusal that names no row), checks the empty-state wording, and checks that every place
  the page writes an empty state passes it the read's unreadable count and limit flag. Each check is re-run
  on a copy of the page with its defect put back and must fail there. CI runs it for the Blueprint and the Matrix.

## 7 December 2026 — Blueprint 2.1.0 and Matrix 1.0.3 (the AECO Explorer skill; Re-check fixes)

- **Blueprint 2.1.0** adds the `aeco-explorer` skill (AECO roles, lifecycle and Revizto feature knowledge, and a
  builder for an organisation's own Explorer). Its dashboard's Re-check all now asks the server again for details its
  format check refused, as 2.0.1's notes said it would, and reads the licence's projects again.
- **Matrix 1.0.3**: Check again and Re-check all ask the server again and read the projects again; the Matrix's own view-cache reset no longer
  replaces the connection layer's reset of the same name (since 1.0.1); every empty project list uses one wording.
- **Tests:** `tools/projects/list-projects.test.mjs` also checks that Re-check asks the server again on every path,
  that the connection reset is declared once (not shadowed), and that no picker writes an empty-state label of its own.

## 3 December 2026 — new blueprints: Carbon, Classification and Change Tracker 1.0.0

- **Revizto Project Intelligence Carbon Blueprint 1.0.0** (`mcp-blueprints/revizto-carbon/`): embodied carbon, A1–A3,
  from a live project's materials, priced against cited factor libraries. Read-only.
- **Revizto Project Intelligence Classification Blueprint 1.0.0** (`mcp-blueprints/revizto-classification/`): classification
  against the user's own list (MasterFormat or Uniclass 2015); no classification text ships.
- **Revizto Project Intelligence Change Tracker 1.0.0** (`mcp-blueprints/revizto-change-tracker/`): compare two
  Revizto object-property exports and write the changes back. Offline.
- **Shared tools.** `tools/claudeai/port.mjs` derives each new blueprint's claude.ai build and refuses what it
  cannot fully apply; a build that carries the white form controls itself is accepted, never given a second
  copy. `NOTICE` lists the third-party components of every item; the copy in each item's folder follows it,
  the JSON Converter's included (its `MANIFEST.json` records the new hash).

## 30 November 2026 — JSON Converter Blueprint 0.1.0

- Add the independent Revizto JSON Converter Blueprint in
  `plugins/revizto-json-converter/`, published as files rather than an archive.
  It converts Search Sets, Clash Tests, and Appearance Templates to readable
  JSON and back through local Python commands. No MCP connection or Claude
  installation is required, so it has no marketplace entry.
- Include JSON schema 14, synthetic examples, dependency and IT guidance,
  encoding limits, issue-reporting instructions, and integrity/roundtrip checks.
- Add a repository check for the converter and include the repository licence,
  notice, and terms in its folder for separately shared copies.
- Remove the empty converter reservation; the catalogue links directly to the
  [JSON Converter Blueprint](plugins/revizto-json-converter/).

## Unreleased — Apache License 2.0 and the Revizto Open-Source Repository Terms 2.0; Blueprint 2.0.0; Matrix 1.0.1

- **New licensing model.** The repository is licensed under the Apache License, Version 2.0 (`LICENSE`), and
  its use is subject to the **Revizto Open-Source Repository Terms and Conditions, Version 2.0 — 13 November
  2026** (`TERMS.md`). `NOTICE` names the copyright holder (Revizto SA), the Excluded Materials and the
  third-party components. They replace the Revizto Custom Licence (`LICENSE.md`, removed) and the
  Blueprint's own Terms 1.1.
- **Terms as approved by legal.** The Terms name the Revizto Project Intelligence Blueprint, by its published
  name, as their example of an Item, and carry no bold text.
- **Copies per plugin.** Each plugin folder carries byte-identical copies of `LICENSE`, `NOTICE` and `TERMS.md`,
  and `OFL.txt` for the embedded Geist fonts. `plugin.json` declares `Apache-2.0`.
- **Blueprint 2.0.0** and **Matrix 1.0.1** show the new Terms in their acceptance gates, word for word, and
  ask every connection to accept them once (Terms version 2.0). Matrix 1.0.1 also makes drag and drop the
  only way to bring a file in. Re-run each plugin's install skill to update an artifact already created.
- **Both plugins install with Claude's Artifact tool.** Cowork live artifacts (`create_artifact`) were retired
  for new artifacts on 19 August 2026, so a new install could no longer complete. Each plugin now ships a
  second build of the same release, `*-claudeai.html`, which reaches Revizto through the artifact's connector
  access by connector name. The install skills use it whenever the session has the Artifact tool, and keep the
  Cowork build for organisations that still have live artifacts. `tools/claudeai/port.mjs` derives each
  claude.ai build from its Cowork build; both plugins' gates re-derive it on every push and fail on any
  byte of difference. Both claude.ai builds draw their own checkboxes, radios and text fields
  (`tools/claudeai/controls.css`), so none renders black in a dark host theme.
- **Security (Blueprint).** CodeQL found a project title and the Compare search text spliced into
  the page as HTML; the audit behind it found the same in other views (titles, issue fields, member names,
  status and workflow names, server errors, stored jobs and milestones, Claude's plans). Every such value is now
  escaped, issue links are URL-encoded and colours validated, and `tests/run.mjs` section 9 fails on any new
  unescaped splice. The repository's own scripts no longer use the tag-matching and sanitising patterns CodeQL
  flagged.
- **Blueprint 2.0.0 is also a redesign** on the Revizto design standard: one project bar on every view with a
  one-line pulse, the portfolio beside the Morning brief's four moves (3 to 10 projects), Analytics opening with
  the headline figures and what changed, and the briefing in place of the four moves. See the Blueprint's
  changelog; the work prepared as Blueprint 1.0.5 ships inside 2.0.0.

## Revizto Blueprints layout, and the Project Intelligence Matrix 1.0.0

The repository becomes **Revizto Blueprints**, a shared home for Revizto MCP blueprints, Claude plugins
and tools, and gains its second plugin.

- **New repository name and address:** `revizto/blueprints` (previously
  `revizto/project-intelligence-blueprint`). Install instructions use the new address; earlier changelog
  entries keep the address that was correct at the time.
- **Two top-level folders.** `mcp-blueprints/` for items that need a live Revizto MCP Server connection
  to do their job; `plugins/` for everything else. The rule is in the [README](README.md).
- **The Project Intelligence Blueprint moved** from the repository root to
  `mcp-blueprints/revizto-project-intelligence/`, by rename, so its history follows it. It is still
  version 1.0.4: its skills, dashboard and manifest are unchanged. Its build and verification gates
  (`tools/`, `tests/`, `package.json`, `RELEASING.md`) moved with it; the version gate now reads the
  Blueprint's own entry from the root marketplace. Its README gives the new install address and corrects
  the build stamp it quotes to the one that ships (`2026-08-28.2`). The plugin name
  (`revizto-project-intelligence`) and marketplace name (`revizto`) are unchanged.
- **Added: the Revizto Project Intelligence Matrix 1.0.0** in `plugins/revizto-pi-matrix/`, with its own
  marketplace entry, install skill and repository gates.
- **One install sequence** in the [README](README.md) covers both plugins.
- **CI** runs each plugin's gates from its own folder.
- **Licence copy per plugin.** Each plugin folder carries a byte-identical copy of the root `LICENSE.md`.
- **Converter reservation.** Initially reserved for Revizto ↔ JSON tools; now
  replaced by the independent [JSON Converter Blueprint](plugins/revizto-json-converter/).
