# Your brand in a Blueprint

A customer Blueprint keeps the Revizto design language (layout, components, type, spacing, states and the connection
model) and carries the organisation's own identity in three places: its **name**, its **logo** and one **accent
colour**. That split is deliberate: the language is what makes the page easy to read and consistent with the
Blueprints your users already know; the identity says whose tool it is.

## What changes, and what does not

| Yours | Stays as designed |
|---|---|
| Organisation name (masthead, footer, copyright, Terms) | Paper ground, white cards, hairlines, ink and muted text |
| Page title, optional title word and subtitle | Teal for selection, focus, links and "ok" |
| Logo (masthead; footer on a white plate) | Warning and error colours (they mean the same thing on every Blueprint) |
| Accent: the main action, eyebrows, the title word, the tour icon | The concrete footer, data ramps, Geist type, sizes and spacing |
| Your terms text | The Terms gate, tour, About and connection panel themselves |

Why only one colour: states must keep their meaning across every Blueprint, data colours are tuned for colour-blind
separation, and the page must read as part of the family. A second brand colour would compete with the teal
selection and the warning and error colours.

## The accent: rules the build enforces

- It must reach **4.5:1 against white and against paper** (the button carries white text; eyebrows are small text on
  white). A lighter brand colour is darkened in 1% lightness steps, same hue, until it passes. The report shows the
  given and the used values and both ratios; tell the user in one line.
- A colour close to the warning (`#C2410C`), error (`#B42318`) or teal (`#009999`) colours is reported as a warning: a
  red or orange main action can read as an alarm, a teal one as a selected control. It is allowed, because many brands
  are red; say what the risk is and let the user decide.
- The build writes the slot as `--red`, `--red-dark` and `--red-tint` (the token names the parts already use).
  Nothing else in the token sheet can be redeclared; the build refuses it.

Run it on its own to show the user before building:

```bash
python3 "$SK/scripts/brand.py" --accent "#0A5BD3"
```

## Taking the brand from a website

When the user gives a link to their organisation's website:

1. **Read the page** with WebFetch. Ask for literal colour values only, with where each appears: the
   `<meta name="theme-color">` value; CSS custom properties whose names suggest brand, primary or accent; the
   background colour of the main buttons and links; the header and footer colours. Also ask for the address of the
   site logo image and of the main stylesheet.
2. **Read the main stylesheet** too, if the page names one and WebFetch can reach it, for the same properties.
3. **Keep only values that are written in the source** (hex, `rgb()`, `hsl()`), convert them to hex, and list each
   with where it was found. Never infer a colour from a description, a screenshot you cannot see, or memory of the
   brand. If the site yields nothing usable, say so and ask the user for the colour.
4. **Ask the user to pick** the accent (AskUserQuestion with up to four candidates, each labelled with its hex and
   source). Show the contrast result for each from `brand.py`.
5. **Logo: ask for the file.** The official logo from the user (SVG preferred, or PNG) is the reliable source. A logo
   taken from the website is used only if the user confirms the organisation owns it and may use it here, and only if
   the file itself can be fetched in this session; if it cannot, ask for the file. Never use a logo from a third-party
   site, a search result, or a client's or partner's site.
6. **Fonts are not taken.** The page embeds Geist under its open licence; web fonts on a site are usually licensed for
   that site only. Say so if the user asks.

Record what you used in the config (`accent`, `logo`, `logoAlt`) and tell the user where each came from.

## The logo file: what the build accepts

PNG, JPEG, WebP or SVG; at most 256 KB; at most 8 times as wide as it is high (the masthead slot is 28px high); a
raster between 16px and 2000px a side. An SVG must be plain vector drawing: no scripts, event attributes, embedded
images, external references, animation, DOCTYPE or entities, and a limited number of `<use>` elements. If an SVG is
refused, export it as plain SVG or PNG. The file must sit in the config's folder or a folder within it.

The masthead shows the logo at 28px high; the footer shows it on a white plate so a dark logo stays visible on the
concrete footer. Without a logo, the organisation's name is set in text.

## Revizto's name and marks

The Revizto logo is not available for customer-built pages and there is no setting for it: Revizto names, logos and
other brand assets are Excluded Materials under the repository's TERMS.md. The build refuses the Revizto logo images,
an SVG or alt text that names Revizto as the logo, an organisation or page title that is just "Revizto", and any
`reviztoLogo` key. The page names Revizto only where it must (the Revizto MCP Server terms, the connection labels) and,
if the user turns it on, in a plain "Built on Revizto" text pill in the footer. Read the Terms before publishing a page
anywhere public.
