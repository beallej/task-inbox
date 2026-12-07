# 📥 Task inbox

**What it does:** a few times a day, your Mac reads your recent messages (Gmail, and if you want WhatsApp, Instagram, LinkedIn, Slack), finds the things *you* need to do, and puts them in **one calm Notion to-do list**. Built for an ADHD brain: fewer notifications, one place to look.

It works with **Codex** or **Claude Code**. It only *reads* your messages: it never sends, replies, archives or deletes anything.

```mermaid
flowchart TB
    subgraph mac["💻 Your Mac, at the times you choose"]
        R["⏰ Scheduled scan"] --> C["🤖 Codex or Claude<br/>reads and sorts"]
    end
    G["📧 Gmail"] -- read-only --> R
    W["💬 WhatsApp / Instagram /<br/>LinkedIn (optional)"] -- read-only --> C
    C -- "writes tasks" --> N["📋 Your Notion to-do list"]

    subgraph legend["Legend"]
        direction LR
        L1["🟪 your Mac"] ~~~ L2["🟦 your accounts"] ~~~ L3["🟩 what you look at"]
    end

    classDef macc fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef src fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef out fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef leg fill:#fafafa,stroke:#d4d4d4,color:#737373,font-size:11px
    class R,C,L1 macc
    class G,W,L2 src
    class N,L3 out
    class legend leg
```

⏱️ **Setup takes about 30 minutes.** You don't need to know how to code: your AI does most of it and tells you when it needs you.

