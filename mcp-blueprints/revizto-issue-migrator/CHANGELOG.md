# Changelog

## 1.0.1 — 17 December 2026 (installs on hosts that name connectors)

A fix release. Re-install to pick it up.

- **Installs where Claude names a connector's tools by connector name.** Cowork now lists a connector's tools as
  `mcp__Revizto_Sydney_MCP__list_licenses`, with no connector id anywhere. The install skill stopped there as
  "host not supported", or asked for an id the user cannot see, and the claude.ai build refused every call on such a
  prefix. The skill now installs whatever prefix the session's tool names carry and never asks for an id or uuid; the
  page routes each call by the installed prefix, id-shaped or name-shaped, to the connector's display name. Id-shaped
  prefixes work as before.
- **The Add box keeps a whole connector name** (PR #18 review): `mcp__Revizto_<uuid>__…` is that name, never the uuid
  inside it; a uuid is fished out of free text only when nothing else parses. **On claude.ai the Add box refuses a connector
  the install did not name**, with the re-install remedy, instead of reporting success for a connection it cannot read.
- **The connection panel's Add box takes a connector name** (as Claude lists its tools, or as typed with spaces) as
  well as an id, and no longer says a name won't work.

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
  The build declares exactly two write tools, and its repository gates fail if that changes. The gates also run the
  write boundary of both shipped files against a stub bridge and go red on every authorisation bypass put back into
  them; the claude.ai shim sends each write once, whatever the platform answers, and refuses every other write tool.
- **Checked, not assumed.** A copy counts as migrated only when it was read back and matched, and only then is its
  source issue marked. Each copy carries its own tag (`migrated-from-<source project id>-<source issue id>`) as well as
  the shared one. A create whose answer is lost, or that was under way when the page closed, is looked for by that
  tag and adopted, never sent again blind and never matched to another issue's copy. A step that is refused, paused
  or read back wrong stays retryable; the provenance comment is never sent twice. Issues already copied to the target
  start unticked, whether the target is chosen before or after the search. A run can be paused, stopped and resumed
  on the same connection.
- **Nothing is sent that was withdrawn, nothing is re-sent that may have landed.** Each write is checked again just
  before it leaves, so a write waiting for Revizto's rate limit is not sent once the run is paused, stopped or
  Read-only is switched on (conn-standard 1.2.4, `hooks.writeDispatch`). Only a refusal raised before a write leaves
  counts as never sent; an unreadable answer is checked by tag first. A copy the target does not show is **Not found
  yet** and is never re-created on its own: **Create again** asks first. A read-back without the copy's tags or
  watchers is read again rather than counted. The provenance comment is marked as tried before it is sent, so a
  reload never sends it twice. **Open the report** keeps the run and its checkpoint, and Stop during a step ends
  stopped.
- **Approval waits for a complete picture.** A run can be approved only once the target's workflow, members and
  existing copies are fully read and every value is mapped, checked again when the plan is staged and when it starts.
  A duplicate check cut short blocks approval. Nothing that cannot be repeated (a create, the provenance comment, the
  source issue's comment) is sent unless the run's progress was saved first; if the browser cannot save it, the run
  pauses. A run that still tracks unconfirmed creates blocks a new plan; **Done** on it asks first and unticks those
  issues. A run cannot be dismissed while it is still waiting on Revizto. A failed search stays visible and is never
  shown as an empty result.
- **Recovery follows the connection.** Each connection's saved run is looked for when the page opens and whenever the
  connection changes, and one waiting blocks a new plan. The duplicate check of a target is kept only if the same
  target is still chosen when it finishes. Comments are sent in calls of their own and are sent again only when
  Revizto refused that call outright; an unclear answer leaves a note to check instead. Issue numbers past the safe
  integer range are refused.
- **One tab at a time.** A run executes only in the tab that holds its connection's lease, starting from the progress
  saved there; another tab says so and cannot rewrite or discard that run's checkpoint. A closed tab frees the lease
  within a minute. A duplicate check that outlives a change of source is dropped too.
- **The target is the record.** Before every create the target is asked for the issue's own copy tag (one copy is
  adopted, several are flagged, none is created); each comment carries a `Copy ref:` line and is written only when
  the issue's comments do not already show it. Anything whose outcome is unknown is never re-sent on its own:
  **Create again** and **Send again** are the person's decision. Creates and comments sent from this browser are
  remembered per connection and target across runs, Done and Discard. Adds the read tool `list_issue_comments`.
- **One person at a time per target, and duplicates are found.** Revizto has no create-if-absent, so two runs at the
  same moment can both create a copy. Every run ends with a count of each issue's copies in the target (and **Check
  for duplicates** repeats it); an issue with more than one is flagged, never counted as migrated. A flag clears only
  to what the target then holds: the run's own copy, another copy to read back and adopt, or none (**Not found yet**).
  Stop during a check ends the run as stopped. A comment counts as written only on Revizto's explicit confirmation
  (otherwise the issue's comments are read), and an issue that moves to another copy has that copy's comments checked
  and, if needed, its own provenance comment written. A failed search lists nothing, partial or old, and a search's summary describes what it searched. The source project is always the connection layer's own selection, never a picker that has not caught up with it (unticking Include archived can no longer leave a hidden project as the source). A source project restored on reopening is read as if chosen; the target picker is usable again once a run is put away; a run stopped during its last check is put away by Done when every issue is settled; and a tag of any name (`constructor` included) is counted by the duplicate check. A run with a flagged issue is kept and reopened until it is settled;
  Done checks first and asks. A record of what was sent is cleared only when it is seen in Revizto, never by age. The
  approval dialog says so.
- **Independent QA before release.** A tab sends and saves only while it holds the connection's lease, and never
  re-takes a lease it lost. Saved progress carries a revision: a tab saves only over the revision it last wrote or
  loaded, so a stale tab can neither overwrite newer progress nor remove another tab's run, and a run executes only
  from its saved progress, never from a tab's memory. Check and retry and Create again are applied after that reload.
  The target's copies are read again when a plan is staged, and an issue with two copies found counts as copied. The
  source issue's tags are read again just before it is tagged, so tags added meanwhile are kept. Dates that were half
  typed or do not exist stop the search, and the search ends on a short page rather than trusting the count.
- **Filters are never widened.** If a server refuses one of the search filters, the search stops and says so; it is
  never re-sent without the filter (conn-standard 1.2.3, `CONN_HOST.meaningArgs`).
- **Every region, one connection per run.** Source and target are read and written through the same Revizto MCP
  connection; a run never continues on another connection.
- **Project list.** A target on another licence shows the same unreadable-project and check-limit notes as the
  source picker. Re-check all reads the selected licence's projects again after its sweep, as the other
  Project Intelligence items do.
- **Revizto design language.** Built on the Revizto design standard: a four-step flow (Select issues, Map fields,
  Review and run, Report), multi-select filters, light only, with white form controls in any host theme.
- **Repository Terms 2.0 and the Apache License 2.0.** The Terms gate shows the Revizto Open-Source Repository Terms in
  full, word for word, before anything is read on each connection (Terms version 2.0).
- **Installs with Claude's Artifact tool** (claude.ai artifact). The claude.ai build is derived by
  `tools/claudeai/port.mjs` from the release file beside it.
- **The report CSV is written verbatim.** Formula-looking cells are not neutralised, so open it in a spreadsheet
  application with care.
