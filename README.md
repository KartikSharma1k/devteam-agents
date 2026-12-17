# devteam: a reusable AI software team for Claude Code

Fifteen Claude Code agents that work as a software team in **any** repository.
Nothing is tied to one project: each repo describes itself in one file,
`.devteam/project.md`, and the agents read it. A guard hook enforces the team's
rules so they hold even when an agent forgets them.

## Who reports to whom

```
                                 YOU (owner: sign the gates)
                                  │ /devteam:run
       planner ─ ─ advises ─ ─ SUPERVISOR  (the only dispatcher; audits and merges)
  (PRD for your sign-off,         │
   milestones, risks)             │ assigns tasks, one fixed brief per reviewer
┌───────────────────┬──────────┬──┼─────────────┬───────────────┬────────────────────┐
Architecture        Design     Build            Test/diagnose   Independent review   Release
backend-architect   designer   fullstack-dev.   tester          code-reviewer        deployer
                               backend-dev.     debugger        architect-reviewer
                               mobile-dev.                      security-auditor
                               resources                        penetration-tester
```

| Agent | Role |
|-------|------|
| **supervisor** | Triages each request, plans phases, is the only agent that assigns work, audits every handoff, merges accepted work, runs the build-review-test-fix loop, gates phases and releases, escalates decisions to you |
| **planner** | Product and project manager in one: writes the PRD for **your** sign-off, keeps milestones, the risk (RAID) log, status and closure reports. Advises; never assigns or approves |
| **backend-architect** | Designs service boundaries, the API contract (OpenAPI/AsyncAPI/Protobuf), data model, security and observability before anything is built |
| **designer** | Design brief, 2-3 visual directions, HTML sample mockups and tokens for **your** approval; then the handoff spec and design QA of built UI (web and mobile) |
| **fullstack-developer** | Features end to end in its own git worktree: web client from the approved design, the app's own API and database |
| **backend-developer** | A separate backend (APIs, database, migrations, auth, queues) from the approved architecture, in its own worktree |
| **mobile-developer** | iOS, Android and cross-platform apps in its own worktree; native only when a requirement needs it; never signs or uploads to a store |
| **resources** | Researches, compares and sets up external libraries, APIs, models, services, env vars |
| **tester** | Tests against exit criteria, files reproducible bugs to the right owner, verifies fixes, fills the release checklist |
| **debugger** | Fix mode: root cause and fix for bugs the owner could not crack. Pattern mode (read-only): error patterns across logs you provide |
| **code-reviewer** | Reviews every diff an agent makes, on every track; read-only |
| **architect-reviewer** | Reviews the architect's design before you sign it, and structural code changes after; read-only; never designs |
| **security-auditor** | System audit each phase and release, plus an OWASP API Top 10 audit whenever endpoints change; read-only, localhost-only proof |
| **penetration-tester** | Tests the running app on local or staging targets **you** list and sign in a scope file; nothing else |
| **deployer** | CI/CD, infrastructure as code, containers, monitoring, staging, releases, rollback, mobile builds; production only with your signed approval |

## How a new project runs

1. **PRD:** the planner writes `.devteam/product/prd.md`; **you sign** `product/approval.md`.
2. **Delivery plan:** the planner writes milestones and risks; the supervisor turns them into phases and tasks in `plan.md`.
3. **Architecture:** the backend-architect designs, a fresh architect-reviewer reviews it, then **you sign** `architecture/approval.md`.
4. **Resources:** anything paid, account-based or restrictively licensed waits for **your** approval.
5. **Design:** the designer's directions wait for **your** sign-off in `design/approval.md`.
6. **Phases:** each runs the flow below.
7. **Release:** **you sign** `security/scope.md`, the penetration tester tests in scope, the tester fills `release.md`, the deployer ships staging, and production waits for **your** signature in `release.md`.
8. **After release:** the debugger looks for error patterns in logs you give it; the planner writes the closure report.

## How a task runs

```
triage ─▶ plan ─▶ (architecture / design gates if needed) ─▶ build in a worktree
   ─▶ supervisor audit (re-runs tests) ─▶ independent reviews, in parallel, fresh each time:
        code-reviewer (always) + architect-reviewer (structural) +
        security-auditor API mode (endpoints) + designer QA (UI)
   ─▶ merge into the phase branch ─▶ tester ─▶ fix loop (owner, or debugger) ─▶ phase gate
        (security-auditor system mode + architect-reviewer + exit criteria)
```

A blocking finding from any reviewer sends the task back to its author, through
the same audit and fresh reviewers. Only you can accept a risk a reviewer
blocked.

### Not every task needs the whole team

Before planning, the supervisor triages each request onto the lightest track
that is safe:

