#!/usr/bin/env python3
"""Turns the private config + profile into the run prompt and the tool allow-list.

Config:  ~/.config/task-inbox/config.json   (never committed)
Profile: ~/.config/task-inbox/profile.md    (never committed)

Usage:
  build_prompt.py prompt --run-dir D --since S --now N --brief 0|1
  build_prompt.py tools            one allowed tool rule per line
  build_prompt.py imap             "<account>\t<file name>" per IMAP account
  build_prompt.py linkedin         prints 1 if LinkedIn is enabled, else 0
  build_prompt.py schedule         "<hour> <minute>" per scheduled run
  build_prompt.py get <dotted.key> one config value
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
CALENDAR = ["mcp__claude_ai_Google_Calendar__create_event", "mcp__claude_ai_Google_Calendar__search_events"]


def load_config():
    with open(os.path.join(CONFIG_DIR, "config.json")) as f:
        return json.load(f)


def load_profile():
    path = os.path.join(CONFIG_DIR, "profile.md")
    if os.path.exists(path):
        with open(path) as f:
            return f.read().strip()
    return "(no profile: neutral, friendly, concise voice)"


def imap_file(account):
    return "mail_" + re.sub(r"[^A-Za-z0-9]+", "_", account) + ".json"


def source_labels(cfg):
    s = cfg.get("sources", {})
    labels = []
    if s.get("gmail_connector"):
        labels.append(s["gmail_connector"]["label"])
    labels += [a["label"] for a in s.get("imap", [])]
    labels += [b["label"] for b in s.get("beeper", [])]
    if s.get("linkedin", {}).get("enabled"):
        labels.append("LinkedIn")
    if s.get("slack_connector"):
        labels.append(s["slack_connector"]["label"])
    labels.append("Added by me")
    return labels


def sources_text(cfg, run_dir):
    s = cfg.get("sources", {})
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
    for b in s.get("beeper", []):
        out.append(
            f'- {b["label"]} via Beeper: mcp__beeper__search_messages with accountIDs ["{b["account_id"]}"], '
            f'dateAfter = the scan start, excludeLowPriority false; page with cursor/direction "before" until done. '
            f'Read 1:1 chats fully; in groups only messages that mention the user, reply to them, or are direct '
            f'requests to everyone that involve them. Source = "{b["label"]}", '
            f'Source ID = "beeper:{b.get("network", "chat")}:<chatID>:<short-slug>".')
    if s.get("linkedin", {}).get("enabled"):
        out.append(
            f'- LinkedIn: read {run_dir}/linkedin_inbox.txt (inbox snapshot). If a thread needs its full text, run: '
            f'python3 -I {REPO}/bin/linkedin_read.py conversation <thread_id> (ids are in the references urls, '
            f'between /thread/ and the last /). Source = "LinkedIn", Source ID = "linkedin:<thread_id>", '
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
    a = cfg.get("actions", {})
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
    p.add_argument("--brief", default="0")
    args = p.parse_args()
    cfg = load_config()

    if args.cmd == "prompt":
        with open(os.path.join(REPO, "templates", "prompt.md")) as f:
            text = f.read()
        values = {
            "LIST_NAME": cfg.get("list_name", "Task inbox"),
            "TIMEZONE": cfg.get("timezone", "UTC"),
            "NOTION_DATA_SOURCE": cfg["notion"]["data_source"],
            "BRIEF_PAGE": cfg["notion"]["brief_page"],
            "AREAS": " / ".join(cfg.get("areas", ["Work", "Personal"])),
            "TOPICS": ", ".join(cfg.get("topics", [])),
            "SOURCE_LABELS": ", ".join(source_labels(cfg)),
            "PROFILE": load_profile(),
            "ALLOWED_ACTIONS": allowed_actions_text(cfg),
            "SOURCES": sources_text(cfg, args.run_dir),
            "RUN_DIR": args.run_dir, "SINCE": args.since, "NOW": args.now, "BRIEF": args.brief,
        }
        for k, v in values.items():
            text = text.replace("{{" + k + "}}", str(v))
        sys.stdout.write(text)
    elif args.cmd == "tools":
        print("\n".join(tools(cfg)))
    elif args.cmd == "imap":
        for a in cfg.get("sources", {}).get("imap", []):
            print(f'{a["account"]}\t{imap_file(a["account"])}')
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
