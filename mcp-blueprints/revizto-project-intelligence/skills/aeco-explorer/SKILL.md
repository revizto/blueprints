---
name: aeco-explorer
description: >
  AECO industry roles, project lifecycle and Revizto feature knowledge, plus a builder for your own AECO
  Explorer. Use when the user wants to "build our AECO Explorer", "make an AECO Explorer for our team",
  "customise the AECO Explorer", or asks about AECO roles and how they use Revizto: "what does a BIM Manager
  do at Stage 4", "who leads technical design", "what should I ask the QS", "does Revizto Site support Draft
  Mode", "what is an Information Manager versus a BIM Manager". Also use alongside the Revizto Project
  Intelligence Blueprint whenever a Blueprint persona, briefing or Ask answer needs role context: it maps the
  Blueprint's nine personas to 19 AECO roles, 8 lifecycle stages and 41 sourced Revizto features.
metadata:
  version: "2.1.0"
---

# AECO Explorer

Revizto's map of the AECO industry: **19 roles**, the **8 RIBA Plan of Work 2020 stages** (with NZCIC, AIA and
ISO 19650 equivalents), a **65-term glossary** and a **41-feature Revizto table** that says which app each feature
works in, with a Revizto source for every claim. Revizto facts were checked against Revizto 5.18 (13 Oct 2026)
and rechecked on 30 Nov 2026; the exact dates are in `data/meta.json`.

The skill does two jobs. Pick by what the user asked.

- **Know** — answer a question about a role, a stage or a Revizto capability, or give role context to the
  Blueprint. Read the references; build nothing.
- **Build** — produce the organisation's own Explorer page (their name, their countries, their roles and
  titles, their house rules), published as an artifact, plus a context brief for Claude.

## Know: answering from the Explorer

| Question about | Read |
|---|---|
| A role: accountabilities, stage involvement, where Revizto fits, questions, pitfalls, country notes | `references/personas.md` (find the `## Role (id)` heading) |
| A stage: purpose, tasks, outputs, who leads, information management, risks | `references/lifecycle.md` |
| A term | `references/glossary.md` |
| Whether Revizto does something, and in which app | `references/revizto-features.md` (table first, then the feature's section and its "Not documented" list) |
| Which role a Blueprint persona is | `data/blueprint-personas.json` |

The files are large; search for the heading or id rather than reading them whole.

Rules that keep answers trustworthy. They are the same rules the dataset was built to.

1. **Revizto capabilities come only from `revizto-features.md`.** "Yes" means a Revizto source says so, "no"
   means a Revizto source says it is not available, "not stated" means no source says either way. Never turn
   "not stated" into yes or no. If the user asks about something in the "Not documented" list, say it is not
   documented and give the documented alternative.
2. **Cite.** Every role and stage lists its public sources; every feature links its Revizto page. Give the
   link when a claim matters.
3. **Licence tiers:** Revizto's own pages disagree (see the licence note in `revizto-features.md`). Never state
   a tier as fact; tell the user to confirm their plan with their Revizto account team.
4. **No invented people, quotes or figures.** The dataset has none and answers should add none.
5. **Country content is tagged** (NZ, UK, AU, US, EU, Global). Ask, or say which country an answer applies to.
6. **Stage marks are for a typical building project on a traditional procurement route.** Design and build
   or early contractor involvement bring some roles in earlier; each role's stage notes say how.

### With the Revizto Project Intelligence Blueprint

The Blueprint holds the live numbers; this skill holds the role context. When the user is working in the
Blueprint (a persona is selected, a morning brief or an Ask answer is being discussed, or they paste a
Blueprint prompt into chat):

- Map the Blueprint persona to Explorer roles with `data/blueprint-personas.json`. The first id is the closest
  match. The Blueprint's **Project Manager** is a generalist: ask which side the user is on if it matters.
- Frame the answer for that role at the project's current stage: what they are accountable for now, which
  questions they should ask, and the pitfalls.
- **Every figure comes from the Blueprint or the Revizto MCP server, never from this skill.** This skill adds
  context, not data.
- If the organisation has built its own Explorer, prefer its `explorer-context.md` (their titles, countries and
  house notes) over the generic references.

The Blueprint's in-page Ask and briefing panels send Claude only the prompt and project data the page itself
supplies. Role context from this skill therefore reaches the answers you give in this chat, including the
Blueprint's "Copy" prompts pasted here; it does not change the panels' own answers.

## Build: the organisation's own Explorer

The page is a **fixed, approved template** filled from the dataset and a small config file. You never write
HTML, CSS or JavaScript for it. If you find yourself writing page code, stop: the only things you author are
the config file and the publish call.

### 1. Ask what changes the build (one batch)

Ask in one batch (AskUserQuestion where the host has it). Skip anything the user has already said.

- **Organisation name** (required) as it should appear on the page.
- **Countries** to show: any of NZ, UK, AU, US, EU. Global content always shows.
- **Roles**: all 19, or a subset (list the ids from the table at the top of `references/personas.md`).
- **Their own titles** for roles they name differently (e.g. `bim` → "Digital Delivery Lead").
- **Default stage view**: RIBA, NZCIC or AIA.
- **House notes** per role (short rules such as "Search sets follow our project template") and any **glossary
  terms** of their own. Optional.
- **Contact line** for corrections ("Spot an error? …"). Optional.
- **Logo**: the organisation's own logo file (PNG, JPEG, WebP or SVG, up to 256 KB, at most 8 times as wide as it is
  high). Optional. Never the Revizto logo.

