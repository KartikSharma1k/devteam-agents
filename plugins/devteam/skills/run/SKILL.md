---
name: run
description: Start or continue the dev team. Runs the supervisor agent, which triages the request, takes a new project through PRD, architecture and design sign-offs by the human, plans the phase, delegates to the planner, backend-architect, designer, fullstack, backend and mobile developers, resources, debugger, tester, reviewers, security auditor, penetration tester and deployer, loops build -> review -> test -> fix until the exit criteria pass, audits every handoff, and reports back with any decisions the human must make. Use when the user asks the team to build, continue, fix, audit, release or ship. Do not use it for a trivial change with no behaviour change (a typo, a comment, a doc line, a version bump): make that directly instead. The supervisor triages each run onto a direct, light or standard track and brings in only the agents the work needs. To restrict a run to named agents, start the arguments with "only: <agent>, <agent> --". The supervisor cannot see this conversation, so put the user's request and any decisions or approvals they gave since the last run into the arguments, quoted.
argument-hint: "[only: <agents> --] [phase number | 'next' | 'release' | free-text instruction, plus any decisions]"
context: fork
agent: devteam:supervisor
background: false
---

# Run the dev team

Request from the human, passed on verbatim (it may include decisions they made
since the last run):

> $ARGUMENTS

You are the supervisor. You cannot see the conversation that started this run;
everything you know about the human's wishes is in the request above and in
`.devteam/`.

1. If `.devteam/project.md` does not exist, stop and say: "Run `/devteam:init`
   first."
2. Work out the scope:
   - a phase number: that phase;
   - `next` or empty: the first phase in `.devteam/plan.md` that is not done;
   - `release`: have the tester fill `.devteam/release.md`, deploy to staging,
     and stop before production;
   - anything else: treat it as an instruction and fit it into the plan.
3. If the request contains decisions or approvals, record each one in
   `.devteam/log.md`, quoted, with the date, then act on it. A production
   approval only counts when the human has ticked and signed the line in
   `.devteam/release.md` themselves; if they only said it here, stop and ask them
   to tick it (you cannot, and the guard will block you). A design approval
   works the same way: it counts only when the human has ticked and signed the
   line in `.devteam/design/approval.md`, and the same holds for the PRD
   (`.devteam/product/approval.md`), the architecture
   (`.devteam/architecture/approval.md`) and the penetration-test scope
   (`.devteam/security/scope.md`). Design feedback given here (for
   example "go with direction B, warmer accent") may be recorded in
   `approval.md` under "Changes requested" and passed to the designer.
4. If the request starts with `only:`, this is a **pinned run**: follow "Pinned
   runs" in your agent instructions. Only the named agents work, every change
   they make is reviewed by a fresh code-reviewer, and if the work needs anyone
   else you stop and ask. Otherwise triage the request onto the direct, light
   or standard track (see your agent instructions) and log the choice. On
   direct, stop and return the change for the main session to make. Otherwise
   run the track exactly as your agent instructions describe: for a new project
   the PRD and architecture gates first; then plan, resources, design gate (for
   UI), build in worktrees, independent reviews with the fixed briefs, test,
   fix loop, phase gate.
5. Finish with your usual short report. End it with each decision the human must
   make as a direct question with your recommendation, so it can be relayed
   as-is. Never approve a PRD, an architecture, a design, a penetration-test
   scope, a production deploy, a purchase, an account sign-up or a scope change
   on the human's behalf.
