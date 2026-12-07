#!/bin/zsh
# Installs (or refreshes) the launchd schedule from ~/.config/task-inbox/config.json.
# Usage: bin/install.sh            install / update
#        bin/install.sh --remove   unload and delete the schedule
set -eu
REPO="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.task-inbox.scan"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
DATA="${TASK_INBOX_DATA:-$HOME/.task-inbox}"

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
if [ "${1:-}" = "--remove" ]; then rm -f "$PLIST"; echo "Schedule removed."; exit 0; fi

[ -f "$HOME/.config/task-inbox/config.json" ] || { echo "Missing ~/.config/task-inbox/config.json (copy examples/config.example.json)"; exit 1; }
[ -f "$HOME/.config/task-inbox/profile.md" ] || cp "$REPO/examples/profile.example.md" "$HOME/.config/task-inbox/profile.md"
# the schedule runs without your Terminal settings: remember where claude/codex/python live
if [ ! -f "$HOME/.config/task-inbox/env" ]; then
  AI="$(python3 -I "$REPO/bin/build_prompt.py" agent)"
  AIDIR="$(dirname "$(command -v "$AI" 2>/dev/null || echo /usr/local/bin/x)")"
  echo "export PATH=\"$AIDIR:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin\"" > "$HOME/.config/task-inbox/env"
fi
zsh "$REPO/bin/setup.sh"   # creates the Notion database if config.json has no IDs yet
if [ "$(python3 -I "$REPO/bin/build_prompt.py" scheduler)" = "orca" ]; then
  rm -f "$PLIST"
  echo "✅ Ready. Scheduling is done by your Orca bot, not by macOS."
  echo "   In your bot's chat in Orca, say:"
  echo "   \"Every day at $(python3 -I "$REPO/bin/build_prompt.py" schedule | awk '{printf "%s%02d:%02d", (NR>1?" and ":""), $1, $2}'), run: zsh $REPO/bin/run.sh"
  echo "    Wait until it finishes, then tell me in 3 short lines what the last part of"
  echo "    ~/.task-inbox/logs/<this month>.log says (new tasks, closed tasks, errors).\""
  exit 0
fi
mkdir -p "$DATA/logs" "$HOME/Library/LaunchAgents"
chmod 700 "$HOME/.config/task-inbox" "$DATA" 2>/dev/null || true

INTERVALS=""
python3 -I "$REPO/bin/build_prompt.py" schedule | while read -r h m; do
  echo "    <dict><key>Hour</key><integer>$h</integer><key>Minute</key><integer>$m</integer></dict>"
done > "$DATA/.intervals"
INTERVALS=$(cat "$DATA/.intervals"); rm -f "$DATA/.intervals"

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array><string>/bin/zsh</string><string>$REPO/bin/run.sh</string></array>
  <key>StartCalendarInterval</key>
  <array>
$INTERVALS
  </array>
  <key>StandardOutPath</key><string>$DATA/logs/launchd.log</string>
  <key>StandardErrorPath</key><string>$DATA/logs/launchd.log</string>
</dict>
</plist>
EOF
plutil -lint "$PLIST" >/dev/null
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Schedule installed: $PLIST"
python3 -I "$REPO/bin/build_prompt.py" schedule | sed 's/^/  runs at /; s/ \([0-9]*\)$/:\1/'
echo "Run one now with: launchctl kickstart gui/$(id -u)/$LABEL"
