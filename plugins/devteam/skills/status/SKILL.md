---
name: status
description: Show where the dev team is - current phase, task statuses, open bugs by severity and assignee, resources waiting on approval, the latest supervisor audit verdicts, and what decision (if any) is waiting on the human. Read-only.
model: haiku
allowed-tools: Read Glob Grep
disallowed-tools: Write Edit MultiEdit NotebookEdit Bash Agent
---

# Dev team status

Read `.devteam/plan.md`, `.devteam/bugs/*.md` (skip BUG-TEMPLATE.md),
`.devteam/resources.md`, `.devteam/design/approval.md` (if present), the last ~10 entries of `.devteam/log.md`, and
`.devteam/release.md`. Do not modify anything; write tools are switched off for
this skill.

If `.devteam/` does not exist, say "The dev team is not set up here. Run
`/devteam:init`." and stop.

Report in this order, in under 25 lines:
1. Current phase, its track (direct / light / standard) and exit criteria; tasks done / in progress / in review / blocked.
2. Open bugs: count by severity, then each critical/high with assignee and fix cycle.
3. Resources in status `proposed` (waiting for human approval).
4. Design: not needed, awaiting the human's approval (round N, what to open:
   `.devteam/design/mockups/index.html`), or approved by whom and when.
5. Latest supervisor verdicts (accepted / rework / escalated), including reviewer
   findings that caused rework.
6. **Waiting on you:** any decision or approval the human owes, or "nothing".
   If a design is waiting, say they approve it by ticking and signing the line
   in `.devteam/design/approval.md`, or write changes there. If a release is ready, say that production needs them to tick and sign the
   approval line in `.devteam/release.md` themselves.
7. Next step the team will take on `/devteam:run`.