| Track | When | Agents used |
|-------|------|-------------|
| **direct** | No behaviour change and tiny (typo, doc line, version bump, one config value) | none: the supervisor returns the change for your main session to make |
| **light** | One small, low-risk change: at most `light_max_files` files (default 3) in one area, no new dependency, no UI or contract change | the area's builder → supervisor audit → code-reviewer → merge |
| **standard** | Everything else, and any change to auth, payments, secrets, personal data, migrations, public APIs, CI/CD or concurrency, however small | the flows above, with each specialist only when needed |
| **pinned** | You name the agents | exactly those agents, plus a code-reviewer for every change they make |

A light task is upgraded to standard as soon as its diff outgrows the limits.
The track and the reason are written to `plan.md` and `log.md`. Set
`routing: standard` in `project.md` to always run the full team.

### Giving a task to only one or two agents

```text
/devteam:run only: debugger, backend-developer -- fix the 500 on POST /login
/devteam:run only: security-auditor -- audit the payments module
```

The guard reads your prompt and writes `.devteam/pinned.json`. While it
exists, the supervisor can spawn only the agents you named, plus a fresh
code-reviewer that reviews every change they make, whether or not it gets
merged. No agent can edit or remove the file; your next `/devteam:run`
without `only:` clears it. If the work needs anyone else, the supervisor stops
and asks you. Unknown agent names are rejected before anything runs, and your
approval gates still apply.

Read-only agents (the reviewers, the security auditor, the planner) can also be
called directly in your own session, for example `@security-auditor`, with no
supervisor involved.

The supervisor stops and asks you whenever a PRD, architecture, design or
penetration-test scope is ready for your signature, something costs money,
needs an account or credentials, changes scope or architecture, deploys to
production or a store, a pinned run needs another agent, or a bug survives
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
   motion, accessibility, acceptance checks per task). The fullstack or mobile
   developer implements
   it on top of the real business logic, and the designer reviews the built UI
   for fidelity alongside the code reviewer.

The designer's instructions cover visual hierarchy, Gestalt principles, grids
and type scales, the Laws of UX, Nielsen's heuristics, color theory and
dark mode, immersive motion (View Transitions, scroll-driven animations,
reduced-motion fallbacks) and Core Web Vitals. It is adapted from Madina
Gbotoe's `ui-ux-designer` agent (CC BY 4.0); see the attribution at the top of
`agents/designer.md`.

## Guardrails

The agents' "Never" rules are also enforced by a hook
(`plugins/devteam/hooks/guard.py`). It runs before every file write, shell
command, file read and subagent spawn (`PreToolUse`), and on every prompt you
submit (`UserPromptSubmit`, to set or clear a pinned run), and only in repos
that have a `.devteam/` folder.

| Rule | Who it applies to |
|------|-------------------|
| No writes to secret files (`.env`, `.env.local`, `*.pem`, `*.key`, SSH keys); `.env.example` is fine | everyone |
| No printing or copying `.env` (`cat .env`, `grep KEY .env` …) | all agents |
| tester writes only test code, `.devteam/bugs/` and `.devteam/release.md` | tester |
| supervisor writes only `.devteam/` (it delegates everything else), and is the only agent that may spawn others | supervisor, all agents |
| planner writes only `.devteam/product/` and `.devteam/project/` | planner |
| backend-architect writes only `.devteam/architecture/` | backend-architect |
| designer writes only `.devteam/design/` (mockups, tokens, specs; never product code) | designer |
| builders stay out of `.github/workflows/` and `.devteam/` (so they cannot change an approved design or the plan) | fullstack-, backend-, mobile-developer, debugger |
| reviewers write nothing, and cannot read `.devteam/log.md` (audit verdicts and handoff summaries) | code-reviewer, architect-reviewer, security-auditor, penetration-tester |
| Each reviewer is spawned only with its fixed brief (`REVIEW BRIEF`, `ARCH BRIEF`, `SECURITY BRIEF`, `PENTEST BRIEF`). The code-reviewer's done-condition must match `plan.md` (or the bug's Expected section) word for word, so the author's justification cannot reach it | whoever spawns a reviewer |
| Nobody but you ticks an approval line: PRD, architecture, design, security-test scope, production | all agents |
| The penetration tester runs no network command until you sign `security/scope.md`, only against hosts in its Targets list, only inside its window, and never brute-force, DoS, wireless, phishing or exploitation-framework tools | penetration-tester |
| The security auditor sends traffic only to localhost | security-auditor |
| On a pinned run the supervisor spawns only the agents you named, plus the code-reviewer; no agent can change `.devteam/pinned.json` | supervisor, all agents |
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

