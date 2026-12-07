#!/usr/bin/env python3
"""Read-only Gmail fetch over IMAP for the task inbox.

Usage: imap_fetch.py <account> [days]  -> prints JSON (one thread per item)

- Password comes from macOS Keychain (service "task-inbox-imap", account = email).
- Mailbox is opened with EXAMINE (read-only): nothing is sent, deleted or marked read.
- Skips Promotions / Social / spam using Gmail's own search (X-GM-RAW).
"""
import email
import email.header
import html
import re
import email.utils
import imaplib
import json
import subprocess
import sys
from email.policy import default as default_policy

HOST = "imap.gmail.com"
BODY_CHARS = 4000


def keychain_password(account):
    return subprocess.run(
        ["security", "find-generic-password", "-s", "task-inbox-imap", "-a", account, "-w"],
        check=True, capture_output=True, text=True,
    ).stdout.strip().replace(" ", "")   # Google shows app passwords as "abcd efgh ijkl mnop"


def all_mail_folder(imap):
    _, folders = imap.list()
    for raw in folders:
        line = raw.decode()
        if "\\All" in line:
            return line.split(' "/" ')[-1]
    raise RuntimeError("All Mail folder not found")


def decode(value):
    if not value:
        return ""
    return str(email.header.make_header(email.header.decode_header(value)))


def text_body(msg):
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None:
        return ""
    try:
        text = part.get_content()
    except Exception:
        return ""
    if part.get_content_type() == "text/html":
        text = re.sub(r"<(style|script|head)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
        text = re.sub(r"<br\s*/?>|</p>|</div>|</td>|</tr>", " \n ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)            # also stray tags inside text/plain parts
    text = html.unescape(text)                      # &nbsp; &amp; ... -> real characters
    text = re.sub(r"https?://\S+", "", text)       # long tracking links eat the budget
    text = re.sub(r"[\u200b-\u200f\u00a0\u034f\u2007\u00ad\ufeff]+", " ", text)  # invisible preheader filler
    return " ".join(text.split())[:BODY_CHARS]


def main():
    account = sys.argv[1]
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 14
    imap = imaplib.IMAP4_SSL(HOST)
    imap.login(account, keychain_password(account))
    imap.select(all_mail_folder(imap), readonly=True)  # EXAMINE = read-only

    query = f'newer_than:{days}d -category:promotions -category:social -in:spam -in:trash'
    _, data = imap.uid("SEARCH", "X-GM-RAW", f'"{query}"')
    uids = data[0].split()

    threads = {}
    for uid in uids:
        _, resp = imap.uid("FETCH", uid, "(X-GM-THRID X-GM-LABELS BODY.PEEK[])")
        meta = resp[0][0].decode(errors="replace")
        thrid = int(meta.split("X-GM-THRID ")[1].split()[0])
        msg = email.message_from_bytes(resp[0][1], policy=default_policy)
        sender = email.utils.parseaddr(msg.get("From", ""))[1].lower()
        item = {
            "date": email.utils.parsedate_to_datetime(msg["Date"]).isoformat() if msg["Date"] else "",
            "from": decode(msg.get("From")),
            "to": decode(msg.get("To")),
            "from_me": sender == account.lower(),
            "subject": decode(msg.get("Subject")),
            "body": text_body(msg),
        }
        t = threads.setdefault(thrid, {
            "account": account,
            "source_id": f"imap:{account}:{thrid:x}",
            "link": f"https://mail.google.com/mail/?authuser={account}#all/{thrid:x}",
            "messages": [],
        })
        t["messages"].append(item)

    imap.logout()
    out = []
    for t in threads.values():
        t["messages"].sort(key=lambda m: m["date"])
        t["subject"] = t["messages"][0]["subject"]
        t["last_from_me"] = t["messages"][-1]["from_me"]
        out.append(t)
    out.sort(key=lambda t: t["messages"][-1]["date"], reverse=True)
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
