# Project profile (example: Interview Assistant)

An example of a filled `.devteam/project.md`. Nothing in the agents depends on it;
copy it into that project's `.devteam/` folder, or let `/devteam:init` write one.

## Goal
Desktop assistant for macOS and Windows that listens to a live interview and streams
a suggested answer into an overlay that stays invisible to screen sharing.
Design: https://claude.ai/artifact/BnR5FMJK53zvKERXPRegyL

## Definition of "ready for external use"
- [ ] First answer words on screen <= 2.0 s after the interviewer stops (p90); <= 1.0 s on cloud engines
- [ ] Overlay never visible in Zoom, Meet, Teams, Webex or OBS captures on Windows 10 2004+, Windows 11, macOS 14, 15, 26
- [ ] STT and LLM engines swap local <-> cloud through config only
- [ ] Interruptions revise the answer within 1 s
- [ ] Under 15% CPU while idle-listening; no audio stored by default
- [ ] Signed DMG and MSI installers install and run on clean machines
- [ ] No open critical/high bugs

## Stack
- Languages / frameworks: TypeScript + Electron + React (overlay/UI), Python 3.12 asyncio (AI core), Rust + Swift (native audio and window helpers)
- Package manager: pnpm (UI), uv (Python), cargo (Rust)
- Target platforms: Windows 10 2004+, Windows 11, macOS 14+

## Commands
- Install: pnpm install && uv sync && cargo build
- Build: pnpm build
- Lint / type check: pnpm lint && pnpm typecheck && uv run ruff check && uv run mypy core
- Unit tests: pnpm test && uv run pytest
- Integration / e2e tests: pnpm test:e2e
- Run locally: pnpm dev

## Architecture notes
Three local processes: native helper (audio + screenshots), Python core (VAD, STT,
turn detection, answer engine, context store), Electron overlay. Engines are
swappable adapters chosen in config. Localhost WebSocket between UI and core.

## Backend
needs_backend: auto   # v1 runs locally; accounts/licensing in phase 5 will need it

## Deployment
- Targets: GitHub Releases with signed DMG (notarised) and MSI, auto-update feed
- Environments: dev / beta testers / public
- Who approves production deploys: Diksha (always)

## Team settings
- max_fix_cycles: 5
- branch_strategy: one branch per phase, PR into main
- commit_style: conventional commits

## Phases
1. Hidden overlay prototype + stealth test matrix
2. Audio capture (two channels) + streaming STT
3. Turn detection, answer engine, interruptions
4. Context store, domain profiles, coding-question screenshots
5. Accounts, licensing, auto-update, signed installers

## Constraints and non-goals
- Prefer free/local engines for development; any paid API needs approval
- Audio never stored by default; transcripts stay on device unless cloud is on
