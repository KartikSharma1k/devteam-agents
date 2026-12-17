# devteam: a reusable AI software team for Claude Code

Eight Claude Code agents that work as a small software team in **any** repository.
Nothing is tied to one project: each repo describes itself in one file,
`.devteam/project.md`, and the agents read it. A guard hook enforces the team's
rules so they hold even when an agent forgets them.

| Agent | Role |
|-------|------|
| **supervisor** | Plans each phase, delegates tasks, audits every handoff, merges accepted work, runs the build-review-test-fix loop, gates releases, escalates decisions to you |
| **designer** | Writes the design brief, proposes 2-3 visual directions with color-theory and design-theory rationale, builds HTML sample mockups and a token-based design system, gets **your** approval, then writes the developer handoff and reviews built UI for fidelity and accessibility |
| **developer** | Writes and fixes product code, with unit tests, in its own git worktree; builds UI only from an approved design, wiring it to the business logic |
| **resources** | Researches, compares and sets up external libraries, APIs, models, services, env vars |
| **backend** | Server, APIs, database, auth, jobs, in its own git worktree; only called when a phase needs it |
| **reviewer** | Reviews every build task's diff for bugs, security, test quality and maintainability; read-only |
| **tester** | Tests against exit criteria, files reproducible bugs to the right agent, verifies fixes |
| **deployer** | CI/CD, packaging, staging deploys, releases, rollback; prod only with your signed approval |

## How a phase runs

```
          you ──/devteam:run──▶ SUPERVISOR ──plans──▶ .devteam/plan.md
                                   │
                    resources (deps, keys)
                                   │
              phase has UI? ──▶ designer ──▶ brief, 2-3 directions, HTML mockups, tokens
                                   │                     │
                                   │          YOU review mockups/index.html
                                   │          and sign design/approval.md
                                   │          (or request changes ─▶ designer, ≤ max_design_rounds)
                                   │                     │ approved
                                   │          designer writes handoff.md
        ┌──────────────────────────┼──────────────┐
        ▼                          ▼              │
    developer                  backend*           │      * only if the phase needs it
    (worktree: approved UI     (worktree)         │
     + business logic)                            │
        └────────────┬─────────────┘              │
                  supervisor audits the task's diff (role, evidence, re-runs tests)
                             ▼                    │
              reviewer (code) + designer QA (UI) ──changes?──▶ rework
                             │ approve            │
                  supervisor merges the task branch into the phase branch
                             ▼
                          tester ──bugs──▶ developer/backend/designer/…  (loop ≤ max_fix_cycles)
                             │
                  phase gate ──▶ next phase … ──▶ release.md ──▶ deployer
                                                  (staging; prod after YOU sign)
```

### Not every task needs the whole team

Before planning, the supervisor triages each request onto the lightest track
that is safe, so small work does not pay for eight agents:

| Track | When | Agents used |
|-------|------|-------------|
| **direct** | No behaviour change and tiny (typo, doc line, version bump, one config value) | none: the supervisor returns the change for your main session to make |
| **light** | One small, low-risk change: at most `light_max_files` files (default 3), no new dependency, no UI change | developer → supervisor audit → reviewer → merge |
| **standard** | Everything else, and any change to auth, payments, secrets, personal data, migrations, public APIs, CI/CD or concurrency, however small | the full flow below, with resources, backend and designer only when needed |

A light task is upgraded to standard as soon as its diff outgrows the limits.
The track and the reason are written to `plan.md` and `log.md`. Set
`routing: standard` in `project.md` to always run the full team.

The supervisor stops and asks you whenever a design is ready for your
approval, something costs money, needs an account or credentials, changes
scope or architecture, deploys to production, or when a bug survives
`max_fix_cycles` attempts.

## Design approval

For any phase that adds or changes screens (`needs_design: auto | yes | no` in
`project.md`), no UI code is written until you approve a design:

1. The **designer** writes `.devteam/design/brief.md`, then proposes 2-3
   genuinely different directions in `concepts.md`, each with a palette and its
   color-theory rationale (harmony, 60-30-10 distribution, OKLCH ramps,
   contrast), a type pairing, layout and motion ideas.
