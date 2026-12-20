---
name: init
description: Set up the devteam in the current repository - create the .devteam/ folder from templates and fill the project profile (goal, stack, commands, release criteria, deployment targets) by scanning the repo and asking the user only what cannot be inferred. Use when the user wants to start using the dev team agents in a project.
argument-hint: "[one-line project goal]"
disable-model-invocation: true
---

# Set up the dev team in this repo

Goal hint from the user: $ARGUMENTS

1. If `.devteam/` already exists, do not overwrite anything. Show what is there,
   offer to update `project.md`, and run step 5 for anything that is missing
   (older setups predate the guard and worktree settings). Copy in any template
   folder that is missing (`product/`, `project/`, `architecture/`,
   `security/`; setups from before v0.5.0 lack them) without overwriting files,
   and offer to add the `## Areas` and `## Security` sections to `project.md`. Copy
   `templates/guard.json` in only if `.devteam/guard.json` does not exist.
2. Otherwise copy the templates:
   ```bash
   mkdir -p .devteam/bugs .devteam/design .devteam/product .devteam/project \
            .devteam/architecture .devteam/security
   cp -n "${CLAUDE_SKILL_DIR}/templates/"*.md "${CLAUDE_SKILL_DIR}/templates/guard.json" .devteam/
   cp -n "${CLAUDE_SKILL_DIR}/templates/bugs/BUG-TEMPLATE.md" .devteam/bugs/
   for d in design product project architecture security; do
     cp -n "${CLAUDE_SKILL_DIR}/templates/$d/"*.md ".devteam/$d/"
   done
   ```
3. Fill `.devteam/project.md` by inspecting the repo (including `areas:`, the
   folders each builder owns): manifests (`package.json`,
   `pyproject.toml`, `Cargo.toml`, `go.mod`, `*.csproj`, `pubspec.yaml` ...), lockfiles,
   CI files, README, Dockerfiles, existing tests, and any design docs. Infer the
   stack and the exact install/build/lint/test/run commands. Try each command
   once and note which work.
4. Ask the user, in one short batch, only for what you could not infer:
   - the goal (if no hint was given) and what "ready for external use" means,
     including any measurable targets (latency, platforms, uptime);
   - deployment targets and environments;
   - budget or licence constraints, and things that are out of scope;
   - for products with a UI: existing brand assets (logo, colors, fonts),
     the feeling the product should give, sites or apps they like, and anything
     to avoid. Fill the Design section of `project.md` with the answers.
5. Prepare the repo for the team's guard and worktrees (merge into existing
   files; never overwrite them):
   - In `.claude/settings.json`, set `"worktree": {"baseRef": "head"}` so the
     builder and debugger worktrees branch from the phase branch instead of
     `main`. Keep every other key as it is.
   - Add `.claude/worktrees/`, `.claude/agent-memory-local/` and
     `.devteam/pinned.json` (set per run by the guard) to `.gitignore`.
   - If the project reads a gitignored `.env`, add a `.worktreeinclude` file
     listing it (for example `.env` and `.env.local`) so worktrees get a copy.
   - Run `python3 --version`. The guard hook needs Python 3.8+; if it is
     missing, tell the user the role and safety checks will not run until it is
     installed.
   - If tests live somewhere the guard does not recognise as test code (it knows
     `tests/`, `__tests__/`, `e2e/`, `*.test.ts`, `test_*.py`, `*_test.go` and
     similar), add that folder as a regex under `write_paths.tester` in
     `.devteam/guard.json`. Add any project-specific production deploy command
     (for example `make deploy-prod`) under `prod_command_patterns`.
6. Write the first phase skeleton in `.devteam/plan.md` (or several phases, if a
   design doc already defines them). Leave tasks for the supervisor to break down.
7. Suggest committing `.devteam/`, `.claude/settings.json` and
   `.claude/agent-memory/` (the team's shared memory), and that `.env` stays
   git-ignored. Tell the user to restart Claude Code if you changed
   `.claude/settings.json`, so the worktree setting takes effect.
8. Finish with: "Run `/devteam:run` to start phase N", where N is the first phase.
