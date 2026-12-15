# Components

The markup each component expects. The page already carries every rule; use the classes as written and add your own
classes (with your own prefix) for anything else. Never restyle a class listed here, and never borrow a state class
(`note`, `msg`, `status`, `connmsg`, `live`, `warnb`, `noproj-on`, `cb-noread`, `ro-toggle`, `srcbadge`, `tab-act`) for
something it does not mean: the build refuses them in your markup. The example project uses most of these.

## Views and layout

```html
<!-- one per tab; the id pair must match the tab id in the config -->
<div class="stack tabpanel" id="panel-overview" role="tabpanel" aria-labelledby="tab-overview" hidden>
  <div class="cb-grid">                         <!-- main column + summary rail (rail moves on top under 1024px) -->
    <div class="cb-main"> …cards… </div>
    <aside class="cb-rail" aria-label="Summary"> …rail cards… </aside>
  </div>
</div>
```

Without a rail, put cards straight in the panel: `.stack` spaces them. Two cards side by side: `<div class="g2">`.
Equal tiles: `<div class="grid g4">` (or `g3`, `g2`); fold them in your sheet at 1024px and 640px.

## Card

```html
<section class="card" aria-labelledby="xH">
  <div class="cardhead">
    <div><h2 id="xH">Title</h2><p class="lead">One line on what this shows</p></div>
    <button class="infobtn" type="button" aria-expanded="false" aria-controls="xTip" aria-label="How this is calculated"><span class="ico ico-info" aria-hidden="true"></span></button>
  </div>
  <div class="tip" id="xTip">How the figure is made, in plain words.</div>
  …content…
</section>
```

The info button toggles its tip (wired by the page). Rail cards: `class="card cb-railcard"` with
`<div class="card-hd"><h3>Title</h3><span class="cb-hint">qualifier</span></div>`. A sub-heading inside a card:
`<h3 class="subh">`. An eyebrow above a heading: `<p class="eyebrow">Next</p>` (the accent colour, so use it sparingly).

## Metric tiles

```html
<div class="grid g4">
  <div class="card metric"><span class="lbl">Total</span><span class="val num" id="mTotal">—</span><span class="ex-sub">what it counts</span></div>
</div>
```

Show "—" until read. Put the qualifier under the figure in your own class (as `ex-sub` in the example; not `note`).
For a compact set in a rail, the KPI list: `<div class="kpis"><div class="kpi"><span class="kl">Label</span><span class="kv"><span class="num">12</span> <small>unit</small></span><span class="kd">detail</span></div></div>`.

## Horizontal bars

```html
<div class="cb-hbars">
  <div class="cb-hbar"><span class="nm">Major</span><span class="tr"><i style="width:62%"></i></span><span class="v num">40</span></div>
</div>
```

Your app writes these rows (the views file carries no inline styles); the width is the one inline style it sets, computed and rounded, never from untrusted text.

## Tables

`<div class="scroll"><table class="atable">…</table></div>` for a main table (right-aligned last column and `.num`
cells); `<table class="mini">` for a compact one. Header cells are muted 12px caps by the page.

## Buttons and links

| Markup | Use |
|---|---|
| `<button class="btn primary">` | The one main action of a view (the accent). The context bar's Read button already is one. |
| `<button class="btn">` | Any other action (export, clear, open) |
| `<button class="linkbtn">` | A text action inside copy (teal, underlined) |
| `<div class="seg"><button aria-pressed="true">A</button><button aria-pressed="false">B</button></div>` | A segmented choice; the pressed one is the teal pill. Never wraps: keep labels short. |
| `<div class="chips"><button class="chip" aria-pressed="false">Label <span class="n">12</span></button></div>` | Filter chips; pressed = teal. Report the count in `appFilterCount()` so the tab row shows it. |

## Badges, verdicts and tags

- Verdict chip: `<span class="vchip vchip--ok">On track</span>` (`--ok`, `--warn`, `--err`, `--mut`).
- Small tag: `<span class="tag">text</span>`, `<span class="tag ok">text</span>`.
- The masthead data badge is the page's: set it with `setDataBadge()`.

## Disclosure, doors and checklists (design-standard components)

```html
<details class="ds-disc"><summary><span class="ico ico-caret-right" aria-hidden="true"></span> More detail</summary><div class="ds-disc-body">…</div></details>
```

Door cards (a "start here" choice, one recommended): `<div class="ds-doors"><button class="ds-door rec" type="button"><span class="ds-door-eyebrow">…</span><span class="ds-door-title">…</span><span class="ds-door-body">…</span><span class="ds-door-go">Start</span></button>…</div>`.
Checklist: `<p class="ds-check-progress">3 of 7 done</p><ol class="ds-check"><li class="ds-check-item done"><label><input type="checkbox" checked><span class="ds-check-text">…<span class="ds-check-meta">…</span></span></label></li></ol>`.

## Icons

`icon(name)` returns a decorative icon, `icon(name, "label")` an announced one, `icon(name, true)` its default label.
Names: `check`, `warn`, `info`, `clock`, `none`, `close`, `caret-down`, `caret-right`, `undo`, `redo`, `settings`, and the
clash types `clash-hard`, `clash-clearance`, `clash-tolerance`, `clash-above`, `clash-below`, `clash-self`,
`clash-inside`, `clash-mixed`. Colour follows the text; size 12px. In static markup use
`<span class="ico ico-NAME" aria-hidden="true"></span>`.

## Tooltips

A definition on a dedicated button: `<button class="proof-i" type="button" data-proof-i data-proof-def="What this means">i</button>`.
A supplementary tip on any element: `data-tip="text"` (add `tabindex="0"` on a non-control). Tip text is set as text,
never markup. Replace native `title=` attributes that carry meaning with `data-tip`.

## The status line

Write to it with `connMsg(kind, html)`: `info` (neutral, what to do), `ok` (done, with the count and the project),
`warn` (retrying, partial, nothing found), `err` (failed, with the server's reason). Escape every value with `esc()`.

## What the page draws for you

Masthead, tabs, the MCP Server pill and connection panel, licence and project pickers, the Terms gate, About, the
tour, the footer, white form controls and the scrollbars. You configure them; you do not write them.
