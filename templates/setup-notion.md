Set up the Notion side of a "task inbox". Run unattended: do not ask questions. Use only the Notion tools. Create everything PRIVATE at workspace level (no parent page).

1. Create the database with mcp__claude_ai_Notion__notion-create-database:
   - title: "{{LIST_NAME}}"
   - description: "Everything I have to do, collected automatically from my messages. Write in Action to get things done, in Learning to teach the scan."
   - schema (use exactly this):
{{SCHEMA}}
2. Set the database icon to "{{LIST_ICON}}" with mcp__claude_ai_Notion__notion-update-page (page_id = the database id, command update_properties, icon only).
3. Read the view DSL spec once (mcp__claude_ai_Notion__notion-fetch id "notion://docs/view-dsl-spec"), then create these views with mcp__claude_ai_Notion__notion-create-view on the new database (database_id + its collection:// data_source_id):
   - table "Today & overdue": ICON "🔥"; FILTER "Status" IN ("To do", "Doing", "Waiting on someone") AND "Due" <= "today"; SORT BY "Due" ASC, "Priority" ASC; SHOW "Task", "Due", "Priority", "Type", "Area", "Source", "From", "Link", "Action", "Action result"; QUICK FILTER "Area", "Source"
   - table "All open": ICON "📋"; FILTER "Status" IN ("To do", "Doing", "Waiting on someone"); SORT BY "Due" ASC, "Priority" ASC; SHOW "Task", "Status", "Due", "Priority", "Type", "Area", "Topic", "Source", "From", "Link", "Action", "Action result", "Learning"; QUICK FILTER "Area", "Type", "Topic", "Source", "Priority"
   - table "Not sure — check these": ICON "🤔"; FILTER "Status" = "Not sure"; SORT BY "Added" DESC; SHOW "Task", "Context", "Source", "From", "Link", "Due", "Action", "Learning"
   - board "Board": ICON "🗂️"; GROUP BY "Status" BY OPTION HIDE EMPTY; FILTER "Status" != "Not a task"; SORT BY "Due" ASC; CARD LAYOUT compact; SHOW "Task", "Due", "Priority", "Area", "Source"
   - calendar "Calendar": ICON "📅"; CALENDAR BY "Due"; FILTER "Status" IN ("To do", "Doing", "Waiting on someone")
   Then fetch the database and rename its original default view to "Everything" (mcp__claude_ai_Notion__notion-update-view, configure: ICON "🗃️"; SORT BY "Added" DESC; HIDE "Source ID", "Auto-closed").
4. Create the brief page with mcp__claude_ai_Notion__notion-create-pages, creation_mode "draft": title "Morning brief", icon "☀️", content: "_Rewritten automatically every morning by the task inbox scan._"
5. As the VERY LAST line of your output, print exactly (one line, valid JSON after the marker):
TASK_INBOX_IDS {"data_source": "<the collection://… url>", "brief_page": "<brief page id>", "database_url": "<database url>"}
If something failed, still print what you have and use "" for missing values.