Reviewers have to judge the work, not be talked into it. Each runs as its own
subagent with its own context, is read-only, and only the supervisor can call
it. The code-reviewer's whole prompt is this brief:

```
REVIEW BRIEF
TASK: T-004
DONE-CONDITION: Valid login redirects to /home; bad password shows an error
DIFF: phase-1...worktree-agent-ab12
WORKTREE: /path/to/repo/.claude/worktrees/agent-ab12
```

The guard denies any reviewer spawn with extra lines, and checks that the
done-condition is the one written in `plan.md` before the build started. The
architect-reviewer, security-auditor and penetration-tester get similar fixed
briefs (task, mode, target). Reviewers treat commit messages and code comments
as claims, not evidence; they run in parallel so none sees another's verdict;
every re-review after rework uses a fresh reviewer; and no agent reviews its own
work.

## Worktrees

fullstack-developer, backend-developer, mobile-developer and debugger run with
`isolation: worktree`: each task gets its own
checkout on its own branch, so parallel tasks never overwrite each other and
the supervisor can audit exactly one agent's diff before merging it.

- `/devteam:init` sets `"worktree": {"baseRef": "head"}` in
  `.claude/settings.json`, so worktrees start from the phase branch instead of
  `main`. Without it the supervisor stops and asks you to add it.
- Worktrees only contain committed files. If your app reads a gitignored `.env`,
  list it in `.worktreeinclude` (init offers to do this).
- To turn worktrees off, delete the `isolation: worktree` line from those four
  agent files.

## Shared state (`.devteam/` in your repo)

| File | Owner | Purpose |
|------|-------|---------|
| `project.md` | you | Goal, stack, exact commands, release criteria, deploy targets, limits. The only project-specific input |
| `guard.json` | you | Optional guard settings (extra paths per role, extra production commands) |
| `plan.md` | supervisor | Phases, tasks, owners, tracks, status |
| `product/` | planner + **you** | PRD and **your** product sign-off |
| `project/delivery.md` | planner | Milestones, RAID log, status and closure reports |
| `architecture/` | backend-architect + **you** | Design, API contract, data model, ADRs and **your** architecture sign-off |
| `resources.md` | resources | External dependencies, licences, costs, env var names (never values) |
| `design/` | designer | Brief, concepts, HTML mockups, design system, tokens, handoff |
| `design/approval.md` | designer + **you** | Directions to review, revision history and **your** design sign-off |
| `bugs/BUG-NNNN.md` | tester | One bug per file: repro, evidence, severity, assignee, fix cycle |
| `log.md` | supervisor | Audit trail of every delegation, review, verdict and escalation |
| `security/scope.md` | **you** | Penetration-test targets, window, exclusions and **your** authorisation |
| `release.md` | tester + supervisor | Release checklist, verdict and **your** approval line |
| `pinned.json` | the guard, from **your** prompt | Present only during a pinned run |

Commit `.devteam/` and `.claude/agent-memory/` so the team's memory survives
between sessions (but not `pinned.json`; init adds it to `.gitignore`). Most
agents keep short lessons about your repo in their agent memory
(`memory: project`); the designer remembers the approved palette, fonts and
your taste notes. The reviewers keep no memory, so each review starts clean.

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
/devteam:run   release       # pen test (after you sign the scope), release checklist, staging; stops before prod
/devteam:run   only: debugger -- why does the export job time out?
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
  tester, `opus` for a builder), `effort:` and `maxTurns:` to trade cost for
  depth, tighten `tools:`, or add stack rules.
- **New roles:** add an `agents/<role>.md` with the same handoff-report section,
  add a row to the supervisor's team table, add its name to `AGENTS` in
  `hooks/guard.py` (so it can be pinned), and, if the role should be limited
  to certain paths, add it to `ALLOW_ONLY` or `DENY` there.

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

- Nested delegation (`/devteam:run` → supervisor → team) uses Claude Code's
  built-in subagent nesting (up to 3 levels by default;
  `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` changes it; keep it at 2 or more).
  Only the supervisor has the Agent tool, and the guard denies a spawn from any
  other team agent.
- The seven agents added in v0.5.0 and the four polished ones (fullstack-developer,
  backend-developer, code-reviewer, deployer) were adapted from agent files the
  project owner supplied; a comment at the top of each says what was changed
  and why.
- Plugin agents ignore the `permissionMode`, `hooks` and `mcpServers`
  frontmatter fields, which is why the guard is a plugin-level hook in
  `hooks/hooks.json` rather than per-agent hooks. Copy an agent into
  `.claude/agents/` if you need those fields.
- If an agent hits its `maxTurns` limit it returns a partial result; the
  supervisor resumes it or splits the task.

## Licence

MIT. See `LICENSE`.
