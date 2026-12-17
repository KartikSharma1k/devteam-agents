---
name: status
description: Show where the dev team is - current phase, task statuses, open bugs by severity and assignee, resources waiting on approval, the latest supervisor audit verdicts, and what decision (if any) is waiting on the human. Read-only.
model: haiku
allowed-tools: Read Glob Grep
disallowed-tools: Write Edit MultiEdit NotebookEdit Bash Agent
---

# Dev team status

Read `.devteam/plan.md`, `.devteam/bugs/*.md` (skip BUG-TEMPLATE.md),
`.devteam/resources.md`, the approval files that exist (`.devteam/product/approval.md`,
`.devteam/architecture/approval.md`, `.devteam/design/approval.md`,
`.devteam/security/scope.md`), `.devteam/pinned.json` (if present), the last ~10 entries of `.devteam/log.md`, and
`.devteam/release.md`. Do not modify anything; write tools are switched off for
this skill.

If `.devteam/` does not exist, say "The dev team is not set up here. Run
`/devteam:init`." and stop.

Report in this order, in under 25 lines:
1. Current phase, its track (direct / light / standard / pinned, and which agents
   are pinned) and exit criteria; tasks done / in progress / in review / blocked.
2. Open bugs: count by severity, then each critical/high with assignee and fix cycle.
3. Resources in status `proposed` (waiting for human approval).
4. Gates: for the PRD, architecture, design and security-test scope, say not
   needed, awaiting the human (and what to open, e.g.
   `.devteam/design/mockups/index.html`), or signed by whom and when.
5. Latest supervisor verdicts (accepted / rework / escalated), including findings from
   the code-reviewer, architect-reviewer, security-auditor and penetration-tester
   that caused rework, and open critical/high security findings.
6. **Waiting on you:** any decision or approval the human owes, or "nothing".
   If a PRD, architecture, design or security-test scope is waiting, say they
   approve it by ticking and signing the line in that file, or write changes there. If a release is ready, say that production needs them to tick and sign the
   approval line in `.devteam/release.md` themselves.
7. Next step the team will take on `/devteam:run`.
