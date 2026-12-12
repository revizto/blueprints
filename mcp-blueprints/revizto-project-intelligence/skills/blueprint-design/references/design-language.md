# The Blueprint design language

The Revizto Project Intelligence Blueprints are calm, light, data-first pages for people who coordinate buildings.
They defer to the project's own data, say exactly where every figure came from, and keep the one thing you need to
do next within reach. This file is the language: what a page is made of, the values it uses and the rules that keep
pages consistent. `components.md` has the markup; `build-reference.md` has the config, the page API and the checks.

## Principles

1. **Defer to the data.** Chrome is quiet (paper ground, white cards, hairline borders); figures are large and dark;
   colour carries meaning, never decoration.
2. **Say where it came from.** A badge says whether the page shows nothing yet or a live read. Every view says what
   was read and when. An explanation of how a figure is computed sits one tap away (the info tip), never hidden.
3. **One main action per view.** It is the only control in the brand colour. Everything else is a white or teal pill.
4. **Put the control where the eye is.** The licence, project and main action live in the context bar at the top of
   every view, not at the edge of the window. A drill-down goes deeper from where the user is; it never moves the
   frame above them.
5. **Honest states.** Nothing read yet, reading, read with nothing found, read, refused, timed out: each has its own
   words. A page never shows a stale figure from another project, and never fills a gap with a guess.
6. **Accessible by default.** 12px is the smallest text. Text reaches 4.5:1. Targets are at least 44px on touch.
   Everything works from the keyboard with a visible teal focus ring. Meaning never rides on colour alone.
7. **Consistent mental model.** The same word means the same thing everywhere (licence, project, read, live). The
   same component looks and behaves the same in every Blueprint.

## Page anatomy (top to bottom)

| Region | What it holds | Rules |
|---|---|---|
| Masthead | Your logo (or organisation name), a divider, the page title, a small mono subtitle. Right: About, Terms, Tour. Below: status badges (data state, Read-only). | Title in the ink colour; an optional title word in the accent. On narrow screens About, Terms and Tour fold into "More". |
| Tab row (sticky) | Grouped tabs (for example Results: Overview, Breakdown; Method: Method), then the MCP Server pill and Re-check. | Tabs appear after the first read. Selected tab = teal pill. Two to six tabs. Group labels in mono caps. |
| Context bar | Licence and project pickers, what was read and when, the main action; the status line under them. | On every view. The main action is the accent button before the first read and becomes a quiet "Re-read" after. |
| Setup card | Shown until the first read: an eyebrow "Next", what to do, in one sentence or two. | The page's empty state. Never sample data. |
| Views | One panel per tab: cards in a grid, an optional summary rail on the right. | Rail is sticky on wide screens and moves above the main column under 1024px. |
| Footer | Your logo on a white plate (or your name), the build and version pill, the copyright pill, optional "Built on Revizto". | Concrete ground; mono pills. |
| Overlays | The connection panel, the Terms gate, About, the tour. | One scrim colour; the Terms gate is the darker scrim, because it is a stop. |

## Colour

Use the token names, never hex values. Only the accent can change (see `branding.md`).

| Role | Token | Use |
|---|---|---|
| Ground | `--paper` | Page background |
| Surface | `--white` | Cards, pickers, controls |
| Hairlines | `--line`, `--line-2` | Card borders, table rules, track backgrounds |
| Text | `--ink`, `--muted` | Body and figures; secondary text, labels |
| Accent (brand slot) | `--red` (and `--red-tint`, `--red-dark`) | The main action, eyebrows, the title word, the tour icon. Nothing else. Default Revizto red; your organisation's colour when set. |
| Selection, focus, ok | `--teal-deep`, `--teal-ink`, `--teal-mid`, `--teal-tint`, `--teal-light`, `--teal-wash`, `--focus`, `--ok` | Selected pills, focus ring, links, "ok" states, neutral data bars |
| Warning | `--warn`, `--warn-bg`, `--warn-line` | Something needs attention but nothing failed |
| Error | `--error`, `--error-bg`, `--error-line`, `--error-ink` | A failure |
| Chrome | `--concrete`, `--concrete-mid`, `--on-concrete*` | Footer only. Never a control state. |
| Stat accent | `--cyan` | Numbers in footer pills |
| Data ramps | `--seq-teal-0..5`, `--seq-risk-0..6`, `--conf-0..4` | Sequential data. Darker means more attention. Never the accent. |

