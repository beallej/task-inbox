#!/usr/bin/env python3
"""Turns the private config + profile into the run prompt and the tool allow-list.

Config:  ~/.config/task-inbox/config.json   (never committed)
Profile: ~/.config/task-inbox/profile.md    (never committed)

Usage:
  build_prompt.py prompt --run-dir D --since S --now N
  build_prompt.py tools            one allowed tool rule per line
  build_prompt.py imap             "<account>\t<file name>" per IMAP account
  build_prompt.py linkedin         prints 1 if LinkedIn is enabled, else 0
  build_prompt.py whatsapp         prints 1 if the WhatsApp Mac app source is on, else 0
  build_prompt.py whatsapp-args    extra arguments for whatsapp_fetch.py, one per line
  build_prompt.py scheduler        "launchd" (Mac schedule, default) or "orca" (an Orca bot/automation runs bin/run.sh)
  build_prompt.py schedule         "<hour> <minute>" per scheduled run
  build_prompt.py get <dotted.key> one config value
  build_prompt.py agent            "claude" (default) or "codex"
  build_prompt.py codex-args       one `-c key=value` override per line (Codex runs only)
  build_prompt.py check            plain-language config check (used by bin/doctor.sh)
"""
import argparse
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.environ.get("TASK_INBOX_CONFIG", os.path.expanduser("~/.config/task-inbox"))
DATA_DIR = os.environ.get("TASK_INBOX_DATA", os.path.expanduser("~/.task-inbox"))

NOTION_TOOLS = [
    "mcp__claude_ai_Notion__notion-query-data-sources",
    "mcp__claude_ai_Notion__notion-fetch",
    "mcp__claude_ai_Notion__notion-create-pages",
    "mcp__claude_ai_Notion__notion-update-page",
]
GMAIL_READ = ["mcp__claude_ai_Gmail__search_threads", "mcp__claude_ai_Gmail__get_thread"]
BEEPER_READ = [
    "mcp__beeper__search_messages", "mcp__beeper__list_messages", "mcp__beeper__search_chats",
    "mcp__beeper__get_chat", "mcp__beeper__get_accounts",
]
CALENDAR = ["mcp__claude_ai_Google_Calendar__create_event", "mcp__claude_ai_Google_Calendar__search_events",
            "mcp__claude_ai_Google_Calendar__list_events", "mcp__claude_ai_Google_Calendar__delete_event"]


def agent(cfg):
    """Which AI runs the scan: "claude" (Claude Code) or "codex" (OpenAI Codex CLI)."""
    return "codex" if str(cfg.get("agent", "claude")).lower() == "codex" else "claude"


# Codex has no claude.ai connectors: these sources/actions are Claude-only.
CLAUDE_ONLY_SOURCES = ("gmail_connector", "slack_connector")

# Codex: MCP server names in ~/.codex/config.toml and the only tools the scan may use on them.
CODEX_NOTION_TOOLS = ["notion-search", "notion-fetch", "notion-query-data-sources", "notion-create-pages",
                      "notion-update-page"]
CODEX_SETUP_TOOLS = ["notion-search", "notion-fetch", "notion-create-database", "notion-create-view",
                     "notion-update-view", "notion-create-pages", "notion-update-page"]
CODEX_BEEPER_TOOLS = ["search_messages", "list_messages", "search_chats", "get_chat", "get_accounts"]


def to_codex(text):
    """Rewrite Claude tool names in a prompt into the names Codex sees."""
    text = re.sub(r"mcp__claude_ai_Notion__([\w-]+)", r"\1 (Notion MCP tool)", text)
    text = re.sub(r"mcp__beeper__([\w-]+)", r"\1 (Beeper MCP tool)", text)
    text = text.replace("read with the Read tool", "read with plain read-only shell commands like cat")
    return text + (
        "\n\nCODEX NOTES\n- You run unattended inside a read-only sandbox. Read the pre-collected files with "
        "cat/head/jq; never edit files, never install anything.\n- Notion and Beeper are MCP tools; if a Notion tool "
        "name above is not available, use the closest Notion tool you do have.\n")


def codex_args(cfg, setup=False):
    """`-c` overrides for `codex exec`: never ask, and only the allowed MCP tools."""
    def toml_list(xs):
        return "[" + ",".join(json.dumps(x) for x in xs) + "]"
    args = ['approval_policy="never"',
            f"mcp_servers.notion.enabled_tools={toml_list(CODEX_SETUP_TOOLS if setup else CODEX_NOTION_TOOLS)}",
            'mcp_servers.notion.default_tools_approval_mode="approve"']
    if not setup and cfg.get("sources", {}).get("beeper"):
        args += [f"mcp_servers.beeper.enabled_tools={toml_list(CODEX_BEEPER_TOOLS)}",
                 'mcp_servers.beeper.default_tools_approval_mode="approve"']
    return args


