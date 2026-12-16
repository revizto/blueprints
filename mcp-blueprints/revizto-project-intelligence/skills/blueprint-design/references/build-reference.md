# Build reference

## The config file

`blueprint.config.json`, next to your four files. Any other key is refused.

| Key | Required | What it is |
|---|---|---|
| `title` | yes | The page title (masthead, browser title, artifact title). Not "Revizto". Names and labels are one line of plain text without `< > " ` \`. |
| `organisation` | yes | Your organisation's name, as it should appear. Not "Revizto". |
| `titleWord` | | An optional word after the title, in the accent (for example "Carbon"). |
| `subtitle` | | The small mono line beside the title. Default: the organisation name. |
| `logo`, `logoAlt` | | Your logo file (relative path, inside this folder) and its alt text (default: the organisation name). |
| `accent` | | Your brand colour, `#RRGGBB`. Default: Revizto red. See `branding.md`. |
| `attribution` | | `true` adds a "Built on Revizto" text pill to the footer. Default `false`. |
| `slug` | | File names and the browser-storage namespace (`bp-<slug>-`, the whole slug, so no two pages share consent or choices; a slug over 48 characters keeps its start and a hash). Default: from organisation and title. Never change it after users have the page: their consent and choices are stored under it. |
| `version` | | `MAJOR.MINOR.PATCH`, shown in the footer and About. Default `1.0.0`. |
| `readLabel`, `readAgainLabel`, `readHint` | | The main action's label before and after the first read, and its hint. |
| `setup` | | `{title, body}` of the setup card shown before the first read. |
| `tabs` | yes | `[{id, label, group}]`, 1 to 6 (2 to 6 recommended). `id`: lower-case letters, digits, hyphens. Tabs with the same `group` sit together under that label. |
| `tour` | yes | At least 3 steps `{tab, target, targetEnd, center, title, body}`. `target` is a CSS selector (`#connCard`, `#tab-overview`, `header.top .badges`) or `null` with `center: true`. `targetEnd` frames a range. A step whose target is not on screen yet is centred; say in its text what makes it appear. |
| `about` | | Paragraphs for the About dialog (plain text). |
| `terms` | yes | `{version, file}` (a text file: blank lines separate paragraphs, `## ` starts a heading) or `{version, text: [paragraphs]}`. At least 200 characters. Raising `version` asks every user to accept again. |
| `reads` | | What the page reads, for the Terms notes ("issue counts by status category and priority"). |
| `tools` | yes | `{tool_name: [argument names you send]}` for every Revizto MCP tool your app calls, apart from `list_accounts`, `list_licenses` and `list_projects` (the connection layer declares those). Read tools only. Every argument listed here is protected: if the server refuses one, the read fails and says so; it is never dropped and retried, because a dropped filter changes the figures. |
| `app` | yes | `{js, css, views}`: your three files. |

## The page API (what `app.js` can call)

