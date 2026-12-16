# Connectors

## Optional connector

The Classification Blueprint works offline from an export CSV. The **Revizto MCP** connector is needed only for the live-read source. The plugin does not bundle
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
> **Two separate gates (Cowork live artifacts only).** Connecting the connector is necessary but **not** sufficient. The
> artifact has its own per-artifact `mcp_tools` allowlist, which the connector grant does **not** populate — the
> install skill's `create_artifact` declares the read tools into it, and only when run locally in Cowork.

## Read-only by construction

The Classification Blueprint declares read tools only (`skills/project-intelligence-classification/assets/manifest.json` → `tools.read`) and its connection layer
refuses any tool whose name carries a write verb before anything reaches the connector. There is no setting that
enables writes.

## Regional connections

The install skill writes one entry per connected region into the connector list, in this shape:

```js
const CONNECTORS=[{prefix:"mcp__<your-connector-id>__",env:"prod",origin:"current",name:"<connector display name>"}];
```

Each connection exposes its tools with a unique `mcp__<connector-id>__` prefix. The install skill reads it for you,
and on the Artifact-tool path it also writes the connector's display name (`name`), which the artifact uses to reach it. Depending on the host, that segment is the connector's id (`mcp__1a2b3c4d-…__`) or its name with spaces as underscores (`mcp__Revizto_Sydney_MCP__`); both work, and you never need to look up an id.

Terms acceptance is recorded on this device: at the first file you bring in, and **per connection at the first
live read**.

## Admin network allowlist (Team/Enterprise)

Allow the Revizto MCP connector domain(s). Fonts are embedded in the Classification Blueprint — no font or script CDN is required.
