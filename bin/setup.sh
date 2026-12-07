#!/bin/zsh
# Creates the Notion database (columns, views, icon),
# then writes its IDs into ~/.config/task-inbox/config.json.
# Runs automatically from install.sh / run.sh when config.json has no Notion IDs yet.
# Usage: bin/setup.sh [--force]   (--force = create a new database even if IDs exist)
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
CONF="${TASK_INBOX_CONFIG:-$HOME/.config/task-inbox}"
[ -f "$CONF/env" ] && source "$CONF/env"
CFG() { python3 -I "$REPO/bin/build_prompt.py" "$@"; }

if [ "${1:-}" != "--force" ] && [ "$(CFG needs-setup)" = "0" ]; then
  echo "Notion already set up ($(CFG get notion.data_source)). Use --force to create a new one."
  exit 0
fi

echo "Creating the Notion database (takes ~1 minute)..."
if [ "$(CFG agent)" = "codex" ]; then
  CARGS=(); for a in "${(@f)$(CFG codex-args setup)}"; do CARGS+=(-c "$a"); done
  OUT=$(codex exec --skip-git-repo-check --sandbox read-only "${CARGS[@]}" "$(CFG setup-prompt)" </dev/null)
else
  SETUP_TOOLS=("${(@f)$(CFG setup-tools)}")
  OUT=$(claude -p "$(CFG setup-prompt)" --permission-mode dontAsk --allowedTools "${SETUP_TOOLS[@]}")
fi
echo "$OUT" | grep -v "TASK_INBOX_IDS" | tail -5
LINE=$(echo "$OUT" | grep "TASK_INBOX_IDS" | tail -1)
if [ -z "$LINE" ]; then echo "❌ Setup did not report IDs. Output above; try again or create it by hand (docs/notion-setup.md)."; exit 1; fi
echo "$LINE" | CFG save-ids