Rules: the accent never encodes data or a state; warning and error never mean "go"; a selected or pressed control is
never black (concrete) and never a solid teal fill, it is the teal pill (`--teal-tint` fill, `--teal-mid` border,
`--teal-ink` text).

## Type

Geist for text, Geist Mono for labels, eyebrows, build stamps and code. Both are embedded (open licence); the page
loads no fonts.

| Token | Size | Use |
|---|---|---|
| `--fs-1` | 12px | Labels, captions, mono eyebrows, notes. The floor. |
| `--fs-2` | 14px | Body text, controls, table cells |
| `--fs-3` | 17px | Card titles, the project picker |
| `--fs-4` | 21px | View titles, the masthead title, dialog titles |
| `--fs-5` | 25px | Metric figures |

Weights 400, 500, 600 and 700 are real. Card and view titles are 500; metric figures 600; labels are 600 caps at 12px
with letter spacing. Figures use tabular numbers (`.num`).

## Spacing, shape and size

- Spacing: one 4/8 scale, `--s1`..`--s7` = 4, 8, 12, 16, 24, 32, 48px. Cards pad 24px; gaps between cards 16px.
- Radii: `--r-xs` 4px (swatches, chips), `--r-md` 12px (controls, inputs, strips), `--r-lg` 16px (cards). Pills and
  buttons are 999px; dots are 50%.
- Breakpoints: `max-width:1024px` (tablet: rail above, grids fold) and `max-width:640px` (phone: one column, More
  menu). No others.
- Targets: 44px minimum for anything tapped; 36 to 40px for dense desktop controls.
- Separate cards never touch; a composite card's parts may.

## States and their words

| State | Badge | Status line | View |
|---|---|---|---|
| Nothing read | "Nothing read yet" | What to do next | Setup card |
| Reading | "Reading…" | "Reading <project>…" | Previous figures cleared |
| Read, nothing found | "Read · nothing found" (warning) | What was read and that it was empty | Views with honest zeros |
| Read | "Live project data" (teal) | "Read N things in <project>." | Views |
| Refused or failed | back to "Nothing read yet" | The server's own reason and what the user can do | Nothing stale |
| Rate-limited or timed out | unchanged | A warning: the page retries; wait and press Re-check | Nothing stale |

Copy rules: short, specific, plain. Quote the server's words for a failure; never present your interpretation of an
error as the cause. Name what cannot be known. Numbers carry units. No "oops", no exclamation marks, no blame.

## Family rules every page keeps

- Light only. White form controls in any host theme (the page carries the controls block).
- Teal pills for selection; the accent for one action per view.
- A guided tour (masthead button, auto-starts once, never over the Terms gate or a dialog), About and Terms.
- A Terms gate before the first contact with a connection, per connection, with the organisation's terms and the
  Revizto MCP Server terms.
- No external files: no CDN scripts, stylesheets, fonts or images. Everything is in the page.
- No sample data.
- Your own logo only; never the Revizto logo.

## Review checklist

Use this for a review; report each miss with the rule and the fix.

1. Does every view show licence and project at the top, and the main action in the context bar?
2. Is the brand colour on exactly one action per view, and nowhere as data or state?
3. Are selected tabs and pressed toggles teal pills, never black or solid fills?
4. Is any text under 12px, or any font size, colour or radius not a token?
5. Do figures say where they came from and when (badge, status line, info tip)?
6. Is every state in the table above handled, including "read, nothing found" and a refusal?
7. Are server values escaped wherever they reach HTML?
8. Do checkboxes, radios and fields stay white with a dark host theme?
9. Does the tour exist, follow the current views, and avoid the Terms gate?
10. Does the page load anything from outside itself, or carry any sample data?
11. Is anything under 44px that is tapped on a phone? Does the 640px layout work in one column?
12. Is the Revizto logo anywhere on the page?
