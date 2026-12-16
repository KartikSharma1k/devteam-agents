# devteam: a reusable AI software team for Claude Code

Seven Claude Code agents that work as a small software team in **any** repository.
Nothing is tied to one project: each repo describes itself in one file,
`.devteam/project.md`, and the agents read it. A guard hook enforces the team's
rules so they hold even when an agent forgets them.

| Agent | Role |
|-------|------|
| **supervisor** | Plans each phase, delegates tasks, audits every handoff, merges accepted work, runs the build-review-test-fix loop, gates releases, escalates decisions to you |
| **developer** | Writes and fixes product code, with unit tests, in its own git worktree |
| **resources** | Researches, compares and sets up external libraries, APIs, models, services, env vars |
| **backend** | Server, APIs, database, auth, jobs, in its own git worktree; only called when a phase needs it |
| **reviewer** | Reviews every build task's diff for bugs, security, test quality and maintainability; read-only |
| **tester** | Tests against exit criteria, files reproducible bugs to the right agent, verifies fixes |
| **deployer** | CI/CD, packaging, staging deploys, releases, rollback; prod only with your signed approval |

## How a phase runs

```
          you ──/devteam:run──▶ SUPERVISOR ──plans──▶ .devteam/plan.md
                                   │
        ┌──────────────┬───────────┼──────────────┐
        ▼              ▼           ▼              │
    resources ──▶  developer   backend*           │      * only if the phase needs it
    (deps, keys)   (worktree)  (worktree)         │
                       └─────┬─────┘              │
                  supervisor audits the task's diff (role, evidence, re-runs tests)
                             ▼                    │
                         reviewer ──changes?──▶ rework
                             │ approve            │
                  supervisor merges the task branch into the phase branch
                             ▼
                          tester ──bugs──▶ developer/backend/…  (loop ≤ max_fix_cycles)
                             │
                  phase gate ──▶ next phase … ──▶ release.md ──▶ deployer
                                                  (staging; prod after YOU sign)
```

The supervisor stops and asks you whenever something costs money, needs an
account or credentials, changes scope or architecture, deploys to production,
or when a bug survives `max_fix_cycles` attempts.

## Guardrails

The agents' "Never" rules are also enforced by a `PreToolUse` hook
(`plugins/devteam/hooks/guard.py`). It runs before every file write and shell
command, and only in repos that have a `.devteam/` folder.

| Rule | Who it applies to |
|------|-------------------|
| No writes to secret files (`.env`, `.env.local`, `*.pem`, `*.key`, SSH keys); `.env.example` is fine | everyone |
| No printing or copying `.env` (`cat .env`, `grep KEY .env` …) | all agents |
| tester writes only test code, `.devteam/bugs/` and `.devteam/release.md` | tester |
| supervisor writes only `.devteam/` (it delegates everything else) | supervisor |
| developer and backend stay out of `.github/workflows/` and `.devteam/` | developer, backend |
| reviewer writes nothing | reviewer |
| Nobody but you ticks the production approval in `release.md` | all agents |
| No force-push, no `rm -rf` of `/`, `~`, `.`, `.git` or `.devteam` | everyone |
| Production deploy/publish commands (`vercel --prod`, `npm publish`, `gh release create`, `--env production`, `kubectl apply … production` …) are blocked until the approval line in `release.md` is ticked and has a name and date | everyone |

Per-project settings go in `.devteam/guard.json` (created by `/devteam:init`):

```json
{
  "enabled": true,
  "write_paths": { "tester": ["^src/testing/"] },
  "prod_command_patterns": ["\\bmake deploy-prod\\b"]
}
```

`write_paths` adds allowed paths (regex, relative to the repo root) for a role;
`prod_command_patterns` adds commands that count as a production deploy.
`"enabled": false` turns the guard off for the repo, and `DEVTEAM_GUARD=off`
turns it off for one session. The guard needs Python 3.8+ on your PATH as
`python3`; without it, the hook fails open and Claude Code shows a hook error.

## Worktrees

developer and backend run with `isolation: worktree`: each task gets its own
checkout on its own branch, so parallel tasks never overwrite each other and
the supervisor can audit exactly one agent's diff before merging it.

- `/devteam:init` sets `"worktree": {"baseRef": "head"}` in
  `.claude/settings.json`, so worktrees start from the phase branch instead of
  `main`. Without it the supervisor stops and asks you to add it.
