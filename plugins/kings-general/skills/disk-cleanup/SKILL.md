---
name: disk-cleanup
description: Finds what is filling a Mac's disk and frees space safely — measures the places that usually grow (Xcode simulators, caches, AI models, Android, cloud folders, old Claude sessions, projects), explains each item in plain language in three groups, and deletes only what the user picks by number. Use when the user says "my disk is full", "free up space on my Mac", "what can I delete?", "what's taking up space", "clean up the Claude temp folder", "meu disco está cheio", "libera espaço no Mac", "o que posso apagar?", "limpa o disco". Hands the measuring to the disk-scanner agent, which only reads.
---

# Disk cleanup

This skill holds the **order**: permission first, measure, explain, wait for the choice, delete,
compare. Nothing is deleted, moved or emptied before the user picks it — not even a cache.

| Step | Who |
|---|---|
| Permission, report, approval, deletion | This session |
| Measure and check use, git state and dates | `disk-scanner` agent (Sonnet), read-only |

macOS only. The measuring is done by `kings disk`, from
[KingsScript](https://github.com/Kings-Platform/KingsScript/tree/main/Scripts/Mac/Disk), read-only; its
`places.tsv` lists the known places, with what each one is and how it comes back.

`kings disk access` fails with "command not found" or "Unknown command" → stop and say KingsScript is
missing or needs an update; don't measure by hand.

## 1. Permission first, once

```bash
kings disk access
```

It raises no pop-up. **`FULL_DISK_ACCESS yes`** → go to §2.

**`no`** → stop and tell the user before touching any folder. Without it macOS asks folder by folder,
and "wants to access data from other apps" comes back even after **Allow**; asking for everything in
one batch doesn't solve it. Give them these steps, naming the app from the `APP` line (the terminal or
editor that runs Claude):

1. System Settings → Privacy & Security → **Full Disk Access**
   (`open "x-apple.systempreferences:com.apple.preference.security?Privacy_AllFiles"`)
2. Turn on the app; not in the list → **+** and pick it in Applications
3. Quit it with Cmd+Q and open it again, then resume this conversation

Say what it grants too: everything that runs inside that app, extensions included, can read Mail,
Messages and other apps' data. It can be turned off after the cleanup.

The user prefers not to → go on: the scan leaves out every place that repeats the pop-up and lists
it as not measured. At most Desktop, Documents and Downloads ask, once each; warn them first.

## 2. Measure

One `disk-scanner` call with `SKIP` (folders the user's instructions or
notes keep off limits: credentials, production data) and `NOTES` (what the user said they need or
don't). One call means one command to approve.

## 3. Report

Say how much is free and what takes the most, then three numbered groups, largest first, at most ten
items each. The numbers run through the three groups, so the user can answer "1, 3 and 7".

| Group | What goes in |
|---|---|
| Safe | Rebuilt or downloaded again by itself |
| Your decision | Works without it, but something is lost or takes effort to get back |
| Don't touch | Big, and deleting it breaks something or loses data |

Each item: what it is in words a non-developer understands, its size, what happens without it, how it
comes back. Then what was not measured, and the sum of the safe group. Don't pad the list with small
items. Finish by asking which numbers to delete.

**Never offer as safe** something with uncommitted, unpushed or stashed work, or changed today, unless
it is a cache.

## 4. Delete what was picked

1. Run `kings disk check <path> …` with every picked path in one call. `IN USE` (ask
   the user to quit the app), `CHANGED TODAY` on anything but a cache, a repository with unsaved work or a `real path` that isn't the expected one → leave that item out
   and say why.
2. `df -h /System/Volumes/Data`.
3. Delete in **one** command, with literal absolute paths: no variables, no wildcards that weren't
   listed, no `sudo`. Prefer the tool's own command when there is one:

| Item | How |
|---|---|
| Simulator runtimes | `xcrun simctl runtime delete <id>`. Two with the same version may serve different devices: compare the runtime identifiers and ask. The space comes back minutes later |
| Package caches | `npm cache clean --force`, `pnpm store prune`, `brew cleanup -s`, `pip cache purge` |
| Old VS Code extensions | Only those in `.obsolete` that `check` doesn't report in use |
| App Store apps | Owned by root: the user removes them in Finder and empties the Trash |
| OneDrive, iCloud and other cloud folders | **Never delete**, it disappears from the cloud too. The user picks "Free up space" / "Remove Download" in Finder |
| Claude conversations | Offer a compressed copy first (`tar` + `zstd`); delete the original only after the copy lists every file |

4. `df -h` again, and confirm each path is gone.

## 5. Claude's temporary folder

`/private/tmp/claude-*` holds one folder per session. Skip the sessions still open and what changed
today. In the rest, separate:

- **Rebuildable** (`.venv`, `node_modules`, downloaded packages): safe
- **Studies and reports** (`.md`, images, prototypes): check whether they already exist in the repo or
  in the user's notes; if not, offer to save them where the user keeps that subject, and delete only
  after the saved copy was read back
- **Clones**: their branches may exist only there. Unsaved work → leave it and say so

A restart also empties `/private/tmp` and shrinks swap, but closes the background sessions: mention
it, never do it.

## 6. Report the result

Free space before and after, what was deleted, what was left out and why. An error or a blocked
command is told as it came.

## What this skill never does

- Delete, move or empty anything the user didn't pick, "go ahead, clean everything" included: that
  still gets the list first
- Use `sudo`, or change permissions to get past a refusal
- Open personal files, keys or credentials: the name and the size are enough
- Print a git remote's URL: it can carry a token
