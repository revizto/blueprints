---
name: blueprint-design
description: >
  Revizto's Blueprint design language (the look, layout and interaction patterns of the Revizto Project Intelligence
  Blueprints) plus a builder for your own Revizto-enabled Blueprint page. Use when the user wants to "build our own
  Blueprint", "make a tool in the Revizto design language", "recreate our dashboard in the Blueprint style", "use the
  Blueprint UX/UI", "brand a Blueprint with our colours/logo", "take our branding from our website", or asks how the
  Blueprints lay out views, cards, tabs, the connection picker, the Terms gate, the tour, empty and error states, or
  which colours, type sizes and spacing to use. Also use to review an existing page against the Blueprint design
  language. Builds read-only Claude artifacts that read live Revizto data through the Revizto MCP Server.
metadata:
  version: "2.2.0"
---

# Blueprint design language and builder

The Revizto Project Intelligence Blueprints share one design language: a light page with a masthead, grouped tabs,
a context bar that carries the licence, the project and the one main action on every view, white cards on a paper
ground, teal for selection, one brand colour for the action that matters, a concrete footer, a guided tour, and a
connection layer that asks for consent before it contacts anything. This skill gives you that language and the
approved parts it is built from, so an organisation can build its own Revizto-enabled tools that look and behave like
the Blueprints while carrying its own name, logo and brand colour.

Pick the job by what the user asked.

- **Know**: answer a design question, or review a page or a mockup against the language. Read the references; build nothing.
- **Brand**: work out the organisation's brand slot (one accent colour and a logo), from a website link or from files they give you.
- **Build**: produce their Blueprint page from the approved starter, their config and their view code, then publish it.

| Question about | Read |
|---|---|
| Principles, page anatomy, colour, type, spacing, states, copy | `references/design-language.md` |
| The markup of each component (cards, metrics, tabs, badges, bars, tables, tips, tour, Terms) | `references/components.md` |
| How a page connects to Revizto: servers, licences, projects, consent, failures, read-only | `references/connection-ux.md` |
| Using the organisation's own brand, and taking it from a website | `references/branding.md` |
| The config file, the page API your code calls, and every build check with its fix | `references/build-reference.md` |

## Rules that hold in every job

1. **The organisation's logo, never Revizto's.** Revizto names, logos and other brand assets are Excluded Materials
   under the repository's TERMS.md. The build refuses a Revizto logo file, a page named just "Revizto" and a logo key
   for one. An optional text pill "Built on Revizto" (config `attribution`) is the only Revizto mention the page adds;
   read the Terms before publishing anywhere public.
2. **One brand slot.** The organisation's colour replaces only the accent: the primary action, eyebrow labels and the
   title accent. Surfaces, text, teal selection, the warning/error/ok colours, data ramps and the concrete footer stay
   as designed, so states keep their meaning. The accent is darkened until it reaches 4.5:1 on white and paper.
3. **Light only, white controls.** No dark theme. Checkboxes, radios and fields are drawn white in any host theme.
4. **Teal for selected, the accent for the one important action, never black pills.** A selected tab, a pressed
   toggle or a status pill is the teal pill; the accent fills only the main action of a view.
5. **Every Blueprint has a guided tour**, About and Terms in the masthead, and a Terms gate that opens before the page
   contacts the Revizto MCP Server, per connection.
6. **No bundled data.** Every figure is read live; a page with nothing read shows an honest empty state that says what
   to do next. No sample, demo or placeholder data in a page, ever.
7. **Read-only.** The starter declares read tools only (`list_*`, `get_*`). Writing to Revizto is out of scope for this
   version; say so if asked, and do not add write tools.
8. **The checks are guardrails, not a sandbox.** They catch the mistakes a good-faith author makes and stop the build
   on each; they cannot prove that deliberately disguised code is safe. Never work around a check: fix the cause.
9. **Never invent.** No made-up projects, people, figures or quotes in a page, its tour, its About text or its terms.
   Where an example needs a name, use an obvious placeholder (Acme, Project Alpha) and say so.

## Finding this skill's folder

Commands below use `SK`, the folder this SKILL.md was loaded from. Each shell call starts fresh, so **begin every
command block with this line**. If you know the folder (the host usually shows where the skill was loaded from), put
`SK=/that/folder;` in front of it; otherwise it uses the plugin folder, then the most recently installed copy it finds:

```bash
SK="${SK:-${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/blueprint-design}}"; [ -f "$SK/scripts/build_blueprint.py" ] || SK="$(find "$HOME" /mnt /sessions /opt -path '*/skills/blueprint-design/SKILL.md' -printf '%T@ %h\n' 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)"; [ -f "$SK/scripts/build_blueprint.py" ] || { echo "STOP: set SK to the folder holding this SKILL.md"; exit 1; }
```

## Know: answering and reviewing

Answer from the references, quoting the token names and component classes, not hex values. When reviewing a page or a
screenshot, check it against the "Review checklist" at the end of `references/design-language.md` and report each
finding with the rule it breaks and the fix. If the user has a built page, run the checks:

