# devteam: a reusable AI software team for Claude Code

Six Claude Code agents that work as a small software team in **any** repository.
Nothing is tied to one project: each repo describes itself in one file,
`.devteam/project.md`, and the agents read it.

| Agent | Role |
|-------|------|
| **supervisor** | Plans each phase, delegates tasks, audits every handoff, runs the build-test-fix loop, gates releases, escalates decisions to you |
| **developer** | Writes and fixes product code, with unit tests |
| **resources** | Researches, compares and sets up external libraries, APIs, models, services, env vars |
| **backend** | Server, APIs, database, auth, jobs; only called when a phase needs it |
| **tester** | Tests against exit criteria, files reproducible bugs to the right agent, verifies fixes |
| **deployer** | CI/CD, packaging, staging deploys, releases, rollback; prod only with your recorded approval |

## How a phase runs

```
          you ──/devteam:run──▶ SUPERVISOR ──plans──▶ .devteam/plan.md
                                   │
        ┌──────────────┬───────────┼──────────────┬───────────────┐
        ▼              ▼           ▼              ▼               ▼
    resources ──▶  developer   backend*        tester  ──bugs──▶ developer/backend/…
    (deps, keys)   (code)      (if needed)     (tests)  ◀─fixed──  (loop ≤ max_fix_cycles)
                                   │
                    supervisor audits each handoff (role, evidence, re-runs tests)
                                   │
                      phase gate ──▶ next phase … ──▶ release.md ──▶ deployer
                                                       (staging; prod after YOUR approval)
```

The supervisor stops and asks you whenever something costs money, needs an
account or credentials, changes scope or architecture, deploys to production,
or when a bug survives `max_fix_cycles` attempts.

## Shared state (`.devteam/` in your repo)

| File | Owner | Purpose |
|------|-------|---------|
| `project.md` | you | Goal, stack, exact commands, release criteria, deploy targets, limits. The only project-specific input |
| `plan.md` | supervisor | Phases, tasks, owners, status |
| `resources.md` | resources | External dependencies, licences, costs, env var names (never values) |
| `bugs/BUG-NNNN.md` | tester | One bug per file: repro, evidence, severity, assignee, fix cycle |
| `log.md` | supervisor | Audit trail of every delegation, verdict and escalation |
| `release.md` | tester + supervisor | Release checklist, verdict and your approval line |

Commit `.devteam/` so the team's memory survives between sessions.

## Install

**As a plugin (recommended: one install, every project, easy updates)**
```bash
claude plugin marketplace add KartikSharma1k/devteam-agents   # or a local path to this folder
claude plugin install devteam@devteam-marketplace
```
Commands: `/devteam:init`, `/devteam:run`, `/devteam:status`.

**By copying files (no plugin system)**
```bash
./install.sh /path/to/your/repo   # this repo only
./install.sh --user               # all your projects
```
Commands: `/devteam-init`, `/devteam-run`, `/devteam-status`.

## Use

```text
/devteam:init  "Desktop app that streams interview answers into a hidden overlay"
/devteam:run   next          # plan + build + test + fix the next phase
/devteam:status              # where are we, what is waiting on me
/devteam:run   release       # release checklist + staging deploy, stops before prod
```

Want the supervisor to *be* your session instead of a delegate? Start Claude Code
with `claude --agent devteam:supervisor` (or `--agent supervisor` for a copied
install) and talk to it directly.

## Adapting it

- **Per project:** edit `.devteam/project.md`. Commands, release criteria,
  `needs_backend`, `max_fix_cycles` and deployment targets all live there.
- **Per team:** edit the agent files. Change `model:` (e.g. `haiku` for a cheap
  tester, `opus` for the developer), tighten `tools:`, or add stack rules.
- **New roles:** add an `agents/<role>.md` with the same handoff-report section,
  and add a row to the supervisor's team table.

An example profile for the Interview Assistant project is in
`examples/interview-assistant/project.md`.

## Notes

- Nested delegation (supervisor → team) uses Claude Code's built-in subagent
  nesting (up to 3 levels by default).
- Plugin agents ignore `permissionMode`, `hooks` and `mcpServers`; copy the agent
  into `.claude/agents/` if you need them.
