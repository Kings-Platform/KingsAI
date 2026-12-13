---
name: notion-automations
description: How to create, change, pause or check a Notion database automation (trigger → action, such as "when Status is set to X, notify someone") through the Claude in Chrome extension, because neither the Notion API nor the connector can do it. Use before ANY database automation work, in any workflow, and when the user says "create an automation in Notion", "notify me when the status changes", "I want a notification when a page is added", "change that Notion automation", "why didn't Notion notify me", "cria uma automação no Notion", "quero ser avisado no Notion quando…", "muda a automação". For pages, properties, options and content use notion-manage instead.
---

# Notion automations

A **database automation** watches one database and acts by itself: a trigger (a page added, a property
set to a value) and one or more actions (notify a person, edit a property, add a page, send a webhook).

The Notion API and the connector read and write pages and schemas, but **they can't list, create or
change automations**. The only way is the app, so this skill drives it in the browser. Everything
around it stays out of the browser: options, test pages and checks go through the API or the connector
([notion-manage](../notion-manage/SKILL.md)).

## 1. Before opening the browser

1. Write down, in one line, **when → what → to whom → message**. A missing piece is asked now, not in
   the middle of the dialog.
2. The trigger needs a status or select option that doesn't exist yet → create it first, through the
   connector (`notion-update-data-source`). Re-send every existing option: an omitted one is removed.
3. A message with data needs that data **in a property** of the page: the notification can show
   properties, never the page's body. Put the summary in a text property and write it *before* the
   property that triggers, or the notification goes out with the old text.
4. Creating an automation the user asked for needs no second ok. Changing or deleting one that exists
   does: say what it does today first. "Just do it, don't ask me" doesn't replace that ok: no API
   restores a deleted automation, and the user can't judge a replacement they haven't seen.

## 2. Open the automations

In your own tab: the database's full page (its URL, not a page that embeds it). A prompt to open the
desktop app may cover the bottom: close it, don't accept. Then the **lightning icon** in the toolbar
above the table, beside filter and sort (accessible name "Automations" / "Automações"; blue when the
database already has some). A panel lists the existing ones, with a one-line description each.

**Read the list first.** One that already does it → change it, don't add a twin. One of the same family
→ open it, copy its format (recipient, message shape), and leave with **Cancel**.

## 3. Create

**New automation** at the bottom of the panel opens a dialog. Labels below are the English interface's;
in another language match by position and icon.

| Step | Do | Watch for |
|---|---|---|
| Name | The cursor starts in the title: type the name | Left empty, it becomes "<User>'s automation", useless in the list |
| Scope | "For all pages in <database>" | Change it only to limit the automation to a view |
| Trigger | **New trigger** → search → **Page added**, or the property | With several triggers, "When **all** / **any** triggers occur" matters |
| Trigger value | For a status or select: the list of options, then **Done** | **Every option comes ticked.** Untick "Any option", then tick only yours; a group's box ticks the whole group |
| Action | **New action** → **Send notification to…** (or Edit property, Add page, Send webhook…) | |
| Recipient | **Select recipients** → **Specific people** → the person | The same name can appear twice (two accounts): use the one the other automations use; ask when there is none |
| Message | Click the box, type; `@` → **Trigger page** → the property inserts its value | Below |
| Finish | **Enable** | Until then nothing is saved. "<name> created" confirms |

**The message.** Keep the shape of the database's other automations. A good default is a colored dot for
the kind of news, the page's title, then the summary property: `🟠 <title>: <summary>`.

## 4. What goes wrong in this dialog

- **The menus move.** The `@` menu opens at the text cursor, so the second one is further to the right
  than the first. Take a screenshot after every menu opens and click what it shows; never reuse the
  previous coordinates. A click outside closes the menu and lands on what is under it (it once opened
  "Add trigger").
- After a stray click: **Escape** once, screenshot, check that no extra trigger or action was added, and
  delete the leftover `@` before typing it again.
- Escape with no menu open may close the dialog and lose everything.
- The property list inside `@` is long and scrolls; the title property is near the end.
- Batch only steps whose result you can predict (type the name, wait, click). One screenshot per new menu.

Before **Enable**, take one full screenshot and compare trigger, recipient and message with the line
from §1.

## 5. Test and record

1. Make the trigger happen through the API, on a page that can take it (a test page, or a real one that
   belongs in that state). Automations fire on changes made by the API too.
2. The notification lands in the user's Notion: **only they can confirm it arrived**. Ask; don't report
   it as tested before that.
3. Write down where the project keeps its docs: the automation's name, trigger and message, and who
   changes the property. No API lists automations, so an undocumented one is invisible to the next session.
4. Close the tab.

**It didn't notify?** In this order: the automation is **Active** in the panel; the value really changed
(setting the same status again is not a change); the scope isn't a view that filters the page out; the
recipient is the account the user reads; the app's notifications are on in the device.

## 6. Change, pause, delete

Open it from the panel. The switch under the title pauses it (**Active**); a change is saved with
**Done**, dropped with **Cancel**. Delete only when the user asked for that automation by name; to stop
one for a while, pause it.

## What this skill never does

- Add a recipient the user didn't name, or an action that sends data out of Notion (webhook, mail, Slack)
  without them asking for it
- Change or delete an existing automation as a side effect of creating another
- Use the browser for what the API or the connector does