2. It builds self-contained HTML sample mockups (mobile and desktop, with
   empty/loading/error states) in `.devteam/design/mockups/`, a design system in
   `system.md` with a WCAG 2.2 AA contrast table, and tokens in `tokens.css` and
   W3C DTCG `tokens.json`.
3. The supervisor stops and asks you to open `.devteam/design/mockups/index.html`.
   In `.devteam/design/approval.md` you either write the changes you want and
   run `/devteam:run next` for another round, or tick
   `Design approved for implementation by: <name> on: <date>` yourself.
   The guard blocks every agent from ticking that line.
4. After approval the designer writes `handoff.md` (components, states, tokens,
   motion, accessibility, acceptance checks per task). The developer implements
   it on top of the real business logic, and the designer reviews the built UI
   for fidelity alongside the code reviewer.

The designer's instructions cover visual hierarchy, Gestalt principles, grids
and type scales, the Laws of UX, Nielsen's heuristics, color theory and
dark mode, immersive motion (View Transitions, scroll-driven animations,
reduced-motion fallbacks) and Core Web Vitals. It is adapted from Madina
Gbotoe's `ui-ux-designer` agent (CC BY 4.0); see the attribution at the top of
`agents/designer.md`.

## Guardrails

The agents' "Never" rules are also enforced by a `PreToolUse` hook
(`plugins/devteam/hooks/guard.py`). It runs before every file write, shell
command, file read and subagent spawn, and only in repos that have a `.devteam/` folder.

| Rule | Who it applies to |
|------|-------------------|
| No writes to secret files (`.env`, `.env.local`, `*.pem`, `*.key`, SSH keys); `.env.example` is fine | everyone |
| No printing or copying `.env` (`cat .env`, `grep KEY .env` …) | all agents |
| tester writes only test code, `.devteam/bugs/` and `.devteam/release.md` | tester |
| supervisor writes only `.devteam/` (it delegates everything else) | supervisor |
| designer writes only `.devteam/design/` (mockups, tokens, specs; never product code) | designer |
| developer and backend stay out of `.github/workflows/` and `.devteam/` (so they cannot change an approved design) | developer, backend |
| reviewer writes nothing, and cannot read `.devteam/log.md` (audit verdicts and handoff summaries) | reviewer |
| The reviewer is spawned only with the fixed review brief (task ID, done-condition, diff range, optional worktree path). The done-condition must match `plan.md` (or the bug's Expected section) word for word, so the developer's justification cannot reach it | whoever spawns the reviewer |
| Nobody but you ticks the production approval in `release.md` or the design approval in `.devteam/design/approval.md` | all agents |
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

### Reviewer isolation

The reviewer has to judge the code, not be talked into it. It runs as its own
subagent with its own context, it is read-only, and the developer cannot call it:
only the supervisor delegates a review. Its whole prompt is this brief:

```
REVIEW BRIEF
TASK: T-004
DONE-CONDITION: Valid login redirects to /home; bad password shows an error
DIFF: phase-1...worktree-agent-ab12
WORKTREE: /path/to/repo/.claude/worktrees/agent-ab12
```

The guard denies any reviewer spawn with extra lines, and checks that the
done-condition is the one written in `plan.md` before the build started. The
reviewer is told to treat commit messages and code comments as claims, not
evidence, and every re-review after rework uses a fresh reviewer.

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
| `design/` | designer | Brief, concepts, HTML mockups, design system, tokens, developer handoff |
| `design/approval.md` | designer + **you** | Directions to review, revision history and **your** design sign-off |
| `bugs/BUG-NNNN.md` | tester | One bug per file: repro, evidence, severity, assignee, fix cycle |
| `log.md` | supervisor | Audit trail of every delegation, review, verdict and escalation |
| `release.md` | tester + supervisor | Release checklist, verdict and **your** approval line |

Commit `.devteam/` and `.claude/agent-memory/` so the team's memory survives
between sessions. The supervisor, tester, resources and deployer keep short
lessons about your repo in their agent memory (`memory: project`); the designer
remembers the approved palette, fonts and your taste notes.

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
  `needs_backend`, `needs_design` and the Design section, `max_fix_cycles`,
  `max_design_rounds`, deployment targets) and `.devteam/guard.json`.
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
