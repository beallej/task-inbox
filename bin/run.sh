#!/bin/zsh
# One scan run. Started by launchd at the times in config.json (see bin/install.sh).
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
DATA="${TASK_INBOX_DATA:-$HOME/.task-inbox}"
export PATH="${TASK_INBOX_PATH:-$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin}"
[ -f "$HOME/.config/task-inbox/env" ] && source "$HOME/.config/task-inbox/env"   # e.g. PATH with node/claude
export UV_HTTP_TIMEOUT=300
CFG() { python3 -I "$REPO/bin/build_prompt.py" "$@"; }

mkdir -p "$DATA/logs" "$DATA/state" "$DATA/runs"
exec >>"$DATA/logs/$(date +%Y-%m).log" 2>&1
echo "=== run start $(date '+%Y-%m-%d %H:%M:%S')"

LOCK="$DATA/state/lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  OLD=$(cat "$LOCK/pid" 2>/dev/null)
  if [ -n "$OLD" ] && kill -0 "$OLD" 2>/dev/null; then echo "another run is in progress (pid $OLD), skipping"; exit 0; fi
  echo "a previous run died without cleaning up (Mac asleep or shut down?): removing its stale lock"
  rm -rf "$LOCK"; mkdir "$LOCK" || exit 1
fi
echo $$ >"$LOCK/pid"
trap 'rm -rf "$LOCK"' EXIT

# first run on a new computer: create the Notion database automatically
if [ "$(CFG needs-setup)" = "1" ]; then
  zsh "$REPO/bin/setup.sh" || { echo "=== run FAILED: Notion setup failed"; exit 1; }
fi

SINCE=$(cat "$DATA/state/last_run" 2>/dev/null || date -u -v-1d '+%Y-%m-%dT%H:%M:%SZ')
NOW=$(date -u '+%Y-%m-%dT%H:%M:%SZ')
RUN="$DATA/runs/$(date +%Y-%m-%dT%H%M)"
mkdir -p "$RUN"; chmod 700 "$RUN"

# Beeper Desktop must be running if any Beeper source is configured
if [ -n "$(CFG get sources.beeper | tr -d '[]')" ] && ! pgrep -xq "Beeper Desktop"; then
  open -g -a "Beeper Desktop"; sleep 45
fi

# 1) collect (no AI, read-only)
CFG imap | while IFS=$'\t' read -r account file; do
  python3 -I "$REPO/bin/imap_fetch.py" "$account" 2 >"$RUN/$file" 2>"$RUN/$file.err" || echo "imap failed: $account"
done
if [ "$(CFG whatsapp)" = "1" ]; then
  # the WhatsApp Mac app only updates its message file while it is open
  if ! pgrep -xq WhatsApp; then open -g -a WhatsApp 2>/dev/null && sleep 60; fi
  WARGS=(${(f)"$(CFG whatsapp-args)"})
  python3 -I "$REPO/bin/whatsapp_fetch.py" --since "$SINCE" "${WARGS[@]}" >"$RUN/whatsapp.json" 2>"$RUN/whatsapp.err" \
    || echo "whatsapp failed: $(head -c 300 "$RUN/whatsapp.err")"
fi
if [ "$(CFG linkedin)" = "1" ]; then
  python3 -I "$REPO/bin/linkedin_read.py" inbox 30 >"$RUN/linkedin_inbox.txt" 2>"$RUN/linkedin.err" || echo "linkedin failed"
fi

# 2) the AI (Claude Code or Codex), restricted to what config.json allows
PROMPT=$(CFG prompt --run-dir "$RUN" --since "$SINCE" --now "$NOW")
cd "$RUN"
if [ "$(CFG agent)" = "codex" ]; then
  # read-only sandbox, never asks, Notion/Beeper limited to read + Notion row writes (see build_prompt.py)
  CARGS=(); for a in "${(@f)$(CFG codex-args)}"; do CARGS+=(-c "$a"); done
  codex exec --skip-git-repo-check --sandbox read-only "${CARGS[@]}" "$PROMPT" </dev/null
else
  TOOLS=("${(@f)$(CFG tools)}")
  claude -p "$PROMPT" --permission-mode dontAsk --add-dir "$RUN" --allowedTools "${TOOLS[@]}"
fi
STATUS=$?

if [ $STATUS -eq 0 ]; then
  echo "$NOW" >"$DATA/state/last_run"
  echo "=== run ok $(date '+%H:%M:%S')"
else
  echo "=== run FAILED ($(CFG agent) exit $STATUS), will rescan from $SINCE next time"
fi

# private message copies: keep only the last 2 days
find "$DATA/runs" -mindepth 1 -maxdepth 1 -type d -mtime +2 -exec rm -rf {} +
