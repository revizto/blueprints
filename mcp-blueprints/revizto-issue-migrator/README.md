# Revizto Project Intelligence Issue Migrator

Issue migration for Revizto, delivered as a Claude artifact.

Choose the issues to move with the Issues API's own filters — numbers, title, status, type, priority, people, stamp,
tags, level, zone, kind and dates — map their statuses, types and people into another project, and copy them there.
Each copy carries its title, people, priority, deadline, tags, status, type and watchers, and a comment recording the
source issue; every copy is read back and checked before it counts as migrated.

It reads and writes through the Revizto MCP connector, source and target on the same connection. It **opens
read-only every session**: nothing is written until you switch Read-only off, review the run and sign it off with your
name and a reason. It ships no sample data: everything it shows comes from a live read of your own projects.

**Status:** `v1.0.0`. Version history in [CHANGELOG.md](CHANGELOG.md).

> ### Upgrading? Re-run the install skill.
>
> Updating the plugin does **not** update an artifact you have already deployed — the artifact still
> contains the code it was built from. Re-run the `project-intelligence-issue-migrator` skill (Step 5).

---

# Install

Five steps, per-user, **no Claude admin required**. Step 2 is required: the Issue Migrator reads and writes through the Revizto MCP connector.

### Prerequisites

- **Claude with artifacts switched on.** The Issue Migrator installs as an artifact. Artifacts need **Settings →
  Capabilities → "Create and edit files"** (on Team and Enterprise an owner sets it).
- **A Revizto licence the MCP Server accepts.** Three things must all be true: the
  Revizto MCP Server app is activated on the organisation account, your licence role is Administrator or
  Owner, and that account is authorised for your connector.
- **Access to both projects.** You read issues in the source project and create and edit issues in the
  target project with your own Revizto permissions. Revizto refuses a write you are not allowed to make, and the
  report shows it against that issue.
- **(Team/Enterprise only)** your Claude admin allows the Revizto MCP connector domain(s) under
  **Admin settings → Capabilities**.

### Step 1 — Check how your Claude creates artifacts

Most Claude accounts now create artifacts with Claude's built-in **Artifact** tool, and the install skills
use it, and the Issue Migrator needs it. Nothing to do in this step.

**Only if your organisation still uses Cowork live artifacts** (organisations on customer-managed encryption
keys, zero data retention or a HIPAA-ready setup): the Issue Migrator does not install that way. A live artifact can
use only the Revizto tools its install skill has already called, and calling the Issue Migrator's write tools at
install would write to your project. It needs Claude's **Artifact** tool.

### Step 2 — Connect the Revizto MCP connector (required)

Add the **Revizto MCP** connector for your region as a custom connector under **Plugins → Connectors** (**Customize → Connectors** on older layouts) →
**Add** → **Add custom connector**,
then sign in with your Revizto account and approve the tool access it requests. One connector per region.
If your organisation manages your Claude account, an owner must add the connector once from
**Organization settings → Connectors** before members can add it.

| Field | Value |
|---|---|
| Type / transport | Streamable HTTP (remote MCP server) |
| URL | `https://api.<region>.revizto.com/mcp` |
| Sign-in method | OAuth → **Your own OAuth client** |
| OAuth Client ID | `revizto-mcp` |
| OAuth Client Secret | leave blank |

Regions: `virginia` (North America), `canada`, `ireland` (Europe), `london` (UK), `frankfurt` (UAE,
hosted in Germany), `saopaulo` (South America), `singapore` (SE Asia), `sydney` (ANZ), `tokyo` (Japan),
`ksa` (KSA Premium), `zurich` (Switzerland).

> **If you belong to several Revizto organisation accounts**, one connector sign-in authorises only the
> accounts covered by that sign-in. Authorise the rest from Revizto Workspace → your profile → **Active
> sessions → API**.

If you already added this connector for another Revizto plugin, the same connector serves this one — do not
add a second one.

