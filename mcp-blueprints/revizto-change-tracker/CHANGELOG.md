# Changelog

## 1.0.0 — 7 December 2026 (first release in Revizto Blueprints)

- **Compare two Revizto exports.** Drop an earlier and a later *Export object properties to CSV* file of the same
  project: elements are matched on Model Id and Revizto Id and shown as New, Removed, Modified or Unchanged, by
  category, with every changed parameter. Every parameter present in both exports is compared, geometry and type Id
  and Name included, so a change to any of them makes the element Modified.
- **How values compare.** A column whose header carries a unit (mm, m, m², m³, ft, deg …) compares as a number, within
  that unit's tolerance; every other column compares as text, exactly as written, so `01` to `1` or `A` to ` A` in a
  Mark is a change. Tick **Ignore spaces at the start and end of text values** on Compare to treat `A` and ` A` as the
  same. A value present in one export and empty in the other is a data gap, shown with what it was or became and not
  counted as a change; that holds when a whole column is filled in one export and empty in the other, too.
- **Write the changes back.** The write-back CSV is the later export with every column unchanged, plus the change flag
  and a version label, for Revizto's custom property import; a changes CSV lists every change.
- **Offline, no connector.** It reads no connector and makes no Revizto call.
- **Revizto design language.** Built on the Revizto design standard and the Blueprint shell: light only, with white
  form controls in any host theme.
- **Files come in by drag and drop only**, one zone per export; a file dropped anywhere else is refused out loud.
- **Repository Terms 2.0 and the Apache License 2.0.** The Terms gate shows the Revizto Open-Source Repository Terms in
  full, word for word, when the first file is dropped (Terms version 2.0); the file is read only once you accept.
- **Installs with Claude's Artifact tool** or Cowork's `create_artifact`, from the same release.
- **CSV files are written verbatim** (data for Revizto, not for a spreadsheet application).