def check(cfg):
    """Plain-language problems with config.json. Prints one line per problem; nothing = fine."""
    problems = []
    s = cfg.get("sources", {})
    if agent(cfg) == "codex":
        for k in CLAUDE_ONLY_SOURCES:
            if s.get(k):
                problems.append(f'"{k}" only works with Claude. With Codex, add that Gmail under "imap" instead '
                                f'(Slack is not available with Codex yet). Set "{k}" to null.')
        if cfg.get("actions", {}).get("calendar_id"):
            problems.append('"actions.calendar_id" only works with Claude: set it to "" (events will become tasks).')
    if not s.get("imap") and not s.get("gmail_connector") and not s.get("beeper") \
            and not s.get("linkedin", {}).get("enabled") and not s.get("slack_connector"):
        problems.append("No message source is turned on in config.json (add at least one Gmail under \"imap\").")
    for a in s.get("imap", []):
        if "@" not in a.get("account", "") or "someone.else" in a.get("account", ""):
            problems.append(f'IMAP account "{a.get("account")}" still looks like the example: put your real address.')
    return problems


def events_rule(cfg):
    """Email events go straight to the calendar instead of the to-do list (config: events_to_calendar)."""
    cal = cfg.get("actions", {}).get("calendar_id")
    if not (cfg.get("events_to_calendar") and cal) or agent(cfg) == "codex":
        return ""
    s = cfg.get("sources", {})
    labels = ([s["gmail_connector"]["label"]] if s.get("gmail_connector") else []) + [a["label"] for a in s.get("imap", [])]
    if not labels:
        return ""
    return (
        "EVENTS FROM EMAIL GO TO THE CALENDAR, NOT THE LIST (sources: " + ", ".join(labels) + ")\n"
        "When one of these emails contains an event with a known date and time (meeting, interview, appointment, "
        "class, booking, invitation, party...), and it is still in the future:\n"
        f'1. Check calendarId "{cal}" first: mcp__claude_ai_Google_Calendar__list_events for that day (and '
        "search_events with 1-2 keywords). Same event = overlapping time AND the same activity/place/organiser "
        "(e.g. same studio or class name), or the invitation itself already on the calendar (any response status). "
        "Another event at the same time (a recurring block, a different class) does NOT count: add it anyway. "
        "If it's there, do nothing to the calendar.\n"
        f'2. If it is NOT there: mcp__claude_ai_Google_Calendar__create_event on calendarId "{cal}" with NO attendees, '
        "no Meet link, no notifications: clear title (who/what), start/end in the user's timezone (1 hour if no end "
        "is given), location or video link, and a description with the key details + the email link, ending with "
        "the line 'Added by task inbox'. Bookings (Wellpass, ClassPass, studios, doctors...) count as events.\n"
        "3. Do NOT create an open to-do for the event itself. Record it as ONE closed row so it is never added twice: "
        'Status "Done", Type "Event / meeting", Auto-closed "__YES__", the usual Source / Source ID / Link / Due, '
        'and "Action result" = "📅 Added to your calendar" (with the event link) or "📅 Already in your calendar".\n'
        "4. If the email ALSO needs something from the user (RSVP, pay, fill a form, prepare, bring something), "
        "create a normal open task for THAT action only, with the event time in Context.\n"
        "5. Dates or times unclear, or the event is already past: no calendar change; create a 'Not sure' task only "
        "if something still needs doing.\n"
        "6. Cancellations of a class or booking ('Cancellation Confirmed', 'was cancelled', 'annulé'...): find the "
        f'matching event on calendarId "{cal}" (list_events for that day + search_events with the class/studio name). '
        "Match = overlapping time AND same class/studio/activity (same time alone is NOT a match). If found, DELETE it "
        "with mcp__claude_ai_Google_Calendar__delete_event, notificationLevel NONE (standing permission from the "
        "user, whether the scan or the user created it). For a recurring event, delete ONLY that one occurrence "
        "(its instance id), never the series. Do NOT delete events that have other guests or come from someone "
        "else's invitation, or events on other calendars: just mention the cancellation in your final output. Not sure it is "
        "the same event? Don't delete, mention it in your final output. Every deletion is listed in your final output "
        "('🗑️ Removed from your calendar: <title>, <date time>'). Cancellations never go into the Notion database: "
        "do NOT create a row and do NOT update any row for them (not even the closed record of the original booking).\n"
        "Other sources (chats, Slack, LinkedIn) keep the normal rule: events become tasks.\n"
    )