### Step 3 — Install the plugin

**Add the marketplace by URL.** In Claude's sidebar open **Plugins** (named **Customize** until your account gets the new Plugins page) →
**Add** → **Add marketplace** → enter `revizto/blueprints`. If the dialog offers **Sync automatically**, turn it
off. Older Cowork layouts: **Directory → Plugins → Personal → +**, then **Sync**.
Then install **revizto-project-intelligence-issue-migrator**.

The install detail should list **1 skill** at version **1.0.0**.

> **Upgrading?** Remove the old entry before installing the new one, or Claude keeps serving the cached
> version.

### Step 4 — Enable the plugin's skill 🔴

**Check the plugin's skill is switched on** — it can arrive switched off. Open the plugin under **Plugins**
(or **Customize → Skills**; **Directory → Skills** on older layouts) and switch on
**`project-intelligence-issue-migrator`** — this is the install action. Confirm with *"list your available skills"* before continuing.

### Step 5 — Open the Issue Migrator

In a Claude task, say:

> Open the Revizto Project Intelligence Issue Migrator — follow the `project-intelligence-issue-migrator` skill.

It copies the bundled file, checks it against its manifest and publishes it as an artifact. It makes no Revizto calls: the artifact asks you to allow its Revizto tools — the read tools and the two write tools, `create_issue` and `update_issues` — the first time it needs them.

If Claude starts *designing* one instead, the skill is not enabled — go back to Step 4.

### Verify

- The Issue Migrator opens on **Select issues**, with the source and target pickers at the top. Without a connector
  it says it cannot reach one and shows nothing: it ships no sample data.
- **Live data:** if the Connections panel opens, choose your Revizto connector. The **Terms** gate then opens,
  before anything is read. Accept it and allow the Revizto tools when the artifact asks; then choose the source and
  target projects and press **Find issues**.
- **Read-only** shows on, and **Review and run** says nothing can be written until you switch it off.
- The footer reads **build … · Issue Migrator 1.0.0**, and **About** reads **Version 1.0.0**.

### Troubleshooting

