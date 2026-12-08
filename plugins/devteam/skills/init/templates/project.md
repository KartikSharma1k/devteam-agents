# Project profile

This file is the only place the team learns about *this* project. Every agent reads it
first. Keep it short and true. `/devteam:init` fills it in; edit it any time.

## Goal
<!-- One or two sentences: what are we building and for whom? -->

## Definition of "ready for external use"
<!-- The release criteria. The tester and supervisor check every line before a release. -->
- [ ] All P0/P1 user flows work end to end
- [ ] No open bugs of severity critical or high
- [ ] Automated tests pass on a clean checkout
- [ ] Setup and run instructions in README work for a new user
- [ ] (project specific, e.g. "answer latency p95 < 1.5 s")

## Stack
- Languages / frameworks:
- Package manager:
- Target platforms (web, desktop OS, mobile, server):

## Commands
<!-- Exact shell commands. Agents run these instead of guessing. Leave blank if none yet. -->
- Install: 
- Build: 
- Lint / type check: 
- Unit tests: 
- Integration / e2e tests: 
- Run locally: 

## Architecture notes
<!-- Links to the system design, module list, key decisions. -->

## Backend
<!-- auto | yes | no. "auto" lets the supervisor decide per phase; the backend agent
     is only used when a phase needs server-side work (APIs, DB, auth, queues). -->
needs_backend: auto

## Deployment
- Targets (e.g. GitHub Releases installer, Vercel, Docker on Fly.io, app store):
- Environments: dev / staging / prod
- Who approves production deploys: the human owner (always)

## Team settings
- max_fix_cycles: 5          # tester <-> developer loops per phase before escalating to the human
- branch_strategy: one branch per phase, PR into main
- commit_style: conventional commits

## Constraints and non-goals
<!-- Budget limits, licenses to avoid, privacy rules, things we will not build. -->
