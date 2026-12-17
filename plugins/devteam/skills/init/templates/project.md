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

## Design
<!-- Read by the designer. Leave "auto" to let the supervisor bring the designer in
     for phases that add or change screens. -->
needs_design: auto           # auto | yes | no
- Audience and context of use (devices, environment, frequency):
- Feeling the product should give (3-5 adjectives):
- Brand assets to respect (logo, colors, fonts, existing design system):
- References the owner likes / dislikes:
- Accessibility target: WCAG 2.2 AA
- Light / dark mode:
- Design approval: the human owner signs `.devteam/design/approval.md` before any UI is built

## Deployment
- Targets (e.g. GitHub Releases installer, Vercel, Docker on Fly.io, app store):
- Environments: dev / staging / prod
- Who approves production deploys: the human owner (always)

## Team settings
- max_fix_cycles: 5          # tester <-> developer loops per phase before escalating to the human
- max_design_rounds: 3
- routing: auto              # auto: the supervisor picks direct / light / standard per request; standard: always the full team
- light_max_files: 3         # the largest change (files touched) the light track takes       # design revision rounds before the supervisor escalates
- branch_strategy: one branch per phase, PR into main
- commit_style: conventional commits

## Constraints and non-goals
<!-- Budget limits, licenses to avoid, privacy rules, things we will not build. -->
