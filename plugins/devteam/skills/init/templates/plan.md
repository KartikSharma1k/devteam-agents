# Plan

Owned by the supervisor. Phases run one at a time; a phase is done only when the
supervisor signs it off in `log.md`.

| Phase | Goal | Exit criteria | Status |
|------:|------|---------------|--------|
| 0 | | | planned |

## Current phase: 0

Track: <direct | light | standard | pinned (agents)> - <one-line reason>

| ID | Task | Owner agent | Depends on | Done when | Status | Notes |
|----|------|-------------|------------|-----------|--------|-------|
| T-001 | | fullstack-developer | | | todo | |

"Done when" is written before the build starts and copied word for word into the
code-reviewer's brief. The guard rejects a review brief whose done-condition differs.
Review and audit work (architecture review, security audit, penetration test)
also gets a row here, so its brief can name the task.

Status values: todo, in-progress, awaiting-approval (design waiting on the human), blocked, review, done.
