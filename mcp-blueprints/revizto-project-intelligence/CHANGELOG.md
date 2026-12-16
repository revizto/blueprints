# Changelog

## 2.2.1 — 2026-12-17 (installs on hosts that name connectors; dashboard build `2026-12-17.1`)

A fix release. Re-install the dashboard to pick it up.

- **Installs where Claude names a connector's tools by connector name.** Cowork now lists a connector's tools as
  `mcp__Revizto_Sydney_MCP__list_licenses`, with no connector id anywhere. The install skill stopped there as
  "host not supported", or asked for an id the user cannot see, and the dashboard's claude.ai build refused every
  call on such a prefix. The skill now installs whatever prefix the session's tool names carry and never asks for an
  id or uuid; the page routes each call by the installed prefix, id-shaped or name-shaped, to the connector's display
  name. Id-shaped prefixes work as before.
- **The connection panel's Add box takes a connector name** (as Claude lists its tools, or as typed with spaces) as
  well as an id, and no longer says a name won't work.
- **Blueprint design skill:** a page you build with it routes name-shaped prefixes the same way (`conn-core.js`, the
  claude.ai shims and `install_connectors.py`).
- **The Add box keeps a whole connector name** (PR #18 review): `mcp__Revizto_<uuid>__…` is that name, never the uuid
  inside it; a uuid is fished out of free text only when nothing else parses. **On claude.ai the Add box refuses a connector
  the install did not name**, with the re-install remedy, instead of reporting success for a connection it cannot read.
- **Release checks refuse a baked connector in any spelling** (PR #18 review): the port and the design skill's
  G-NOID now catch a name-shaped prefix as well as a uuid, under a bare, double- or single-quoted `prefix` key, in any
  quote style, or as a string value; the Matrix's connector table must ship empty, as the others' already did.

## 2.2.0 — 2026-12-13 (adds the Blueprint design skill; dashboard unchanged, build `2026-12-07.1`)

A new skill, `blueprint-design`, ships in this plugin. The dashboard is unchanged, so there is nothing to re-install.

- **The Blueprint design language, written down.** Page anatomy, colour roles, type, spacing, components, states and
  their words, and how a Blueprint connects to Revizto, with a review checklist, so Claude can answer design
  questions and review a page against the language.
- **Build your own Blueprint.** From a config file and three files of your own (views, app code, app styles) the
  skill builds a read-only Blueprint page that reads live Revizto data through the Revizto MCP Server, with the
  masthead, tabs, context bar, connection panel, Terms gate, tour and footer of the Blueprints. A complete example
  (issue counts by status and priority) is included.
- **Your brand, not ours.** Your organisation's name, logo and one accent colour, which can be read from your
  website. The accent is darkened until it reaches 4.5:1; the Revizto logo is refused.
- **Checked before it is written.** Every build checks the approved parts byte for byte and runs self-tested checks
  on your files: design tokens only, teal selection, white controls, declared read-only tools, escaping, no sample
  data, no native dialogs, a tour and your terms. The claude.ai build comes from the repository's own port.
- **Your filters are never dropped.** Every argument your page declares is protected: if the server refuses one, the
  read stops and says so, rather than being retried without it and quietly counting something else. Each page keeps
  its own browser storage (consent and choices) under its whole slug. The Terms dialog links the Revizto MCP Server
  Terms it asks you to agree to, and `appResize()` is called on every viewport change.
- **Enable it** under Plugins (or Customize → Skills): `blueprint-design`, optional.

## 2.1.0 — 2026-12-07 (adds the AECO Explorer skill; dashboard fixes; build `2026-12-07.1`)

A new skill, `aeco-explorer`, ships in this plugin, and the dashboard carries two fixes from the review of 2.0.1.

> **Action required.** Re-run the `project-intelligence-dashboard` skill to install the 2.1.0 dashboard. The Terms are
> unchanged, so you are not asked to accept them again.

- **Re-check all asks the server again.** Once the Revizto MCP server's format check refused the model-revision details,
  the Blueprint stopped asking for them for the rest of the session, even after the server was fixed. Re-check all in
  the MCP Server panel now asks again, as 2.0.1's notes said it would, and reads the licence's projects again, so a
  fixed server's details show without a reload.
- **Empty states name what happened.** An archived-only licence no longer offers a licence switch it does not need, and
  an unreadable or incomplete read shows in the warning colour on the status line.
- **AECO industry knowledge.** 19 roles (from owner to trade partner, building control, facilities and software
  builders), the eight RIBA Plan of Work 2020 stages with NZCIC, AIA and ISO 19650 equivalents, a glossary and a
  Revizto feature table that says which app each feature works in. Every Revizto claim links its Revizto page; every
  industry claim links a public source. Revizto facts checked against Revizto 5.18 and rechecked on 30 November 2026.
- **Works with the Blueprint.** The skill maps the Blueprint's nine personas to those roles, so Claude can frame a
  briefing or an Ask answer for the person asking: what they are accountable for at this stage, what to ask, and the
  pitfalls. Figures still come only from the Blueprint.
- **Build your own Explorer.** From a short config file (organisation, countries, roles, your own titles, house notes
  and glossary terms) the skill builds a read-only Explorer page as an artifact, plus a context brief Claude can use in
  your projects. The page is a fixed template; the build checks it byte for byte and runs self-tested guards on the
  data and your config before it writes anything.
- **Enable it** under Directory → Skills (`aeco-explorer`, optional).

## 2.0.1 — 2026-12-02 (a fix for the Revizto MCP server's output-format check; build `2026-12-02.2`)

A fix release. On the Ireland (EU) region the Blueprint could show "No projects in this licence" and an empty
Morning brief under the error "The Revizto MCP couldn't serve the request — Invalid structured output for tool
'list_projects' …". The cause is on the Revizto MCP server: its newer build declares that every ID in a project
listing is a standard (hyphenated) UUID, but Revizto still stores some IDs in an older form — every model revision,
and some older user accounts. Claude checks each response against the format the server declares and refuses the
whole listing when one ID does not match. Nothing in your account, licence or connector causes it.

> **Action required.** Re-run the `project-intelligence-dashboard` skill to install 2.0.1. The Terms are unchanged,
> so you are not asked to accept them again.

- **Projects list again on every region.** When the server's own format check refuses the model-revision details,
  the Blueprint asks for the project list without them and remembers that for the connection, so the refused
  request is not repeated. Re-check asks again, so a fixed server is picked up without a new release.
- **The model revision is named as unavailable, never guessed.** Where the server cannot supply it, the project bar,
  the project facts and the Model data sharing check say the revision is unavailable from this server. The Blueprint
  no longer shows "Model rev #0", or the previous project's revision, in its place.
- **One unreadable project no longer hides the rest.** A project the server cannot describe (for example one owned
  by an older Revizto account) is set aside; the others list, and the project picker says how many could not be
  read and why. A licence whose only projects are unreadable says so instead of reading as empty.
- **An incomplete read is never shown as an empty licence.** The Blueprint checks a limited number of projects one by
  one. If that limit is reached before any readable project is found, the page, the picker and the status line say the
  search stopped at the limit and that not every project could be checked; they no longer say "No projects in this
  licence". A licence whose projects are all archived says so, with the unreadable count beside it.
- **A failed read is shown as a failure.** When the projects cannot be read at all, the dashboard shows the cause in
  place of the views; it no longer paints "0 active of 0", "No projects in this licence" or zero members over an
  error banner. A server format fault no longer tells you to reload, because reloading returns the same refusal.
- **Licences stay selectable.** A licence whose projects the server returned is treated as readable even when the
  format check refuses part of the response.
- **Pages are capped at 1440 px again.** A comment in the stylesheet closed early and disabled the page-width cap
  (found 25 November, fixed in the source then; it ships here).

## 2.0.0 — 2026-11-24 (the Revizto Open-Source Repository Terms 2.0 and the Apache License 2.0; installs with Claude's Artifact tool; security; a redesign on the Revizto design standard; build `2026-11-24.3`)

The first release since 1.0.4. It carries everything prepared as 1.0.5, which was not released on its own (the
new licensing model, installation with Claude's Artifact tool and the security fixes, listed under 1.0.5
below), and a redesign. The redesign changes how the Blueprint looks and is laid out; the data, the
calculations, the connection model and every safeguard behind a write are those described under 1.0.5.

> **Action required.** Re-run the `project-intelligence-dashboard` skill. Every connection asks you to accept
> the Terms again, because they have changed (Terms 2.0).

- **Built on the Revizto design standard (1.6).** Geist and Geist Mono, one set of colour, type and spacing
  tokens, and drawn icons in place of text symbols (with screen-reader text wherever a symbol carried meaning).
  Brand red marks the main action only; status uses its own colours (on plan teal, watch amber, at risk red).
- **A new masthead and navigation.** Status badges sit under the title, and the six views are grouped as
  Understand (Morning brief, Checklist, Analytics, Portfolio) and Act (Ask, Action). On a narrow screen the
  product links fold into a More menu.
- **One project bar on every view.** Licence, project, its facts, a one-line pulse (verdict, active issues,
  % resolved), the detail sample and Refresh sit in the same light bar on all six views; the pulse opens the
  Morning brief. Dark panels now mean one thing: Claude is speaking or listening (Ask, Action, the briefing).
- **The Morning brief, recomposed.** The four moves fill the main column and your portfolio sits beside them,
  aligned with the first cards and on screen as you scroll. Choose how many projects it shows (3 to 10): the
  ones you viewed most recently come first, then the most recently active (remembered on this device).
- **Analytics opens with the numbers.** The project pulse (verdict and the four headline figures) and What
  changed (one table, the last 24 hours beside the last 7 days) now head 03 Analytics, side by side.
- **The detailed briefing opens in place of the four moves,** with a switch between the two, so nothing else on
  the page moves. A briefing belongs to the project and persona it was written for: switching either returns
  the column to the moves.
- **One figure for unresolved criticals.** While the issue sample is partial, the brief, its recommendations
  and the headline figure all show the same project-wide estimate (≈), with the count in the sample beside it.
- **Smaller fixes.** People are named rather than shown by e-mail address in the brief; the verdict is stated
  once; every move card has an action (Project radar opens Analytics); the timeline's "Today" label no longer
  overlaps the line's values; a disabled Compare button says what is missing ("Select one more project").
- **Interaction.** Focus stays on a tab after you choose it; portfolio tiles have a real "Switch to this
  project" button and work-table rows a real checkbox; every dialog names itself from its heading; Discard
  asks in the page in Cowork too.
- **Gates.** `tests/output-encoding.json` re-reviews the splices the new markup adds (619, all escaped or
  constant) and pins the escaped form of the redesigned project picker and portfolio tiles; the claude.ai port
  accepts the in-page Discard confirm and the not-connected kind that 2.0.0 carries natively.

## 1.0.5 — not released separately; shipped in 2.0.0 (the Revizto Open-Source Repository Terms 2.0 and the Apache License 2.0; installs with Claude's Artifact tool; security; build `2026-11-24.2`)

The Blueprint now carries the repository's new licensing model, and installs with Claude's Artifact tool.
The Cowork build (`dashboard.html`) behaves as 1.0.4; the claude.ai build differs only where its host does.

> **Action required.** Re-run the `project-intelligence-dashboard` skill. Every connection asks you to accept
> the Terms again, because they have changed.

- **Security: every value from Revizto, from you or from Claude is escaped before it is shown.** A project
  title, issue field, member name or e-mail, status, type or workflow name, error message, stored job or milestone,
  or a plan Claude proposed, could previously be inserted into the page as HTML in some views (the Compare and
  project pickers, the portfolio list, the work table, signals, recommendations, the approval and undo text, the
  timeline). Anyone able to name a project could have placed markup in another user's Blueprint. Every one of these places
  now escapes its values (apostrophes included), issue links encode each part of the URL, and colours from Revizto
  are accepted only as hex values. `tests/run.mjs` section 9 pins the escaped form of every fixed site and fails on
  any new splice into the page that is neither escaped nor reviewed (`tests/output-encoding.json`,
  `tests/encoding.mjs`).
- **Installs with Claude's Artifact tool.** Cowork live artifacts (`create_artifact`) were retired for new
  artifacts on 19 August 2026, so a 1.0.4 install could no longer complete. The plugin now also ships
  `dashboard-claudeai.html`, the same build for Claude's Artifact tool: it reaches your Revizto connectors by
  their names through the artifact's own connector access (the 06 write, `update_issues`, included and still
  behind the read-only switch and approvals), backs the brief and Ask with the artifact's access to Claude,
  and asks you to allow the Revizto tools before its first live read, so the install makes no Revizto calls.
  Where the host differs, so does the claude.ai build: Discard (for a paused bulk update) asks in the page,
  because the claude.ai viewer blocks native dialogs; a connector you have not connected gets its own
  message; help that pointed at Cowork, or at adding a connector id, points at the install skill or the
  artifact's Permissions menu; and checkboxes, radios and text fields are drawn white in any host theme (the
  claude.ai host painted them black on the Blueprint's light page), keeping the red tick on the Terms box, the
  amber tick on write approvals, and a white box with a red tick on the Read-only pill when it is on.
  The install skill uses it whenever the session has the Artifact tool, and keeps `dashboard.html` and the
  `create_artifact` path for organisations that still have live artifacts. It is derived from
  `dashboard.html` by `tools/claudeai/port.mjs` and checked byte for byte by `tests/run.mjs` and
  `tools/build.mjs --check`.
- **Terms as approved by legal.** The Terms gate names the Revizto Project Intelligence Blueprint, by its published
  name, as the Terms' example of an Item, and the Terms carry no bold text (TERMS.md and the gate alike).
- **Licence.** The Blueprint is licensed under the Apache License, Version 2.0 (`LICENSE`), with `NOTICE`,
  and is subject to the **Revizto Open-Source Repository Terms and Conditions, Version 2.0 — 13 November
  2026** (`TERMS.md`). These replace the Revizto Custom Licence (`LICENSE.md`) and the Blueprint's own
  Terms 1.1. Revizto's brand assets and the third-party components listed in `NOTICE` are not licensed
  under the Apache License.
- **In-app Terms.** The acceptance gate shows the Repository Terms in full, word for word, with their links
  live, and the agreement names the Revizto MCP Server Terms as well. The Terms version moves from 1.1 to
  2.0, so every connection is asked to accept them once.
- **Fonts.** `OFL.txt` now ships with the Blueprint, for the embedded Geist and Geist Mono typefaces.

## 1.0.4 — 2026-08-28 (the `_cb` outage; an argument contract; no environment concept; guards that cannot go stale; build `2026-08-28.2`)

A customer reported every connection showing *"Connected · licences not readable."* The connections were
fine. This build was sending an argument Revizto refuses, so every read was rejected before it reached
Revizto — and the Blueprint then blamed the customer's connector for it.

> **Action required.** Re-run the `project-intelligence-dashboard` skill. 1.0.3 artifacts carry the
> defect and cannot be repaired in place.

### The outage

- **A synthetic `_cb` property was added to the arguments of every read**, to defeat the host's read
  cache. Revizto's tool schemas declare `additionalProperties: false`, and `list_accounts` declares
  `properties: {}` — it takes no arguments at all — so the bridge refused every read with
  `Additional object properties are not allowed: ["_cb"]`. Licence discovery opens with `list_accounts`,
  so the artifact died on its first call, on every load, on every production region.
- **Three faults compounded.** The refusal matched the `drift` branch, `drift` is in `CALL_NO_RETRY`, so
  the retry that would have re-sent without `_cb` and succeeded was suppressed; and `drift` maps to
  `restricted`, so a healthy, authenticated connector was reported as unreadable and the user was sent
  to reconnect something that was never broken.
- **One connector appeared to work.** The Barcelona stage instance does not yet enforce
  `additionalProperties: false`. That asymmetry is why the failure read as a difference between server
  builds rather than as a fault in this one.
- **Argument-side cache-busting is now structurally impossible.** There is no schema-legal substitute.
  In-app Refresh re-issues reads but the host may serve them cached; the view header's **Reload** is the
  guaranteed-fresh path.

### `clientargs` — a build that is wrong now says so

- A rejection caused by our own arguments is no longer reported as server drift. It is classified
  separately, names the offending property, states that the connector, account and licence are fine, and
  never tells the user to reconnect. It ranks above every user-actionable cause, because it is the one
  cause that is certainly not theirs.

### An outbound argument contract

- **Three outages have now had the same shape** — `limit:200/500` out of range (1.0.1), `accountUuid`
  missing (1.0.3), `_cb` undeclared (this one). Every call funnels through one function, so that is where
  the class is closed. `ARG_CONTRACT` declares the arguments each tool may receive; anything else is
  stripped before sending, logged, and surfaced in-product against the build stamp.
- **It is not a copy of Revizto's schema.** The bridge exposes tool *names* to an artifact but not their
  schemas, so a faithful copy is not obtainable from inside the artifact and a hand-copied one would rot
  silently. The contract is instead the list of arguments this build is known to send. Unknown tools pass
  through untouched — the contract exists to stop our mistakes, not to stop the product growing.
- **A self-healing retry** backs it up: any rejection naming an undeclared property strips exactly what
  the server named and retries once.

### Guards that describe the file rather than remembering it

- **`assets/manifest.json` is generated from the asset** — bytes, lines, sha256, build stamp, and the
  read/write tool lists derived from `ARG_CONTRACT` itself. `SKILL.md` verifies against it and no longer
  states a size, a line count, a build stamp or a tool list anywhere.
- **This mattered.** 1.0.3's install guard asserted a size, a line count, a build stamp *and* a tool list
  that were all wrong by the time it shipped — a guard that fails on a correct file teaches installers to
  ignore it. A transcribed tool list is also how a nine-tool skill came to be run against a ten-tool
  build, producing *"no licences at all."*
- **`tests/run.mjs`** enforces five gates on every push (`.github/workflows/verify.yml`): the script
  parses; no argument reaches the wire undeclared; failures are classified correctly and blame the right
  party; defects already shipped once cannot return; and the manifest and SKILL.md cannot go stale. Each
  gate was verified by mutation — deliberately reintroducing the defect and confirming the gate fails.


### No environment concept, and no internal region, in shipped source

- **`REGION_NAMES` named an internal pre-production region.** The table carried
  a display label for an internal test region — a label only, never a connector, and no
  staging connector id has ever shipped. But it named internal Revizto infrastructure in a public
  artifact, which this build already forbids itself elsewhere: the connection-identity notes carry the
  rule *"internal server names must not appear in shipped source"* and then omit their own examples.
  The region table did not honour it. `regionName()` already passes unmapped codes through verbatim, so
  an internal region now renders as its bare code.
- **The private/stage environment concept is removed outright.** A connection could be declared
  `env:"stage"`, which sorted it last, rendered a *private stage* badge, and appended *(stage)* or
  *staging* to the connection label, the About footer and the report metadata. None of it named
  anything internal, but the concept only exists to describe a build that is not the shipping one, and
  it has no place in the shipping one. Gone: the `env` key from the configured and runtime-added
  connector shapes and from persisted connection state, the `.cbadge.stage` style, the badge, the
  ordering rule, and every environment suffix. Connections now list in configured order and are
  described by region and health alone. An artifact deployed by an earlier build that still carries
  `env:"prod"` is unaffected — the key is simply ignored.
- **Two hygiene guards enforce both.** `REGION_NAMES` is asserted to name no pre-production or internal
  region, and the asset is asserted to carry no environment concept at all. Both were negative-tested:
  each fails when its defect is reinstated, and fails rather than passing vacuously.

## 1.0.3 — 2026-08-18 (accountUuid; no synthetic data; writes on every server; build `2026-08-18.1`)

Revizto made `accountUuid` a required parameter on `list_licenses` across every region. This release
adapts licence discovery to that, removes the last of the build's synthetic data, and makes the write
surface available on every connected server rather than some of them.

> **Action required.** Re-run the `project-intelligence-dashboard` skill. This release adds two tool
> authorisations per server — `list_accounts`, without which no licence can be discovered at all, and
> `update_issues` for the write surface — so an artifact deployed by 1.0.2 cannot serve this build.

### Licence discovery is account-scoped, and that is now the only path

- **`accountUuid` is required on `list_licenses` on every region.** Verified against all connected
  regions on 2026-08-18. Discovery now calls `list_accounts`, keeps the accounts the MCP can serve, and
  issues one scoped `list_licenses` per account at concurrency 4, merged and deduplicated.
- **The bare-probe fallback is gone.** 1.0.2 probed without `accountUuid` first and fell back to scoping
  on rejection, caching the winning mode per connector. With the parameter required everywhere that first
  call could only ever fail — one wasted round trip per server per session, feeding the rate limiter.
- **A parameter rejection still names the parameter.** The branch that reports a server-build mismatch is
  retained, so an older on-prem build is reported accurately instead of being called unreachable.

### Accounts the MCP cannot use are now disclosed

- **Gated accounts were counted and discarded.** On an estate where 14 of 23 accounts are not enabled for
  MCP, the licence list simply came back short with nothing said. Both halves are now listed against
  their server: accounts that are not available, and accounts that accepted the request and then refused
  the read. Revizto's own explanation is quoted verbatim against each.
- The detail sits behind a collapsed summary line, so the picker stays a picker. The server list scrolls
  rather than growing past the bottom of the panel.

### No synthetic data remains in the build

- **Earlier builds shipped a fabricated project** — as the initial value of the data object, as a
  standalone demo mode, and, most seriously, painted behind the Terms gate inside Cowork. A real install
  therefore showed invented figures before anything had been accepted.
- All of it is removed. With no connection the Blueprint shows a connect prompt and nothing else. There
  is no bundled, sample or demonstration data anywhere in the file.

### Writes on every server

- `update_issues` is declared for **every** connected server. Previously some servers carried only the
  read tools, so a write against them failed with an allowlist error after the user had already approved
  it. The Blueprint still opens read-only every session; the toggle is what enables writes.

### Diagnosis fixes found in review

- An all-accounts-refused result reported "connect your MCP server" to a connected, authenticated server.
  The underlying cause — usually an account authorisation the user can fix themselves — is now reported.
- The dashboard and the Connections panel could disagree about the same server, with the panel disabling
  the radio button of the connection being read from. One rule now decides.
- A failed probe no longer inherits the previous probe's account detail.
- Where accounts fail for different reasons, the actionable cause is reported rather than whichever
  account happened to sort first.
- "Not found on this instance" and "lives on a different region" are reported as connected-but-limited
  rather than unreachable.


## 1.0.2 — 2026-07-30 (OAuth client ID change; build `2026-07-30.2`)

Revizto changed the OAuth client ID for the MCP server to `revizto-mcp`. Connectors created with the
previous client ID stop authorising and must be re-added. This release makes the consequences of that
change legible instead of mysterious, and corrects install documentation that was wrong in ways that
blocked first-time users.

> **Action required.** Re-add each Revizto MCP connector using client ID `revizto-mcp` with the client
> secret left blank, then **re-run the `project-intelligence-dashboard` skill**. Re-adding a connector mints
> a new connector id, and an already-deployed Blueprint's tool authorisations are bound to the old one.

### An unauthorised account now says what you can do about it

- **"OAuth2 application is not authorized to access this account" has two causes, and the Blueprint only
  ever named one.** It reported the account as missing the Revizto MCP Server app — an admin-side setting
  most users cannot change — and said nothing about the other cause: the account simply not being covered
  by your most recent connector authorisation. The Revizto MCP can only reach accounts authorised under the
  authentication method used at sign-in, so an estate spanning several organisation accounts needs each one
  authorised, from Revizto Workspace → your profile → **Active sessions → API**. That is self-service, it
  takes a minute, and after any connector is re-added it is the likelier of the two. Both causes are now
  stated, the self-service one first. Verified against a role-Owner licence that failed for exactly this
  reason while lower-privileged licences on authorised accounts succeeded — proving the cause is the
  account, not the role.
- The licence picker's short reason changed from "MCP not enabled for this account" — which asserted the
  wrong cause — to "This account isn't authorised for MCP yet".
- A de-registered connection now states the client ID and regional URL needed to re-add it.

### Install documentation

- **Enabling the plugin's skills is now a step of its own.** Installing the plugin does not enable its
  skills, and the install action is a skill — so a correct plugin install still produced no dashboard, and
  sometimes produced a hand-written imitation of one. This was missing from the instructions entirely.
- Step 2 now gives the full connector configuration: transport, regional URL table, client ID
  `revizto-mcp`, blank secret, and the Claude-specific path including the organisation-owner prerequisite.
- The Revizto-side prerequisites are stated as the three separate conditions they are: app activated on the
  account, sufficient licence role, and that account authorised for your connector.
- Four new troubleshooting rows: skills not enabled, an unauthorised account, connections that broke on the
  client ID change, and a stale build stamp.

## 1.0.1 — 2026-07-30 (licence and project resolution; build `2026-07-30.1`)

A bug-fix release. Everything below was reported by first-time users: licences and projects not resolving
correctly, and the MCP connection appearing to drop.

> **Action required.** Updating the plugin does not update a Blueprint you have already deployed.
> **Re-run the `project-intelligence-dashboard` skill** to deploy this version. Tool authorisations are
> unchanged from 1.0.0 — the same ten tools per server — so there is nothing new to approve.

### Licences now show whether they can actually be read

- **Every licence is verified, not assumed.** Reading a licence's projects over the MCP needs *both* a
  licence role of Administrator or Owner *and* the MCP application enabled on that licence's Revizto
  account — and the second condition is not visible in the licence list, so it cannot be predicted. Each
  licence is now checked with a real call and labelled with the verified outcome.
- **The picker groups licences into Readable, Checking… and Not readable**, and a licence that cannot be
  read says why — "Your role on this licence can't read it via the MCP", "MCP not enabled for this
  account", "Lives on a different regional server". Unreadable licences stay visible so you can see your
  whole estate and what would need changing, but cannot be selected.
- **The Blueprint now opens on a licence that works.** It previously defaulted to the first licence
  alphabetically, which on a large estate is frequently one you cannot read — so a first open showed
  "Licence not accessible" before you had touched anything, then jumped to a different licence with a
  warning. Expiry dates are shown where relevant.

### Projects

- **All projects are now listed.** A licence with more than 100 projects was silently truncated to the
  first 100, with no indication that anything was missing.
- **Archived and frozen projects are excluded by default.** They previously appeared alongside live work
  and could be selected — and because an archived project often carries the most recent activity date, it
  could even be chosen as the default. An "Include archived" toggle in the project picker reveals them,
  tagged.
- Selecting a project that no longer belongs to the current licence now says so, instead of quietly
  showing a different project's details.

### The connection no longer drops under normal use

- **Overlapping refreshes are collapsed into one.** Switching project or licence while a load was running
  started a second load without stopping the first, so both ran together and doubled the number of
  requests — enough to trip the host's rate limit, which surfaced as the connection dropping. Loads are
  now single-flight, and the newest request always wins.
- **Contributor workload resolves in seconds instead of minutes.** It previously issued one request per
  contributor, in sequence, most of them only to establish that someone had no open work. It now derives
  what it can and stops as soon as the remaining figures are provably zero.
- **Requests that cannot succeed are no longer retried.** A licence you lack rights for, or an account
  without the MCP enabled, was being asked twice.

### Accuracy

- **Sample coverage is reported honestly.** A project could be described as fully read when only half of it
  had been, on both the project view and the cross-project comparison. Anything drawn from a sample now
  says so, and states how much was read against the right total.
- **Workload concentration is measured against the whole open backlog.** It was previously divided by the
  work it could attribute to named people, so unassigned issues inflated one person's share — and could
  offer a rebalance suggestion on a project that had no imbalance. Where open work cannot be fully
  attributed, the figure is presented as indicative and no rebalance is proposed.
- Figures shown to the assistant in Ask anything are now labelled as exact or sampled, so answers cannot
  present an estimate as a count.

## 1.0.0 — 2026-07-29 (general availability: server-first connection model; build `2026-07-29.2`)

First GA release. The connection model is now deterministic and three real data faults are fixed.

> **Upgrading from a release candidate — action required.** Updating the plugin does not update a Blueprint
> you have already deployed. **Re-run the `project-intelligence-dashboard` skill** to deploy this version.
> Tool authorisations are unchanged from rc.13 (the same ten tools per server), so there is nothing new to
> approve.

### The connection model is now yours to choose

- **One Revizto MCP server = one connection, chosen explicitly.** Previously the Blueprint was
  *licence-first*: it probed every connected region, merged all visible licences into one picker, and
  auto-resolved whichever connection happened to serve the licence you picked. That meant the app guessed,
  and a guess is the wrong default for a tool whose product is trust. You now pick the server, and every
  licence and project comes from that server alone — nothing merged, nothing inferred.
- **New MCP Server panel.** One row per connected server, named with the name you gave the connector in
  Claude (read from the artifact's own metadata — nothing to configure). Each row shows environment,
  licence count and licence data residency. Servers that are connected but unusable are greyed, cannot be
  selected, and state the reason — "Needs sign-in", "No longer registered", "Not authorised for this
  artifact", "Connected — no licences visible", "Connected — licences not readable".
- **The control bar states the data path:** **MCP Server → Licence → Project.** The server used to sit to
  the right of Licence as trailing metadata, which inverted the real dependency — the server determines
  which licences exist at all.
- **Terms acceptance is now per server, on first use.** Previously one acceptance covered every configured
  connection, so you consented for servers you might never select, and adding one re-gated everything.
- **Licence and project selections are remembered per server.** A licence UUID means nothing on a different
  regional instance, so carrying the selection across a switch would silently resolve to a different
  project set.

### Demo data sanitised

- **The pre-live snapshot is now fully synthetic.** The dataset rendered before the first live read (and
  behind the Terms gate) previously contained **18 real Revizto colleague email addresses**, three real
  names, internal `+tag` test accounts, the internal project / sheet / issue identifiers, and an internal
  stage project. It had shipped in every release candidate. Identities now come from the same fictional
  cast already used by the offline demo (`example.com` addresses, fictional firms); every numeric value is
  unchanged, so the pre-live view renders exactly as before.
- The internal stage region label is stripped from the customer build, and internal server names no longer
  appear in source comments.
- The release derivation gained an identity gate that fails on any real address or internal marker, and it
  ignores base64 asset blobs so it cannot be fooled into crying wolf. Like every other gate, it carries a
  self-test proving it can fire.

### Data faults fixed

- **Issue sampling was failing validation.** Every paginated read requested 200 rows (issue and
  cross-project sampling) or 500 (rebalance paging) against an API that caps reads at 100 and rejects
  anything larger. All read page sizes are now bound to one constant. Write batching is unchanged at 200,
  which `update_issues` still accepts — reads and writes have different ceilings.
- **The "insufficient rights" branch never fired.** The code matched `insufficient rights`; the API returns
  *"You don't have enough rights to perform this action."* Dead since the multi-region release. A licence
  with a role problem was reported as an unreachable connection, and the permanent failure was treated as
  transient so recovery never triggered.
- **Region was removed from the licence picker.** A licence's `region` is where its data is hosted, not
  which server serves it. Some older licences report a region that differs from the server serving them, so
  the picker could label an ANZ licence "North America (USA)". Residency now appears only in the MCP Server
  panel, as plain per-region counts.

### Reliability

- **Rate-limit backoff is now shared, not per call.** Each in-flight call used to discover the limiter
  independently, sleep briefly and retry together — five workers amplifying one problem. The client now
  backs off as a single actor with a shared cooldown and adaptive concurrency that steps down under
  pressure and recovers on a success streak. Across three live loads: 80% of calls wasted → 3% → 0%.
- **A de-registered connector no longer stalls a load.** Its failure signature is treated as permanent and
  skipped for the session — but only for a connector that has never succeeded. The same signature also
  occurs as a one-off transport blip on a healthy connection, which must not blacklist it.
- **Region labels added** for `ap-southeast-2` and `ali-me-central-1`.

### Verification

Four QA gates, each carrying a self-test that proves it can detect the failure it claims to detect:
a load smoke test that executes the artifact against a DOM shim (added after a temporal-dead-zone bug
passed both `node --check` and a unit harness while rendering a blank shell), a unit suite asserting
against the API's real error strings, a naming suite, and a rate-limiter simulation. Release gates: zero
connector ids, structurally empty registry, app code byte-identical to canonical, and no increase in
internal markers versus the previous release.

## 1.0.0-rc.13 — 2026-07-24 (WS25 follow-up: Connections ⓘ help copy for Re-check + Add connector; build `2026-07-24.1`)

- **Connection controls get their own ⓘ.** The status popover was overloaded, so control help is split into a second icon: the existing ⓘ now shows connection **status** only, and a new ⓘ beside Re-check/Add explains just those controls — **Re-check** (re-probes every connection to recover a dropped link; works whether or not read-only is on) and **Add connector** (paste a connector id / `mcp__…__` prefix to add a connection at runtime; remembered next session; two-gate caveat — tools return data only once authorised for the artifact via the install skill).
- Copy-only change to `renderConnHealth()`'s proof definition. No logic, CONFIG, or allowlist change. `node --check` + div-balance pass; scrub gates pass (0 connector ids, 0 stage markers). Build stamp unchanged (`2026-07-24.1`).
- Version `1.0.0-rc.12` → `1.0.0-rc.13` (plugin + marketplace + skill).

## 1.0.0-rc.12 — 2026-07-24 (WS25 connection resilience: rate-limit taming + runtime connector management; build `2026-07-24.1`)

Addresses the dominant real-world failure — "Artifact MCP rate limit exceeded" — and makes MCP connections self-serviceable inside the running Blueprint without re-running the install skill.

- **Rate-limit gate + backoff on the shared `call()` path.** A global concurrency cap (5) plus exponential backoff-with-jitter on rate-limit and transient bridge errors stops the parallel fan-out stampeding the Artifact MCP limiter (the top field failure, ahead of transient network drops). Writes pass the gate but are never auto-retried.
- **Runtime connector management, independent of read-only.** The Connections panel gains a **Re-check** control (re-probes every configured connector to self-heal a transient drop, debounced) and an **Add connector** field (enter a connector id/prefix; persisted to `localStorage` and merged with the configured set *before* connection resolution). Both work in read-only and normal mode — read-only governs only the "action anything" write features, not connector management.
- **Per-connection health persists** across sessions, so the Connections panel shows continuity (last-seen) instead of a blank start.
- **Honest rate-limit messaging** added to the connection error mapper.
- Two-gate honesty preserved: an added/newly-appeared connector is probed and remembered, but its tools are only callable once authorised into the artifact's allowlist (install-skill declaration / rebuild) — the panel says so.
- Verification: `node --check` + div-balance pass; scrub gates pass — 0 connector ids, 0 internal stage markers, 0 id leaks. Diff vs rc.11 is exactly the WS25 feature hunks + build stamp.
- Version `1.0.0-rc.11` → `1.0.0-rc.12` (plugin + marketplace + skill). Release `CONFIG` unchanged (`connectors:[]`, `readOnly:false`, `tcsVersion:"1.1"`); build `2026-07-22.1` → `2026-07-24.1`.

## 1.0.0-rc.11 — 2026-07-22 (WS24 multi-licence connection hardening; build `2026-07-22.1`)

Fixes a fault where a licence's serving connection could be dropped on view switches or a transient timeout — the dashboard would blank or appear "disconnected." Surfaced on the multi-connection staging test bed; the fix applies to every install.

- **Connection is pinned per licence and only re-homes on a *fatal* cause** (`appauth` / `rights` / `xregion` / `notfound`). A timeout or generic bridge error is treated as **transient** and holds the pinned connection — it no longer falls through to another candidate and silently re-homes (the flip that also re-locked read-only and re-stamped the region). Single-connection installs are unaffected by design; multi-connection installs stop flipping on a blip.
- **Transient failures preserve last-good data.** A mid-load timeout no longer wipes the view — it holds the last live data and shows "Couldn't refresh — showing last live data. Reload to retry." Only a genuine no-data state blanks.
- **Leaving the 03 Cross-project view aborts its multi-project fan-out** (new per-view load token), so it can't keep saturating the shared connection the single-project views depend on.
- Health-probing remains observation-only (no connection side effects).
- Verification: `node --check` + div-balance pass; 14/14 logic harness (timeout-holds-pin, fatal-re-homes, compare-abort); independent QA review PASS, no regressions. Scrub gates pass — 0 stage/PII markers; diff vs rc.10 is exactly the WS24 app-code hunks (byte-identical scrub otherwise).
- Version `1.0.0-rc.10` → `1.0.0-rc.11` (plugin + marketplace + skill). Dashboard app code updated; `CONFIG` unchanged (`connectors:[]`, `readOnly:false`, `tcsVersion:"1.1"`); build `2026-07-20.1` → `2026-07-22.1`.

## 1.0.0-rc.10 — 2026-07-21 (Terms link published; repo relocated; build `2026-07-20.1`)

- **Terms & Conditions link published.** The in-text link in the acceptance gate (and its review mode) now points to the canonical **`https://revizto.com/legal/revizto-mcp-server`** — the long-standing placeholder (`href="#"`, "Link to be provided") is gone. Applied to both canonical and release dashboards.
- **`tcsVersion` bumped `1.0` → `1.1`.** A Terms change re-prompts acceptance: on next load every connection re-shows the gate once and re-records consent against v1.1 (this is the intended, built-in behaviour). No other T&C text changed.
- **Repository relocated** to `github.com/revizto/project-intelligence-blueprint` (from `jhowden-revizto/revizto-project-intelligence`): all install commands, marketplace-add references and doc URLs updated; git remote repointed. Install identifier unchanged (`revizto-project-intelligence@revizto`).
- Doc consistency: README/SKILL `CONFIG` examples corrected to the shipped values (`readOnly:false, tcsVersion:"1.1"`); Configuration table + Known-open-items T&C entry updated (now resolved).
- Version `1.0.0-rc.9` → `1.0.0-rc.10` (plugin + marketplace + skill). Dashboard change is the Terms `href` + `tcsVersion` value; `node --check` + div-balance pass; build stays `2026-07-20.1`.
- **README restructured (install-first).** The `rc.4`–`rc.10` release-note blockquotes are consolidated here in CHANGELOG and removed from the README top. The README now leads with a clean, per-user, **no-admin install** (Personal scope — add-by-URL *or* ZIP local upload), states the run-on-your-computer step first, and pushes all reference/advanced material (two-gates, Region & Licensing, Configuration, Trust, Demo, Repo layout) below a `# Reference` divider. Added an **Admin / org-wide rollout** section (Owner path + the private-repo caveat + the Cowork/Skills prerequisite). Docs-only; no version bump.

## 1.0.0-rc.9 — 2026-07-20 (Read-only pill is a live toggle; approval-gated writes enabled; build `2026-07-20.1`)

Requested change: the header **Read-only** pill was hard-locked on (`CONFIG.readOnly:true`); it is now a working per-session toggle.

- **`CONFIG.readOnly` flipped `true` → `false`** in the release build, activating the existing toggle logic (no app-code change — the toggle branch was already there). Safety defaults are unchanged and deliberate: the Blueprint **opens read-only every session** (WS17) and **re-asserts read-only when the artifact is reopened/re-shown** (WS18). Turning writes on is an explicit, per-session action.
- **`update_issues` now declared on the artifact allowlist at install** (install `SKILL.md`: declare ten tools per connector prefix — the nine reads + `update_issues`). This lets an *approved* write actually execute when the user toggles read-only off. **`update_issues` is declared but never called during install** — it is a write, and only a user-approved 06 action ever invokes it.
- **The approval pipeline is unchanged.** Every write still runs through count-first targeting → diff + sample preview → name + reason approval modal → audit note → reversible, with connection-stamped staged jobs. The two-wall model still holds: your approval gate (in-app) + the Cowork allowlist (host). rc.9 opens the host wall for `update_issues` so approved writes land.
- Docs updated across README (status, six-views note, Configuration `readOnly:false` row, trust posture, tool allowlist, install step, verify step), `CONNECTORS.md`, and the in-file `CONFIG` comment.
- Version `1.0.0-rc.8` → `1.0.0-rc.9` (plugin + marketplace + skill). Dashboard change is the one `CONFIG.readOnly` value + a comment; `node --check` + div-balance pass; build stays `2026-07-20.1`. To revert to a hard read-only build: set `CONFIG.readOnly:true` and drop `update_issues` from the install declaration.
- **Repository relocated** to `github.com/revizto/project-intelligence-blueprint` (from `jhowden-revizto/revizto-project-intelligence`). All install commands, marketplace-add references and doc URLs updated; git remote repointed. Install identifier unchanged (`revizto-project-intelligence@revizto`) — the marketplace/plugin names are independent of the repo path.

## 1.0.0-rc.8 — 2026-07-20 (confirmed working end-to-end; local-session step made prominent; build `2026-07-20.1`)

**First fully-working install confirmed.** Running the install in a session **on the user's computer** (not the cloud) bound the nine read tools to the artifact, and the Blueprint went live — header "Live", a real licence on the North America (USA) region, a real project loaded. The whole chain is now proven: marketplace → plugin → verbatim deploy → tool allowlist → licence/region discovery → live data.

- **README:** the local-vs-cloud requirement is promoted to a 🔴 **CRITICAL FIRST STEP** at the top, plus an explicit **Step 0** in the install flow, with the exact control: the **run-location picker at the top-right of the Claude window → "On your computer"** (laptop icon, not cloud), and the default toggle at **Settings → Cowork → "Run new tasks in the cloud" (off)**.
- **Install `SKILL.md`:** prerequisite updated with the same exact control and a note that a local session is confirmed to bind the allowlist and load live data.
- Version `1.0.0-rc.7` → `1.0.0-rc.8` (plugin + marketplace + skill). No dashboard code change (build stays `2026-07-20.1`).

## 1.0.0-rc.7 — 2026-07-20 (local-session requirement; build `2026-07-20.1`)

rc.6 ran the skill correctly — copied the real Blueprint verbatim, inserted the connector prefix, and called all nine read tools in-session (confirmed: `list_licenses` returned a real licence, region us-east-1) — yet the dashboard still showed "Licence not accessible via MCP / tools aren't authorised for this artifact / No projects". Runtime logs settled it: the session was a **cloud** Cowork session (`cse_…`, `remote_cowork.sign_for_session_header`, remote `/artifacts/cse_…/versions`). The cloud→desktop artifact bridge **does not bind the `mcp_tools` allowlist**, so the artifact opens empty regardless of everything upstream.

Not a config bug. The `CONFIG.connectors` prefix (`mcp__<connector-id>__`), the licence-first model (no region/licence baked in), and the licence/region discovery are all correct and proven — the same connector answers "what is my licence" with full detail (a real licence.

- **Install `SKILL.md`: local-session prerequisite.** New up-front block — the install must run in a **local (on-your-computer)** Cowork session; the skill checks for a cloud session and stops with guidance rather than producing a dashboard that can't read. call-then-declare (rc.6) and copy-verbatim (rc.5) unchanged.
- **README:** rc.7 note + rewritten "tools aren't authorised / licence not accessible" troubleshooting row (cloud-session cause + local-session fix), and an explicit statement that the config/prefix/licence are correct.
- Version `1.0.0-rc.6` → `1.0.0-rc.7` (plugin + marketplace + skill). No dashboard code change (build stays `2026-07-20.1`).

**Open for Revizto/Anthropic:** confirm whether a cloud-created artifact can ever be granted the `mcp_tools` allowlist (e.g. a per-artifact tool-permission grant in the desktop UI), or whether local creation is mandatory. Until then, local install is the supported path.

## 1.0.0-rc.6 — 2026-07-20 (install skill binds the tool allowlist; build `2026-07-20.1`)

rc.5 deployed the correct Blueprint verbatim, but it opened on "The Blueprint's tools aren't authorised for this artifact yet" — the artifact's `mcp_tools` allowlist was empty. Root cause: Cowork's `create_artifact` only adds a tool to the artifact allowlist **if that tool was actually called in the same session** (per the tool's own contract). The rc.5 skill declared the nine read tools without calling them first, so nothing bound. (This also answers the long-standing open question — the native `create_artifact` *can* populate the allowlist; it just requires the tools to have been exercised in-session.)

- **Install `SKILL.md`: call-then-declare.** New mandatory step 4 — for each connected connector prefix, call each of the nine read tools once (`list_licenses` → `list_projects` → project-scoped reads), which both verifies the licence is MCP-accessible and registers the tools for the session. Step 5 (`create_artifact`) now stresses `mcp_tools` is REQUIRED and lists all nine per prefix. Step 6 adds a tools-bound check (must reach Terms/licence picker, not the allowlist panel). The rc.5 copy-verbatim recipe is unchanged and confirmed working (deploys the real ~879 KB Blueprint).
- **README:** rc.6 note + rewritten "tools aren't authorised" troubleshooting row (real cause + call-then-declare fix).
- Version `1.0.0-rc.5` → `1.0.0-rc.6` (plugin + marketplace + skill). Clear the plugin cache / re-sync so the desktop picks up rc.6 (see the cache-clear troubleshooting). No dashboard code change (build stays `2026-07-20.1`).

## 1.0.0-rc.5 — 2026-07-20 (install skill deploys the dashboard verbatim; build `2026-07-20.1`)

After rc.4 installed cleanly, running the install skill in the user's Cowork session **rebuilt a dashboard from scratch** instead of deploying the bundled Blueprint. Root cause: `create_artifact` takes an `html_path` (a file you write), and the rc.4 skill said "read the bundled HTML and create the artifact from it" — which the model interpreted as licence to author its own dashboard. The bundled `dashboard.html` is a finished, approved ~879 KB / 3,857-line artifact; it must be **copied**, not regenerated.

- **Install `SKILL.md` rewritten as a strict copy-don't-author recipe.** Explicit prohibition on authoring/rebuilding/redesigning a dashboard; deterministic steps: `cp` the bundled `assets/dashboard.html` to scratch → make exactly one edit (insert the connector prefix into the empty `CONFIG.connectors` array) → `create_artifact` with `html_path` pointing at the copied file and the nine read tools declared per connector prefix → **verify** the deployed artifact is ≈ 879 KB / 3,857 lines and carries `buildStamp:"2026-07-20.1"` and the six-view chrome; if not, it was regenerated — discard and redo by copying. No dashboard code change (build stays `2026-07-20.1`).
- **README:** rc.5 note + Install Step 3 caution — the skill copies the bundled file verbatim; if you see Claude *designing/writing* a dashboard, stop and re-run.
- Version `1.0.0-rc.4` → `1.0.0-rc.5` (plugin + marketplace + skill). Re-sync the marketplace and update the plugin to pick up the corrected skill.
- **README troubleshooting: "Stuck on an old plugin version (clear the cache)."** Re-syncing and reinstalling can keep serving a cached version (anthropics/claude-code#17361); added the on-disk cache-clear procedure (`~/.claude/plugins/cache` + `marketplaces/` + `known_marketplaces.json`, with the macOS `chflags -R nouchg` step and the Windows path), plus how to verify the published version on GitHub first.

## 1.0.0-rc.4 — 2026-07-20 (marketplace validation fix; build `2026-07-20.1`)

rc.3 could not be added as a marketplace at all. The first user's log gave the exact server-side cause (repeated on every Sync attempt):

```
MARKETPLACE_ERROR:REMOTE_SYNC_FAILED [remoteMarketplaceOps] status: failed_content
{"plugins":[{"name":"revizto-project-intelligence",
  "error":"MCP server 'Revizto MCP' must have a 'url' field that is a string"}],
 "message":"1 plugins found, 1 failed validation"}
```

Cowork's marketplace validator runs server-side and requires every plugin-declared MCP server to carry a `url` string. The plugin bundled the Revizto MCP connector in `.mcp.json` as `{"type":"sse"}` with no URL — deliberately, because it's a regional, OAuth, user-added connector with no static endpoint. The validator rejected it, and the desktop UI surfaced only the generic "Marketplace sync failed. Check the repository URL" (a red herring — the repo is public and was parsed fine).

- **Removed the plugin's bundled MCP-server declaration.** Deleted `.mcp.json` and the `mcpServers` key from `plugin.json`. The plugin now ships **skills only** and validates. Nothing in the working flow depended on the plugin declaring the connector: the artifact's `mcp_tools` allowlist is populated by the install skill's `create_artifact`, and the Revizto MCP connector is added by the user in Settings → Connectors (already a documented prerequisite). No dashboard code change (build stays `2026-07-20.1`).
- **Docs aligned:** README status → rc.4 with the fix note; repo layout drops `.mcp.json`; install detail now reads "3 skills" (no bundled MCP server); the by-name `.mcp.json` resolution open item is retired (moot — the plugin doesn't declare the connector); `CONNECTORS.md` reframed (connector is user-added, not bundled); `TEST` guide updated. README now states the repo must be **public** for the desktop install path (Cowork sync is anonymous + server-side, per anthropics/claude-code#61271).

Confirmed en route: the repo is public and the marketplace manifest is valid and anonymously reachable — repo visibility was never the blocker (the validator parsed it and rejected the plugin's MCP entry).

- **Install docs: "Sync automatically" must be OFF (required).** After rc.4 validated and the marketplace added, the first user hit `github_repo_not_accessible` — "Automatic sync on push requires the Claude GitHub App to be installed on this repository." That's the auto-update toggle, not a repo conflict. README Install Step 2 and the test guide now make turning **"Sync automatically" OFF** a mandatory step (manual sync reads the public repo anonymously; no GitHub App, no interaction with the user's other connected repos), with matching troubleshooting rows. Docs-only; package unchanged at rc.4.

## 1.0.0-rc.3 — 2026-07-20 (installable + self-explaining; build `2026-07-20.1`)

Fixes the first-user install failure: the Blueprint showed "Connect the Revizto MCP Server" while the connector *was* connected. Root cause (traced from runtime evidence): a Cowork artifact enforces its **own per-artifact `mcp_tools` allowlist**, separate from the connector grant, and it was empty — every MCP call was refused with `Tool "…" is not in this artifact's mcp_tools allowlist`, which `mcpFailKind()` didn't recognise, so the graceful zero-connection block funnelled it into the "please connect" CTA (a false negative). Connecting/granting the connector does not populate that allowlist; only the install-skill `create_artifact` declaration does, and only when run natively from an installed plugin.

- **Package is now installable as a plugin.** Added `.claude-plugin/marketplace.json` (one-plugin marketplace, `source: "./"`). Without it, `/plugin marketplace add` and the desktop plugin browser had no working path, so the tool-declaring native install couldn't happen. Install identifier: **`revizto-project-intelligence@revizto`** (`/plugin marketplace add revizto/project-intelligence-blueprint` → `/plugin install revizto-project-intelligence@revizto`).
- **Dashboard surfaces the allowlist error (code fix, build `2026-07-20.1`).** `mcpFailKind()` gains an `allowlist` branch matching `/not in this artifact's mcp_tools allowlist/i`, returning an actionable cause ("the tools aren't authorised for this artifact yet — re-create through the install skill"). Because that branch returns a *specific* kind, the existing zero-connection logic automatically promotes it over the "please connect" CTA — so a connected-but-unauthorised artifact no longer masquerades as "not connected". The no-connection copy is also broadened to name the two-gate cause. Applied identically to canonical and the release build; app logic remains byte-identical between them (only `CONFIG` + demo snapshot differ). `node --check` + div-balance pass.
- **Docs reframed around the two gates and plugin-first install.** README leads with the connector gate vs artifact-tool gate distinction, makes plugin install the one true path (clone/select-folder is documented as inspect/edit only, since it can't authorise tools), adds the marketplace commands and desktop-browser flow, flags the prefix as per-user/per-connector-name (don't copy examples verbatim), and rewrites the troubleshooting rows (new "tools aren't authorised for this artifact" row). Install `SKILL.md` calls the tool declaration load-bearing; `CONNECTORS.md` documents the second gate.

Still open at rc.3 (flagged in README): confirm the native `create_artifact` actually declares the tools into the allowlist on the current desktop build (this cut is what lets the first user test it), the exact artifact-runtime prefix form, and the placeholder Terms & Conditions URL (its publication bumps `tcsVersion`).

## 1.0.0-rc.2 — 2026-07-20 (licence-first release candidate; build `2026-07-17.9`)

Second release candidate. Consolidates all post-rc.1 work (WS20 → WS23) into a shippable cut. The headline change since rc.1 is the **connector model**: rc.1 configured a single `CONFIG.server` prefix that the installer rewrote; rc.2 is **licence-first / connector-agnostic** — you list one entry per connected region in `CONFIG.connectors` and the Blueprint routes each licence to its serving connection automatically. Release posture unchanged: production deep-links (`ws.revizto.com`), `readOnly:true`, ships `connectors:[]` (empty) and a synthetic demo snapshot, zero PII / stage identifiers (scrub verified).

Docs brought back into line with the shipped build in this cut: README rewritten for licence-first with a step-by-step **MCP Region & Licensing** section and worked one-/multi-region examples; install `SKILL.md` corrected (artifact id `revizto-project-intelligence-blueprint`, `CONFIG.connectors` population, per-connector tool declaration); `CONNECTORS.md` gained connector-prefix discovery. Product name is **Project Intelligence Blueprint** throughout.

Still open at rc.2 (flagged in README): the by-name connector-resolution question, and the placeholder Terms & Conditions URL (its publication will bump `tcsVersion`, re-prompting acceptance on every connection).

- **Graceful zero-connection state (WS23):** the Blueprint never demands connections it doesn't have. It probes every configured Revizto MCP connection, uses whichever respond, and skips the rest. With no connectors configured (fresh install) or none reachable, it shows a calm first-run state — "Connect the Revizto MCP Server to enable live project intelligence" with plain-language setup guidance — instead of an error; specific failure causes (account not enabled in the Developer Portal, insufficient rights, wrong region, timeout) keep their precise, actionable messages. The live status pill reads "Revizto MCP not connected" in a calm setup tone, not an error red.
- **Control bar rebuilt as two designed rows (WS22):** replaces the zone grid, which overflowed at the fixed content width and wrapped the licence badge onto a phantom row while breaking the totals line mid-phrase. Row 1: licence context + session actions (Read-only, Refresh). Row 2: project scope + Detail sample with its coverage caption beneath + live status. Licence and project controls share one width formula so edges align between rows; all controls sit on a shared 34px line; breakpoints (1024/640) rebuilt to match. Build 2026-07-17.9.
- **Licence-first, connector-agnostic routing (WS21, supersedes the WS20 region dropdown):** users pick a LICENCE, never a connector. The dashboard probes every configured Revizto MCP connection in parallel, aggregates licences (deduped) into ONE picker shown as "Licence name — Region", and resolves the serving connection automatically (probe + on-device cache, self-healing). The displayed region is always the SELECTED LICENCE's own Revizto region (masthead badge), never a connector label. A Connections ⓘ shows per-connection health. Works with ANY subset of regional connectors a customer chooses to add — one entry behaves exactly like the classic single-region build; adding a region is one CONFIG entry + allowlist update, zero code change. Honest failures per cause, including exact guidance when an account hasn't enabled the Revizto MCP in the Developer Portal. Trust hardening: T&C acceptance recorded per connection (one gate stamps all); staged write jobs are connection-stamped, stored under their own connection's key, never resumable cross-connection, and the serving connection is pinned while a job is active; all loaders are sequence-guarded so no stale response can repopulate state after a switch; unreachable projects in Compare are labelled "Couldn't load", never scored as zeros.
- **Multi-region (WS20):** the dashboard now carries a deploy-time REGION REGISTRY (`CONFIG.servers`) instead of a single connector prefix. Each Revizto region is its own MCP connector; add one entry per region with YOUR connector id (see CONNECTORS.md). With one entry the build behaves single-region (no new UI); with several, a Region dropdown appears in the toolbar. Every MCP call routes through the selected region's connector; switching regions does a full state reset, re-locks read-only, re-runs the per-region T&C acceptance, and re-targets issue deep-links to the region's workspace host. Failures surface honestly per cause (account hasn't authorised the MCP app · insufficient licence role · licence on a different regional instance · not found · timeout), and per-region MCP tool gaps degrade per panel (e.g. a region build without `list_sheets` shows an explicit note, never a fabricated 0). Trust hardening with it: staged write jobs are region-stamped and region-stored — a job can only ever resume on the region it was approved for; in-flight loads are invalidated on switch.
- Removed the "Reset acceptance (demo)" button (and its handler) from the Terms & Conditions review footer. The footer now shows only the acceptance record and Close; the on-device acceptance can no longer be cleared from the UI (demo-only affordance retired).
- Read-only re-asserts on re-show, not only on reload. A popped-out or reopened artifact view keeps its live JS state, so the start-time read-only default didn't apply to it. Added `pageshow` + `visibilitychange`→visible listeners that force read-only back on whenever the artifact becomes visible again. Guarded: it never interrupts an approved job that is mid-run, and it only ever tightens to read-only (never enables writes). Release deploy-time hard-lock unchanged.
- Read-only forced ON at every open. `READONLY` no longer initialises from the remembered `localStorage` value — it starts `true` on every load, so the Blueprint always opens read-only. The toggle stays per-session (writes can be enabled during a session on non-locked builds); the last state is never persisted back into the start. The deploy-time hard-lock (`CONFIG.readOnly:true`, this release build) is unchanged and still disables the toggle.
- Morning brief · Next Moves: removed the misleading "Run clash tests" action button and the matching "run the … clash tests" narrative clause. The MCP connector is read-only on clash tests (it can list them, not trigger runs), so clash is no longer offered as an actionable next move — the clash state stays surfaced in the 02 Project checklist and the persona Hot Spots. Next-Moves narrative now guards the empty case.
- Approval gate — resume hardening: `runJob` now refuses to write any job missing a name or reason (e.g. a job persisted before the name-gate) and re-routes its remaining issues back through the approval gate to re-collect attribution, so no write can proceed unattributed on any path.
- Approval gate hardened (trust-critical): a write could proceed with the audit-trail **name/initials** field left empty. The confirm gate (`executePlan`) now requires BOTH a reason and a name before anything is written — an empty (or whitespace-only) name throws an inline error, focuses the field, and blocks; no write job is created and nothing is sent to Revizto until both are filled. Both fields are marked · required in the modal. `executePlan` is the single approval gate for every write path (06 single/multi-step, undo, and the 04→selection handoff), so all writes are now gated on attribution. No change to the write/execution logic.
- Action workflow unified (WS14): the 04 Coordination-analytics **Issue actions** section no longer writes directly. The inline "Edit selected issues" form + "Review & apply…" (which jumped straight to the approval modal, bypassing 06's Plan/preview) is removed; selecting issues now routes solely through the existing **"Action N in 06 →"** handoff, so every change is composed, previewed count-first and approval-gated in 06 Action anything, writing to exactly the selected issues. One write surface, one trust pipeline; the direct-write path is gone.
- Design review v2.2 — Section B + before-release fixes complete: T&C modal migrated to the `--fs` type tokens (no raw sizes left); the "Agree and continue" button is always enabled with click-time validation (message + field focus, writes only when valid); a visible build stamp (`Build 2026-07-09.2`) in About and the gate footer; ⓘ tooltips now tap-toggle on touch (touch-suppression guard) with keyboard/Esc intact; synthetic demo data painted behind a lighter T&C gate scrim with plain-language summary chips (consent-before-live-load preserved); 8pt spacing grid across all spacing/radii; breakpoints consolidated to 640/1024 + a single coarse-pointer block; calmer ⓘ layer at AA contrast; 44px touch targets incl. `.fbtn`; the tour "Six views" step split into two. Independent QA: SHIP; trust/write pipeline unchanged.
- Action-planning logic fixed (root cause: "open" was conflated with "active" = open + in-progress). Per-assignee load carried a dual meaning — exact "open" when the exact contributor load resolved, sample "unresolved" otherwise — so the same figure read as "70% of the whole backlog" in one card and "89% of the open backlog" in another, and a rebalance was recommended on a project where the owner had 0 open issues (all in-progress) and then couldn't be planned. Fixes: (1) Rebalance moves OPEN (unstarted) issues only and fires only when exact open counts show real open concentration; every entry point (recommendation card, brief CTA, Next-Moves button, and proposeRebalance itself) is gated the same way, so it never proposes a move that can't run and never dead-ends waiting on open issues that don't exist. (2) The move is capped to a bounded first batch rather than a single giant reassignment. (3) The concentration figure is labelled honestly and mode-aware — "active" (open + in-progress) against the active total in sample mode, "open" against the open total in exact mode — so numerator, label and denominator always agree. (4) Next Moves scales the critical count to match the Triage card (one estimate, not a raw sample count beside a scaled one) and is framed as "address the load concentrated on X" rather than promising a rebalance that may not apply. Known follow-up: the rebalance card and its plan modal describe the "open backlog" against slightly different scopes (top-N vs full pool) — both self-disclosed in their proofs.
- AI-brief CTA icon: the "Action this rebalance in Revizto" button used a small, faint lightning glyph. Canonical now uses a filled SVG bolt at 16px; the release copy still carried the older literal "⚡ … →" text-glyph button, so this also reconciles the release brew-CTA to canonical (filled bolt + arrow SVG, `brewgo-cta` styling). App code back in parity.
- Rebalance now plans from data we already hold. Root cause of the "can't take place" recommendation: the planner did a fresh paged `list_issues` read at click time, which intermittently timed out on the connector — so a valid, visible move became "impossible". It now builds the move-set from the issues already in memory (the loaded project sample: uuid + assignee + open status). A bounded connector read runs only as a best-effort top-up when the sample didn't hold enough of the owner's open issues, and never dead-ends. Only if zero of the owner's open issues have loaded yet does it ask you to let sampling finish and retry. Combined with Stage 1 (lands in 06, Try again), a recommended rebalance now reliably executes.
- Action unification, Stage 1: fixed the morning-brief rebalance dead-end. Rebalance now switches to the 06 Action view first, and the two "Couldn't plan rebalance / the connector isn't responding" dialogs now offer a **Try again** button (the connector stall is transient) instead of terminating. Rebalance already composes its full fair-share plan + proof into the shared approval modal and job runner; this makes it recoverable and lands it in 06. Follow-up stages: route the match-based triggers (triage criticals, worklist) into 06's Match/Do workbench, and surface the rebalance plan as an editable pre-built plan in 06.
- Terms button: dropped the document glyph so it matches the text-only About pill (About · Terms · Tour).
- Issue actions (06): the status filter now defaults to "Any status" instead of "Open" — reordered the options and removed the JS that forced it back to Open on the 04→06 handoff.
- Warn/caution polish. Retuned the semantic warn colour from the muddy burnt-orange `#B45309` to a cleaner orange-red `#C2410C` (with a warmer tint and border), applied via the single `--warn` token so every write/risk surface updates together — rec tiles, badges, banners, the identity "SET" tag, and the approval modal. Still AA-compliant. Replaced all thin text "⚠" glyphs with a crisp SVG warning triangle at a legible 14px, and made the recommendation-card arrow a bolder 17px SVG, so caution icons read clearly instead of being nearly invisible.
- 06 Action fix: recoverable people pickers. When the assignee/reporter/watcher candidate list came back empty or short (members not yet loaded), there was no way to find or reload members, so a person you needed couldn't be picked. Added a search box and a "Refresh members" button to each people match field (re-fetches `list_project_members` and re-renders, repopulating both the match checklist and the change-assignee dropdown), an empty-state hint when nothing is loaded, and a "Refresh member list" button inside the "pick the right people" blocker.
- UI fix: the six view tabs now stay on one line in Read-only mode. The read-only padlock on "06 Action anything" was widening the tab enough to wrap it to a second row; tightened tab padding (16→12px) and the number/label gap (8→6px) to reclaim the space. `flex-wrap` retained so genuinely narrow viewports still wrap gracefully.
- Design system ("Designfix A") captured from the UX/UI review: introduced a type-scale token set (`--fs-1`…`--fs-5`) replacing ad-hoc font sizes across the product, and split the red palette by meaning — brand red (`--red`) for primary CTAs and brand marks only; write/risk states on amber `--warn` with an aria-hidden ⚠; failures and "at risk" on `--error` red. Applied to CSS chrome and the JS-rendered status layer (risk dots, readiness state, "At risk", negative indicators moved off brand red onto `--error`). Also fixed 3 all-caps "SHOWCASE" left in the T&Cs warranty/liability clauses (now "BLUEPRINT"). Behaviour, copy, aria/keyboard, and the tour are unchanged. Follow-ups (Section B, next API cycle): 8pt spacing re-base, breakpoint consolidation, calm ⓘ layer, watch-amber token migration.
- T&Cs dialog: removed the duplicate header "Close" (the footer Close plus Esc / click-outside dismiss remain in review mode). An optional "email me a copy" of the acceptance was evaluated and dropped: the dashboard runs in a sandboxed iframe where `mailto:` and pop-ups are blocked, so a client-side send can't work, and a static front-end cannot send email itself. The email field was removed entirely — the acceptance record is now name + UTC timestamp + version. Any genuine emailed confirmation is deferred to the server-side acceptance logging already flagged for pre-release (same backend). No T&Cs version change.
- Renamed to the official product name **Project Intelligence Blueprint** (masthead keeps "Intelligence" in Revizto Red, appends "Blueprint"). Applied across browser title, screen-reader heading, tour copy, the bulk-write audit-comment label, and the full T&Cs: "Revizto Project Intelligence Dashboard Showcase" → "Revizto Project Intelligence Blueprint" and the defined term "Showcase" → "Blueprint" through all 24 sections. The separate defined term "Dashboard" (the interface) is preserved. Internal artifact id/slug/filenames unchanged.
- Terms & Conditions acceptance gate — a **Terms** button (About-style pill + document glyph) sits next to About in the masthead (About · Terms · Tour). On first load, and whenever `CONFIG.tcsVersion` changes, a mandatory, non-dismissible gate presents the full Showcase T&Cs (24 sections) with a required name field, optional email, and an **Agree** checkbox; the dashboard is blocked and **no live project data is fetched from the connector until the user accepts** (consent precedes access). Acceptance is recorded on-device (name, email, ISO-UTC timestamp, T&Cs version) and re-prompts only on a version bump; the recorded identity also seeds the 06 Action "me/my" resolver. The Terms button re-opens the T&Cs read-only afterwards with the acceptance record shown. Modal follows the existing approval-modal pattern: `role="dialog"`, `aria-modal`, focus-trap, background `inert`; gate mode suppresses Esc/backdrop/close, review mode is dismissible. All existing trust behaviour and the `list_issues`/`update_issues` surface unchanged. Note: the in-text link to the Revizto MCP Server T&Cs is a placeholder pending the canonical URL.
- 06 Action anything — multi-step editor redesigned as a two-column **Match / Do** workbench: a cool teal "Match issues where…" (filter/search) half and a warm red "Then apply…" (action) half, joined by a → connector, so it's unmistakable which side searches and which side acts. Fields render as inline-expand rows — only the fields in use are shown; **+ Add filter / + Add change** reveal the rest (no more wall of empty controls). Step-tool and caret icons moved from faint unicode glyphs to the dashboard's crisp inline-SVG icon set, enlarged. Collapsed rows are keyboard-operable (role/aria-expanded, Enter/Space). All trust behaviour unchanged: count-first honesty labels, never-broaden block, comment-only, 04 selection-mode target banner, and the exact `list_issues`/`update_issues` surface.
- Demo mode v2: two contrasting sample projects (Riverside Medical Centre, Hillcrest Aquatic Centre), synthetic issue timeline so 04 Coordination analytics renders offline, demo-aware refresh so project switching re-seeds instead of attempting a live load. Live path untouched.
- README: exact customer install steps (prerequisites, connect → get → create → verify) + troubleshooting table.
- Read-only pill lock: when `CONFIG.readOnly` is true the header pill is checked, disabled and carries an explainer tooltip — read-only deployments are visibly immutable. In write-enabled builds (`readOnly:false`) the pill remains a live user toggle. Writes additionally require `update_issues` on the artifact's declared tool list (host-enforced outer gate).
- Timeline series legibility (04): 8-hue non-semantic categorical ramp (red/amber/green reserved for risk states, never identity); end-of-line identity labels with collision avoidance; interactive legend chips (hover to focus, click to isolate); generic Top-6 + "Other (n more)" aggregation across Assignee/Stamp/Type/Company/Department group-bys, with recursive drill-down into "Other" and breadcrumb back. Whole-project totals, milestones and projections always compute from the full dataset regardless of drill level.

## 1.0.0-rc.1 — 2026-07-06 (WS10 package)

First packaged release candidate, from the WS1–WS9 showcase build (feature-complete, QA/QC'd 2026-07-05: F1 persona narratives live-derived, F2 sharing cadence on publish date, F3 90-day-flow loading state, view titles aligned).

- `CONFIG` flipped for release: `wsHost` → `ws.revizto.com` (production deep-links), `readOnly` → `true` (write surface off by default).
- Snapshot fallback fully scrubbed: synthetic demo project ("Riverside Medical Centre — demo"), fictional people on `@example.com`, no staff emails, no stage licence/project identifiers; AI context region derived from live metadata instead of a literal.
- Bundled curated skills: `skill-aeco-innovation-revizto`, `skill-aeco-innovation-revizto-api`.
- Plugin scaffold refreshed from the 2026-06 stage dry-run (`.mcp.json` by-name production entry; manifest, connectors and README rewritten for release posture).

Known open item: by-name connector-prefix resolution for `CONFIG.server` in plugin context (see README).