def load_config():
    with open(os.path.join(CONFIG_DIR, "config.json")) as f:
        return json.load(f)


def load_profile():
    """Private profile if present, else the repo default (Nathy Peluso-style voice)."""
    for path in (os.path.join(CONFIG_DIR, "profile.md"), os.path.join(REPO, "examples", "profile.example.md")):
        if os.path.exists(path):
            with open(path) as f:
                return f.read().strip()
    return "(no profile: friendly, concise voice)"


COLORS = ["blue", "pink", "purple", "green", "orange", "brown", "yellow", "red", "gray"]


def opts(values):
    clean = [str(v).replace("'", "’").replace(",", " ") for v in values]
    return ", ".join(f"'{v}':{COLORS[i % len(COLORS)]}" for i, v in enumerate(clean))


def schema_ddl(cfg):
    return (
        'CREATE TABLE ("Task" TITLE, '
        "\"Status\" STATUS('Not sure':yellow:to_do, 'To do':gray:to_do, 'Doing':blue:in_progress, "
        "'Waiting on someone':purple:in_progress, 'Done':green:complete, 'Not a task':gray:complete), "
        '"Due" DATE, '
        "\"Priority\" SELECT('🔥 Urgent':red, 'High':orange, 'Normal':blue, 'Low':gray), "
        "\"Type\" SELECT('Reply needed':orange, 'Action':purple, 'Waiting on someone':gray, 'Event / meeting':blue), "
        f'"Area" SELECT({opts(cfg.get("areas", ["Work", "Personal"]))}), '
        f'"Topic" MULTI_SELECT({opts(cfg.get("topics", ["Admin & money", "Health"]))}), '
        f'"Source" SELECT({opts(source_labels(cfg))}), '
        '"From" RICH_TEXT, "Link" URL, "Context" RICH_TEXT, '
        "\"Source ID\" RICH_TEXT COMMENT 'Used by the scan to avoid duplicates', "
        '"Auto-closed" CHECKBOX, "Added" CREATED_TIME, '
        "\"Action\" RICH_TEXT COMMENT 'You write: what the next run should do (add to calendar, draft a reply, mark done...)', "
        "\"Action result\" RICH_TEXT COMMENT 'The scan writes what it did, or Needs you', "
        "\"Learning\" RICH_TEXT COMMENT 'You write: a rule for all future runs (e.g. no task for X)')"
    )


def needs_setup(cfg):
    n = cfg.get("notion") or {}
    ds = str(n.get("data_source", ""))
    return not ds or "00000000" in ds


SETUP_TOOLS = [
    "mcp__claude_ai_Notion__notion-create-database", "mcp__claude_ai_Notion__notion-create-view",
    "mcp__claude_ai_Notion__notion-update-view", "mcp__claude_ai_Notion__notion-create-pages",
    "mcp__claude_ai_Notion__notion-update-page", "mcp__claude_ai_Notion__notion-fetch",
]


def save_ids(line):
    """Parse 'TASK_INBOX_IDS {...}' from setup output and store the IDs in config.json."""
    path = os.path.join(CONFIG_DIR, "config.json")
    data = json.loads(line.split("TASK_INBOX_IDS", 1)[1].strip())
    if not data.get("data_source", "").startswith("collection://"):
        sys.exit(f"setup did not return usable IDs: {data}")
    with open(path) as f:
        cfg = json.load(f)
    cfg.setdefault("notion", {})
    cfg["notion"].update({"data_source": data["data_source"], "database_url": data.get("database_url", "")})
    with open(path + ".tmp", "w") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    os.replace(path + ".tmp", path)
    os.chmod(path, 0o600)
    print(f"Saved Notion IDs to {path}: {data.get('database_url') or data['data_source']}")


def imap_file(account):
    return "mail_" + re.sub(r"[^A-Za-z0-9]+", "_", account) + ".json"


def usable_sources(cfg):
    """Sources the configured agent can actually read (Codex has no claude.ai connectors)."""
    s = dict(cfg.get("sources", {}))
    if agent(cfg) == "codex":
        for k in CLAUDE_ONLY_SOURCES:
            s.pop(k, None)
    return s


