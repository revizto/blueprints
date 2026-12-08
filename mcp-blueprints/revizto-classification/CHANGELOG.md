# Changelog

## 1.0.0 — 7 December 2026 (first release in Revizto Blueprints)

- **Classification for Revizto, with no classification text shipped.** Bring your own `code,title` list as a CSV —
  MasterFormat from your licensed edition, or Uniclass 2015, free to download from NBS (its Title column is found by
  its header). With a MasterFormat list, recommended section numbers (numbers only) fill in for each Revit category;
  with a Uniclass 2015 list you choose the codes. A code that is not in your list is shown as "not in your list" and never
  exported. No codes and no sample objects ship.
- **Code lists are read by their header.** A column headed Title supplies the titles wherever it sits (earlier
  builds took the second column, so a `Code,Level,Title` file read Level as its title); a file whose rows stop short
  of its Title column is refused, and a row with more cells than the header is read only when its extra cells are
  unheaded columns after the named ones; a row whose cells would shift the named columns (as a title holding an
  unquoted comma does) is skipped and named by its line. The app reads MasterFormat and Uniclass 2015; lists in
  recognisable OmniClass or Uniformat forms (such as 23-13 11 11 or B2010) are refused by name.
- **Two sources.** A Revizto *Export object properties to CSV* file (recommended; its Revizto ID cells round-trip
  exactly) or a live read through the Revizto MCP connector (optional, read-only).
- **Export for Revizto's custom property import.** One row per mapped object keyed on Revizto ID, with properties
  written as `group→property` (by default Classification → Classification Code and Classification Title; `{group}` adds
  the MasterFormat division or the Uniclass table and group). IDs from a live read are marked as not yet proven for
  import.
- **Revizto design language.** Built on the Revizto design standard: a context bar with the source, facts and a pulse
  chip; Source, Codes, Map and Export tabs that carry their step state; a summary rail on Map; light only, with white
  form controls in any host theme.
- **Files come in by drag and drop only**, one zone per file; a file dropped anywhere else is refused out loud.
- **Map**: every type of a category can be edited — a filter finds a family or type, and Show more reveals types past
  the first 300. A rule that can never match (every word is caught first by an earlier rule) says so and names the
  rules that take its types.
- **Live reads are read-only by construction**: the read-only floor is on, so only the six declared read tools can be
  sent. A read keeps the scene, model and limit it started with. Re-check all reloads the licence's project list.
- **Repository Terms 2.0 and the Apache License 2.0.** The Terms gate shows the Revizto Open-Source Repository Terms in
  full, word for word, before the first file or live read (Terms version 2.0).
- **Installs with Claude's Artifact tool** or Cowork's `create_artifact`, from the same release.
- **CSV files are written verbatim** (data for Revizto, not for a spreadsheet application).
