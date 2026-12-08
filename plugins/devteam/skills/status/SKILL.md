---
name: status
description: Show where the dev team is - current phase, task statuses, open bugs by severity and assignee, resources waiting on approval, the latest supervisor audit verdicts, and what decision (if any) is waiting on the human. Read-only.
---

# Dev team status

Read `.devteam/plan.md`, `.devteam/bugs/*.md` (skip BUG-TEMPLATE.md),
`.devteam/resources.md`, the last ~10 entries of `.devteam/log.md`, and
`.devteam/release.md`. Do not modify anything.

Report in this order, in under 25 lines:
1. Current phase and its exit criteria; tasks done / in progress / blocked.
2. Open bugs: count by severity, then each critical/high with assignee and fix cycle.
3. Resources in status `proposed` (waiting for human approval).
4. Latest supervisor verdicts (accepted / rework / escalated).
5. **Waiting on you:** any decision or approval the human owes, or "nothing".
6. Next step the team will take on `/devteam:run`.