def source_labels(cfg):
    s = usable_sources(cfg)
    labels = []
    if s.get("gmail_connector"):
        labels.append(s["gmail_connector"]["label"])
    labels += [a["label"] for a in s.get("imap", [])]
    if s.get("whatsapp_local"):
        labels.append(s["whatsapp_local"].get("label", "WhatsApp"))
    labels += [b["label"] for b in s.get("beeper", [])]
    if s.get("linkedin", {}).get("enabled"):
        labels.append("LinkedIn")
    if s.get("slack_connector"):
        labels.append(s["slack_connector"]["label"])
    labels.append("Added by me")
    return labels


def sources_text(cfg, run_dir):
    s = usable_sources(cfg)
    out = []
    g = s.get("gmail_connector")
    if g:
        out.append(
            f'- {g["label"]} (the Gmail account connected to Claude): mcp__claude_ai_Gmail__search_threads '
            f'(query: {g.get("query", "newer_than:2d -category:promotions -category:social -in:spam")}) '
            f'+ get_thread when needed. Source = "{g["label"]}", Source ID = "gmail:<threadId>", Link = thread viewUrl.')
    for a in s.get("imap", []):
        out.append(
            f'- {a["label"]}: read {run_dir}/{imap_file(a["account"])} (threads with messages, from_me, '
            f'last_from_me, link, source_id). Source = "{a["label"]}"; use the file\'s source_id and link.')
    w = s.get("whatsapp_local")
    if w:
        out.append(
            f'- {w.get("label", "WhatsApp")} (WhatsApp Mac app, read-only copy): read {run_dir}/whatsapp.json. Each item is '
            f'a chat with new messages (from, from_me, date, text, is_group, mentions_me, last_from_me, link, source_id). '
            f'If "newest_message" is more than 2 days old, the WhatsApp app has not synced: report WhatsApp as stale. '
            f'Read 1:1 chats fully; in groups only messages that mention the user, reply to them, or are direct requests '
            f'involving them. Source = "{w.get("label", "WhatsApp")}", Source ID = "<the chat source_id>:<short-slug>", '
            f'Link = the chat link if there is one.')
    for b in s.get("beeper", []):
        out.append(
            f'- {b["label"]} via Beeper: mcp__beeper__search_messages with accountIDs ["{b["account_id"]}"], '
            f'dateAfter = the scan start, excludeLowPriority false; page with cursor/direction "before" until done. '
            f'Read 1:1 chats fully; in groups only messages that mention the user, reply to them, or are direct '
            f'requests to everyone that involve them. Source = "{b["label"]}", '
            f'Source ID = "beeper:{b.get("network", "chat")}:<chatID>:<short-slug>".')
    if s.get("linkedin", {}).get("enabled"):
        out.append(
            f'- LinkedIn: read {run_dir}/linkedin_inbox.txt (inbox snapshot). '
            + ('Use the snapshot only (no network in this run). ' if agent(cfg) == "codex" else
               f'If a thread needs its full text, run: python3 -I {REPO}/bin/linkedin_read.py conversation '
               f'<thread_id> (ids are in the references urls, between /thread/ and the last /). ')
            + f'Source = "LinkedIn", Source ID = "linkedin:<thread_id>", '
            f'Link = https://www.linkedin.com/messaging/thread/<thread_id>/. Recruiter job pitches: ONE shared row '
            f'with Source ID "linkedin:pitches", Status "Not sure", Priority Low, listing company + date; real '
            f'job-process steps (interviews, requests for availability or a CV) are normal tasks.')
    sl = s.get("slack_connector")
    if sl:
        tools = ", ".join(sl.get("tools", [])) or "the Slack read tools"
        out.append(
            f'- {sl["label"]} (Slack connector, read tools only: {tools}): find messages since the scan start that are '
            f'DMs to the user, mention them (or their user groups), or are new replies in threads they took part in. '
            f'Skip bot noise and channel chatter that does not involve them. Source = "{sl["label"]}", '
            f'Source ID = "slack:<channel_id>:<thread_ts or ts>", Link = message permalink.')
    return "\n".join(out) or "- (no sources enabled in config.json)"


def allowed_actions_text(cfg):
    a = cfg.get("actions", {}) if agent(cfg) == "claude" else {}
    out = []
    if a.get("calendar_id"):
        out.append(
            f'- Add to calendar → mcp__claude_ai_Google_Calendar__create_event on calendarId "{a["calendar_id"]}", '
            f'NO attendees, no Meet link; search_events first to avoid duplicates. No date/time known → "Needs you".')
    if a.get("gmail_drafts") and cfg.get("sources", {}).get("gmail_connector"):
        out.append('- Draft a reply/email → mcp__claude_ai_Gmail__create_draft in the connected Gmail only. NEVER send. '
                   'Result: "draft ready in Gmail, review and hit send".')
    return "\n".join(out) or "- (no external actions enabled)"


