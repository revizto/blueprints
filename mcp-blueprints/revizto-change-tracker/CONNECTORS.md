# Connectors

## None

The Change Tracker reads **no connector** and makes **no Revizto call**. It compares two files you export from Revizto
and writes files you import into Revizto yourself. The plugin declares no tools (`skills/project-intelligence-change-tracker/assets/manifest.json` →
`tools.read` and `tools.write` are both empty), and its claude.ai build carries no connector route at all.

## Admin network allowlist (Team/Enterprise)

Nothing to allow: fonts are embedded and no script is loaded from a CDN.
