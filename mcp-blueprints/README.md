# MCP blueprints

Items in this folder need a live **Revizto MCP Server** connection to do their job. They read (and, where
you explicitly allow it, write) your Revizto project data through the MCP connector you add in Claude —
plus the Change Tracker, which completes the Project Intelligence Blueprints from Revizto's own exports and needs no connector.

| Blueprint | What it does |
|---|---|
| [revizto-project-intelligence](revizto-project-intelligence/) | Live project intelligence dashboard in Claude Cowork, plus curated Revizto platform skills. Read-only by default. |
| [revizto-carbon](revizto-carbon/) | Embodied carbon (A1–A3) from a live project's materials, priced against cited factor libraries. Read-only; ships no sample data, reads live through the connector. |
| [revizto-classification](revizto-classification/) | Classification against your own list (MasterFormat or Uniclass 2015), exported for Revizto's custom property import. Export-CSV route needs no connector; live reads optional, read-only. |
| [revizto-change-tracker](revizto-change-tracker/) | Compare two Revizto object-property exports and write the changes back. Offline: no connector. |
| [revizto-issue-migrator](revizto-issue-migrator/) | Copy selected issues from one project to another: Issues API filters, mapped values, a signed-off run, every copy read back. Opens read-only; writes only a run you approve. |

## Prerequisites

Each blueprint's README states its exact prerequisites and install steps — follow it from Step 1. For the
Project Intelligence Blueprint they are, in outline:

- Claude with artifacts switched on (**Settings → Capabilities → "Create and edit files"**). A task needs to run
  **on your computer** only if your organisation still uses Cowork live artifacts (Step 1 of the README);
- a Revizto licence you administer (Administrator or Owner role), with the **Revizto MCP Server** app
  switched on for that Revizto account;
- the Revizto MCP connector added in Claude for each region you use (`https://api.<region>.revizto.com/mcp`);
- on Team/Enterprise, the region domains and `cdn.jsdelivr.net` allowlisted by your Claude admin.

Other items that work without an MCP connection belong in [`../plugins/`](../plugins/) — the Change Tracker is
the one exception; see the rule in the [repository README](../README.md).
