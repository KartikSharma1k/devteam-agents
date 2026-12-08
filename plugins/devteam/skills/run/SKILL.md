---
name: run
description: Start or continue the dev team on a phase - the supervisor plans the phase, delegates to the resources, developer, backend, tester and deployer agents, loops build -> test -> fix until the exit criteria pass, audits every handoff, and reports back with any decisions the human must make. Use when the user asks the team to build, continue, fix, release or ship.
argument-hint: "[phase number | 'next' | 'release' | free-text instruction]"
---

# Run the dev team

Request: $ARGUMENTS

1. If `.devteam/project.md` does not exist, stop and tell the user to run
   `/devteam:init` first.
2. Delegate the whole request to the **supervisor** agent (listed as
   `devteam:supervisor` when installed as a plugin, `supervisor` when copied).
   Pass it, verbatim, the user's request, plus:
   - which phase to work on (the number given, or "the first phase in
     `.devteam/plan.md` that is not done" for `next` / empty),
   - "release" means: fill `release.md`, deploy to staging, and stop before
     production,
   - any decisions the user has made since the last run (quote them), so the
     supervisor can record them in `log.md` and act on them.
3. Wait for the supervisor's report. Do not do the team's work yourself in this
   conversation.
4. Relay to the user, briefly: what got done, open bugs by severity, and each
   decision the supervisor needs, as a direct question with its recommendation.
   If the user answers, run this skill again with their answer.

Never approve a production deploy, a purchase, an account sign-up or a scope
change on the user's behalf. Those approvals must come from the user and be
written into `.devteam/release.md` or `.devteam/log.md` with their name.
