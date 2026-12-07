#!/usr/bin/env python3
"""Read-only WhatsApp fetch from the WhatsApp Mac app's local database (no Beeper, no API).

Usage: whatsapp_fetch.py --since <ISO time, e.g. 2026-12-06T08:30:00Z> [--name "Sam" --name "Samantha"]
       -> prints JSON: one item per chat with new messages

- Needs the WhatsApp Mac app (linked to your phone) and Full Disk Access for the app that runs the
  scan (e.g. Orca, when the scan runs from an Orca bot or automation).
- The database is opened read-only (?mode=ro): nothing is sent, changed or marked read.
- 1:1 chats: every new message. Groups: only chats where you wrote recently, or where a message
  contains one of your --name values (mentions). Status updates and system events are skipped.
"""
import argparse
import datetime as dt
import json
import os
import sqlite3
import sys

DB = os.path.expanduser(
    "~/Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite")
APPLE_EPOCH = 978307200          # WhatsApp stores seconds since 2001-01-01
GROUP_LOOKBACK_DAYS = 7          # "you wrote recently" window for groups
MAX_MESSAGES_PER_CHAT = 80
TEXT_CHARS = 1500
MEDIA = {1: "[photo]", 2: "[video]", 3: "[voice message]", 4: "[contact]", 5: "[location]",
         8: "[document]", 11: "[GIF]", 15: "[sticker]", 7: "[link]"}


def fail(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def to_apple(iso):
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return t.timestamp() - APPLE_EPOCH


def iso_local(apple_seconds):
    return dt.datetime.fromtimestamp(apple_seconds + APPLE_EPOCH).astimezone().isoformat(timespec="minutes")


def open_db():
    if not os.path.exists(os.path.dirname(DB)):
        fail("WhatsApp for Mac is not installed or never opened (no WhatsApp data folder).")
    try:
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        con.execute("select 1 from ZWAMESSAGE limit 1")
        return con
    except (sqlite3.OperationalError, PermissionError) as e:
        fail("Cannot read WhatsApp's messages: macOS blocked it (" + str(e) + "). Give Full Disk Access to the "
             "app that runs the scan (System Settings → Privacy & Security → Full Disk Access → Orca), "
             "then quit and reopen it.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--since", required=True)
    p.add_argument("--name", action="append", default=[], help="your name(s), to spot mentions in groups")
    args = p.parse_args()
    since = to_apple(args.since) - 3600          # 1-hour overlap, the scan dedupes
    names = [n.lower() for n in args.name if n.strip()]
    con = open_db()

    newest = con.execute("select max(ZMESSAGEDATE) from ZWAMESSAGE").fetchone()[0] or 0
    rows = con.execute(
        """
        select m.Z_PK, m.ZCHATSESSION, m.ZMESSAGEDATE, m.ZISFROMME, m.ZMESSAGETYPE, m.ZTEXT,
               s.ZPARTNERNAME, s.ZCONTACTJID, s.ZSESSIONTYPE,
               coalesce(gm.ZCONTACTNAME, gm.ZFIRSTNAME, pn.ZPUSHNAME, gm.ZMEMBERJID, m.ZFROMJID) as sender
        from ZWAMESSAGE m
        join ZWACHATSESSION s on s.Z_PK = m.ZCHATSESSION
        left join ZWAGROUPMEMBER gm on gm.Z_PK = m.ZGROUPMEMBER
        left join ZWAPROFILEPUSHNAME pn on pn.ZJID = gm.ZMEMBERJID
        where m.ZMESSAGEDATE >= ?
          and coalesce(m.ZMESSAGETYPE, 0) <> 6          -- 6 = system event (joined, left, renamed...)
          and coalesce(s.ZCONTACTJID, '') not like '%status@broadcast%'
          and coalesce(s.ZREMOVED, 0) = 0
        order by m.ZMESSAGEDATE
        """, (since,)).fetchall()

    # groups where the user wrote in the last few days
    active_groups = {r[0] for r in con.execute(
        "select distinct ZCHATSESSION from ZWAMESSAGE where ZISFROMME = 1 and ZMESSAGEDATE >= ?",
        (since - GROUP_LOOKBACK_DAYS * 86400,))}

    chats = {}
    for pk, chat, when, from_me, mtype, text, partner, jid, stype, sender in rows:
        c = chats.setdefault(chat, {
            "source_id": f"whatsapp:{chat}", "chat": partner or jid, "is_group": stype == 1,
            "link": ("whatsapp://send?phone=" + jid.split("@")[0]) if jid and jid.endswith("@s.whatsapp.net") else "",
            "messages": [], "mentions_me": False,
        })
        body = (text or "").strip() or MEDIA.get(mtype, "[attachment]" if mtype else "")
        if not body:
            continue
        if names and not from_me and any(n in body.lower() for n in names):
            c["mentions_me"] = True
        c["messages"].append({
            "date": iso_local(when), "from_me": bool(from_me),
            "from": "me" if from_me else (sender if stype == 1 else (partner or jid)),
            "text": body[:TEXT_CHARS],
        })

    out = []
    for chat, c in chats.items():
        if c["is_group"] and chat not in active_groups and not c["mentions_me"]:
            continue
        msgs = c["messages"][-MAX_MESSAGES_PER_CHAT:]
        if not msgs:
            continue
        c["messages"] = msgs
        c["last_from_me"] = msgs[-1]["from_me"]
        out.append(c)

    json.dump({"newest_message": iso_local(newest) if newest else None, "chats": out},
              sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