def tools(cfg):
    s = cfg.get("sources", {})
    rules = ["Read(/" + os.path.join(DATA_DIR, "runs") + "/**)"] + NOTION_TOOLS
    if s.get("gmail_connector"):
        rules += GMAIL_READ
    if s.get("beeper"):
        rules += BEEPER_READ
    if s.get("linkedin", {}).get("enabled"):
        rules.append(f"Bash(python3 -I {REPO}/bin/linkedin_read.py conversation:*)")
    if s.get("slack_connector"):
        rules += s["slack_connector"].get("tools", [])
    a = cfg.get("actions", {})
    if a.get("calendar_id"):
        rules += CALENDAR
    if a.get("gmail_drafts") and s.get("gmail_connector"):
        rules.append("mcp__claude_ai_Gmail__create_draft")
    rules += cfg.get("extra_allowed_tools", [])
    return list(dict.fromkeys(rules))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd")
    p.add_argument("key", nargs="?")
    p.add_argument("--run-dir")
    p.add_argument("--since")
    p.add_argument("--now")
    args = p.parse_args()
    cfg = load_config()

    if args.cmd == "prompt":
        with open(os.path.join(REPO, "templates", "prompt.md")) as f:
            text = f.read()
        values = {
            "LIST_NAME": cfg.get("list_name", "Task inbox"),
            "TIMEZONE": cfg.get("timezone", "UTC"),
            "NOTION_DATA_SOURCE": cfg["notion"]["data_source"],
            "AREAS": " / ".join(cfg.get("areas", ["Work", "Personal"])),
            "TOPICS": ", ".join(cfg.get("topics", [])),
            "SOURCE_LABELS": ", ".join(source_labels(cfg)),
            "PROFILE": load_profile(),
            "ALLOWED_ACTIONS": allowed_actions_text(cfg),
            "SOURCES": sources_text(cfg, args.run_dir),
            "EVENTS_RULE": events_rule(cfg),
            "RUN_DIR": args.run_dir, "SINCE": args.since, "NOW": args.now,
        }
        for k, v in values.items():
            text = text.replace("{{" + k + "}}", str(v))
        sys.stdout.write(to_codex(text) if agent(cfg) == "codex" else text)
    elif args.cmd == "tools":
        print("\n".join(tools(cfg)))
    elif args.cmd == "setup-prompt":
        with open(os.path.join(REPO, "templates", "setup-notion.md")) as f:
            text = f.read()
        text = (text.replace("{{LIST_NAME}}", cfg.get("list_name", "My Task Inbox"))
                    .replace("{{LIST_ICON}}", cfg.get("list_icon", "💅"))
                    .replace("{{SCHEMA}}", "   " + schema_ddl(cfg)))
        sys.stdout.write(to_codex(text) if agent(cfg) == "codex" else text)
    elif args.cmd == "setup-tools":
        print("\n".join(SETUP_TOOLS))
    elif args.cmd == "agent":
        print(agent(cfg))
    elif args.cmd == "codex-args":
        print("\n".join(codex_args(cfg, setup=args.key == "setup")))
    elif args.cmd == "check":
        print("\n".join(check(cfg)))
    elif args.cmd == "needs-setup":
        print(1 if needs_setup(cfg) else 0)
    elif args.cmd == "save-ids":
        save_ids(sys.stdin.read().strip().splitlines()[-1])
    elif args.cmd == "imap":
        for a in cfg.get("sources", {}).get("imap", []):
            print(f'{a["account"]}\t{imap_file(a["account"])}')
    elif args.cmd == "whatsapp":
        print(1 if cfg.get("sources", {}).get("whatsapp_local") else 0)
    elif args.cmd == "whatsapp-args":
        for n in (cfg.get("sources", {}).get("whatsapp_local") or {}).get("my_names", []):
            print("--name"); print(n)
    elif args.cmd == "scheduler":
        print("orca" if str(cfg.get("scheduler", "launchd")).lower() == "orca" else "launchd")
    elif args.cmd == "linkedin":
        print(1 if cfg.get("sources", {}).get("linkedin", {}).get("enabled") else 0)
    elif args.cmd == "schedule":
        for h, m in cfg.get("schedule", [[8, 30], [14, 0]]):
            print(h, m)
    elif args.cmd == "get":
        v = cfg
        for part in args.key.split("."):
            v = v.get(part, "") if isinstance(v, dict) else ""
        print(v)
    else:
        sys.exit(f"unknown command {args.cmd}")


if __name__ == "__main__":
    main()
