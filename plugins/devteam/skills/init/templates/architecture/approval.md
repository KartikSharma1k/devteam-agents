# Architecture approval

The backend-architect fills in "What to review"; the architect-reviewer must
approve first. **Only the human fills in the decision.** Agents are blocked
from ticking the approval line, and no build task that depends on the
architecture starts until it is ticked with a name and a date.

## What to review
- Overview and decisions (ADRs): `.devteam/architecture/overview.md`
- API contract: `.devteam/architecture/api/`
- Data model: `.devteam/architecture/data-model.md`
- Security and observability: `.devteam/architecture/security.md`, `observability.md`
- Architect-reviewer verdict: approve (task ID: ____)
- Proposed SLOs and anything that costs money:

## Revision history
<!-- Backend-architect: one line per round, what changed and why. -->

## Human decision
- Changes requested:
  -
- [ ] Architecture approved by: ________  on: ________
