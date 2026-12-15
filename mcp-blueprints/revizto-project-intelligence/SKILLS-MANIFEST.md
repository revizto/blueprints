# Skills manifest

## Ships in this bundle

| Skill | Role |
|---|---|
| `project-intelligence-dashboard` | Install action — deploys the dashboard artifact against the installer's own discovered licence/project. Authored for this plugin. |
| `skill-aeco-innovation-revizto` | Revizto platform knowledge (3D/2D, issues, stamps, clash, publishing, licensing). Curated copy — content sourced from Revizto Help Centre / Academy / developer.revizto.com. |
| `skill-aeco-innovation-revizto-api` | Revizto REST API v5, pyRevizto, MCP server, integration patterns. Curated copy — same public sources. Requires Revizto+. |
| `aeco-explorer` | AECO industry roles (19), RIBA Plan of Work 2020 lifecycle with NZCIC/AIA/ISO 19650 equivalents, glossary and a sourced Revizto feature table; maps the Blueprint's personas to those roles, and builds an organisation's own Explorer page from a config file. Generated from Revizto's AECO Explorer by Revizto's release tooling (not part of this repository): every citation is a public link, and the dataset, references and page template are never hand-edited. |
| `blueprint-design` | Revizto's Blueprint design language (layout, components, type, colour, states, connection UX) and a builder for an organisation's own read-only, Revizto-MCP-connected Blueprint page: approved parts checked byte for byte, one brand slot (accent colour + own logo, contrast-checked), self-tested guards, and the repository's claude.ai port. Generated from Revizto's design-standard, conn-standard and the shipped Blueprint and Carbon sources by Revizto's release tooling. |

Cross-references inside the curated skills may name sibling skills (e.g. `revizto-issues`, `revizto-clash`, `integration-patterns`) that are **not** bundled — they are pointers to the wider skill library, not runtime dependencies. Nothing breaks in their absence.

## Never ships (internal only)

All GTM / sales-enablement / customer-intel / competitive-intel skills, all meta skills (navigator, orchestrator, prompt-engineer, model-selector, learnings, skill-author), API gap analysis, brand/deck production internals, and anything referencing internal memory or projects. The bundle is a product surface, not a mirror of the author's workspace.