| Symptom | Fix |
|---|---|
| "This viewer cannot run the Revizto connectors for this page" | The request to allow the Revizto tools was declined, or the connector is not connected for you. Allow them from the artifact's Permissions menu, or reconnect (Step 2). |
| "This Revizto MCP connection is no longer registered" | The connector was renamed, re-added or rebuilt since the install, or the install did not record its name. Re-run the skill (Step 5). |
| "Read-only is on, so nothing can be written" | Expected: the Issue Migrator opens read-only every session. On **Review and run**, press **Switch Read-only off**, then **Review and approve…** to sign the run off. |
| A status, type or person is unmatched on **Map fields** | The target has no status or type with that id or name, or no member with that e-mail. Choose a home for it in the map; a run cannot be approved while a gap remains. |
| An issue's outcome is **Not confirmed yet** | Revizto's answer to its create was lost, so the copy may or may not exist. It is never sent again blind: use **Check and retry** in the run panel. The Issue Migrator looks for the copy by its own tag (`migrated-from-<source project id>-<source issue id>`) and adopts it if it is there; it never takes over another issue's copy. |
| **Review and approve…** stays off with "Reading the target project…" or "The duplicate check of the target is not complete" | Approval waits until the target's workflow, members and existing copies are all read and every value is mapped. If the target holds more copies from this source than the check reads, approval stays blocked so nothing is copied twice: use a new target project. |
| **Review and approve…** stays off with "The last run has issues with more than one copy in the target" | Delete the extra copies in Revizto and press **Check for duplicates**, or **Done** to stop tracking them (it asks first). |
| **Review and approve…** stays off with "The last run still has issues to check" | An earlier run has creates Revizto has not confirmed. Use **Check and retry** or **Create again** in the run panel, or **Done** to stop tracking them: those issues are unticked, so a new run cannot copy them again blind. |
| **Review and approve…** stays off with "An interrupted run on this connection is waiting" | This connection has a run that was interrupted, saved on this device. Use **Continue** or **Discard** in the banner; switching to the connection shows the banner too. |
| "This run is open in another tab or window" | One tab at a time runs a connection's migration. Pause or close it in the other tab, then **Resume** here; a closed tab frees it within a minute. The run continues from the progress saved there. |
| "This run was changed or closed in another tab or window" | Another tab moved the run on, or finished and closed it. Nothing was written from this tab. **Resume** loads the latest saved progress; if the run was closed elsewhere, use **Done** here. |
| "Created from is not a complete date" (or "not a date that exists") | A date field was half typed, or names a day that does not exist. Fix or clear it; the search never runs with a date it could not read. |
| "Issue numbers not understood" | A number or range was not read: ranges are at most 500 wide, and numbers beyond 9,007,199,254,740,991 are refused. |
| "This browser could not save the run's progress" | The run pauses before sending anything it could not record, so a reload can never send it twice. Allow site data for claude.ai or free some storage, then **Resume**. |
| An issue's outcome is **Not found yet** | A create for it was sent before (in this run or an earlier one on this browser) and the target does not show the copy yet. It may still be on its way (a Revizto prompt can be approved late), so it is never created again on its own. **Check and retry** looks again. If the target has no copy, **Create again** asks you to confirm and looks once more before sending. |
| "Revizto did not confirm the provenance comment" (or the source issue's comment) | The comment may still arrive. **Check and retry** reads the issue's comments; if it has no `Copy ref:` comment, **Send again** writes it, after you confirm. |
| An issue's outcome is **Check by hand** with "copies of this issue are in the target" | Two runs created it at the same moment (another person, another browser), or a create arrived late. Keep one copy and delete the others in Revizto. **Check for duplicates** in the run panel looks again at any time; if the copy you kept is not this run's, **Check and retry** then adopts it. |
| An issue's outcome is **Not finished** | Its copy exists, but a later step (status, type and watchers, the read-back, or the source issue's comment and tag) was refused, paused, read back incomplete or did not match. It is not counted as migrated, and its source is not marked. **Check and retry** in the run panel picks it up from that step; the provenance comment is never sent twice. |
| The artifact was closed during a run | Reopen it on the same connection: it offers to resume the run where it stopped. A create that may have reached Revizto before the page closed is looked for by its tag first, never sent again blind, and a provenance comment or source-issue comment that was being sent is never sent again (the issue finishes with a note to check it). |
| Some projects are listed as unreadable, or the picker says not every project could be checked | The Revizto MCP server's own format check refuses part of its data for those projects. Nothing is wrong with your account, licence or connector, and the projects that are listed read normally. **Re-check all** in the connections panel asks the server again. |
| A licence sits under **Not readable via the MCP Server** | Read the reason beside it. A role problem needs Administrator or Owner on that licence. "This Revizto account isn’t authorised for MCP yet" is fixed in Revizto Workspace → your profile → **Active sessions → API** (Step 2). A licence on another region needs that region's connector. |
| Asking Claude to open it does nothing, or it starts **designing** one | The `project-intelligence-issue-migrator` skill is not enabled (Step 4). It should copy a file, never author one. |
| The install skill stops with "manifest.json is unfilled" or "does not match the manifest" | The package is incomplete or was altered. Remove the plugin, re-sync the marketplace and install again. Do not deploy the file by hand. |
| Marketplace add fails: `github_repo_not_accessible`, or a prompt about the Claude GitHub App | "Sync automatically" was left **on**. Remove the entry and re-add with it off (Step 3). |
| Adding the marketplace says it needs **admin** | You are on the **Organization** tab. Use **Personal** — per-user, no admin. |

---

# Reference

## The views

