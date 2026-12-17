#!/usr/bin/env python3
"""devteam guard: a PreToolUse hook that turns the team's "Never" rules into checks.

It runs before every Write/Edit/MultiEdit/NotebookEdit/Bash/Read/Grep/Agent call and denies:
  * writes to secret files (.env, keys, certificates), by anyone;
  * a subagent ticking a human approval box: production in release.md, or the
    design sign-off in .devteam/design/approval.md;
  * writes outside a role's lane (tester -> tests only, supervisor -> .devteam/ only,
    designer -> .devteam/design/ only, developer/backend -> not CI or team state);
  * force-push and wiping the repo, .git or .devteam;
  * subagents printing secret files (cat .env, ...);
  * production deploy/publish commands until release.md carries the human approval;
  * spawning the reviewer with anything but the fixed review brief (task ID,
    done-condition copied from plan.md or the bug's Expected section, diff range,
    optional worktree path), so no developer justification reaches the reviewer;
  * the reviewer reading .devteam/log.md, where audit verdicts and handoff
    summaries live.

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
    r"^.*\[[xX]\]\s*(?:Approved to deploy to production|Design approved for implementation).*$",
    re.MULTILINE | re.IGNORECASE,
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

# Roles listed here may ONLY write paths matching one of these patterns.
ALLOW_ONLY = {
    "supervisor": [r"^\.devteam/", MEMORY],
    "tester": [TEST_PATH.pattern, r"^\.devteam/bugs/", r"^\.devteam/release\.md$", MEMORY],
    "reviewer": [MEMORY],
    "designer": [r"^\.devteam/design/", MEMORY],
}
# Roles listed here may write anything EXCEPT these patterns.
DENY = {
    "developer": [r"^\.github/workflows/", r"^\.devteam/"],
    "backend": [r"^\.github/workflows/", r"^\.devteam/"],
}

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
            deny("only the human can tick an approval line (production deploy in "
                 "release.md, design sign-off in .devteam/design/approval.md). Leave the "
                 "box unticked and escalate to the human.")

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


def check_review_brief(ti, root):
    if (ti.get("subagent_type") or "").split(":")[-1].strip().lower() != "reviewer":
        return
    fields, err = parse_brief(ti.get("prompt"))
    if err:
        deny(f"the reviewer gets only the fixed review brief, and this prompt does not match it: {err}. "
             "Leave out the developer's report, reasoning and your own opinion. Template:\n" + BRIEF_TEMPLATE)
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
    if role != "reviewer":
        return
    if tool == "Bash":
        if LOG_FILE.search(ti.get("command") or ""):
            deny("the reviewer may not read .devteam/log.md. Judge the diff on its own.")
        return
    path = ti.get("file_path") or ti.get("path") or ""
    if path and rel_path(root, path, cwd) in (".devteam/log.md", ".devteam"):
        deny("the reviewer may not read .devteam/log.md (audit verdicts and handoff summaries). "
             "Judge the diff on its own; read project.md, plan.md and bug reports directly.")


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
    role = (data.get("agent_type") or "").split(":")[-1].strip().lower()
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
        check_review_brief(ti, root)


if __name__ == "__main__":
    main()
