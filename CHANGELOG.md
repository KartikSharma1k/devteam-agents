# Changelog

All notable changes to the devteam plugin. Versions follow
[semantic versioning](https://semver.org/); the version lives in
`plugins/devteam/.claude-plugin/plugin.json`.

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
