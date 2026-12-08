---
name: init
description: Set up the devteam in the current repository - create the .devteam/ folder from templates and fill the project profile (goal, stack, commands, release criteria, deployment targets) by scanning the repo and asking the user only what cannot be inferred. Use when the user wants to start using the dev team agents in a project.
argument-hint: "[one-line project goal]"
disable-model-invocation: true
---

# Set up the dev team in this repo

Goal hint from the user: $ARGUMENTS

1. If `.devteam/` already exists, do not overwrite anything. Show what is there and
   offer to update `project.md` only.
2. Otherwise copy the templates:
   ```bash
   mkdir -p .devteam/bugs
   cp -n "${CLAUDE_SKILL_DIR}/templates/"*.md .devteam/
   cp -n "${CLAUDE_SKILL_DIR}/templates/bugs/BUG-TEMPLATE.md" .devteam/bugs/
   ```
3. Fill `.devteam/project.md` by inspecting the repo: manifests (`package.json`,
   `pyproject.toml`, `Cargo.toml`, `go.mod`, `*.csproj`, `pubspec.yaml` ...), lockfiles,
   CI files, README, Dockerfiles, existing tests, and any design docs. Infer the
   stack and the exact install/build/lint/test/run commands. Try each command
   once and note which work.
4. Ask the user, in one short batch, only for what you could not infer:
   - the goal (if no hint was given) and what "ready for external use" means,
     including any measurable targets (latency, platforms, uptime);
   - deployment targets and environments;
   - budget or licence constraints, and things that are out of scope.
5. Write the first phase skeleton in `.devteam/plan.md` (or several phases, if a
   design doc already defines them). Leave tasks for the supervisor to break down.
6. Suggest adding `.devteam/` to version control (it is the team's shared memory)
   and that `.env` stays git-ignored.
7. Finish with: "Run `/devteam:run` to start phase N", where N is the first phase.
