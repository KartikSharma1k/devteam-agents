# Penetration test scope and authorisation

The supervisor may propose the targets below. **Only the human fills in the
authorisation.** Until the line at the bottom is ticked with a name and a date,
the guard blocks every network command the penetration tester runs, and it
blocks any host not listed under Targets or a date outside the window.

Only list environments this project owns and runs for testing: local or
staging. Never production, shared environments or third-party services.

## Targets
<!-- One host per line, e.g. "- localhost" or "- staging.example.com".
     A host with a port or URL is fine: "- http://localhost:3000". -->
-

## Window
Window: YYYY-MM-DD to YYYY-MM-DD

## Test accounts
<!-- Names or roles of throwaway test users only. Never real users' credentials,
     and never secret values in this file: name the env vars that hold them. -->
-

## Exclusions and limits
- No production, shared environments or third-party services
- No brute force, denial of service, social engineering, phishing, wireless or physical testing
- Max request rate: 5 per second
-

## Stop and contact
- If real personal data is reached, stop and report it as critical.
- Contact: the human owner

## Human authorisation
- [ ] Security testing authorised by: ________  on: ________
