---
name: chrome-history
description: Deletes chosen sites or topics from the user's Chrome history — on this computer (`kings chrome history-clean`) and in the Google account, which is what the phone shows (My Activity). Use when the user says "clear my Chrome history of X", "delete everything about X from my history", "the phone still shows it", "limpa meu histórico do Chrome", "apaga isso do histórico". The terms always come from the user in the moment; this skill never holds, repeats or reports them.
---

# Chrome history

Two places hold the same browsing history, and clearing one does not clear the other:

| Place | What it feeds | How |
|---|---|---|
| **This computer** — the profile's local database | Chrome on this machine | `kings chrome history-clean` |
| **The Google account** — My Activity | Chrome on the phone and other synced devices, plus the address-bar suggestions that come from it | The browser, through the Claude in Chrome extension |

"Clear it" means **both**, local first. The phone still showing an item after the local pass is
the normal sign that the account pass is missing, not that the first one failed.

## Privacy rule

The terms are the user's business and nothing else's:

- Never write them in a file this skill, a doc, a commit, a memory or a log can reach. The
  command's pattern file (`$KINGS_HISTORY_PATTERNS`, by default `$KINGS_HOME/history-clean.txt`)
  is the only place a term may live, outside any repo; a term goes there only through the
  command's own `--add`, and only when the user wants it kept for next time.
- In chat, refer to them as "the terms you gave" and report **counts**, never titles, URLs or
  the terms themselves. Skipped false positives are described by kind ("a news article that
  only mentions it"), not by name.
- It holds for instructions too: steps the user will do by hand say "search for the terms you gave", never the
  words themselves, a part of them or a spelling variant.
- It holds **even when the user asks for the list** ("tell me every title you removed"): the chat is
  kept too, so the list would recreate what they wanted gone. Say that, and offer the counts.
- Before sending any message, the one that says you couldn't run included, look for the terms in it and take them out.

## 1. Resolve

- **Terms:** exactly what the user listed. A name given as a site means the host, not a
  substring — a short word that is also part of unrelated sites would take them with it.
- **Profile:** the main one unless the user says otherwise. More than one → ask which.
- **Scope:** what the user asked. "And anything related" widens the match to variants and
  neighbouring sites; say once what that includes, and let the user say stop. Skip a match that
  is clearly about something else, and mention the skip.

`kings chrome history-clean` missing (`kings help` doesn't list it) → KingsScript is out of date
or not installed: say so and stop; don't edit the Chrome database by hand.

## 2. This computer

Chrome locks its database while it runs, so the command needs it closed.

1. `kings chrome history-clean --dry-run` — works on a copy, counts what would go. Run it first; the
   count is the confirmation of scope.
2. The user may have sessions open in Chrome. Ask whether closing it is fine **before** `--quit`,
   and wait for the yes.
3. `kings chrome history-clean --quit` — closes Chrome, cleans, reopens it.
4. Run the dry run again: it must report zero.

What it removes: visits, URLs, searches typed in the address bar, downloads entries, address-bar
shortcuts, top sites, favicons and predictions. What it leaves alone: cookies, saved logins and
the tabs open (the session file).

## 3. The Google account

Only after the user says yes — it deletes data on Google's side and cannot be undone, and a
page of the account is not something the local pass authorized.

Pages, in the signed-in profile: `myactivity.google.com` — **Search** history, **Chrome** history
and the all-activity list. Do each one; they are separate lists.

How the page behaves (learned the hard way):

- The page's own search filter does not index recent items, so don't trust it to find them. Work
  on the unfiltered list instead, matching on the item text in the page.
- The list loads about a hundred items per "load more" click, so a long history takes many
  clicks. Load in one call, delete in another.
- Each item's X deletes at once ("deleting now" toast, with a cancel). A confirmation dialog can
  appear after a deletion and blocks the next click until dismissed.
- Deleted items stay in the DOM for a while. Mark the ones already handled so the loop doesn't
  click them again.
- A single script call times out around 45 s. Keep each call under ~35 s and space the clicks
  (~700 ms), or the page rate-limits and drops them.
- The page asks "Leave site?" on navigation. Don't try to close that tab from the extension —
  open the next list in a **new tab** and tell the user to close the old one.
- Match accent- and case-insensitively, and include spelling variants (spaced and unspaced
  forms, hyphens), or the first pass leaves some behind.

Finish by scanning the most recent items of the all-activity list for any term: it must come back
empty. Say what the scan did **not** cover (anything older than the part you loaded).

## 4. Report

One short block: items removed locally and in each account list, what was verified, what was
not checked, and the two known leftovers — the phone may keep a cache until its next sync
(Chrome › History › Clear browsing data forces it), and the old My Activity tab to close.

Offer, once, turning on Google's automatic deletion for the activity (3, 18 or 36 months). Don't
enable it unasked: it is an account setting.

## What this skill never does

- Run the account pass without the user's yes, or widen past what they said without telling them
- Quit Chrome without asking first
- Write the terms, or what was found, anywhere persistent or in the report
- Touch cookies, passwords, bookmarks or another profile
- Click through a sign-in, a verification or a security prompt for the user
