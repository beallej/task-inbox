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
zsh "$REPO/bin/setup.sh"   # creates the Notion database + brief page if config.json has no IDs yet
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
