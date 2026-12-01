# Changelog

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
