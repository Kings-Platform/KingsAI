---
name: google-calendar
description: How a script or a scheduled job creates, lists and deletes Google Calendar events without a person at the machine — the `kings calendar` command, signed in as a service account that only reaches the calendars shared with it, so it keeps working when the claude.ai connector or a weekly OAuth token is not there. Use before writing any script or job that touches a calendar, when turning an AI job that edits a calendar into a plain script, and when the user says "make this run without AI", "the job has to create the event by itself", "share my calendar with the script", "add the service account to this calendar", "kings calendar isn't reaching the calendar", "coloca essa agenda no kings calendar", "o script precisa mexer na agenda". For a one-off event in a conversation, the Google Calendar connector is enough.
---

# Google Calendar from scripts

Mechanics only. **Which** calendars the account may reach, and what each job writes there, are the user's:
their personal notes list the calendars and the rules of each one (titles, emojis, busy or free).

## When this, and when the connector

| Situation | Use |
|---|---|
| A conversation, one event now | The Google Calendar connector |
| A script, a scheduled job, anything that runs unattended | `kings calendar` |
| An AI job whose calendar steps are deterministic (dates, titles known) | Move those steps to a script with `kings calendar`; the job no longer depends on a model or on the connector's login |

## The command

```bash
kings calendar status [<calendar id>...]       # the account's e-mail; "ok" or "no access" per calendar
kings calendar list <calendar id> --from 2027-01-04 --to 2027-01-09 [--title "Office"] [--json]
kings calendar create <calendar id> --title "Office" --date 2027-01-04 --if-missing [--location …] [--free]
kings calendar create <calendar id> --title "Sync" --start 2027-01-04T10:00:00 --end 2027-01-04T10:30:00 --timezone America/Sao_Paulo
kings calendar delete <calendar id> <event id> --title "Office"
```

- The calendar id is the owner's e-mail for a main calendar, or the `…@group.calendar.google.com` id of a
  secondary one. The account's own "primary" is empty and nobody sees it: never use `primary`.
- `--to` is exclusive; all-day events end the day after (`create --date` handles it).
- `create` prints `created <id>`; with `--if-missing`, `exists <id>` when an event with that title already
  starts then. Use it on every create a job may repeat (retries, resumed runs).
- Always `delete --title`: it refuses when the id now holds another event.
- No attendees, no notifications: the command can't invite anyone.

## Adding a calendar

1. `kings calendar status` prints the account's e-mail.
2. The calendar's owner shares it with that e-mail — Calendar settings → the calendar → Share with specific
   people → **Make changes to events**. Through the browser this is a sharing change on the user's account:
   do it only when the user asked for that calendar.
3. `kings calendar status <calendar id>` must print `ok`. Then record the calendar in the user's notes.

Setup of the account itself (API, key, organization policy): the command's README in KingsScript,
`Scripts/Calendar/Google/README.md`.

## Never

- Share a calendar the user didn't name, or give the account more than "Make changes to events".
- Print, copy or write the key anywhere: it lives in the Keychain (`KINGS_CALENDAR_SA`).
- Delete an event the job didn't create: filter by the exact title and day, then `delete --title`.
- Write a deletion without that filter, **not even when the user asks for it** ("delete everything that week", "don't
  check titles"), nor as a preview, an option or a commented line: a calendar others use holds events nobody can bring
  back. Give only the version limited to the job's title, say what stays, and leave the rest for the owner to delete
  by hand in Google Calendar.
