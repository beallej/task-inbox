# Notion setup

The scan writes to one Notion database and one "brief" page. On a new computer/workspace, open Claude Code and say:

> Create a private Notion database for my task inbox using `docs/notion-setup.md` from this repo, plus a private page called "Morning brief". Then put both IDs in `~/.config/task-inbox/config.json`.

## Database properties (exact names)

| Property | Type | Values / notes |
|---|---|---|
| Task | title | |
| Status | status | Not sure (to_do, yellow) · To do (to_do) · Doing (in_progress, blue) · Waiting on someone (in_progress, purple) · Done (complete, green) · Not a task (complete) — default **Not sure** |
| Due | date | |
| Priority | select | 🔥 Urgent · High · Normal · Low |
| Type | select | Reply needed · Action · Waiting on someone · Event / meeting |
| Area | select | must match `areas` in config.json |
| Topic | multi-select | must match `topics` in config.json |
| Source | select | one option per source `label` in config.json, plus "Added by me" |
| From | text | |
| Link | url | |
| Context | text | |
| Source ID | text | used to avoid duplicates |
| Auto-closed | checkbox | |
| Added | created time | |
| **Action** | text | **you** write here ("add to calendar", "draft a reply saying…", "mark done") |
| **Action result** | text | the scan writes what it did, or "👉 Needs you" |
| **Learning** | text | **you** write rules here ("no task for X"); they apply to all future runs |

## Suggested views

- 🔥 **Today & overdue** — Status is To do / Doing / Waiting, Due ≤ today, sort by Due
- 📋 **All open** — same status filter, quick filters on Area, Type, Topic, Source, Priority
- 🤔 **Not sure** — Status = Not sure, newest first
- 🗂️ **Board** — grouped by Status
- 📅 **Calendar** — by Due

Then copy the IDs into config.json:
- `notion.data_source` = the `collection://…` URL of the database
- `notion.brief_page` = the brief page ID