```bash
SK="${SK:-${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/blueprint-design}}"; [ -f "$SK/scripts/build_blueprint.py" ] || SK="$(find "$HOME" /mnt /sessions /opt -path '*/skills/blueprint-design/SKILL.md' -printf '%T@ %h\n' 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)"; [ -f "$SK/scripts/build_blueprint.py" ] || { echo "STOP: set SK to the folder holding this SKILL.md"; exit 1; }
python3 "$SK/scripts/check_no_black_pills.py" page.html; python3 "$SK/scripts/check_controls.py" page.html
```

## Brand: the organisation's slot

Follow `references/branding.md`. In short: if the user gives a website link, read the site (WebFetch the page, and its
main stylesheet if the page names one) for literal colour values only, list the candidates with where each was found,
and ask the user to pick the accent (AskUserQuestion where the host has it). Never guess a colour that is not written in
the source. Ask the user to attach their logo file (SVG or PNG); a logo taken from a website needs the user's
confirmation that they may use it. Then run:

```bash
SK="${SK:-${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/blueprint-design}}"; [ -f "$SK/scripts/build_blueprint.py" ] || SK="$(find "$HOME" /mnt /sessions /opt -path '*/skills/blueprint-design/SKILL.md' -printf '%T@ %h\n' 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)"; [ -f "$SK/scripts/build_blueprint.py" ] || { echo "STOP: set SK to the folder holding this SKILL.md"; exit 1; }
python3 "$SK/scripts/brand.py" --accent "#RRGGBB"
```

and tell the user the result in one line, including any darkening and any warning. Type stays Geist (embedded, open
licence); the organisation's own fonts are not used.

## Build: their Blueprint page

The page is assembled from approved parts that you never edit. You author only four things: the config, the views
HTML, the app JavaScript and the app CSS. If you find yourself editing a file under `assets/starter/parts`, stop.

### 1. Ask what changes the build (one batch)

Skip anything already said. Use AskUserQuestion where the host has it.

- **What the tool does**, in a sentence, and **which Revizto data** it needs. Check the tool exists in this session
  (`mcp__<id>__<tool>` names) and read its schema; call it once read-only on a project the user names to see the real
  response shape before writing code against it. Name the argument list exactly as the schema has it.
- **Organisation name**, **page title**, optional subtitle.
- **Brand**: a website link, or an accent colour, and the logo file. Optional: the default accent is Revizto red.
- **Views**: the tabs (2 to 6), grouped (for example Results and Method).
- **Their terms** for the page (a short file: what it is, no warranty, whose data, who to contact). Offer to draft
  them from those headings; they are the organisation's terms, so the user must confirm the text.
- **Built on Revizto** pill: on or off (default off).

### 2. Start from the example

Find this skill's folder and copy the example project into the working (outputs) folder, the folder your shell, file
tools and the Artifact tool can all reach:

```bash
SK="${SK:-${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/blueprint-design}}"; [ -f "$SK/scripts/build_blueprint.py" ] || SK="$(find "$HOME" /mnt /sessions /opt -path '*/skills/blueprint-design/SKILL.md' -printf '%T@ %h\n' 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)"; [ -f "$SK/scripts/build_blueprint.py" ] || { echo "STOP: set SK to the folder holding this SKILL.md"; exit 1; }
cp -r "$SK/assets/example" ./my-blueprint && ls ./my-blueprint
```

The example is a complete, working Blueprint ("Issue Snapshot": issue counts by status and priority, from
`get_issue_stats`). Read its four files before changing them: they show every pattern the page expects.

### 3. Write the config and the code

- `blueprint.config.json`: keys and rules in `references/build-reference.md`. Every tool your app calls goes in
  `tools` with the argument names it sends. The tour needs at least three steps that follow your views.
- `views.html`: one `<div class="stack tabpanel" id="panel-<tab id>" role="tabpanel" aria-labelledby="tab-<tab id>" hidden>`
  per tab, built from the components in `references/components.md`. No scripts, styles, images or inline handlers.
- `app.js`: define `appRead()` and `appReset()`; call Revizto only through `callOn()`; put every server value into
  HTML through `esc()`; check `abort()` after every await; show failures with `classifyFailure(e)`. The page API is in
  `references/build-reference.md`.
- `app.css`: your own classes only (prefix them), design tokens only.

### 4. Build

```bash
SK="${SK:-${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/blueprint-design}}"; [ -f "$SK/scripts/build_blueprint.py" ] || SK="$(find "$HOME" /mnt /sessions /opt -path '*/skills/blueprint-design/SKILL.md' -printf '%T@ %h\n' 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)"; [ -f "$SK/scripts/build_blueprint.py" ] || { echo "STOP: set SK to the folder holding this SKILL.md"; exit 1; }
cd ./my-blueprint && python3 "$SK/scripts/build_blueprint.py" --config blueprint.config.json --out-dir out
```

Every later block runs from the working folder: start each one with `cd ./my-blueprint &&`, as here.

