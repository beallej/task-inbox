# Instructions for the AI helper (Codex, Claude Code…)

The person you are talking to is probably **not a developer**. They opened this project in Orca (or a terminal) to set up or fix their task inbox. Human guide: [README.md](README.md).

## How to talk to them

- Plain words, short messages, **one step at a time**. Say what you are about to do and why in one sentence before each command.
- Run commands yourself whenever you can. Ask them to act only for things only they can do (marked 🔐 below), and tell them exactly where to click or what to type.
- **Never ask them to paste a password, app password or token into the chat.** They type secrets into Terminal themselves (`security add-generic-password … -w` asks for it without showing it).
- After each step, check it worked (`zsh bin/doctor.sh`) before moving on. Celebrate progress briefly.
- If something fails twice, stop, explain what is blocked in one sentence, and suggest they send the doctor report to the person who shared the project (see README.md → "When things go wrong" → "Ask a human").

## Where things live

| What | Where | Shared? |
|---|---|---|
| Code (this repo) | `~/task-inbox` | public, never put personal data here |
| Settings | `~/.config/task-inbox/config.json` | private |
| Voice / people / special rules | `~/.config/task-inbox/profile.md` | private |
| PATH for the schedule | `~/.config/task-inbox/env` | private |
| Logs, state, 2-day message cache | `~/.task-inbox/` | private |
| Email app passwords | macOS Keychain, service `task-inbox-imap` | private |

`config.json` key `"agent"`: `"codex"` = scans run with `codex exec`, `"claude"` (default) = `claude -p`.

## Setup ("set me up")

First find out which AI they use: if you are Codex, it's Codex; if you are Claude Code, it's Claude. Follow the steps below and use the line for your agent where they differ (README.md has the same steps for humans). Run `zsh bin/doctor.sh` at the end of each step.

