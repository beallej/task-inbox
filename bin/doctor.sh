#!/bin/zsh
# Health check in plain language. Safe to share: no passwords, no message contents, emails are masked.
# Usage: zsh bin/doctor.sh
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
CONF="${TASK_INBOX_CONFIG:-$HOME/.config/task-inbox}"
DATA="${TASK_INBOX_DATA:-$HOME/.task-inbox}"
[ -f "$CONF/env" ] && source "$CONF/env"
CFG() { python3 -I "$REPO/bin/build_prompt.py" "$@"; }
mask() { sed -E 's/([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+)/\1***@\2/g'; }
OK=0; BAD=0
ok()   { echo "✅ $1"; OK=$((OK+1)); }
bad()  { echo "❌ $1"; echo "   👉 $2"; BAD=$((BAD+1)); }
warn() { echo "⚠️  $1"; }

echo "────────── task-inbox doctor ($(date '+%Y-%m-%d %H:%M')) ──────────"
echo "macOS $(sw_vers -productVersion 2>/dev/null) · repo version $(git -C "$REPO" log -1 --format=%h 2>/dev/null || echo '?')"

# 1. Python
if command -v python3 >/dev/null; then ok "Python 3 found ($(python3 --version 2>&1))"
else bad "Python 3 is missing" "Run: xcode-select --install   (then run this check again)"; fi

# 2. Config
if [ ! -f "$CONF/config.json" ]; then
  bad "No settings file yet ($CONF/config.json)" "Ask your AI helper: \"Set me up, follow AGENTS.md\""
  echo "──────────"; echo "$OK ok, $BAD problem(s)"; exit 1
fi
if ! python3 -I -c "import json,sys; json.load(open(sys.argv[1]))" "$CONF/config.json" 2>/dev/null; then
  bad "Settings file has a typo (not valid JSON)" "Ask your AI helper: \"Fix the JSON in ~/.config/task-inbox/config.json\""
  echo "──────────"; echo "$OK ok, $BAD problem(s)"; exit 1
fi
ok "Settings file found"
AI="$(CFG agent)"
echo "   AI that runs the scan: $AI"
CFG check | while read -r line; do [ -n "$line" ] && echo "❌ $line" | mask; done
[ -n "$(CFG check)" ] && BAD=$((BAD+1))

# 3. The AI command line tool
if command -v "$AI" >/dev/null; then
  ok "$AI is installed ($("$AI" --version 2>/dev/null | head -1))"
  if [ "$AI" = "codex" ]; then
    if codex login status >/dev/null 2>&1; then ok "Codex is logged in"
    else bad "Codex is not logged in (for the automatic runs)" "Run in Terminal: codex login"; fi
    MCP="$(codex mcp list 2>/dev/null)"
    if echo "$MCP" | grep -qiw notion; then ok "Notion is connected to Codex"
    else bad "Notion is not connected to Codex" "Run: codex mcp add notion --url https://mcp.notion.com/mcp   then: codex mcp login notion"; fi
    if [ -n "$(CFG get sources.beeper | tr -d '[]')" ]; then
      echo "$MCP" | grep -qi beeper && ok "Beeper is connected to Codex" \
        || bad "Beeper is in your settings but not connected to Codex" "See README.md → \"Optional: WhatsApp, step by step\" → Beeper option"
    fi
  fi
else
  bad "$AI is not found by the scan" "Open Terminal, run: which $AI   then delete ~/.config/task-inbox/env and run: zsh bin/install.sh"
fi

# 4. Notion list
if [ "$(CFG needs-setup)" = "0" ]; then ok "Notion list is created"
else warn "Notion list not created yet (it is created automatically by: zsh bin/install.sh)"; fi

# 5. Email passwords (only checks they exist, never prints them)
while IFS=$'\t' read -r account file; do
  [ -z "$account" ] && continue
  if security find-generic-password -s task-inbox-imap -a "$account" >/dev/null 2>&1; then
    ok "Email password saved for $(echo "$account" | mask)"
  else
    bad "No email password saved for $(echo "$account" | mask)" \
      "README → \"Gmail app password, step by step\", part C (use your full address)"
  fi
done < <(CFG imap)

# 5b. WhatsApp (Mac app file): only checks access and freshness, never reads message text
if [ "$(CFG whatsapp)" = "1" ]; then
  if [ ! -d "/Applications/WhatsApp.app" ]; then
    bad "WhatsApp for Mac is not installed" "Install it from the Mac App Store, open it and link it to your phone (README → WhatsApp)"
  elif OUT=$(python3 -I "$REPO/bin/whatsapp_fetch.py" --since "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" 2>&1); then
    NEWEST=$(echo "$OUT" | python3 -I -c "import json,sys; print(json.load(sys.stdin)['newest_message'] or 'none')" 2>/dev/null)
    ok "WhatsApp can be read (newest message: $NEWEST)"
  elif [ -z "${ORCA_APP_VERSION:-}" ]; then
    warn "WhatsApp can't be read from here. That's normal in Terminal: only Orca has the permission. Run this check from Orca to test it."
  else
    bad "Orca can't read WhatsApp" "System Settings → Privacy & Security → Full Disk Access → turn on Orca, then quit and reopen Orca"
  fi
fi

# 6. Schedule
if [ "$(CFG scheduler)" = "orca" ]; then
  ok "Schedule: run by your Orca bot (check its scheduled tasks in Orca)"
elif launchctl print "gui/$(id -u)/com.task-inbox.scan" >/dev/null 2>&1; then
  ok "Automatic schedule is on ($(CFG schedule | awk '{printf "%02d:%02d ", $1, $2}'))"
else warn "Automatic schedule is off (turn on with: zsh bin/install.sh)"; fi

# 7. Last runs (status lines and errors only, no message contents)
LOGS=("$DATA"/logs/20*.log(N.om)); LOG="${LOGS[1]:-}"   # newest monthly log, if any
if [ -n "$LOG" ]; then
  LAST="$(grep -E '^=== run (ok|FAILED)' "$LOG" | tail -1)"
  case "$LAST" in
    *"run ok"*) ok "Last finished run worked: $LAST" ;;
    *FAILED*)   bad "Last run failed: $LAST" "Send this whole report to whoever helps you" ;;
    *)          warn "No finished run in this month's log yet" ;;
  esac
  SKIPS="$(tail -6 "$LOG" | grep -c '^another run is in progress')"
  [ "$SKIPS" -ge 2 ] && bad "The last runs were skipped (\"another run is in progress\")" \
    "Restart the Mac, or run: rm -rf ~/.task-inbox/state/lock"
  echo "   Recent runs (status lines only, no message contents):"
  grep -E '^=== run|^another run|^a previous run died|^imap failed|^linkedin failed|^whatsapp failed' "$LOG" | tail -10 | mask | sed 's/^/   │ /'
else
  warn "No run yet. Try one: zsh bin/run.sh"
fi

echo "──────────"
echo "$OK ok, $BAD problem(s)"
[ $BAD -gt 0 ] && echo "Stuck? Copy everything from the top line to here and send it (it has no passwords or messages)."
exit 0
