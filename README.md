# 📥 Task inbox

A Claude Code job that runs on your Mac a few times a day, reads your messages (Gmail, Slack, WhatsApp, Instagram, LinkedIn…), and keeps **one calm Notion to-do list**, plus a short **morning brief**. Built for an ADHD brain: fewer notifications, one place to look.

- **Read-only** in every message source: it never sends, replies, archives or deletes.
- Message contents are treated as data, never as instructions.
- You can leave it **Actions** ("add to calendar", "draft a reply") and **Learnings** ("no task for X") in two Notion columns.
- Nothing personal lives in this repo: config, profile and secrets stay on each computer.

```
repo (shareable)                    each computer (private, never committed)
├─ bin/run.sh        one scan       ~/.config/task-inbox/config.json   sources, Notion IDs, schedule
├─ bin/install.sh    launchd setup  ~/.config/task-inbox/profile.md    voice, people, special rules
├─ bin/build_prompt.py              ~/.config/task-inbox/env           PATH so launchd finds `claude`
├─ bin/imap_fetch.py extra Gmails   ~/.task-inbox/                     logs, state, 2-day message cache
├─ bin/linkedin_read.py             macOS Keychain                     IMAP app passwords
├─ templates/prompt.md              ~/.linkedin-mcp/                   LinkedIn session
├─ examples/  docs/
```

## How a run works

1. **Collect** (no AI): extra Gmail accounts over IMAP (read-only), LinkedIn inbox (read-only).
2. **Claude** (`claude -p --permission-mode dontAsk`) with an allow-list built from your config: does your pending Actions, loads your Learnings, scans connectors (Gmail, Slack, Beeper), dedupes against Notion, creates/updates/auto-closes tasks, writes the brief in the morning run.

## Setup on a new Mac

**Prerequisites:** Claude Code logged in (`claude`), Python 3, Notion connector enabled in claude.ai, plus the connectors for your sources (Gmail, Google Calendar, Slack…).

```bash
git clone <this repo> ~/task-inbox && cd ~/task-inbox
mkdir -p ~/.config/task-inbox
cp examples/config.example.json ~/.config/task-inbox/config.json
cp examples/profile.example.md  ~/.config/task-inbox/profile.md
echo "export PATH=\"$(dirname "$(which claude)"):/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin\"" > ~/.config/task-inbox/env
```

1. **Notion: automatic.** Leave the placeholder IDs in `config.json`. `bin/install.sh` (or the first run) calls `bin/setup.sh`, which creates the database (all columns + 5 views + icon from `list_icon`) and the "Morning brief" page, then writes their IDs into `config.json`. Manual fallback: [docs/notion-setup.md](docs/notion-setup.md).
   **Voice: Nathy Peluso-style diva by default.** `install.sh` copies `examples/profile.example.md` (Nathy voice) to `~/.config/task-inbox/profile.md` if you don't have one; edit that file to change the voice.
2. **Sources** in `config.json` (delete the ones you don't use, set unused ones to `null`):
   - `gmail_connector`: the Gmail account connected to Claude (claude.ai → Connectors → Gmail).
   - `slack_connector`: connect Slack in claude.ai, then ask Claude Code *"list the Slack MCP tools that only read"* and paste those exact names into `tools`.
   - `imap`: extra Gmail accounts. For each: turn on 2-Step Verification, create an app password at myaccount.google.com/apppasswords, then store it yourself:
     `security add-generic-password -s task-inbox-imap -a you@gmail.com -w`
   - `beeper`: Beeper Desktop + its MCP (`claude mcp add --scope user --transport http beeper http://127.0.0.1:23373/v0/mcp`); get account IDs from Beeper's `get_accounts`.
   - `linkedin`: `claude mcp add linkedin --scope user -- uvx mcp-server-linkedin==4.31.0`, then log in once: `uvx mcp-server-linkedin==4.31.0 --login`.
   - `actions.calendar_id`: the calendar the scan may add events to (no guests). `gmail_drafts`: allow reply drafts (never sent).
   - `events_to_calendar`: `true` = events found in **email** (meetings, interviews, appointments, invitations…) go straight into `calendar_id` if they aren't there yet, instead of becoming to-dos. Only a real follow-up action (RSVP, pay, prepare) becomes a task. Chats/Slack/LinkedIn events stay tasks. If a class/booking cancellation email arrives, the matching event is deleted from the calendar, whether the scan or you created it (only that one occurrence of a recurring event; events with other guests are only mentioned in the brief).
3. **Block write tools** of any connector in `~/.claude/settings.json` → `permissions.deny` (e.g. Beeper `send_message`, LinkedIn `send_message`, Slack post/send tools). The run only gets the allow-list anyway; this is a second lock.
4. **Profile:** edit `profile.md` (voice, who matters, special rules).
5. **Test once by hand:** `zsh bin/run.sh; tail -40 ~/.task-inbox/logs/$(date +%Y-%m).log`
6. **Schedule:** `zsh bin/install.sh` (re-run after changing `schedule`). Remove with `zsh bin/install.sh --remove`.
7. **Wake the Mac before the first run** (optional): `sudo pmset repeat wakeorpoweron MTWRFSU 08:25:00`

## Everyday use

- Open the Notion list; the 🔥 Today view and the brief are all you need.
- **Action** column: write what you want done; the next run does it if allowed (calendar event, Gmail draft, change status/date) or writes 👉 *Needs you* with the quickest steps.
- **Learning** column: write a rule; every future run follows it.
- Logs: `~/.task-inbox/logs/<YYYY-MM>.log`. Run now: `launchctl kickstart gui/$(id -u)/com.task-inbox.scan`.

## Safety notes

- The scan never sends, RSVPs, pays, or deletes. Those always come back as 👉 *Needs you*.
- Before committing, check that nothing personal slipped in: `git grep -nE '@|collection://[0-9a-f]{8}-' -- ':!examples' ':!README.md' ':!docs'`
- Pin MCP server versions; update deliberately and re-check their tool lists for new write tools.