1. **Check tools.** `python3 --version` (if missing: `xcode-select --install`, 🔐 they click Install). **Codex:** `which codex`; in a plain Terminal, `codex login status`; if not logged in, 🔐 they run `codex login` (the schedule uses this login, not Orca's). **Claude:** `which claude`; if `claude -p "say ok"` fails, 🔐 they run `claude` once and log in.
2. **Settings.** `mkdir -p ~/.config/task-inbox`, copy the example settings → `~/.config/task-inbox/config.json` (**Codex:** `examples/config.codex.example.json`; **Claude:** `examples/config.example.json`, then ask which Gmail is connected in claude.ai for `gmail_connector`, and set unused sources to `null` / `[]`) and `examples/profile.simple.md` → `~/.config/task-inbox/profile.md` (offer `examples/profile.example.md` if they want a fun diva voice). Ask, one question at a time: their Gmail address(es), timezone, what to call the list, when the scan should run (default 8:30 and 14:00), whether an **Orca bot** will run the scans (then `"scheduler": "orca"`; required for WhatsApp without Beeper), and whether they want WhatsApp. Fill `config.json`. Leave the Notion IDs as zeros.
3. **Notion.** **Claude:** nothing to install; 🔐 they turn on the Notion connector in claude.ai → Settings → Connectors (also Gmail / Google Calendar if wanted). **Codex:** `codex mcp add notion --url https://mcp.notion.com/mcp`, then 🔐 they run `codex mcp login notion` and click "Allow" in the browser (if `mcp add` refuses the URL, add `[mcp_servers.notion]` with `url = "https://mcp.notion.com/mcp"` to `~/.codex/config.toml`, then log in).
For every 🔐 step, walk them through the matching click-by-click section of README.md ("Connect Notion, step by step", "Gmail app password, step by step"), one small step per message, and wait for them to say it's done.

4. **Gmail (IMAP, read-only).** Codex: every Gmail address. Claude: only the extra ones (not the one connected in claude.ai). For each address, 🔐 they: turn on 2-Step Verification (myaccount.google.com/security), create an app password at https://myaccount.google.com/apppasswords (name it "task inbox"), then in Terminal run `security add-generic-password -s task-inbox-imap -a THEIR@ADDRESS -w` and paste the 16 letters when asked (nothing shows while typing, that's normal). Test: `python3 -I bin/imap_fetch.py THEIR@ADDRESS 1 | head -c 300` (a `[` or `{` = works).
   Only Gmail / Google Workspace addresses work (the script uses Gmail search). Work accounts may have app passwords disabled by their admin: then skip that account.
5. **Create the list + schedule.** `zsh bin/install.sh` (creates the Notion database; then either the macOS schedule, or, with `"scheduler": "orca"`, it prints the exact message to paste in their Orca bot's chat: walk them through README.md → "Run it automatically with your Orca bot, step by step"). Then a first scan: `zsh bin/run.sh` and show the last lines of `~/.task-inbox/logs/$(date +%Y-%m).log`. Give them the Notion link (`notion.database_url` in config.json).
6. **Optional:** wake the Mac before the morning run: 🔐 `sudo pmset repeat wakeorpoweron MTWRFSU 08:25:00` (asks their Mac password).
7. **Optional, WhatsApp (no Beeper):** walk them through README.md → "Optional: WhatsApp, step by step": WhatsApp for Mac linked to their phone, 🔐 Full Disk Access for **Orca** (then quit and reopen Orca), then add `"whatsapp_local": {"label": "WhatsApp", "my_names": ["<first name>"]}` under `sources`. It only works when scans run inside Orca (`"scheduler": "orca"`). Check from inside Orca with `zsh bin/doctor.sh` (in plain Terminal the WhatsApp check is expected to warn). Instagram, or WhatsApp outside Orca: the Beeper option in the same README section. LinkedIn: README.md → "Optional sources".

With Codex, these Claude-only features are off: Gmail connector, Slack, Google Calendar actions, Gmail drafts. Events become tasks instead of calendar entries.

## Fixing problems ("it's not working")

1. Run `zsh bin/doctor.sh` and fix each ❌ by following its 👉 line.
2. Read the end of `~/.task-inbox/logs/<YYYY-MM>.log`. Logs contain private message summaries: read them to diagnose, but don't paste them anywhere outside this chat.
3. Common causes:
   - "another run is in progress" every time → a run died (Mac slept). `run.sh` now clears dead locks itself; if it persists: `rm -rf ~/.task-inbox/state/lock`.
   - Notion errors / "unauthorized" → 🔐 Codex: `codex mcp login notion` again. Claude: reconnect Notion in claude.ai → Settings → Connectors.
   - `imap failed` / "AUTHENTICATIONFAILED" → app password revoked or mistyped: delete it (`security delete-generic-password -s task-inbox-imap -a ADDRESS`) and add it again (step 4).
   - Nothing runs at the scheduled time → Mac was asleep/off, or the schedule is off: `zsh bin/install.sh`. Run one now: `launchctl kickstart gui/$(id -u)/com.task-inbox.scan`.
   - `codex: command not found` in the log → delete `~/.config/task-inbox/env` and run `zsh bin/install.sh` again.
   - `whatsapp failed` / "Cannot read WhatsApp" → Orca lacks Full Disk Access, or Orca wasn't restarted after granting it. "stale" → the WhatsApp Mac app is unlinked: relink it (QR code).
   - Bot schedule didn't fire → Orca closed or Mac asleep at that time; ask the bot to list its scheduled tasks.
   - Wrong or silly tasks → not a bug: tell them to write a rule in the Notion **Learning** column (e.g. "no task for newsletters from X").
4. Don't change code in this repo to fix one person's setup. If the code is truly broken, write a short bug summary they can send (what they did, what happened, the doctor report).

## Rules for changing code

- Never commit personal data (emails, names, Notion IDs, phone numbers). The repo is public.
- The scan must stay **read-only** in every message source. Never add send/reply/delete tools to allow-lists.
- Test both modes: `python3 -I bin/build_prompt.py prompt --run-dir /R --since S --now N` with `"agent": "claude"` and `"codex"`.