Every check runs against a seeded defect first, then against the page, and prints PASS, WARN or FAIL. **Any FAIL stops
the build: fix the config or your four files, never the parts.** Each FAIL says what to change. Node 18 or later is
required (the claude.ai port and the script check run on it); if Node is missing, say so and stop. The build refuses
the example's own terms text: write the organisation's terms before building for real.

### 5. Connect and publish

1. **Connectors.** Read the Revizto connector prefix for each connected region from this session's tool names
   (`mcp__<id>__...`) and each connector's display name exactly as the host lists it (the Artifact tool's capability
   help or the connector settings show it). Never guess a name. If no Revizto connector is connected, tell the user the
   page needs one (Settings → Connectors in Claude; a custom connector: Streamable HTTP,
   `https://api.<region>.revizto.com/mcp`, OAuth client ID `revizto-mcp`, client secret blank) and wait, or publish
   without connectors and say the page will show nothing until one is added.
2. **Install them into the page.** Write `connectors.txt` (two lines per connector: prefix, then display name) and run

   ```bash
   SK="${SK:-${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/skills/blueprint-design}}"; [ -f "$SK/scripts/build_blueprint.py" ] || SK="$(find "$HOME" /mnt /sessions /opt -path '*/skills/blueprint-design/SKILL.md' -printf '%T@ %h\n' 2>/dev/null | sort -nr | head -1 | cut -d' ' -f2-)"; [ -f "$SK/scripts/build_blueprint.py" ] || { echo "STOP: set SK to the folder holding this SKILL.md"; exit 1; }
   cd ./my-blueprint && python3 "$SK/scripts/install_connectors.py" out/<slug>-claudeai.html connectors.txt out/<slug>-live.html
   ```

   It changes the one connector line and proves nothing else changed.
3. **Publish `out/<slug>-live.html`** with the artifact tool this session has. Title: the page title; a one-line
   description. Declare the capabilities
   `{"mcp": {"servers": [{"server": "<display name>", "tools": [<every tool in out/<slug>.manifest.json tools.read that exists in this session>]}]}, "downloads": true}`
   in the publish call, or, where the artifact tool declares capabilities in a separate step, right after publishing.
   The page asks the user to approve its tools the first time it needs them. To update a page, publish to the same
   artifact so its link survives.
   - **Cowork live artifacts** (`create_artifact`) instead: use `out/<slug>.html` with the connector line installed the
     same way (name lines may be empty). Tools are bound only when `create_artifact` runs on the user's computer and
     every read tool in the manifest was called once in this session (tell the user first; read-only), then passed
     fully qualified as `mcp_tools`. If this host's `create_artifact` cannot take `mcp_tools`, use the Artifact path.
   - **Neither tool:** stop and tell the user artifacts are switched off for them.
4. **Tell the user how it opens:** choose the MCP server, accept the Terms (per connection), choose licence and
   project, press the main action. Two Revizto-side conditions surface as unreadable licences: the Revizto MCP Server
   app must be activated on the organisation account, and each organisation account must be authorised for the
   connector.

### 6. Changing it later

Edit the config or the four files and rebuild, then publish to the same artifact so its link survives. When this
plugin updates, rebuild from the same files to pick up the new parts.

## What is in this folder

| Path | What it is |
|---|---|
| `references/*.md` | The design language, components, connection UX, branding, and the build reference. |
| `assets/starter/parts/` | The approved parts: design-standard tokens, fonts, icons and components; the Blueprint 2.0 shell sheets and family rules; the Revizto MCP connection layer; the shell, Terms, tour, tabs and page scripts. Checked byte for byte against `assets/manifest.json` on every build. |
| `assets/example/` | A complete example Blueprint project: config, views, app code, sheet, terms and a placeholder logo. |
| `assets/manifest.json` | Part checksums, where each part came from, and the fingerprints of the Revizto logos the build refuses. |
| `scripts/build_blueprint.py` | Config + your files + parts -> the page, its claude.ai build and a manifest, with every check. |
| `scripts/install_connectors.py` | Writes your connectors into a built page, one line, proved. |
| `scripts/brand.py` | Accent colour -> the brand slot, contrast-checked. |
| `scripts/logo_guard.py` | Logo file checks, including the Revizto logo refusal. |
| `scripts/check_no_black_pills.py`, `scripts/check_controls.py` | Two of the family checks, runnable on any page. |
| `scripts/claudeai/` | The repository's claude.ai port and its runtime shim, used by the build. |

## Limits

- Read-only: no write tools, no approval flow for writes in this version.
- Claude artifacts only (Cowork live artifacts and the Artifact tool). Pages for other hosts are not covered.
- One brand colour and a logo. Fonts, surfaces and state colours are not customisable.
- No charting library is bundled; the bars, metrics and tables in the components cover most views. A page that needs
  charts must load nothing from outside the page, so ask before adding one.
- The builder checks what it can see. It cannot prove that your figures are right: test the page on a project whose
  numbers you know, and compare with Revizto.
