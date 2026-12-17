# Changelog

All notable changes to the devteam plugin. Versions follow
[semantic versioning](https://semver.org/); the version lives in
`plugins/devteam/.claude-plugin/plugin.json`.

## 0.5.0 - 2026-12-17

### Added
- **Seven agents**, adapted from agent files the project owner supplied (each
  file says what was changed):
  - **planner**: product and project manager in one. Writes the PRD for the
    human's sign-off (`.devteam/product/`) and keeps milestones, the RAID log,
    status and closure reports (`.devteam/project/`). Advises; never assigns
    work or approves.
  - **backend-architect**: service boundaries, API contract, data model,
    security and observability design in `.devteam/architecture/`.
  - **architect-reviewer**: independent, read-only review of the architect's
    design before the human signs it, and of structural code changes.
  - **mobile-developer**: iOS, Android and cross-platform apps in a worktree;
    native only when a requirement needs it; store releases stay with the
    deployer behind the production gate.
  - **debugger**: fix mode for bugs the owner could not crack, and a read-only
    pattern mode for error patterns across logs (merges the error-detective
    file).
  - **security-auditor**: read-only system audit per phase and release, plus an
    OWASP API Top 10 (2023) audit whenever endpoints change (merges the API
    security audit file). Proof against localhost only.
  - **penetration-tester**: tests the running app only on local or staging
    targets the human lists and signs in `.devteam/security/scope.md`, inside
    its window. Social engineering, phishing, wireless, persistence, evasion,
    brute force and DoS from the source file were removed.
- **Pinned runs**: `/devteam:run only: <agents> -- <request>`. A new
  `UserPromptSubmit` guard hook writes `.devteam/pinned.json` from the human's
  own prompt; the guard then lets the supervisor spawn only those agents plus a
  code-reviewer, which reviews every change they make. Unknown names are
  rejected; agents cannot change the file.
- **New human gates**: product (`product/approval.md`), architecture
  (`architecture/approval.md`) and security-test scope (`security/scope.md`),
  alongside design and production. No agent can tick any of them.
- **Fixed briefs for every reviewer**: `ARCH BRIEF`, `SECURITY BRIEF` and
  `PENTEST BRIEF` join the code-reviewer's `REVIEW BRIEF`; all reviewers are
  read-only, blocked from `log.md`, run in parallel and fresh each time.
- **Guard:** lanes for the new roles; only the supervisor may spawn agents;
  the penetration tester's network commands are limited to the signed scope's
  hosts and window and its forbidden-tool list; the security auditor may only
  reach localhost.
- `project.md`: an `areas:` block for path ownership between builders, and a
  Security section. New templates for the PRD, delivery plan, architecture
  approval and pen-test scope.

### Changed
- **Renamed and polished:** developer → **fullstack-developer**, backend →
  **backend-developer**, reviewer → **code-reviewer**. The guard still accepts
  the old names; `install.sh --update` removes the old copied files.
  **deployer** keeps its name and gains the DevOps engineer's IaC, container,
  observability and progressive-delivery practice, with production still
  behind the human's signature.
- The code-reviewer now reviews every change an agent makes on every track,
  including CI and infrastructure changes, with language-specific checks.
- The supervisor runs new projects through PRD, delivery plan, architecture,
  resources and design gates, routes hard bugs to the debugger, and runs the
  security audit and architecture check at each phase gate.
- `install.sh` registers the `UserPromptSubmit` hook too; re-run it with
  `--update` for copied installs.

## 0.4.0 - 2026-12-17

### Added
- **Task triage and routing**: the supervisor sizes each request before
  planning and picks the lightest safe track. *direct* spawns no agents and
  hands the change back to the main session; *light* runs developer, audit,
  reviewer and merge only; *standard* is the full flow. Risky areas (auth,
  payments, secrets, personal data, migrations, public APIs, CI/CD,
  concurrency) always take standard, and a light task is upgraded as soon as it
  outgrows `light_max_files`. New `routing` and `light_max_files` settings in
  `project.md`.
- **Reviewer isolation**: the reviewer is briefed only with a fixed template
  (task ID, done-condition, diff range, optional worktree path). The guard
  denies any reviewer spawn whose prompt has other text, and checks the
  done-condition against the task's new `Done when` column in `plan.md` (or the
  bug's Expected section). The reviewer may not read `.devteam/log.md`, treats
  commit messages and comments as claims, and every re-review is a fresh
  reviewer.

### Changed
- The guard hook now also runs on Read, Grep and Agent/Task calls (update
  copied installs with `install.sh --update`).
- `plan.md` template: a `Track:` line per phase and a `Done when` column.
  Existing plans need that column before the reviewer can be briefed.

## 0.3.0 - 2026-12-16

### Added
- **designer agent** (`agents/designer.md`): a UI/UX designer that writes a
  design brief, proposes 2-3 distinct visual directions with color-theory and
  design-theory rationale, builds self-contained HTML sample mockups, a design
  system with a WCAG 2.2 AA contrast table, and design tokens (`tokens.css` and
  W3C DTCG 2025.10 `tokens.json`). After approval it writes the developer
  handoff and reviews built UI for fidelity (design QA). Covers visual
  hierarchy, Gestalt, grids and type scales, the Laws of UX, Nielsen's
  heuristics, color harmonies, 60-30-10, OKLCH palettes, dark mode,
  color-vision deficiency, immersive motion and Core Web Vitals. Adapted from
  Madina Gbotoe's `ui-ux-designer` agent under CC BY 4.0, with attribution.
- **Human design-approval gate**: `.devteam/design/approval.md` (new init
  template). The supervisor runs a design step for phases with UI
  (`needs_design` in `project.md`), stops for the human's sign-off, loops
  revisions up to `max_design_rounds`, and only then delegates UI build tasks.
- Guard: the designer may only write `.devteam/design/`, and no agent may tick
  the design approval line.
- Design section in the `project.md` template and the example profile.

### Changed
- developer implements UI only from an approved design, through the tokens,
  and wires it to the business logic; reviewer flags hard-coded design values;
  tester routes design spec gaps to the designer; `/devteam:status` shows the
  design approval state.

## 0.2.0 - 2026-12-16

### Added
- **Guard hook** (`hooks/guard.py`, registered in `hooks/hooks.json`): turns the
  agents' "Never" rules into checks. It blocks writes to secret files, keeps each
  role in its lane (tester writes tests only, supervisor writes `.devteam/` only,
  developer and backend stay out of CI and team state), blocks force-push and
  repo wipes, stops agents printing `.env`, stops any agent ticking the human
  production approval, and blocks production deploy/publish commands until that
  approval is signed. Inactive in repos without `.devteam/`. Configurable per
  project in `.devteam/guard.json`; `DEVTEAM_GUARD=off` bypasses it.
- **reviewer agent**: read-only code review of every build task (correctness,
  security, tests, maintainability) between the supervisor's audit and testing.
- Worktree isolation for developer and backend (`isolation: worktree`), so
  parallel tasks never share a working tree and each diff is auditable alone.
  `/devteam:init` sets `worktree.baseRef: "head"` so worktrees start from the
  phase branch.
- `maxTurns` and `effort` on every agent; `memory: project` on supervisor,
  tester, resources and deployer.
- `install.sh --update` to refresh a copied install; the copied install now
  includes the reviewer and registers the guard hook in `settings.json`.
- MIT licence, this changelog, and CI (guard tests, shellcheck, install smoke
  test, `claude plugin validate`).

### Changed
- `/devteam:run` runs directly in the supervisor (`context: fork`,
  `agent: devteam:supervisor`) instead of asking the main session to delegate.
- `/devteam:status` runs on Haiku with write tools switched off.
- developer and backend report task status and bug fix notes as STATE UPDATES;
  the supervisor records them, then merges the task branch after audit and review.
- The tester claims bug numbers atomically, and the supervisor runs one tester
  at a time, so bug files cannot collide.
- The example profile is now a neutral team task tracker web app.

## 0.1.0

- First release: supervisor, developer, resources, backend, tester and deployer
  agents; `init`, `run` and `status` skills; `.devteam/` templates.
