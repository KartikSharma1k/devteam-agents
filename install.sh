#!/usr/bin/env bash
# Copy the devteam agents and skills into a project (or your user folder) without
# using the plugin system. Usage:
#   ./install.sh /path/to/your/repo      # project scope: <repo>/.claude/
#   ./install.sh --user                  # every project: ~/.claude/
set -euo pipefail
SRC="$(cd "$(dirname "$0")/plugins/devteam" && pwd)"
if [[ "${1:-}" == "--user" ]]; then DEST="$HOME/.claude"
elif [[ -n "${1:-}" ]]; then DEST="$(cd "$1" && pwd)/.claude"
else echo "usage: $0 <repo-path> | --user" >&2; exit 1; fi

mkdir -p "$DEST/agents" "$DEST/skills"
for f in "$SRC"/agents/*.md; do
  if [[ -e "$DEST/agents/$(basename "$f")" ]]; then
    echo "skip (exists): agents/$(basename "$f")"
  else
    cp "$f" "$DEST/agents/"
  fi
done
# Skills are renamed devteam-init / devteam-run / devteam-status so they do not
# clash with built-in commands such as /init.
for s in init run status; do
  d="$DEST/skills/devteam-$s"
  if [[ -e "$d" ]]; then echo "skip (exists): skills/devteam-$s"; continue; fi
  cp -R "$SRC/skills/$s" "$d"
  sed -i.bak -e "s/^name: $s\$/name: devteam-$s/" \
             -e 's#/devteam:init#/devteam-init#g; s#/devteam:run#/devteam-run#g; s#/devteam:status#/devteam-status#g' \
             "$d/SKILL.md" && rm -f "$d/SKILL.md.bak"
done
for f in "$DEST"/agents/{supervisor,developer,resources,backend,tester,deployer}.md; do
  sed -i.bak -e 's#/devteam:init#/devteam-init#g; s#/devteam:run#/devteam-run#g' "$f" && rm -f "$f.bak"
done
echo "Installed devteam into $DEST"
echo "Next: open Claude Code in your repo and run /devteam-init"
