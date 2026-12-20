#!/usr/bin/env bash
# Copy the devteam agents, skills and guard hook into a project (or your user
# folder) without using the plugin system.
#
# Usage:
#   ./install.sh /path/to/your/repo            # project scope: <repo>/.claude/
#   ./install.sh --user                        # every project: ~/.claude/
#   ./install.sh --update /path/to/your/repo   # overwrite devteam files with this version
#   ./install.sh --update --user
#
# Without --update, files that already exist are left alone, so your own edits
# are safe. With --update, the devteam agents, skills and guard are replaced;
# nothing else in .claude/ is touched.
set -euo pipefail

SRC="$(cd "$(dirname "$0")/plugins/devteam" && pwd)"
AGENTS=(supervisor planner backend-architect designer fullstack-developer backend-developer
        mobile-developer resources tester debugger code-reviewer architect-reviewer
        security-auditor penetration-tester deployer)
SKILLS=(init run status)
UPDATE=0
SCOPE=""

usage() { echo "usage: $0 [--update] <repo-path> | [--update] --user" >&2; exit 1; }

for arg in "$@"; do
  case "$arg" in
    --update) UPDATE=1 ;;
    --user) SCOPE="user" ;;
    -h|--help) usage ;;
    -*) echo "unknown option: $arg" >&2; usage ;;
    *) [[ -z "$SCOPE" ]] || usage; SCOPE="$arg" ;;
  esac
done
[[ -n "$SCOPE" ]] || usage

if [[ "$SCOPE" == "user" ]]; then
  DEST="$HOME/.claude"
  GUARD_CMD="python3 \"$DEST/hooks/devteam-guard.py\""
else
  [[ -d "$SCOPE" ]] || { echo "not a directory: $SCOPE" >&2; exit 1; }
  DEST="$(cd "$SCOPE" && pwd)/.claude"
  # shellcheck disable=SC2016  # expanded later by Claude Code, not here
  GUARD_CMD='python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/devteam-guard.py"'
fi

# sed -i differs between GNU and BSD; write to a temp file instead.
rewrite() {
  local f="$1"; shift
  sed "$@" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
}
# Command names differ outside the plugin: /devteam:run -> /devteam-run.
unprefix() {
  rewrite "$1" -e 's#/devteam:init#/devteam-init#g; s#/devteam:run#/devteam-run#g; s#/devteam:status#/devteam-status#g'
}

mkdir -p "$DEST/agents" "$DEST/skills" "$DEST/hooks"

for a in "${AGENTS[@]}"; do
  dst="$DEST/agents/$a.md"
  if [[ -e "$dst" && $UPDATE -eq 0 ]]; then echo "skip (exists): agents/$a.md"; continue; fi
  cp "$SRC/agents/$a.md" "$dst"
  unprefix "$dst"
  echo "installed: agents/$a.md"
done

# Agents renamed in v0.5.0. On --update, remove the old copies so two agents do
# not claim the same job.
if [[ $UPDATE -eq 1 ]]; then
  for old in developer backend reviewer; do
    if [[ -e "$DEST/agents/$old.md" ]] && grep -q "devteam" "$DEST/agents/$old.md"; then
      rm -f "$DEST/agents/$old.md"; echo "removed (renamed): agents/$old.md"
    fi
  done
fi

# Skills are renamed devteam-init / devteam-run / devteam-status so they do not
# clash with built-in commands such as /init.
for s in "${SKILLS[@]}"; do
  d="$DEST/skills/devteam-$s"
  if [[ -e "$d" && $UPDATE -eq 0 ]]; then echo "skip (exists): skills/devteam-$s"; continue; fi
  rm -rf "$d"
  cp -R "$SRC/skills/$s" "$d"
  # Agent names are bare outside the plugin: devteam:supervisor -> supervisor.
  rewrite "$d/SKILL.md" -e "s/^name: $s\$/name: devteam-$s/" -e 's/^agent: devteam:/agent: /'
  while IFS= read -r -d '' f; do unprefix "$f"; done < <(find "$d" -name '*.md' -print0)
  echo "installed: skills/devteam-$s"
done

# Guard hook: copy the script and register it in settings.json.
cp "$SRC/hooks/guard.py" "$DEST/hooks/devteam-guard.py"
chmod +x "$DEST/hooks/devteam-guard.py"
echo "installed: hooks/devteam-guard.py"

SETTINGS="$DEST/settings.json"
if command -v python3 >/dev/null 2>&1; then
  python3 - "$SETTINGS" "$GUARD_CMD" <<'PY'
import json, os, sys
path, cmd = sys.argv[1], sys.argv[2]
data = {}
if os.path.exists(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
hooks = data.setdefault("hooks", {})
for event, matcher in (("PreToolUse", "Write|Edit|MultiEdit|NotebookEdit|Bash|Read|Grep|Agent|Task"),
                       ("UserPromptSubmit", None)):
    groups = hooks.setdefault(event, [])
    groups[:] = [g for g in groups
                 if not any("devteam-guard.py" in (h.get("command") or "") for h in g.get("hooks", []))]
    group = {"hooks": [{"type": "command", "command": cmd, "timeout": 10}]}
    if matcher:
        group = {"matcher": matcher, **group}
    groups.append(group)
with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
    f.write("\n")
print("registered guard hook in " + path)
PY
else
  cat <<MSG
python3 was not found, so the guard hook was not registered and will not run.
Install Python 3.8+ and re-run this script, or add this to $SETTINGS by hand:
  "hooks": {"PreToolUse": [{"matcher": "Write|Edit|MultiEdit|NotebookEdit|Bash|Read|Grep|Agent|Task",
    "hooks": [{"type": "command", "command": "$GUARD_CMD"}]}],
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "$GUARD_CMD"}]}]}
MSG
fi

echo "Installed devteam into $DEST"
echo "Next: open Claude Code in your repo and run /devteam-init"