- Worktrees only contain committed files. If your app reads a gitignored `.env`,
  list it in `.worktreeinclude` (init offers to do this).
- To turn worktrees off, delete the `isolation: worktree` line from
  `agents/developer.md` and `agents/backend.md`.

## Shared state (`.devteam/` in your repo)

| File | Owner | Purpose |
|------|-------|---------|
| `project.md` | you | Goal, stack, exact commands, release criteria, deploy targets, limits. The only project-specific input |
| `guard.json` | you | Optional guard settings (extra paths per role, extra production commands) |
| `plan.md` | supervisor | Phases, tasks, owners, status |
| `resources.md` | resources | External dependencies, licences, costs, env var names (never values) |
| `bugs/BUG-NNNN.md` | tester | One bug per file: repro, evidence, severity, assignee, fix cycle |
| `log.md` | supervisor | Audit trail of every delegation, review, verdict and escalation |
| `release.md` | tester + supervisor | Release checklist, verdict and **your** approval line |

Commit `.devteam/` and `.claude/agent-memory/` so the team's memory survives
between sessions. The supervisor, tester, resources and deployer keep short
lessons about your repo in their agent memory (`memory: project`).

## Install

**As a plugin (recommended: one install, every project, easy updates)**
```bash
claude plugin marketplace add KartikSharma1k/devteam-agents   # or a local path to this folder
claude plugin install devteam@devteam-marketplace
```
Commands: `/devteam:init`, `/devteam:run`, `/devteam:status`. The guard hook
comes with the plugin.

**By copying files (no plugin system)**
```bash
./install.sh /path/to/your/repo            # this repo only
./install.sh --user                        # all your projects
./install.sh --update /path/to/your/repo   # refresh to this version (overwrites devteam files)
```
Commands: `/devteam-init`, `/devteam-run`, `/devteam-status`. The script copies
the guard to `.claude/hooks/devteam-guard.py` and registers it in
`.claude/settings.json`. Without `--update`, existing files are never touched.

## Use

```text
/devteam:init  "Web app where small teams track projects and tasks"
/devteam:run   next          # plan + build + review + test + fix the next phase
/devteam:status              # where are we, what is waiting on me
/devteam:run   release       # release checklist + staging deploy, stops before prod
```

`/devteam:run` runs inside the supervisor agent, which cannot see your
conversation. Put decisions in the request, for example
`/devteam:run next. Approved: use Resend for email on the free tier.`

To ship to production, open `.devteam/release.md`, tick the approval box and
fill in your name and the date yourself, then run `/devteam:run release` again.

Want the supervisor to *be* your session instead of a delegate? Start Claude Code
with `claude --agent devteam:supervisor` (or `--agent supervisor` for a copied
install) and talk to it directly.

## Adapting it

- **Per project:** edit `.devteam/project.md` (commands, release criteria,
  `needs_backend`, `max_fix_cycles`, deployment targets) and `.devteam/guard.json`.
- **Per team:** edit the agent files. Change `model:` (e.g. `haiku` for a cheaper
  tester, `opus` for the developer), `effort:` and `maxTurns:` to trade cost for
  depth, tighten `tools:`, or add stack rules.
- **New roles:** add an `agents/<role>.md` with the same handoff-report section,
  add a row to the supervisor's team table, and, if the role should be limited
  to certain paths, add it to `ALLOW_ONLY` or `DENY` in `hooks/guard.py`.

An example profile for a team task tracker web app is in
`examples/team-tasks-web/project.md`.

## Development

```bash
python3 -m unittest discover -s tests   # guard hook tests
shellcheck install.sh
claude plugin validate . && claude plugin validate plugins/devteam
```
CI runs all of these plus an `install.sh` smoke test on every push and pull
request. See `CHANGELOG.md` for what changed between versions.

## Notes

- Nested delegation (supervisor → team) uses Claude Code's built-in subagent
  nesting (up to 3 levels by default; `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`
  changes it).
- Plugin agents ignore the `permissionMode`, `hooks` and `mcpServers`
  frontmatter fields, which is why the guard is a plugin-level hook in
  `hooks/hooks.json` rather than per-agent hooks. Copy an agent into
  `.claude/agents/` if you need those fields.
- If an agent hits its `maxTurns` limit it returns a partial result; the
  supervisor resumes it or splits the task.

## Licence

MIT. See `LICENSE`.