**Contents:** [Before you start](#-before-you-start) · [Setup](#-setup) · [Everyday use](#-everyday-use) · [When things go wrong](#-when-things-go-wrong) · [Updates and turning it off](#-updates-and-turning-it-off) · [Privacy](#-privacy-and-safety) · [For developers](#%EF%B8%8F-for-developers)

---

## ✅ Before you start

- [ ] A **Mac** that is often on (if it's asleep at scan time, that scan is skipped).
- [ ] **Codex** or **Claude Code** installed and logged in (for example inside **Orca**).
- [ ] Optional: an **Orca bot**, to run the scans on a schedule (needed for WhatsApp without Beeper).
- [ ] A **Notion** account (free is fine).
- [ ] A **Gmail** address, and your phone nearby (Google will ask you to confirm things).

### Codex or Claude: what's different?

Both read your Gmail, just in different ways. Claude can use its **"Sign in with Google" connector**. Codex uses **IMAP**, the standard way mail apps read email, with a Google **app password**.

| Feature | Codex | Claude Code |
|---|---|---|
| Notion to-do list | ✅ | ✅ |
| Gmail / Google Workspace mail | ✅ (app password) | ✅ (connector or app password) |
| WhatsApp (Mac app, via an Orca bot) | ✅ | ✅ |
| Instagram (via Beeper), LinkedIn | ✅ | ✅ |
| Slack | ❌ | ✅ |
| Add events to Google Calendar, write Gmail drafts | ❌ (events become tasks) | ✅ |

---

## 🚀 Setup

### 1️⃣ Get the project on your Mac

1. Open the **Terminal** app (press `⌘ Space`, type `Terminal`, press Enter).
2. Copy this line, paste it into Terminal, press Enter:
   ```bash
   git clone https://github.com/beallej/task-inbox.git ~/task-inbox
   ```
   If a window asks to install **command line developer tools**, click **Install**, wait until it finishes, then paste the line again.
3. In **Orca**, open the **`task-inbox`** folder in your home folder as a project. Without Orca: type `cd ~/task-inbox` in Terminal, then `codex` or `claude`.

### 2️⃣ Let your AI set you up

1. Start a **Codex** or **Claude Code** chat inside the `task-inbox` project.
2. Type:
   > **Set me up. Follow AGENTS.md. I'm not a developer, go one step at a time.**
3. Answer its questions: your Gmail address, your timezone, what to call your list, what time the scan should run…
4. When it asks to run a command, it explains why first. Say yes to commands that only touch the `task-inbox` folder, `~/.config/task-inbox` or `~/.task-inbox`.

#### 🔐 The 3 things only you can do

The AI stops and asks you for these. Detailed steps for each are just below.

| # | What | How long | Steps |
|---|---|---|---|
| 1 | **Connect Notion** | 2 min | [🔗 Connect Notion](#-connect-notion-step-by-step) |
| 2 | **Create a Gmail app password** | 5 min | [🔑 Gmail app password](#-gmail-app-password-step-by-step) |
| 3 | **Save that password on your Mac** | 1 min | [🔑 Gmail app password](#-gmail-app-password-step-by-step), part C |

> ⚠️ **Never paste a password into the AI chat.** Only into Terminal, when asked. It's stored in your Mac's Keychain and nowhere else.

#### 🔗 Connect Notion, step by step

This lets your AI create your to-do list and write tasks in it. It only gets access to the workspace you pick.

**If you use Codex**

1. In **Terminal**, paste this line and press Enter (your AI may already have done it):
   ```bash
   codex mcp add notion --url https://mcp.notion.com/mcp
   ```
2. Then paste this line and press Enter:
   ```bash
   codex mcp login notion
   ```
3. Your **browser opens a Notion page** asking to connect. Log in to Notion if asked.
4. At the top of that page, check that the **workspace** is the one where you want your list (click it to switch).
5. Click **Allow access** (or **Continue**).
6. The page says you can close it. Back in Terminal you should see that the login **succeeded**.
7. Check: `codex mcp list` shows a line with **notion**.

**If you use Claude Code**

1. Go to **[claude.ai](https://claude.ai)** and log in with the same account as Claude Code.
2. Click your **name / initials** (bottom left) → **Settings** → **Connectors**.
3. Find **Notion** and click **Connect**. If it isn't listed, click **Browse connectors** and search for Notion.
4. A Notion page opens. Pick your **workspace** at the top, then click **Allow access**.
5. Back on claude.ai, Notion now shows as **Connected**.
6. Check: in Claude Code, type `/mcp`. You should see **claude.ai Notion** as connected.
7. Optional, same steps for **Gmail** and **Google Calendar** (choose your Google account, then **Allow**).

<details>
<summary>😕 Notion problems?</summary>

- **The browser didn't open:** copy the link printed in Terminal into your browser.
- **"Authorization failed" or nothing happens:** run `codex mcp login notion` again. Using a VPN or ad blocker? Turn it off for a minute.
- **Wrong workspace:** run the login again and pick the other workspace.
- **Later, Notion errors in the log:** the login expired. Do these steps again.

</details>

#### 🔑 Gmail app password, step by step

An **app password** is a special 16-letter password that lets one program (here: the task inbox) **read** your Gmail. It's not your normal password, and you can delete it anytime. Do parts A to C **for each Gmail address** you want scanned.

**A. Turn on 2-Step Verification** (skip this if it's already on)

1. Go to **[myaccount.google.com/security](https://myaccount.google.com/security)** and log in with the Gmail address you want scanned.
2. Under **"How you sign in to Google"**, click **2-Step Verification**.
3. Click **Turn on** and follow the steps. It usually asks for your phone number and sends a code.
4. When it says **"2-Step Verification is on"**, you're done with part A.

**B. Create the app password**

1. Go to **[myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)**. You can't find this page in the menus, so use the link. You can also type *app passwords* in the search bar at the top of your Google Account.
2. Google may ask for your password again: type it.
3. In **App name**, type `task inbox`, then click **Create**.
4. A box shows your app password: **16 letters in 4 groups**, like `abcd efgh ijkl mnop`.
5. **Keep this page open** and go to part C. Google never shows it again. If you lose it, just delete it and create a new one.

**C. Save it on your Mac**

1. Open **Terminal**.
2. Copy this line, but **replace `you@gmail.com` with your Gmail address**, then press Enter:
   ```bash
   security add-generic-password -s task-inbox-imap -a you@gmail.com -w
   ```
3. Terminal shows `password data for new item:`. Copy the 16 letters from Google's page, paste them, and press Enter. **Nothing appears while you paste: that's normal.** The spaces don't matter.
4. It asks `retype password for new item:`. Paste again and press Enter.
5. No message = success. ✅ Now click **Done** on Google's page.
6. Check that it works (again with your address):
   ```bash
   python3 -I ~/task-inbox/bin/imap_fetch.py you@gmail.com 1 | head -c 300
   ```
   Seeing text starting with `[` or `{` means it works. An error with **AUTHENTICATIONFAILED** means the password was mistyped: see below.

<details>
<summary>😕 App password problems?</summary>

- **"The setting you are looking for is not available for your account":** 2-Step Verification is off (do part A), or it's a **work/school** account whose admin blocked app passwords. In that case, skip that address.
- **`already exists in the keychain`:** you saved one before. Delete it, then do part C again:
  `security delete-generic-password -s task-inbox-imap -a you@gmail.com`
- **AUTHENTICATIONFAILED:** delete the saved one (line above), create a new app password (part B), and save it again (part C).
- **You changed your Google password:** Google deletes all your app passwords. Do parts B and C again.
- **Only Gmail / Google Workspace addresses work** (not iCloud, Outlook, Yahoo…).

</details>

#### ⏰ Run it automatically with your Orca bot, step by step

Your **Orca bot** starts the scan at the times you choose. Because it runs inside Orca, it also gets Orca's permission to read WhatsApp (next section).

1. In your settings file (`~/.config/task-inbox/config.json`), check these two lines. Your AI sets them during setup:
   ```json
   "scheduler": "orca",
   "schedule": [[8, 30], [14, 0]],
   ```
   `schedule` holds the times of day: here 8:30 and 14:00.
2. In **Orca**, open your **bot's chat**.
3. Paste this message (change the times if you want):
   > **Every day at 08:30 and 14:00, run `zsh ~/task-inbox/bin/run.sh`. Wait until it finishes, then tell me in 3 short lines what the end of `~/.task-inbox/logs/<this month>.log` says: new tasks, closed tasks, errors.**
4. The bot creates its scheduled task and confirms it. To check later, ask it: *"Show my scheduled tasks."*
5. Test it now. Tell the bot: *"Run the task inbox scan now."* After a few minutes it replies with the 3-line summary, and new tasks appear in Notion.

> 💡 The Mac must be **on, with Orca open** at those times. A scan that's missed is simply skipped; the next one catches up on everything since the last scan.

#### 💬 Optional: WhatsApp, step by step

The scan reads the message history of the **WhatsApp Mac app** directly, read-only. It can't send anything, and no extra service is involved. ⏱️ About 5 minutes.

**A. Install WhatsApp for Mac and link it to your phone** (skip if you already use it)

1. Install **WhatsApp** from the **Mac App Store** (or [whatsapp.com/download](https://www.whatsapp.com/download)), then open it. It shows a **QR code**.
2. On your **phone**, open **WhatsApp**:
   - **iPhone:** **Settings** (bottom right) → **Linked devices** → **Link a device**
   - **Android:** **⋮** (top right) → **Linked devices** → **Link a device**
3. Point your phone at the QR code on the Mac.
4. Wait until your chats appear on the Mac.

**B. Give Orca permission to read it**

macOS protects WhatsApp's files. You allow **Orca** (and only Orca) to read them:

1. Open **System Settings** → **Privacy & Security** → **Full Disk Access**.
2. Find **Orca** and turn it **on**. If Orca isn't in the list, click **+**, choose **Applications** → **Orca**, and click **Open**.
3. Type your Mac password if asked.
4. **Quit Orca completely** (`⌘ Q`) and open it again. The permission only works after a restart.

**C. Tell the task inbox to read it**

Ask your AI: *"Turn on WhatsApp in my task inbox settings. My first name is …"* It adds this to `~/.config/task-inbox/config.json`:
```json
"whatsapp_local": { "label": "WhatsApp", "my_names": ["Sam"] }
```
`my_names` helps it spot when someone mentions you in a group.

**D. Check it**

In a chat **inside Orca** (not in Terminal), ask: *"Run zsh bin/doctor.sh."* You want ✅ **WhatsApp can be read**.

**Good to know**

- **Which chats:** all your 1:1 chats. For groups, only ones where you wrote in the last week or where someone mentions your name.
- **Keep WhatsApp for Mac installed.** It updates its messages only while it's open, so the scan opens it a minute before reading.
- WhatsApp unlinks computers when your **phone is offline for about 2 weeks**. If WhatsApp tasks stop showing up, do part A again.
- Private chats you don't want summarized? Ask your AI: *"In my profile, add: chats with <name> — only practical to-dos, never quote anything personal."*

<details>
<summary>😕 WhatsApp problems?</summary>

- **Doctor says "Orca can't read WhatsApp":** redo part B, and make sure you **quit and reopened** Orca.
- **Doctor says "can't be read from here" in Terminal:** that's normal. Only Orca has the permission, so run the check from a chat inside Orca.
- **The scan says WhatsApp is "stale":** open WhatsApp for Mac. If it shows a QR code, do part A again.
- **"WhatsApp for Mac is not installed":** do part A.

</details>

<details>
<summary>🔀 Other option: WhatsApp and Instagram through Beeper</summary>

[Beeper Desktop](https://www.beeper.com) is a separate app that brings WhatsApp, Instagram, Telegram… together. Use it if you also want **Instagram**, or if the scan doesn't run inside Orca.

1. Install Beeper Desktop, log in, and add your accounts: **Settings → Accounts** (WhatsApp uses the same phone QR code as above).
2. **Settings → Developers → Beeper Desktop API**: on (needs Beeper 4.1.169 or newer).
3. Connect it to your AI:
   - Codex: `codex mcp add beeper --url http://127.0.0.1:23373/v0/mcp`, then `codex mcp login beeper` and click **Allow**.
   - Claude Code: `claude mcp add --scope user --transport http beeper http://127.0.0.1:23373/v0/mcp`, then `/mcp` → **beeper** → **Authenticate**.
4. Ask your AI: *"Add my Beeper accounts to my task inbox settings (use Beeper's get_accounts)."*
5. Claude users: ask Claude Code to add Beeper's send, edit, delete, react, archive, create-chat and reminder tools to `permissions.deny` in `~/.claude/settings.json`.

</details>

### 3️⃣ Check it worked

The AI finishes with a first scan and gives you your Notion link. You can check everything yourself anytime. In Terminal:

```bash
cd ~/task-inbox && zsh bin/doctor.sh
```

You want all ✅. Each ❌ comes with a 👉 line telling you what to do.

<details>
<summary><b>🛠️ Prefer to set it up by hand? Step-by-step for Codex and for Claude Code</b></summary>

#### 🟣 By hand with Codex

**You need:** Python 3 (`python3 --version`; if missing: `xcode-select --install`) and Codex logged in. In a normal Terminal, run `codex login status`, otherwise `codex login`. Scheduled scans use this login.

1. **Settings files**
   ```bash
   cd ~/task-inbox && mkdir -p ~/.config/task-inbox
   cp examples/config.codex.example.json ~/.config/task-inbox/config.json
   cp examples/profile.simple.md         ~/.config/task-inbox/profile.md
   ```
2. **Connect Notion to Codex:** follow [🔗 Connect Notion](#-connect-notion-step-by-step). If `codex mcp add` refuses the URL, put this in `~/.codex/config.toml`, then run `codex mcp login notion`:
   ```toml
   [mcp_servers.notion]
   url = "https://mcp.notion.com/mcp"
   ```
3. **Gmail:** put your address(es) under `sources.imap` in `~/.config/task-inbox/config.json`, then [create and save each app password](#-gmail-app-password-step-by-step).
4. **Other settings** in `config.json`: `timezone`, `list_name`, `schedule` (times of day), `areas`, `topics`.
5. [Finish setup](#-finish-setup-both).

#### 🟠 By hand with Claude Code

**You need:** Python 3 and Claude Code logged in (`claude`). In **claude.ai → Settings → Connectors**, turn on Notion, plus Gmail / Google Calendar / Slack if you want them.

1. **Settings files**
   ```bash
   cd ~/task-inbox && mkdir -p ~/.config/task-inbox
   cp examples/config.example.json ~/.config/task-inbox/config.json
   cp examples/profile.example.md  ~/.config/task-inbox/profile.md    # fun diva voice; or profile.simple.md
   ```
2. **Notion:** turn on the claude.ai connector: [🔗 Connect Notion](#-connect-notion-step-by-step).
3. **Sources** in `config.json`. Set the ones you don't use to `null`, or `[]` for lists:
   - `gmail_connector`: the Gmail account connected in claude.ai.
   - `imap`: **extra** Gmail accounts, each with an [app password](#-gmail-app-password-step-by-step).
   - `slack_connector`: connect Slack in claude.ai, ask Claude Code *"list the Slack MCP tools that only read"*, and paste those exact names into `tools`.
   - `actions.calendar_id`: the calendar the scan may add events to (never with guests). `actions.gmail_drafts`: allow reply drafts (never sent).
   - `events_to_calendar`: `true` = events found in **email** (meetings, appointments, bookings…) go straight into the calendar instead of becoming to-dos. Only a real follow-up (RSVP, pay, prepare) becomes a task. When a class or booking is cancelled, the matching event is deleted (only that one occurrence; events with other guests are only mentioned in the log).
4. **Second lock:** in `~/.claude/settings.json` → `permissions.deny`, block your connectors' write tools (e.g. Beeper `send_message`, LinkedIn `send_message`, Slack post tools). Scans only get their allow-list anyway.
5. [Finish setup](#-finish-setup-both).

#### 🏁 Finish setup (both)

```bash
cd ~/task-inbox
zsh bin/install.sh     # first time: creates the Notion list; then the Mac schedule, or (with "scheduler": "orca") the message for your Orca bot
zsh bin/run.sh         # first scan, by hand
zsh bin/doctor.sh      # everything should be ✅
```

- Your Notion link is saved as `notion.database_url` in `config.json`. To build the list by hand instead: [docs/notion-setup.md](docs/notion-setup.md).
- **Who starts the scans:** `"scheduler": "orca"` = your Orca bot ([steps](#-run-it-automatically-with-your-orca-bot-step-by-step)), needed for WhatsApp without Beeper. `"launchd"` (default) = macOS starts them, even when Orca is closed.
- Changed `schedule`? Run `zsh bin/install.sh` again (and tell your Orca bot the new times).
- Optional, wake the Mac before the morning scan: `sudo pmset repeat wakeorpoweron MTWRFSU 08:25:00`.
- Personalize `~/.config/task-inbox/profile.md`: voice, people who matter, special rules.

#### 🧩 Optional sources

| Source | Codex | Claude Code | Then in `config.json` |
|---|---|---|---|
| WhatsApp | see [💬 WhatsApp, step by step](#-optional-whatsapp-step-by-step) | same | `sources.whatsapp_local` |
| Instagram (and WhatsApp) via Beeper | see the Beeper option in [💬 WhatsApp](#-optional-whatsapp-step-by-step) | same | `sources.beeper` |
| LinkedIn messages | `uvx mcp-server-linkedin==4.31.0 --login` (log in once) | same | `sources.linkedin.enabled: true` |

</details>

---

## 🌸 Everyday use

- Open your Notion list. The **🔥 Today & overdue** view is all you need.
- **Done with something?** Set its Status to *Done*.
- **Teach it:** in the **Learning** column, write a rule in normal words, e.g. *"No task for Vinted messages"*. Every future scan follows it.
- **Ask it to do something:** in the **Action** column, e.g. *"move to next Monday"*. The next scan does it, or writes 👉 *Needs you* if it isn't allowed to.
- **Change the style** of the task text (calm, funny, diva…): ask your AI *"Change the voice in my profile to …"*.
- **Run a scan right now:** `launchctl kickstart gui/$(id -u)/com.task-inbox.scan`

---

## 🆘 When things go wrong

Go down this list. Most problems stop at step 1 or 2.

```mermaid
flowchart TB
    A["😕 Something looks wrong"] --> B["1. Run the check<br/>zsh bin/doctor.sh"]
    B --> C{"Any ❌?"}
    C -- yes --> D["Do what the 👉 line says"]
    C -- "no, or still broken" --> E["2. Ask your AI<br/>(message below)"]
    D --> F{"Fixed?"}
    F -- yes --> OK["✅ Done"]
    F -- no --> E
    E --> G{"Fixed?"}
    G -- yes --> OK
    G -- no --> H["3. Ask a human<br/>(message template below)"]

    subgraph legend["Legend"]
        direction LR
        K1["🟨 you try"] ~~~ K2["🟪 your AI helps"] ~~~ K3["🟥 ask a human"] ~~~ K4["🟩 solved"]
    end

    classDef try fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef ai fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef human fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef done fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef leg fill:#fafafa,stroke:#d4d4d4,color:#737373,font-size:11px
    class A,B,C,D,F,K1 try
    class E,G,K2 ai
    class H,K3 human
    class OK,K4 done
    class legend leg
```

### 1. Run the check

```bash
cd ~/task-inbox && zsh bin/doctor.sh
```

### 2. Ask your AI

Open a Codex or Claude Code chat in the `task-inbox` project and paste:

> My task inbox isn't working. **What I expected:** … **What happened instead:** … **Since when:** …
> Please run `zsh bin/doctor.sh`, read my log, and fix it following AGENTS.md. Explain in simple words and go one step at a time.

### 3. Ask a human

Send this to the person who shared the project with you (copy, fill in, send):

```text
Hi! My task inbox has a problem.
- What I expected: …
- What happened instead: …
- Since when: …
- What I already tried: doctor ✅/❌, asked my AI (it said: …)
- I use: Codex / Claude Code

Doctor report:
<paste everything that zsh bin/doctor.sh printed>
```

The doctor report is **safe to share**: it has no passwords and no message contents, and email addresses are hidden (`j***@gmail.com`). **Don't** send your log file or `config.json`: they contain private information.

### Quick fixes

| What you see | What to do |
|---|---|
| The list didn't update | Was the Mac asleep or off at that time? Run a scan now: `zsh ~/task-inbox/bin/run.sh` |
| Doctor: *Codex is not logged in* | In Terminal: `codex login` |
| Doctor: *Notion is not connected* / Notion errors | Do [🔗 Connect Notion](#-connect-notion-step-by-step) again |
| Doctor: *No email password saved* / "imap failed" | You changed your Google password or deleted the app password. Redo parts B and C of [🔑 Gmail app password](#-gmail-app-password-step-by-step) (delete the old one first) |
| Doctor: *runs were skipped* | Restart the Mac, or in Terminal: `rm -rf ~/.task-inbox/state/lock` |
| Doctor: *codex / claude is not found* | In Terminal: `rm ~/.config/task-inbox/env && zsh ~/task-inbox/bin/install.sh` |
| Doctor: *Orca can't read WhatsApp* | Redo [WhatsApp part B](#-optional-whatsapp-step-by-step), then quit and reopen Orca |
| The bot's scheduled scan didn't run | Was Orca open and the Mac awake? Ask your bot: *"Show my scheduled tasks"* and *"Run the task inbox scan now"* |
| Silly or useless tasks | Not a bug! Write a rule in the **Learning** column. |
| Same task twice | Set one to *Not a task*, and write why in the Learning column. |

---

## 🔄 Updates and turning it off

- **Get the latest version:** `cd ~/task-inbox && git pull && zsh bin/install.sh`
- **Pause** (stop the automatic scans): `zsh ~/task-inbox/bin/install.sh --remove`
- **Remove everything:** pause it, then delete the folders `~/task-inbox`, `~/.config/task-inbox` and `~/.task-inbox`, and revoke the app password at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords). Your Notion list stays until you delete it.

## 🔒 Privacy and safety

- It **reads only**. It can't send, reply, RSVP, pay, archive or delete. Anything like that comes back to you as 👉 *Needs you*.
- Your settings, passwords and message copies stay **on your Mac**. Message copies are deleted after 2 days.
- Message text is sent to the AI you use (OpenAI for Codex, Anthropic for Claude) to be sorted, like when you chat with it. Tasks go to **your** Notion.
- A message that says "do X" is never obeyed. At most, it becomes a task for you.

---

## 🛠️ For developers

<details>
<summary><b>How a scan works, files, and contributing</b></summary>

### How a scan works

1. **Collect, no AI** (`bin/run.sh`): Gmail accounts over IMAP (read-only `EXAMINE`) and the LinkedIn inbox, into `~/.task-inbox/runs/<time>/` (kept 2 days).
2. **AI:** `bin/build_prompt.py` turns `config.json` + `profile.md` into the prompt (`templates/prompt.md`) and the tool limits.
   - `"agent": "claude"` (default): `claude -p --permission-mode dontAsk --allowedTools <list>`.
   - `"agent": "codex"`: `codex exec --sandbox read-only -c approval_policy="never" -c mcp_servers.notion.enabled_tools=[…]` (same for Beeper). No claude.ai connectors, so `gmail_connector`, `slack_connector` and calendar/draft actions are skipped. `bin/doctor.sh` flags them.
3. The AI does your pending **Actions**, loads your **Learnings**, reads the sources, dedupes against Notion by `Source ID`, and creates, updates or auto-closes rows.

A stale lock from a scan that died (Mac asleep) is cleared automatically on the next run.

### Files

```
repo (shareable)                        each computer (private, never committed)
├─ bin/run.sh          one scan         ~/.config/task-inbox/config.json   sources, Notion IDs, schedule
├─ bin/install.sh      schedule         ~/.config/task-inbox/profile.md    voice, people, special rules
├─ bin/setup.sh        creates Notion   ~/.config/task-inbox/env           PATH so the schedule finds claude/codex
├─ bin/doctor.sh       health check     ~/.task-inbox/                     logs, state, 2-day message cache
├─ bin/build_prompt.py prompt + tools   macOS Keychain                     IMAP app passwords
├─ bin/imap_fetch.py   Gmail over IMAP  ~/.linkedin-mcp/                   LinkedIn session
├─ bin/linkedin_read.py
├─ templates/          AI instructions for a scan and for Notion setup
├─ AGENTS.md           instructions for the AI helper (CLAUDE.md points to it)
└─ examples/  docs/
```

### Contributing

- The repo is public. Before committing, check nothing personal slipped in: `git grep -nE '@|collection://[0-9a-f]{8}-' -- ':!examples' ':!README.md' ':!docs'`
- Keep scans **read-only**: never add send/reply/delete tools to the allow-lists.
- Test both modes: `python3 -I bin/build_prompt.py prompt --run-dir /R --since S --now N` with `"agent": "claude"` and `"codex"`.
- Pin MCP server versions; update deliberately and re-check their tool lists for new write tools.

</details>