| View | What it does |
|---|---|
| Select issues | Source and target projects on one connection, the Issues API's own filters with Revizto's exact count, and the issues to copy. Issues already copied to the target start unticked. |
| Map fields | Statuses and types matched by id, then by name; people by e-mail against the target's members; you choose a home for anything that does not match. |
| Review and run | What the run will write, what happens to the source issues (left untouched, or a comment and a tag), Read-only and the sign-off; then the run, which can be paused, stopped and resumed. |
| Report | Every issue's outcome, checked against Revizto's own answer; downloads as CSV. |

## How copies and comments are never doubled

The target project is the record. Before every create, the Issue Migrator looks in the target for the issue's own copy
tag (`migrated-from-<source project id>-<source issue id>`): one copy is adopted, several are flagged for you, none is
created. Each comment it writes starts with a `Copy ref:` line, and it reads the issue's comments before writing one,
so a comment that already landed is never written again. Anything Revizto did not confirm is never sent again on its
own, however long it takes to arrive: it is looked for, and **Create again** or **Send again** is your decision, which
a later duplicate check cancels. Progress saved in your browser lets a run resume; it is not what prevents duplicates.

**One person at a time per target.** Revizto cannot create an issue only if it is absent, so two people (or two
browsers) starting the same migration at the same moment can both create a copy. The Issue Migrator cannot prevent
that, but it finds it: when a run finishes or is stopped, when you press **Done** or **Discard**, when the page reopens
a finished run, and whenever you press **Check for duplicates** (in the run panel) or **Check now** (on the Report), it counts the
copies of each issue in the target and flags any issue with more than one. A flagged issue is never counted as
migrated. Once you delete the extra copies and check again, the flag clears to what the target now holds: if the
copy left is the run's own, the issue is migrated again; if it is another copy, the issue waits as **Not confirmed
yet** until **Check and retry** reads that copy back and adopts it; if none is left, it is **Not found yet** and
**Create again** makes one. A run with a flagged issue stays in the run panel, saved, across every reopen, and a new
run waits until it is settled; **Done** checks first and asks before it stops tracking a flagged issue. The run panel, the Report and its CSV
show when the run was last checked; a check that could not read the target, or that is older than the run's last
change, says **Not checked for duplicates**, never "clean".

## Your data

- **Writes only what you sign off.** The Issue Migrator opens read-only every session. A run is sent only after
  you switch Read-only off, review it and approve it with your name and a reason; its writes pass a single-use gate,
  so an approval covers that run and nothing after it. It writes to the target project with `create_issue` and
  `update_issues`, and to the source project only if you choose **Add a comment and a tag** — never a status change,
  never a delete.
- **Every copy is checked.** An issue counts as migrated only when its new copy was read back and matched. A create
  whose answer was lost, or that was under way when the page closed, is never sent again blind: it is looked for by
  the copy's own tag (`migrated-from-<source project id>-<source issue id>`). Every copy also carries the shared tag
  `migrated-from-<source project id>`. A step that fails stays retryable; the source issue is marked only after its
  copy matched.
- **What is not carried.** Comments and attachments are not replayed, and the Issues API cannot set viewpoint,
  position, markup, snapshot, sheet placement, clash link or visibility. The comment on each copy names the source
  issue, links to it and lists these gaps.
- **Stays on this device.** Nothing is uploaded. Search results are held in memory only. A run in progress and the
  name you sign with are kept in your browser's storage for this artifact, per connection, so a run can resume.
  Terms acceptance is recorded on this device, per connection, before anything is read.
- Tools declared at install, per connector: read from `skills/project-intelligence-issue-migrator/assets/manifest.json`
  → `tools.read` and `tools.write`. The writes are exactly `create_issue` and `update_issues`; the install never
  calls them.
- **The report it writes is written verbatim.** The migration report CSV keeps every cell exactly as Revizto and the run had it: a cell that begins with `=`, `+`, `-` or `@` is not neutralised. Open it in a spreadsheet application with care — it may read such a cell as a formula.

## Plugin layout

This plugin lives in `mcp-blueprints/revizto-issue-migrator/` of the [Revizto Blueprints](../../README.md) repository.

