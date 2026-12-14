# Plugins and tools

Items in this folder do their job **without** a Revizto MCP Server connection: Claude plugins that don't
depend on one (they may use it optionally), and standalone tools you run outside Claude.

| Item | Type | Status |
|---|---|---|
| [revizto-pi-matrix](revizto-pi-matrix/) | Claude plugin — Revizto Project Intelligence Matrix | `1.0.3`. Works offline; the Revizto MCP connector adds read-only live data. |
| [revizto-json-converter](revizto-json-converter/) | Standalone Blueprint — Revizto JSON Converter | `0.1.0`. Local Python conversion of Search Sets, Clash Tests, and Appearance Templates to readable JSON and back. No MCP or Claude required. |
| [revizto-api-examples](revizto-api-examples/) | Standalone tools — Revizto API Examples | `0.2.0`, experimental. Local Python tools that call the Revizto REST API from your own computer (Object Data Checker, Issue Creator from Photos, Issue Creator from CSV). No MCP or Claude required. |

Anything that needs a live MCP connection to do its job belongs in [`../mcp-blueprints/`](../mcp-blueprints/)
— see the rule in the [repository README](../README.md).

A Claude plugin added here gets its own folder with a `.claude-plugin/plugin.json`, a byte-identical copy of
the root `LICENSE`, `NOTICE` and `TERMS.md`, and an entry in the root `.claude-plugin/marketplace.json`. Standalone tools have no
marketplace entry.
