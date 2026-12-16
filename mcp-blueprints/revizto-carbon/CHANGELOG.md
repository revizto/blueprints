# Changelog

## 1.0.1 — 17 December 2026 (installs on hosts that name connectors)

A fix release. Re-install to pick it up.

- **Installs where Claude names a connector's tools by connector name.** Cowork now lists a connector's tools as
  `mcp__Revizto_Sydney_MCP__list_licenses`, with no connector id anywhere. The install skill stopped there as
  "host not supported", or asked for an id the user cannot see, and the claude.ai build refused every call on such a
  prefix. The skill now installs whatever prefix the session's tool names carry and never asks for an id or uuid; the
  page routes each call by the installed prefix, id-shaped or name-shaped, to the connector's display name. Id-shaped
  prefixes work as before.
- **The Add box keeps a whole connector name** (PR #18 review): `mcp__Revizto_<uuid>__…` is that name, never the uuid
  inside it; a uuid is fished out of free text only when nothing else parses. **On claude.ai the Add box refuses a connector
  the install did not name**, with the re-install remedy, instead of reporting success for a connection it cannot read.
- **The connection panel's Add box takes a connector name** (as Claude lists its tools, or as typed with spaces) as
  well as an id, and no longer says a name won't work.

## 1.0.0 — 3 December 2026 (first release in Revizto Blueprints)

- **Embodied carbon, A1–A3, from a live Revizto project.** Reads every element's material, volume and level through the
  Revizto MCP connector — the whole model or one or more saved search sets — and prices them against a cited factor
  library (ANZ, EU/UK, global and North American libraries, each with its sources on **Sources**). Results by level,
  material, element type and search set; an element register; coverage and assumptions shown beside every figure.
  It ships no sample data: every figure comes from a live read through the Revizto MCP connector.
- **Read-only, always.** The build declares read tools only; there is no write path to Revizto.
- **Revizto design language.** Built on the Revizto design standard: a context bar on every view with the licence,
  project, read facts and a pulse chip; Results and Method tab groups; a summary rail beside Overview; filters as one
  chip row; data on the teal sequence, brand red only on each view's main action; light only, with white form
  controls in any host theme.
- **Files come in by drag and drop only.** A factor library or material mapping CSV is dropped on its own zone; a file
  dropped anywhere else is refused out loud.
- **Repository Terms 2.0 and the Apache License 2.0.** The Terms gate shows the Revizto Open-Source Repository Terms in
  full, word for word, at the first live read of each connection (Terms version 2.0).
- **Installs with Claude's Artifact tool** (claude.ai artifact) or Cowork's `create_artifact`, from the same release:
  the claude.ai build is derived by `tools/claudeai/port.mjs`.
- **CSV files are written verbatim.** The register, the library template and a mapping keep every cell as it was;
  formula-looking cells are not neutralised, so open them in a spreadsheet application with care.
