#!/usr/bin/env python3
"""devteam guard: a PreToolUse hook that turns the team's "Never" rules into checks.

It runs before every Write/Edit/MultiEdit/NotebookEdit/Bash/Read/Grep/Agent call
(PreToolUse) and on every prompt the human submits (UserPromptSubmit). It denies:
  * writes to secret files (.env, keys, certificates), by anyone;
  * a subagent ticking a human approval box: production in release.md, the design,
    product (PRD) or architecture sign-off, or the security-testing authorisation;
  * writes outside a role's lane (tester -> tests only, supervisor -> .devteam/ only,
    designer -> .devteam/design/ only, planner -> .devteam/product|project/ only,
    backend-architect -> .devteam/architecture/ only, reviewers and auditors ->
    nothing, builders -> not CI or team state);
  * force-push and wiping the repo, .git or .devteam;
  * subagents printing secret files (cat .env, ...);
  * production deploy/publish commands until release.md carries the human approval;
  * spawning a reviewer (code-reviewer, architect-reviewer, security-auditor,
    penetration-tester) with anything but its fixed brief, so no author's
    justification reaches it;
  * a reviewer reading .devteam/log.md, where audit verdicts and handoff
    summaries live;
  * the penetration tester touching the network before the human has signed
    .devteam/security/scope.md, or any host outside its Targets list, inside its
    window; the security auditor sending traffic anywhere but localhost;
  * any team agent but the supervisor spawning another agent;
  * on a pinned run (/devteam:run only: a, b -- ...), the supervisor spawning any
    agent the human did not name, except the code-reviewer, which reviews every
    change. The UserPromptSubmit hook writes .devteam/pinned.json from the
    human's own prompt; agents cannot edit or remove it.

It does nothing in a repo without a .devteam/ folder, so installing the plugin is
safe for every project. Per-project settings live in .devteam/guard.json:
  {"enabled": true,
   "write_paths": {"tester": ["^src/testing/"]},     # extra allowed paths per role (regex)
   "prod_command_patterns": ["\\bmake deploy-prod\\b"]}  # extra prod commands (regex)
Set DEVTEAM_GUARD=off in the environment to bypass it for one session.

Standard library only; needs Python 3.8+.
"""
import json
import os
import re
import sys

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
AGENT_TOOLS = {"Agent", "Task"}

SECRET_FILE = re.compile(
    r"(^|/)("
    r"\.env(\.(?!example$|sample$|template$|dist$|defaults$)[\w.-]+)?"
    r"|[^/]+\.(pem|key|p12|pfx|keystore|jks)"
    r"|id_(rsa|dsa|ecdsa|ed25519)(\.pub)?"
    r"|\.netrc|\.pgpass"
    r")$",
    re.IGNORECASE,
)

APPROVAL_TICKED = re.compile(
    r"^.*\[[xX]\]\s*(?:Approved to deploy to production|Design approved for implementation"
    r"|Product requirements approved|Architecture approved|Security testing authori[sz]ed).*$",
    re.MULTILINE | re.IGNORECASE,
)
SCOPE_FILLED = re.compile(
    r"\[[xX]\]\s*Security testing authori[sz]ed by:\s*(?!_)[^\s_][^\n]*?\bon:\s*(?!_)\S",
    re.IGNORECASE,
)
APPROVAL_FILLED = re.compile(
    r"\[[xX]\]\s*Approved to deploy to production by:\s*(?!_)[^\s_][^\n]*?\bon:\s*(?!_)\S",
    re.IGNORECASE,
)

TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|__mocks__|specs?|e2e|integration|testdata|test-?data|fixtures|"
    r"test-?utils|cypress|playwright)/"
    r"|(^|/)(test_[^/]+\.py|[^/]+_test\.(py|go|rs|exs?|rb|dart)|[^/]+\.(test|spec)\.[cm]?[jt]sx?"
    r"|conftest\.py|[^/]+Tests?\.(cs|java|kt|swift|m)|[^/]+_spec\.rb)$"
    r"|(^|/)(playwright|vitest|jest|cypress|karma)\.config\.[cm]?[jt]s$"
    r"|(^|/)(pytest\.ini|tox\.ini)$",
    re.IGNORECASE,
)

