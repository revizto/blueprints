# Changelog

## 1.0.0 — 11 December 2026 (first release in Revizto Blueprints)

- **Issue migration between Revizto projects.** Finds issues in a source project with the Issues API's own filters
  (issue numbers, title, status, type, priority, assignee, reporter, stamp, tags, level, zone, kind and dates), with
  Revizto's exact count; maps statuses and types (by id, then by name) and people (by e-mail against the target's
  members) into a target project on the same connection, and asks you to resolve anything that does not match; then
  copies each selected issue: title, assignee, reporter, priority, deadline and tags with `create_issue`, then status,
  type and watchers with `update_issues`, with a comment on each copy naming the source issue. Comments and
  attachments are not replayed; what the Issues API cannot carry is listed in that comment.
- **Source issues: your choice.** Leave them untouched, or add a "Migrated to …" comment and a tag. Their status is
  never changed.
- **Read-only until you sign off.** Opens read-only every session. A run is sent only after Read-only is switched off
  and the run is approved with a name and a reason; its writes pass a single-use gate that closes when the run ends.
  The build declares exactly two write tools, and its repository gates fail if that changes.
- **Checked, not assumed.** A copy counts as migrated only when it was read back and matched. A create whose answer is
  lost is looked for by the tag every copy carries and adopted, never sent again blind. Issues already copied to the
  target start unticked on the next search. A run can be paused, stopped and resumed on the same connection.
- **Every region, one connection per run.** Source and target are read and written through the same Revizto MCP
  connection; a run never continues on another connection.
- **Project list.** Re-check all reads the selected licence's projects again after its sweep, as the other
  Project Intelligence items do.
- **Revizto design language.** Built on the Revizto design standard: a four-step flow (Select issues, Map fields,
  Review and run, Report), multi-select filters, light only, with white form controls in any host theme.
- **Repository Terms 2.0 and the Apache License 2.0.** The Terms gate shows the Revizto Open-Source Repository Terms in
  full, word for word, before anything is read on each connection (Terms version 2.0).
- **Installs with Claude's Artifact tool** (claude.ai artifact). The claude.ai build is derived by
  `tools/claudeai/port.mjs` from the release file beside it.
- **The report CSV is written verbatim.** Formula-looking cells are not neutralised, so open it in a spreadsheet
  application with care.
