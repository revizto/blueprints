# Connection UX: how a Blueprint reaches Revizto

Every Blueprint reads Revizto through the Revizto MCP Server, with the same connection layer, so a user who knows one
Blueprint knows them all. The starter carries that layer unchanged; you configure it and call it. This file explains
what the user sees, what the layer guarantees, and what your code must do to keep those guarantees.

## What the user sees

1. **MCP Server.** A pill beside the tabs names the connection the page reads from (one Revizto region per Claude
   connector). With none chosen, the connection panel opens and lists every configured connector with its state:
   not checked yet, ready, needs sign-in, no organisation account available, no longer registered, and so on. The
   page never picks a server silently; when it has to choose, it says so.
2. **Terms gate.** Before anything is sent to a connection, the Terms gate opens: your terms, then notes on what the
   page reads, what it cannot do and where data stays. The user types their name and ticks the box. Acceptance is
   recorded on the device, per connection and per terms version: a new connection, or new terms, asks again.
3. **Licence, then project.** The pickers list only licences the user can actually read (verified by a real call,
   not guessed from a role) and show blocked ones greyed with the reason. Projects are paged in full; archived
   projects are hidden behind "Include archived".
4. **The main action.** Enabled once a project is chosen. Your `appRead()` runs; the badge says "Reading…", then
   "Live project data", or the status line explains why not.
5. **Changing anything clears everything below it.** A new connection clears licence, project and figures; a new
   project clears figures (your `appReset()` runs). Nothing from one project is ever shown under another.

## What the layer guarantees (and your code must not undo)

| Guarantee | What it means for your code |
|---|---|
| Consent gates the wire | `callOn()` refuses before sending if the Terms are not accepted for that connection. Never call the bridge or the capability directly. |
| Declared tools only | `callOn()` refuses a tool that is not declared, and any tool whose name is a write, before sending. Declare every tool in the config's `tools`. |
| Declared arguments only | Revizto tools refuse unknown arguments. Each tool's argument list in the config is enforced at the door; an argument not listed is stripped loudly. An argument that is listed and refused by the server fails the read with the server's words; it is never dropped and retried. Copy names from the tool's schema. |
| Only a real refusal is remembered | A timeout, a rate limit or a network failure is "did not answer", not "refused": it is retried and never stored as the connector's state. |
| Rate limits are paced | Calls are queued and retried with back-off. Reads are retried; writes would never be (there are none here). Do not add your own retry loop around `callOn()`. |
| Errors are quoted, not interpreted | `classifyFailure(e)` gives a title and detail built from the page's own refusal or the server's own words, and the remedies that fit. Show them as given. |
| Pagination is complete | The project list is read page by page until a short page. If your tool pages (cursor or page/limit), read to the end or say exactly what was cut ("first 1,000 of 4,212"). |
| No capability table is assumed | What a connector can do is found out at run time. Do not hard-code that a region has a tool; handle "unknown tool" with a clear message. |

## Your read, step by step (the pattern in the example)

```js
async function appRead() {
  const myConn = S.conn.prefix, prj = currentProject(); if (!prj) return;
  const seq = ++READ_SEQ;
  const abort = () => seq !== READ_SEQ || S.conn.prefix !== myConn || (currentProject() || {}).uuid !== prj.uuid;
  appReset(); setDataBadge("reading"); connMsg("info", "Reading <b>" + esc(prj.title) + "</b>…");
  try {
    const res = await callOn(myConn, "get_issue_stats", {projectUuid: prj.uuid, groupBy: ["statusCategory"]}, {timeout: 60000});
    if (abort()) return;                                   // the user moved on: drop this answer
    if (!res || !Array.isArray(res.groups)) throw shapeErr("get_issue_stats", "groups", res);   // shape changed: say so
    …store, then render…
    setDataBadge("live"); showAnalytics(true); connMsg("ok", "Read <b>…</b> in <b>" + esc(prj.title) + "</b>.");
  } catch (e) {
    if (abort()) return;
    const k = classifyFailure(e);
    connMsg(k.k === "timeout" || k.k === "ratelimit" ? "warn" : "err", "<b>" + esc(k.t) + "</b> — " + k.d);
    setDataBadge("none");
  } finally { if (seq === READ_SEQ) syncReadBtn(); }
}
```

- Read the real response shape first: call the tool once in the session on a project the user names, and code
  against what came back. Check the field you rely on and throw `shapeErr` if it is missing.
- Prefer aggregate tools (`get_issue_stats`, `get_clash_stats`) over paging through every record.
- Headline totals must be exact. If a figure is sampled or capped, label it so in the view.
- Keep reads small and in sequence; the layer paces them, but fewer calls are faster for the user.

## Words to use

Licence (not license, except in tool names), project, connection or MCP server, read, live, Terms. "Read-only" for
what the page cannot do. Never "sync", "import" or "upload" for a read.

## Out of scope in this version

Writing to Revizto (creating or updating issues, statuses, members). The Blueprints that write use an explicit
per-session write switch, a staged change the user reviews, and an approval per write; that flow is not part of this
starter. If a user asks for writes, say so, and build the read side.