| Name | What it does |
|---|---|
| `callOn(prefix, tool, args, {timeout})` | Call one declared Revizto MCP tool on a connection. Returns the parsed result. Refuses, before sending, without consent or for an undeclared tool or argument. Name the tool literally. |
| `S.conn.prefix`, `S.conn.licenceUuid`, `S.conn.projectUuid` | The current connection, licence and project. Read them; do not assign them. |
| `currentProject()` | The chosen project record (`uuid`, `title`, …) or `null`. |
| `classifyFailure(e)` | `{k, t, d}` for any failure, the page's own refusals (no consent, undeclared tool) first: `k` the kind (`timeout`, `ratelimit`, …), `t` a plain-text title (escape it), `d` the detail with remedies (HTML, already escaped). |
| `shapeErr(tool, field, res)` | An error for "the response did not have the field I need", classified like any other failure. |
| `connMsg(kind, html)` | Write the status line: `info`, `ok`, `warn`, `err`. |
| `esc(s)` | Escape text for HTML. Every value from Revizto goes through it before `innerHTML`. |
| `setDataBadge(mode)` | `none`, `reading`, `live`, `empty`. |
| `showAnalytics(on)` | Show your views (and the tabs), or the setup card. |
| `blankData()` | Clear everything: calls your `appReset()`, shows the setup card, resets the badge. |
| `syncReadBtn()` | Re-enable or disable the main action for the current project (call it when a read ends). |
| `showTab(id)`, `currentTab()` | Open a view; the current one. |
| `download(name, text, mime)` | Save a file (the viewer's downloads capability on claude.ai). |
| `icon(name, label)` | An icon (see `components.md`). |
| `showModalMsg(title, html)` | A simple dialog with a Close button. Never `alert`, `confirm` or `prompt`. |
| `READ_LABEL`, `APP_TITLE`, `APP_TABS` | Values from your config. |

Functions the page calls in your code: `appRead()` and `appReset()` (required), `appOnProjectChange(p)`,
`appOnTab(id)`, `appResize()`, `appFilterCount()` and `readInvalidate()` (optional). Your code must not define any
other name the page already defines; the build lists any clash.

## The checks, and how to fix each

Every check first runs on a seeded defect and must catch it, or the build stops. The checks are guardrails for a page written in good faith: they catch the usual mistakes and stop on each, but they cannot prove deliberately disguised code safe. Fix the cause; never work around a check.

| Check | Fails when | Fix |
|---|---|---|
| G-CFG | A key is unknown or missing; a tool is not a read; the tour has under 3 steps; the organisation, title or logo names Revizto; a name or label holds markup characters or a line break; | Follow the message |
| G-PARTS | A part differs from the release | Reinstall the plugin; never edit parts |
| G-LOGOFILE | The logo is not a safe PNG, JPEG, WebP or plain SVG within size, or is Revizto's | Export a plain SVG or PNG of your own logo |
| G-APPCSS | A selector without one of your own classes (restyling the page itself); a colour that is not a palette token (hex, `rgb()`, `color-mix()`, a named colour); a font size not `var(--fs-1..5)`; any radius not a token, 999px, 50% or 0; a media query other than max-width 640px, max-width 1024px or prefers-reduced-motion; a transform that scales text down; a design token redeclared anywhere; `font`, `zoom`, `url()`, `@import`, `!important`, CSS escapes or a dark scheme | Your own classes and tokens (`design-language.md`). Your own custom properties are fine. |
| G-PILLS | A selected tab or pressed toggle ends up any colour but the teal pill | Remove your override |
| G-CONTROLS | The white-controls block is missing, edited or doubled | Rebuild; do not edit the page |
| G-ANCHOR, G-NOID | The install anchor is missing, or a connector id or name is baked in | Rebuild; connectors go in at install, never in code |
| G-TOOLS | Your app calls an undeclared or write tool; calls `callOn` other than directly with a literal tool name; or uses the connection internals, `fetch`, `import()`, timers given strings, `eval` or `Function`, `Reflect`, storage, navigation, or computed `window[...]`/`this[...]` access | Declare it, name it literally, call through `callOn()` only |
| G-OVERRIDE | Your app defines, or assigns to, a name the page already defines | Rename yours |
| G-HOOKS | `appRead()` or `appReset()` is missing | Define them |
| G-VIEWS | A tab has no panel, an id repeats, the views are not balanced, or they use a tag or attribute outside the allow-list (no scripts, styles, images, media, frames, forms, `base`, `meta` or CDATA; no `on…` handlers or `style`; links `https://`, `mailto:` or `#` only) | One panel per tab; code in app.js, style in app.css |
| G-MARKUP | A string in your app writes an image, frame, script, inline handler, `src` or `url()` | Draw with the components and icons |
| G-CLASSES | Your markup or code uses a family state class | Use your own class |
| G-TOUR | The tour driver is missing or a step targets an id that is not on the page | Point steps at real ids |
| G-TERMS | The gate lacks your terms, their version or the Revizto MCP Server terms; your terms are under 200 characters | Write real terms |
| G-LOGO | A Revizto logo image is anywhere in the page | Remove it |
| G-NOSAMPLE | An identifier such as `sampleData` or `mockRows`, a long literal list of records, lorem ipsum, or the example's terms left unchanged | Read live; show the empty state; write your own terms |
| G-DIALOG | `alert`, `confirm` or `prompt` | Use `showModalMsg` or the status line |
| G-ESCAPE | A text field of a record (`.title`, `.name`, `["label"]`, …) reaches `innerHTML`, `insertAdjacentHTML`, `connMsg` or `showModalMsg` without `esc()`. Catches the common shapes, not every one: a value copied into another variable first is not followed. | Wrap it in `esc()` |
| G-ESCAPE-WIDE (warning) | Any other value concatenated into those sinks without `esc()`, `fmtN()` or another formatter | Check each; escape text |
| G-PARSE | The page script does not parse | Fix the syntax error named |
| G-PORT | The repository's claude.ai port refuses the page | Follow its message; usually a changed part or a skeleton tag in your views |

## Outputs

`<slug>.html` (Cowork live artifact), `<slug>-claudeai.html` (Artifact tool) and `<slug>.manifest.json` (version,
build stamp, sizes and sha256 of both, the install anchor and the read tools to declare). Publish the claude.ai build
after `install_connectors.py` has written your connectors into it.
