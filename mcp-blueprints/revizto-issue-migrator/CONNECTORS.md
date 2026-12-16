# Connectors

## Required connector

The Issue Migrator reads and writes Revizto issues, so the **Revizto MCP** connector is required: source and target are read and written through it, on the same connection. The plugin does not bundle
it: the connector has a per-region endpoint and OAuth sign-in, so you add it yourself under **Customize → Connectors**
(README, Step 2), one connection per region you use. A connector already added for another Revizto plugin serves this
one too.

| Connector | How you add it | Notes |
|---|---|---|
| Revizto MCP (project data) | Customize → Connectors → add "Revizto MCP" for your region, sign in | OAuth 2.1 PKCE against the regional Revizto API. One connection per region. |

> **Installed with Claude's Artifact tool** (the usual case): the artifact declares its Revizto tools by
> connector name and asks you to allow them before its first live read. If you decline, it says
> "This viewer cannot run the Revizto connectors"; allow them from the artifact's Permissions menu.
>
> **Not installed as a Cowork live artifact.** A live artifact can use only the tools its install has called,
> and calling the write tools at install would write to your project, so the install skill uses Claude's Artifact
> tool only.

## Writes, by sign-off only

The Issue Migrator declares read tools and exactly two write tools, `create_issue` and `update_issues`
(`skills/project-intelligence-issue-migrator/assets/manifest.json` → `tools.read`, `tools.write`). Its connection
layer opens **read-only** every session and refuses, before anything reaches the connector, any tool it does not
declare and any write while Read-only is on. A declared write is sent only through its write gate, which opens for
one run that you have reviewed and signed off with your name and a reason, on the connection the run belongs to, and
closes again when the run ends. There is no setting that makes writes permanent.

## Regional connections

The install skill writes one entry per connected region into the connector list, in this shape:

```js
const CONNECTORS=[{prefix:"mcp__<your-connector-id>__",env:"prod",origin:"current",name:"<connector display name>"}];
```

Each connection exposes its tools with a unique `mcp__<connector-id>__` prefix. The install skill reads it for you,
and on the Artifact-tool path it also writes the connector's display name (`name`), which the artifact uses to reach it. Depending on the host, that segment is the connector's id (`mcp__1a2b3c4d-…__`) or its name with spaces as underscores (`mcp__Revizto_Sydney_MCP__`); both work, and you never need to look up an id.

Terms acceptance is recorded **per connection, before anything is read**, on this device. A run belongs to the
connection it was approved on and never continues on another.

## Admin network allowlist (Team/Enterprise)

Allow the Revizto MCP connector domain(s). Fonts are embedded in the Issue Migrator and no script is loaded from a CDN.