### 2. Write the config

Write `explorer.config.json` in the working folder. Keys (any other key is refused, at the top level and inside a
glossary entry, which takes `term`, `def` and optional `cat`, `where`, `src`):

```json
{
  "organisation": "Example Construction",
  "contact": "Tell the Digital Delivery team, with the card and its source.",
  "logo": "our-logo.png",
  "jurisdictions": ["NZ", "AU"],
  "personas": ["owner", "ownrep", "arch", "eng", "bim", "gc", "cm", "mep", "trade", "fm"],
  "titles": {"bim": "Digital Delivery Lead"},
  "defaultFramework": "nzcic",
  "houseLabel": "In Example Construction",
  "houseNotes": {"bim": ["Search sets follow our project template."]},
  "glossary": [{"term": "Pre-start", "def": "The meeting where a trade partner is inducted to the project."}]
}
```

Only `organisation` is required. `assets/example.config.json` is a complete example. House notes and glossary
terms are the organisation's own words and are shown labelled as theirs. The build refuses a house note or glossary
definition that names one of the capabilities in the "Not documented" list without saying it is unavailable, but it
cannot check every claim: keep house notes about the organisation's own process, and don't describe Revizto
capabilities in them. Titles and notes must name roles that are in `personas`, and glossary terms must not repeat
a shipped term. `slug` (optional) names the browser storage the page uses; it defaults to the organisation name. Renamed roles keep the industry title
as an alias, so search still finds them.


**The organisation's own logo, never Revizto's.** `logo` (optional) is the path to the organisation's own logo file,
relative to the config and inside its folder or a folder within it (no absolute path, no `..`, and no link that leads
out of the folder); `logoAlt` (optional) is its alt text and defaults to the organisation name. The logo sits in the
masthead, in place of the name, and again at the start of the footer on a white plate, embedded in the page (it loads
nothing). The build checks the file by its content, not its name: PNG, JPEG, WebP or SVG, at most 256 KB (262,144
bytes). The masthead slot is 28 px high, so the logo must be at most 8 times as wide as it is high, or as high as it is
wide (an SVG by its `viewBox` and its `width` and `height`; it must give one of them); a PNG, JPEG or WebP must be at
most 2000 px a side and at least 16 px on its shorter side. An SVG must be plain vector drawing: the build refuses one
with a script, an event attribute (`onload` and the like), `foreignObject`, an embedded image, a link or reference
outside the file (an `href` other than `#id`, a CSS `url()` other than `url(#id)`, `@import`), a DOCTYPE or entity, a
processing instruction such as `xml-stylesheet`, CDATA, animation, an editor's own elements and attributes, more than
256 `<use>` elements, or `<use>` nested more than 2 deep. If it is refused, export the logo as plain SVG or as PNG.
Without `logo`, the organisation's name, set as text, sits in the masthead.
`assets/example.config.json` uses `assets/example-logo.svg`, a fictional sample mark: replace both.

