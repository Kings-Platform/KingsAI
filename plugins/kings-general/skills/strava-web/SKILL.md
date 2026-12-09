---
name: strava-web
description: How to read and edit the user's own Strava activities through the website, in their logged-in Chrome, without an API app — list activities, change title, description and tags without losing the other fields, read the per-length times of a swim, and what the website can't do (strength sets). Use before ANY Strava work, in any workflow, and when the user says "rename this activity", "fix my Strava titles", "put this description on my run", "list my activities of this week", "arruma o título no Strava", "edita a atividade", "lista meus treinos do Strava". The user's own naming pattern and workouts live in their personal notes or skill, not here.
---

# Strava on the web

Mechanics only: **what** to write is the caller's. Listing and saving go to the **`strava-editor`**
agent; this skill prepares its input and judges its answer.

## Requirements

- Claude in Chrome connected, with the user logged in at `www.strava.com`. Logged out → the user
  signs in; never type a password
- More than one Chrome connected, and the agent answers `LOGGED_OUT` → the session may live in the
  other one. Ask the user which Chrome to use (or to sign in); never switch browsers on your own
- Only the user's own activities

## How to do it

| Need | Do |
|---|---|
| See activities | Call `strava-editor` with `MODE: list` and `SINCE` (the earliest date needed, not the whole history) |
| Change activities | `MODE: save` with one item per activity: id, current title, and only the fields that change. Many items go in one call: the agent saves them in chunks of 10 and stops at the first failure |
| Understand a swim | `MODE: lengths` with the id: seconds per pool length |

Pass `SCRIPT`, the absolute path of `scripts/strava.js` in this skill's folder.

**Before saving:** the user asked for that change, or approved the list.

**Old activities:** the script refuses to save one from before 2023 unless the call carries
`ALLOW_OLD: yes`. Pass it only after the user approved that, knowing the times are recomputed.

**More than 10 activities:**

1. Show a before → after table and get the user's go
2. Keep the old titles somewhere recoverable (the user's notes or the page's `localStorage`)
3. Save one and check it, then 10, then the rest: one agent call each
4. List everything again and compare every field with the plan: only name, description and tags may
   differ (and, for old activities, the recomputed times and elevation)

**After saving:** `ok: true` means the new values were read back and nothing else changed. Anything
in `unexpected` is a side effect: stop, tell the user and restore it before going on.

## What was learned the hard way

- Saving sends the **whole** activity. The list doesn't return two form fields, `activity[tags][]`
  and `activity[trainer]`; leaving them out erases the tags and the indoor flag. The script fills both
- `PATCH /activities/{id}` with only the name keeps the indoor flag but **erases the tags**: don't use it
- Tags come back as numbers and are saved by name. Only three pairs are confirmed: `Workout`,
  `Commute` and `WithPet`. **Use only these**: another name may save but fails the read-back. The
  script refuses an activity that already has an unknown tag
- Four ids are set by Strava itself and never show ticked in the editor: 4 (virtual ride), 5 (run),
  6 (ride) and 8 (hike). A save keeps them
- To map a new tag, open the activity's inline editor, see which box is ticked, and add the pair to
  `TAG_NAMES` in the script
- Saving an **old** activity (roughly before 2023) makes Strava recompute its moving time, elapsed time
  and elevation with the current method: the changes can be large and can't be undone. Warn the user
  and get an explicit go before saving old ones; recent ones come back unchanged
- A browser call is cut at about 45 s, and an old activity can take 30 s just to be found. The agent
  starts every job in the background and polls for it
- These are the site's internal endpoints: they can change without notice. An error → report it,
  don't improvise another request

## What the website doesn't do

Strength exercises (sets, reps, weight) don't appear in the web editor. In the mobile app, the
activity's **Add exercises** takes typed text, photo, voice or a recent workout, so the most this
skill can do is prepare the text for the user to paste. See
[Strava's article](https://support.strava.com/en-us/articles/15401547-strength-training).

## Which exercises Strava knows

`python3 -I scripts/exercises.py [term ...]` searches the exercise types published in
[Strava's upload documentation](https://developers.strava.com/docs/uploads/) (about 650, English
identifiers; `exercises.py CALF`, `exercises.py DECLINE CRUNCH`). No login needed. It is the list for
uploads: the app's own library and its translated names may differ. An exercise that isn't there →
say so and offer the closest ones; never pretend one matches.

## What the script doesn't do, but the edit page does

The sport can only be changed in the activity's edit page (`/activities/{id}/edit`, the `Sport` select),
by filling the form and clicking **Save**. Do it only when the user asks for that activity.

## What this skill never does

- Delete an activity, or change its visibility, sport or data on its own
- Give kudos, comment, follow or message
- Copy the session's cookie or token out of the browser