```
.claude-plugin/plugin.json             plugin manifest
skills/
  project-intelligence-issue-migrator/ install action
    assets/issue-migrator.html         the Issue Migrator (single self-contained file) — the source of the port; not installed
    assets/issue-migrator-claudeai.html the same release for Claude's Artifact tool, derived by tools/claudeai/port.mjs
    assets/manifest.json               size, checksums, version, tools — written by tools/build.mjs
tools/build.mjs                        writes and checks the manifest from the asset (--check in CI)
tools/verify.mjs                       repository gates (asset, public-safe, declared tools, write boundary, version, licence; --selftest)
tools/write-boundary.mjs               the write-boundary probe and its bypasses (run by verify.mjs and write-gate.test.mjs)
tools/write-gate.test.mjs              the same probe, listed check by check for both shipped files
CHANGELOG.md · CONNECTORS.md · SKILLS-MANIFEST.md · LICENSE · NOTICE · TERMS.md · OFL.txt
```

## How it's tested

CI runs this folder's repository gates on every push: `tools/build.mjs --check` (the manifest describes the
asset), `tools/verify.mjs --selftest` then `tools/verify.mjs` (asset, public-safe, declared-tools, version and licence
gates, each proven able to fail; the declared-tools gate requires the reads plus exactly `create_issue` and
`update_issues`, and the write-boundary gates run each shipped file's write boundary rather than look for patterns in
it, and must go red on each of thirteen authorisation bypasses put back into the file, among them the write-gate hook
replaced with `return true` and the core's read-only floor skipped), `tools/write-gate.test.mjs`
(the same probe, check by check: the write boundary cut from both shipped files and run against a stub bridge: nothing reaches Revizto with
Read-only on, without an approved run, with a used ticket, on another connection, from a paused run, for an
undeclared write or outside the run's projects, or when the run is paused or Read-only comes on while a write waits
to be sent; each bypass is put back and must turn a check red), the claude.ai
port's own checks (`tools/claudeai/port.mjs --selftest` and `--check`, and `tools/claudeai/shim.test.mjs` for the
connector shim, which forwards `create_issue` and `update_issues` once each, also when the platform times out,
rate-limits, refuses or the viewer declines consent, refuses all 32 undeclared write tools on the Revizto surface and
any write on a connector the install did not name, and goes red on six shim defects put back into it),
`tools/claudeai/install-helper.test.py` for the install skill's connector helper, and
`tools/projects/list-projects.test.mjs`, which runs this page's own project-list read against a scripted server that
refuses data the way the Revizto MCP server can, each check proven to fail on its defect.

The behavioural suite runs before each release in the source project the asset is built from. It drives the built
page against an in-memory Revizto holding placeholder projects: no call before the Terms, the source and target
reads, the filters as sent (and a refused filter stopping the search), mapping and its gaps, read-only and the write
gate, the sign-off, a run with a lost create (adopted, never sent again), a page closed mid-create, two issues with
the same title, a pause mid-create, refused and mismatched updates, a target chosen after the search, the target
licence's unreadable-project notes, what reaches each project, the source-issue option and the report. Every check is re-run
against mutants that must turn it red. The write path was also run against a live Revizto project before release. The
suite needs that project's fixtures, so it is not part of this repository.

## Licence and terms

This item is licensed under the [Apache License, Version 2.0](LICENSE), except for Revizto's names, logos,
trademarks, service marks and other brand assets (the Excluded Materials, Section 5 of the Terms) and the
third-party components listed in [NOTICE](NOTICE), which keep their own licences. Its use is subject to the
[Revizto Open-Source Repository Terms and Conditions, Version 2.0 — 13 November 2026](TERMS.md).

The Issue Migrator embeds the Geist and Geist Mono typefaces (Copyright 2024 The Geist Project Authors), used
under the SIL Open Font License 1.1 — see [OFL.txt](OFL.txt).