The Revizto logo is not available for customer-built pages, and there is no setting for it (Revizto names, logos and
other brand assets are Excluded Materials under the repository's `TERMS.md`). The build refuses a logo file that is, or
contains, either Revizto logo image: its exact bytes, or in a PNG the same pixels, whatever the PNG's chunks, metadata,
compression, colour type or interlacing. A copy re-encoded as JPEG or WebP, scaled, cropped, recoloured or redrawn is
not recognised. The build also refuses an SVG whose text, title, description, `id` or `class` names Revizto; a logo
file name that names Revizto, including the name of the file a link leads to (for an organisation whose own name
contains Revizto, such as "Revizto Partners", only a name that reads as the bare Revizto logo, such as `revizto.png`,
`revizto-logo.svg` or `logo_revizto.png`); a `logoAlt` that names Revizto (the organisation's own name is allowed); a
`reviztoLogo` key in any spelling and at any level; an organisation named just "Revizto", which would read as the
Revizto wordmark (spaces, punctuation, symbols such as ® and ™, "TM" or "(R)" after the name, invisible characters,
look-alike letters and digits such as "Revizt0" make no difference; "Revizto Partners" is fine); and an image in any of
the user's text: a Markdown image `![alt](target)`, an HTML image tag with a source, inline `<svg>` markup or a
`data:image` URI. Text that only mentions one ("the `<svg>` element", "Important![1]") is fine. Names are compared on
letters and digits alone. The G-LOGO guard checks the pages the build writes: the only image is the supplied logo, once
in each of its two places, or there is none; no Revizto logo image, by its exact bytes or, in a PNG, its pixels,
anywhere, in base64 after decoding CSS, JavaScript, HTML and URL escapes and dropping line breaks and separators; no
link, share-image or embed elements, CSS images other than the template's own icons, or inline SVG. If the user asks
for the Revizto logo, tell them it is not available for customer-built pages.

`explorer-context.md` says the organisation has a logo but never contains the image. It is Markdown: outside code
spans every `<` that could start HTML is written `\<` and every `![` as `!\[`, so nothing in it renders as HTML or as an
image, and `<Project>-<Originator>` still reads as written (inside backticks it is left exactly as typed). The brief
and Ask Claude prompt the page copies are plain text and are copied as they are.

### 3. Build

Find this skill's folder, then run the build in the working (outputs) folder — the folder your shell, file
tools and the Artifact tool can all reach.

```bash
PR="${CLAUDE_PLUGIN_ROOT:-${PR:-}}"
SK="$PR/skills/aeco-explorer"
[ -f "$SK/scripts/build.py" ] || { echo "STOP: set PR to the folder containing this plugin's .claude-plugin/plugin.json (name revizto-project-intelligence), then re-run this block."; exit 1; }
python3 "$SK/scripts/build.py" --config explorer.config.json --out aeco-explorer.html --full aeco-explorer-standalone.html --context explorer-context.md
```

(If `$CLAUDE_PLUGIN_ROOT` isn't set, find the plugin folder — the one whose `.claude-plugin/plugin.json` `name` is
`revizto-project-intelligence` — and add `PR=/path/to/that/folder` before the block.)

The build runs every guard against a seeded defect first, then against the build, and prints PASS, WARN or
FAIL for each. **Any FAIL stops the build; fix the config, never the template or the data.** A WARN that no
role leads a stage is expected when the user chose a subset of roles: tell them which stages are uncovered.

Optional, if Node and the `jsdom` package are available: `node "$SK/scripts/smoke.js" aeco-explorer-standalone.html`
clicks through every view and must print `SMOKE OK`. If they are not available, say the interaction test was not
run; do not install packages without asking.

### 4. Publish

- **The Artifact tool is available** → publish `aeco-explorer.html` with title `<Organisation> AECO Explorer`,
  icon `map`, and a one-line description. The page needs no capabilities and no connectors.
- **No Artifact tool** → give the user `aeco-explorer-standalone.html`. It is a single self-contained file that
  opens in any browser.

The page names Revizto, because the facts it explains are Revizto's. Revizto's name and brand assets are governed by the repository's `TERMS.md` (Revizto brand
assets are Excluded Materials); share the page within the organisation and its project teams, and read the Terms
before publishing it anywhere public.

Then offer `explorer-context.md`: it is the organisation's version of the role knowledge (their titles,
countries, house notes and the Blueprint persona crosswalk). Saving it where Claude will see it, such as
project knowledge or the folder the team works in, is what lets the Blueprint work in chat use their context.

### 5. Updating

To change the page, edit the config and rebuild, then publish to the same artifact so its link survives. When a
new version of this plugin ships with rechecked Revizto facts, rebuild from the same config.

## What is in this folder

| Path | What it is |
|---|---|
| `data/*.json` | The dataset. `meta.json` holds the version and check dates. Generated by Revizto's release tooling: do not edit. |
| `data/blueprint-personas.json` | Blueprint persona → Explorer role crosswalk. |
| `references/*.md` | The same data as readable Markdown. Generated: do not edit. |
| `assets/template/` | The approved page template. Checked byte-for-byte against `assets/manifest.json` on every build. |
| `assets/example.config.json` | A complete example config. |
| `assets/example-logo.svg` | The example config's logo: a fictional sample mark, generated for the example. |
| `scripts/build.py` | Config + dataset → page, context brief, guards. Python 3.8+; fontTools optional. |
| `scripts/smoke.js` | Optional interaction test (Node + jsdom). |

## Limits

- Roles are generic industry roles, not people. Organisations can rename, subset and annotate them; adding
  entirely new roles is not supported in this version.
- Country filtering hides tagged items (aliases, qualifications, country notes, glossary terms). Untagged prose
  that mentions a country stays.
- Stage marks assume a traditional procurement route.
- Revizto facts are as of the check dates in `data/meta.json`. Revizto's Help Centre is the authority when they
  differ.