MEMORY = r"^\.claude/agent-memory(-local)?/"

# Agent names from before v0.5.0, kept so older copied installs still match.
ROLE_ALIASES = {"developer": "fullstack-developer", "backend": "backend-developer",
                "reviewer": "code-reviewer"}

AGENTS = ("supervisor", "planner", "backend-architect", "designer", "fullstack-developer",
          "backend-developer", "mobile-developer", "resources", "tester", "debugger",
          "code-reviewer", "architect-reviewer", "security-auditor", "penetration-tester", "deployer")
REVIEWERS = ("code-reviewer", "architect-reviewer", "security-auditor", "penetration-tester")
BUILDERS = ("fullstack-developer", "backend-developer", "mobile-developer", "debugger")

# Roles listed here may ONLY write paths matching one of these patterns.
ALLOW_ONLY = {
    "supervisor": [r"^\.devteam/", MEMORY],
    "planner": [r"^\.devteam/(product|project)/", MEMORY],
    "backend-architect": [r"^\.devteam/architecture/", MEMORY],
    "tester": [TEST_PATH.pattern, r"^\.devteam/bugs/", r"^\.devteam/release\.md$", MEMORY],
    "designer": [r"^\.devteam/design/", MEMORY],
}
for _r in REVIEWERS:
    ALLOW_ONLY[_r] = [MEMORY]
# Roles listed here may write anything EXCEPT these patterns.
DENY = {b: [r"^\.github/workflows/", r"^\.devteam/"] for b in BUILDERS}
PINNED_FILE = ".devteam/pinned.json"


def norm_role(name):
    name = (name or "").split(":")[-1].strip().lower()
    return ROLE_ALIASES.get(name, name)

FORCE_PUSH = re.compile(r"\bgit\b[^;&|\n]*\bpush\b[^;&|\n]*(\s--force(?!-with-lease)\b|\s-[a-zA-Z]*f\b|\s\+\S)")
WIPE = re.compile(
    r"\brm\s+(-[a-zA-Z]*[rR][a-zA-Z]*\s+)+(--\s+)?['\"]?(/|~|\$HOME|\.|\./|\*|\.git|\.devteam)/?['\"]?(\s|$|;|&|\|)"
)
SECRET_READERS = re.compile(
    r"(^|[\s;&|(])(cat|bat|less|more|head|tail|nl|od|xxd|hexdump|strings|grep|egrep|rg|awk|sed|cut|sort|base64|cp|scp|curl)\b"
)
SECRET_TOKEN = re.compile(
    r"(^|[\s=<'\"/])\.env(\.(?!example\b|sample\b|template\b|dist\b|defaults\b)[\w-]+)?(?=$|[\s'\";|&)])"
)

PROD_PATTERNS = [
    r"\bvercel\b[^;&|\n]*\s--prod\b",
    r"\bnetlify\s+deploy\b[^;&|\n]*\s--prod\b",
    r"\b(npm|pnpm|yarn|bun)\s+(npm\s+)?publish\b",
    r"\bcargo\s+publish\b",
    r"\btwine\s+upload\b",
    r"\b(uv|poetry|flit|hatch)\s+publish\b",
    r"\bgem\s+push\b",
    r"\bdotnet\s+nuget\s+push\b",
    r"\bfastlane\b[^;&|\n]*\b(release|deliver|supply|appstore|playstore)\b",
    r"\bgh\s+release\s+create\b(?![^;&|\n]*\s--(draft|prerelease)\b)",
    r"\b(terraform|tofu|pulumi)\s+(apply|up)\b[^;&|\n]*\b(prod|production)\b",
    r"\b(kubectl|helm)\s+(apply|create|delete|replace|patch|scale|set|rollout|upgrade|install|uninstall)\b"
    r"[^;&|\n]*\b(prod|production)\b",
    r"--(env|environment|stage|target)[=\s]+['\"]?(prod|production)\b",
]


