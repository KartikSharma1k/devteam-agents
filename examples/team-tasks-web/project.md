# Project profile (example: Team Tasks)

An example of a filled `.devteam/project.md`. Nothing in the agents depends on it;
copy it into a project's `.devteam/` folder as a starting point, or let
`/devteam:init` write one from your repo.

## Goal
A small web app where teams of up to 50 people create projects, assign tasks,
comment, and see what is due this week. Aimed at small companies that find
larger tools too heavy.

## Definition of "ready for external use"
- [ ] Sign up, create a team, invite by email, create and assign a task, comment, and close it, end to end
- [ ] Board and list views load in under 1.0 s (p95) with 2,000 tasks in a team
- [ ] Users only ever see their own team's data (authorisation tests cover every endpoint)
- [ ] Works on the latest two versions of Chrome, Firefox, Safari and Edge, and on mobile widths down to 360 px
- [ ] WCAG 2.2 AA on the main flows (axe checks pass, keyboard-only use works)
- [ ] Database migrations run forward and back on a copy of staging data
- [ ] No open critical/high bugs

## Stack
- Languages / frameworks: TypeScript, Next.js (App Router), React, Tailwind CSS
- Backend: Next.js route handlers, PostgreSQL 16 with Drizzle ORM, Auth.js (email magic link)
- Package manager: pnpm
- Target platforms: web (desktop and mobile browsers)

## Commands
- Install: pnpm install
- Build: pnpm build
- Lint / type check: pnpm lint && pnpm typecheck
- Unit tests: pnpm test
- Integration / e2e tests: pnpm db:test:up && pnpm test:e2e
- Run locally: pnpm db:up && pnpm dev

## Architecture notes
Single Next.js app. Server components read through a data layer in `src/server/`
that always scopes queries by team ID. Schema and migrations in `src/db/`.
Email goes through a provider adapter so dev uses a local mail catcher.

## Backend
needs_backend: no    # one Next.js app: the fullstack-developer builds auth, DB and server code;
                     # the backend-architect still designs the data model, auth and API in phase 1

## Areas
areas:
- web (fullstack-developer): src/   # single Next.js app: UI, server components, data layer and migrations

## Security
- Standards to map against: GDPR (EU customers)
- Personal data the product stores: names, emails, task content
- Penetration test before release: yes   # scope signed in .devteam/security/scope.md

## Design
needs_design: auto
- Audience and context of use: team leads and members at small companies, mostly desktop at work, quick checks on phones
- Feeling: calm, focused, trustworthy, quietly confident
- Brand assets: none yet; the designer proposes a palette and type pairing
- References: likes Linear's speed and keyboard flow; dislikes dense enterprise dashboards
- Accessibility target: WCAG 2.2 AA
- Light / dark mode: both, following the system setting
- Design approval: the project owner signs `.devteam/design/approval.md` before UI work starts

## Deployment
- Targets: Vercel (app), managed PostgreSQL
- Environments: dev (local) / staging (preview deploys) / prod
- Who approves production deploys: the project owner (always)

## Team settings
- max_fix_cycles: 5
- max_design_rounds: 3
- routing: auto              # auto: the supervisor picks direct / light / standard per request; standard: always the full team
                             # "/devteam:run only: <agents> -- ..." pins a run to the named agents (plus the code-reviewer)
- light_max_files: 3         # the largest change (files touched) the light track takes
- branch_strategy: one branch per phase, PR into main
- commit_style: conventional commits

## Phases
1. Auth, teams and invitations
2. Projects and tasks (create, assign, due dates, list view)
3. Board view, comments, activity feed
4. Notifications (email digest), search
5. Billing-free beta hardening: accessibility, performance, backups, launch

## Constraints and non-goals
- Any paid service (email provider, database tier) needs approval before signing up
- No real-time collaboration in v1; refresh-on-focus is enough
- Store only the personal data needed to run the app (name, email); no tracking scripts