def deny(reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "devteam guard: " + reason,
        }
    }))
    sys.exit(0)


def find_root(start):
    d = os.path.abspath(start)
    while True:
        if os.path.isdir(os.path.join(d, ".devteam")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def load_config(root):
    try:
        with open(os.path.join(root, ".devteam", "guard.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError):
        return {}


def rel_path(root, path, cwd):
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    rel = os.path.relpath(os.path.normpath(path), root).replace(os.sep, "/")
    # A subagent worktree lives under .claude/worktrees/<name>/; judge the path
    # inside the worktree, not the worktree folder itself.
    m = re.match(r"^\.claude/worktrees/[^/]+/(.*)$", rel)
    return m.group(1) if m else rel


def new_text(tool, ti):
    if tool == "Write":
        return ti.get("content") or ""
    if tool == "Edit":
        return ti.get("new_string") or ""
    if tool == "MultiEdit":
        return "\n".join(e.get("new_string") or "" for e in ti.get("edits") or [])
    if tool == "NotebookEdit":
        return ti.get("new_source") or ""
    return ""


def old_text(tool, ti, abspath):
    if tool == "Edit":
        return ti.get("old_string") or ""
    if tool == "MultiEdit":
        return "\n".join(e.get("old_string") or "" for e in ti.get("edits") or [])
    try:
        with open(abspath, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def production_approved(root):
    try:
        with open(os.path.join(root, ".devteam", "release.md"), encoding="utf-8") as f:
            return bool(APPROVAL_FILLED.search(f.read()))
    except OSError:
        return False


def check_write(tool, ti, role, root, cwd, cfg):
    path = ti.get("file_path") or ti.get("notebook_path") or ti.get("path") or ""
    if not path:
        return
    abspath = path if os.path.isabs(path) else os.path.join(cwd, path)
    rel = rel_path(root, path, cwd)

    if SECRET_FILE.search(rel):
        deny(f"'{rel}' looks like a secrets file. Put values in the platform's secret "
             "store and only list env var names in .env.example and .devteam/resources.md.")

    if not role:
        return  # the main session acts for the human; lane rules are for subagents

    ticked = set(m.strip() for m in APPROVAL_TICKED.findall(new_text(tool, ti)))
    if ticked:
        before = set(m.strip() for m in APPROVAL_TICKED.findall(old_text(tool, ti, abspath)))
        if not ticked <= before:
            deny("only the human can tick an approval line (production in release.md, or the "
                 "design, product, architecture or security-testing sign-off). Leave the box "
                 "unticked and escalate to the human.")

    if rel == PINNED_FILE:
        if role != "supervisor" or os.path.exists(abspath):
            deny("only the human's /devteam:run only: ... prompt sets or clears a pinned run. "
                 "Agents may not change .devteam/pinned.json.")

    if rel.startswith("../"):
        return  # outside the project: not ours to police

    extra = (cfg.get("write_paths") or {}).get(role) or []
    if role in ALLOW_ONLY:
        allowed = ALLOW_ONLY[role] + list(extra)
        if not any(re.search(p, rel) for p in allowed):
            deny(f"the {role} may not write '{rel}'. That file belongs to another role; "
                 "report what needs to change in your handoff report instead.")
    elif role in DENY:
        if any(re.search(p, rel) for p in extra):
            return
        for p in DENY[role]:
            if re.search(p, rel):
                owner = "the deployer" if "workflows" in p else "the supervisor"
                deny(f"the {role} may not write '{rel}'; it belongs to {owner}. Put the "
                     "change in your handoff report (STATE UPDATES) instead.")


def check_bash(ti, role, root, cfg):
    cmd = ti.get("command") or ""
    if FORCE_PUSH.search(cmd):
        deny("force-push rewrites shared history. Use a normal push, or "
             "--force-with-lease on your own branch after asking the human.")
    if WIPE.search(cmd):
        deny("this rm would wipe the repo, home folder, .git or .devteam.")
    if role and SECRET_READERS.search(cmd) and SECRET_TOKEN.search(cmd):
        deny("agents must not print or copy secret files such as .env. Read the "
             "variable names from .env.example instead.")
    if role and PINNED_TOUCH.search(cmd) and not re.match(r"^\s*(cat|head|less|grep|jq|test|ls)\b", cmd):
        deny("only the human's /devteam:run prompt sets or clears a pinned run. Agents may "
             "not change or remove .devteam/pinned.json.")
    if role == "penetration-tester":
        check_pentest_command(cmd, root)
    elif role == "security-auditor":
        check_local_only(cmd)
    patterns = PROD_PATTERNS + list(cfg.get("prod_command_patterns") or [])
    for p in patterns:
        try:
            hit = re.search(p, cmd, re.IGNORECASE)
        except re.error:
            continue
        if hit:
            if production_approved(root):
                return
            deny(f"'{hit.group(0).strip()}' looks like a production deploy or publish. It needs "
                 "the human approval line ticked and filled (name and date) in "
                 ".devteam/release.md first. Deploy to staging, or escalate.")


# --- network limits for the security roles ------------------------------------
PINNED_TOUCH = re.compile(r"pinned\.json")
NET_TOOLS = re.compile(
    r"(^|[\s;&|(])(curl|wget|http|https|httpie|nc|ncat|netcat|nmap|nikto|sqlmap|ffuf|gobuster|"
    r"dirb|dirsearch|wfuzz|nuclei|zap|zap-cli|zaproxy|testssl|sslscan|whatweb|wpscan|feroxbuster|"
    r"arjun|dalfox|commix|xsstrike|telnet|ssh|openssl\s+s_client)\b")
FORBIDDEN_PENTEST = re.compile(
    r"(^|[\s;&|(])(hydra|medusa|patator|ncrack|john|hashcat|crowbar|hping3|slowloris|slowhttptest|"
    r"t50|siege|ab|wrk|vegeta|locust|masscan|zmap|aircrack-ng|airodump-ng|aireplay-ng|reaver|wifite|"
    r"bettercap|ettercap|responder|setoolkit|gophish|evilginx2?|msfconsole|msfvenom|beef-xss|"
    r"theharvester|maltego|recon-ng|amass|subfinder|sherlock)\b", re.IGNORECASE)
URL_HOST = re.compile(r"\b[a-z][a-z0-9+.-]*://(?:[^/@\s]*@)?(\[[^\]]+\]|[^/:\s'\"?#]+)", re.IGNORECASE)
BARE_HOST = re.compile(
    r"^(localhost|\d{1,3}(?:\.\d{1,3}){3}|\[[0-9a-f:]+\]|[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,})"
    r"(?::\d+)?(?:/\S*)?$", re.IGNORECASE)
FILE_EXT = re.compile(r"\.(txt|json|xml|html?|log|md|ya?ml|sh|py|csv|js|ts|pem|key|out|cfg|conf|ini|toml)$",
                      re.IGNORECASE)
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]", "0.0.0.0", "host.docker.internal"}


def command_hosts(cmd):
    """Every host a network command names: URL hosts plus bare host arguments."""
    hosts = set(h.lower().strip("[]") for h in URL_HOST.findall(cmd))
    for seg in re.split(r"[;&|\n]+", cmd):
        if not NET_TOOLS.search(seg):
            continue
        for tok in seg.split():
            tok = tok.strip("'\"")
            if tok.startswith(("-", "@")) or "://" in tok:
                continue
            m = BARE_HOST.match(tok)
            if m and not FILE_EXT.search(m.group(1)):
                hosts.add(m.group(1).lower().strip("[]"))
    return hosts


def read_scope(root):
    """(authorised, targets, window) from .devteam/security/scope.md."""
    try:
        with open(os.path.join(root, ".devteam", "security", "scope.md"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return False, set(), None
    targets = set()
    m = re.search(r"^##\s*Targets\s*$(.*?)(?=^##\s|\Z)", text, re.MULTILINE | re.DOTALL)
    for line in (m.group(1) if m else "").splitlines():
        line = re.sub(r"<!--.*?-->", "", line).strip()
        hit = re.match(r"^[-*]\s+`?([^\s`]+)`?", line)
        if hit and not hit.group(1).startswith("_"):
            host = hit.group(1).lower()
            host = URL_HOST.findall(host)[0].lower() if "://" in host else re.sub(r":\d+$", "", host)
            targets.add(host.strip("[]"))
    window = re.search(r"Window:\s*(\d{4}-\d{2}-\d{2})\s*(?:to|-|–)\s*(\d{4}-\d{2}-\d{2})", text)
    return bool(SCOPE_FILLED.search(text)), targets, (window.groups() if window else None)


def check_pentest_command(cmd, root):
    hit = FORBIDDEN_PENTEST.search(cmd)
    if hit:
        deny(f"'{hit.group(2)}' is outside the penetration tester's rules: no brute force, "
             "password cracking, denial of service, mass scanning, wireless, phishing, social "
             "engineering, OSINT on people or exploitation frameworks.")
    if not NET_TOOLS.search(cmd) and not URL_HOST.search(cmd):
        return
    ok, targets, window = read_scope(root)
    if not ok:
        deny("no network testing until the human ticks and signs the authorisation line in "
             ".devteam/security/scope.md. Report blocked and escalate.")
    if window:
        import datetime
        today = datetime.date.today().isoformat()
        if not window[0] <= today <= window[1]:
            deny(f"today ({today}) is outside the testing window {window[0]} to {window[1]} in "
                 ".devteam/security/scope.md.")
    outside = sorted(h for h in command_hosts(cmd) if h not in targets)
    if outside:
        deny(f"{', '.join(outside)} is not in the Targets list of .devteam/security/scope.md. "
             "Test only the hosts the human authorised.")


def check_local_only(cmd):
    outside = sorted(h for h in command_hosts(cmd) if h not in LOCAL_HOSTS)
    if outside:
        deny(f"the security auditor proves findings against localhost only; {', '.join(outside)} "
             "is not local. Never send traffic to staging, production or third parties.")


# --- reviewer isolation -------------------------------------------------------
BRIEF_HEADER = "REVIEW BRIEF"
BRIEF_FIELDS = ("TASK", "DONE-CONDITION", "DIFF", "WORKTREE")
BRIEF_TEMPLATE = ("REVIEW BRIEF\nTASK: <task or bug ID>\nDONE-CONDITION: <copied verbatim from "
                  "plan.md, or the bug's Expected section>\nDIFF: <phase-branch>...<task-branch>\n"
                  "WORKTREE: <absolute path, optional>")
TASK_ID = re.compile(r"^[A-Za-z][A-Za-z0-9]*-\d+$")
BUG_ID = re.compile(r"^BUG-\d+$", re.IGNORECASE)
GIT_RANGE = re.compile(r"^[\w./@^~-]+\.\.\.?[\w./@^~-]+$")
LOG_FILE = re.compile(r"(^|[\s'\"=/])\.devteam/log\.md\b")


def norm(text):
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    return " ".join(text.split()).strip().lower()


def parse_brief(prompt):
    """Return (fields, error). Only the four fixed fields are allowed."""
    lines = [ln.rstrip() for ln in (prompt or "").strip().splitlines()]
    if not lines or lines[0].strip() != BRIEF_HEADER:
        return None, f"the first line must be exactly '{BRIEF_HEADER}'"
    fields, current = {}, None
    for line in lines[1:]:
        if not line.strip():
            current = None
            continue
        m = re.match(r"^([A-Z-]+):\s*(.*)$", line.strip())
        if m and m.group(1) in BRIEF_FIELDS:
            key = m.group(1)
            if key in fields:
                return None, f"the field {key} appears twice"
            fields[key], current = m.group(2).strip(), key
        elif current == "DONE-CONDITION":
            fields[current] += " " + line.strip()
        else:
            return None, f"it contains a line the template does not allow: '{line.strip()[:60]}'"
    for key in ("TASK", "DONE-CONDITION", "DIFF"):
        if not fields.get(key):
            return None, f"the field {key} is missing or empty"
    return fields, None


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip())
    if cells and cells[0] == "":
        cells = cells[1:]
    if cells and cells[-1] == "":
        cells = cells[:-1]
    return [c.strip() for c in cells]


def plan_done_condition(root, task_id):
    """The 'Done when' cell of task_id in .devteam/plan.md, '' if the task has no
    such cell, or None if the task is not in the plan."""
    try:
        with open(os.path.join(root, ".devteam", "plan.md"), encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    id_col = done_col = None
    found = None
    for line in lines:
        if not line.strip().startswith("|"):
            id_col = done_col = None
            continue
        cells = split_row(line)
        lower = [c.lower() for c in cells]
        if "id" in lower:
            id_col = lower.index("id")
            done_col = next((i for i, c in enumerate(lower) if c.startswith("done")), None)
            continue
        if id_col is None or id_col >= len(cells) or cells[id_col].lower() != task_id.lower():
            continue
        if done_col is not None and done_col < len(cells):
            return cells[done_col]
        found = ""
    return found


def bug_expected(root, bug_id):
    folder = os.path.join(root, ".devteam", "bugs")
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return None
    for name in names:
        if re.match(re.escape(bug_id) + r"(\b|[-_.])", name, re.IGNORECASE) and name.endswith(".md"):
            with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as f:
                m = re.search(r"^##\s*Expected\s*$(.*?)(?=^##\s|\Z)", f.read(), re.MULTILINE | re.DOTALL)
            return m.group(1) if m else ""
    return None


def plan_has_task(root, task_id):
    return plan_done_condition(root, task_id) is not None


def generic_brief(prompt, header, allowed, required):
    lines = [ln.rstrip() for ln in (prompt or "").strip().splitlines()]
    if not lines or lines[0].strip() != header:
        return None, f"the first line must be exactly '{header}'"
    fields = {}
    for line in lines[1:]:
        if not line.strip():
            continue
        m = re.match(r"^([A-Z-]+):\s*(.*)$", line.strip())
        if not m or m.group(1) not in allowed:
            return None, f"it contains a line the template does not allow: '{line.strip()[:60]}'"
        if m.group(1) in fields:
            return None, f"the field {m.group(1)} appears twice"
        fields[m.group(1)] = m.group(2).strip()
    for key in required:
        if not fields.get(key):
            return None, f"the field {key} is missing or empty"
    return fields, None


OTHER_BRIEFS = {
    "architect-reviewer": ("ARCH BRIEF", ("TASK", "MODE", "TARGET", "WORKTREE"), ("TASK", "MODE", "TARGET"),
                           "ARCH BRIEF\nTASK: <task ID in plan.md>\nMODE: design | code\nTARGET: "
                           "<.devteam/architecture/... for design, or phase-branch...task-branch for code>\n"
                           "WORKTREE: <absolute path, optional>"),
    "security-auditor": ("SECURITY BRIEF", ("TASK", "MODE", "TARGET", "WORKTREE"), ("TASK", "MODE", "TARGET"),
                         "SECURITY BRIEF\nTASK: <task ID in plan.md>\nMODE: system | api\nTARGET: "
                         "<git ref or range, e.g. phase-2 or main...phase-2>\nWORKTREE: <absolute path, optional>"),
    "penetration-tester": ("PENTEST BRIEF", ("TASK", "SCOPE"), ("TASK", "SCOPE"),
                           "PENTEST BRIEF\nTASK: <task ID in plan.md>\nSCOPE: .devteam/security/scope.md"),
}
GIT_REF = re.compile(r"^[\w./@^~-]+(\.\.\.?[\w./@^~-]+)?$")


def check_other_brief(target, ti, root):
    header, allowed, required, template = OTHER_BRIEFS[target]
    fields, err = generic_brief(ti.get("prompt"), header, allowed, required)
    if err:
        deny(f"the {target} gets only its fixed brief, and this prompt does not match it: {err}. "
             "Leave out the author's report, reasoning and your own opinion. Template:\n" + template)
    task = fields["TASK"]
    if not TASK_ID.match(task) or not plan_has_task(root, task):
        deny(f"TASK must be one task ID that is in .devteam/plan.md, not '{task[:40]}'.")
    wt = fields.get("WORKTREE")
    if wt and not os.path.isabs(wt):
        deny("WORKTREE must be an absolute path.")
    if target == "architect-reviewer":
        mode, tgt = fields["MODE"].lower(), fields["TARGET"]
        if mode == "design":
            if not re.match(r"^\.devteam/architecture/[\w./-]+$", tgt) or ".." in tgt:
                deny("in design mode TARGET must be a path under .devteam/architecture/.")
        elif mode == "code":
            if not GIT_RANGE.match(tgt):
                deny("in code mode TARGET must be a git range such as phase-1...task-branch.")
        else:
            deny("MODE must be design or code.")
    elif target == "security-auditor":
        if fields["MODE"].lower() not in ("system", "api"):
            deny("MODE must be system or api.")
        if not GIT_REF.match(fields["TARGET"]):
            deny("TARGET must be a git ref or range, with nothing else on the line.")
    elif target == "penetration-tester":
        if fields["SCOPE"] != ".devteam/security/scope.md":
            deny("SCOPE must be exactly .devteam/security/scope.md.")
        ok, targets, _ = read_scope(root)
        if not ok or not targets:
            deny("the human has not signed .devteam/security/scope.md, or it lists no Targets. "
                 "Ask the human to fill and sign it before any penetration test.")


def read_pinned(root):
    try:
        with open(os.path.join(root, PINNED_FILE), encoding="utf-8") as f:
            data = json.load(f)
        agents = [norm_role(a) for a in data.get("agents") or []]
        return agents or None
    except (OSError, ValueError, AttributeError):
        return None


def check_spawn(ti, role, root):
    target = norm_role(ti.get("subagent_type") or "")
    if role in AGENTS and role != "supervisor":
        deny(f"only the supervisor assigns work. The {role} may not start other agents; "
             "report what you need under OPEN ISSUES instead.")
    if role == "supervisor":
        pinned = read_pinned(root)
        if pinned is not None and target not in pinned and target != "code-reviewer":
            deny(f"this is a pinned run: the human named only {', '.join(pinned)} (plus the "
                 f"code-reviewer for every change). Do not bring in {target or 'another agent'}; "
                 "report blocked and ask the human.")
    if target == "code-reviewer":
        check_review_brief(ti, root)
    elif target in OTHER_BRIEFS:
        check_other_brief(target, ti, root)


def check_review_brief(ti, root):
    fields, err = parse_brief(ti.get("prompt"))
    if err:
        deny(f"the code-reviewer gets only the fixed review brief, and this prompt does not match it: {err}. "
             "Leave out the author's report, reasoning and your own opinion. Template:\n" + BRIEF_TEMPLATE)
    task = fields["TASK"]
    if not TASK_ID.match(task):
        deny(f"TASK must be one task or bug ID such as T-004 or BUG-0002, not '{task[:40]}'.")
    if not GIT_RANGE.match(fields["DIFF"]):
        deny("DIFF must be a git range such as phase-1...task-branch, with nothing else on the line.")
    wt = fields.get("WORKTREE")
    if wt and not os.path.isabs(wt):
        deny("WORKTREE must be an absolute path to the task's worktree.")
    if BUG_ID.match(task):
        expected, source = bug_expected(root, task), f".devteam/bugs/{task.upper()}*.md (Expected section)"
        if expected is None:
            deny(f"no bug file for {task} in .devteam/bugs/.")
    else:
        expected, source = plan_done_condition(root, task), f"the 'Done when' column of {task} in .devteam/plan.md"
        if expected is None:
            deny(f"{task} is not in .devteam/plan.md. Add it with its done-condition before review.")
        if not expected.strip():
            deny(f"{task} has no done-condition in .devteam/plan.md. Give the task table a 'Done when' "
                 "column (see the init skill's plan.md template), fill it in, then send the brief.")
    if norm(fields["DONE-CONDITION"]) != norm(expected):
        deny(f"DONE-CONDITION must be copied word for word from {source}, so nothing written after "
             "the build can reach the reviewer.")


def check_reviewer_read(tool, ti, role, root, cwd):
    if role not in REVIEWERS:
        return
    if tool == "Bash":
        if LOG_FILE.search(ti.get("command") or ""):
            deny(f"the {role} may not read .devteam/log.md. Judge the work on its own.")
        return
    path = ti.get("file_path") or ti.get("path") or ""
    if path and rel_path(root, path, cwd) in (".devteam/log.md", ".devteam"):
        deny(f"the {role} may not read .devteam/log.md (audit verdicts and handoff summaries). "
             "Judge the work on its own; read project.md, plan.md and bug reports directly.")


# --- pinned runs: set from the human's own prompt ------------------------------
RUN_PROMPT = re.compile(r"^\s*/devteam[:-]run\b(.*)$", re.DOTALL | re.IGNORECASE)
ONLY = re.compile(r"\bonly:\s*(.*?)(?:\s+--(?:\s|$)|\n|$)", re.IGNORECASE)


def block_prompt(reason):
    print(json.dumps({"decision": "block", "reason": "devteam guard: " + reason}))
    sys.exit(0)


def handle_prompt(data, root):
    m = RUN_PROMPT.match(data.get("prompt") or "")
    if not m:
        return
    path = os.path.join(root, PINNED_FILE)
    only = ONLY.search(m.group(1))
    if not only:
        if os.path.exists(path):
            os.remove(path)
        return
    names = [n for n in re.split(r"[\s,]+", only.group(1).strip()) if n]
    agents, unknown = [], []
    for n in names:
        a = norm_role(n)
        if a in AGENTS and a != "supervisor":
            if a not in agents:
                agents.append(a)
        else:
            unknown.append(n)
    if unknown or not agents:
        block_prompt(f"cannot pin {', '.join(unknown) or 'nobody'}. Name one or more of: "
                     f"{', '.join(a for a in AGENTS if a != 'supervisor')}. "
                     "Example: /devteam:run only: debugger, backend-developer -- fix the login 500")
    import datetime
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"agents": agents, "plus": ["code-reviewer"], "set_by": "human prompt",
                   "at": datetime.datetime.now().isoformat(timespec="seconds")}, f, indent=2)
        f.write("\n")


def main():
    if os.environ.get("DEVTEAM_GUARD", "").lower() in ("off", "0", "false"):
        return
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    cwd = data.get("cwd") or os.getcwd()
    root = find_root(cwd)
    if not root:
        return
    cfg = load_config(root)
    if cfg.get("enabled") is False:
        return
    if data.get("hook_event_name") == "UserPromptSubmit":
        handle_prompt(data, root)
        return
    role = norm_role(data.get("agent_type"))
    tool = data.get("tool_name") or ""
    ti = data.get("tool_input") or {}
    if tool in WRITE_TOOLS:
        check_write(tool, ti, role, root, cwd, cfg)
    elif tool == "Bash":
        check_reviewer_read(tool, ti, role, root, cwd)
        check_bash(ti, role, root, cfg)
    elif tool in ("Read", "Grep"):
        check_reviewer_read(tool, ti, role, root, cwd)
    elif tool in AGENT_TOOLS:
        check_spawn(ti, role, root)


if __name__ == "__main__":
    main()
