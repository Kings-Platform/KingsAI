---
name: open-design
description: Hands design work to OpenDesign, the local design app whose agent has design skills and design systems — prototypes, screens, design fixes, icon sets, SVG redraws, visual explorations — and brings the result back to look at. Use when the user says "ask OpenDesign", "send this to Open Design", "pede pro Open Design", "manda pro Open Design", "redesign these icons", "prototype this screen", "make a design for", or when a design question would be decided faster by seeing options than by reading. Also starts, stops, updates and checks OpenDesign ("start Open Design", "is Open Design up to date?", "sobe o Open Design", "atualiza o Open Design"). Runs `kings open-design`.
---

# OpenDesign

The command does the work — daemon, projects, runs, files — and its options are in
[KingsScript](https://github.com/Kings-Platform/KingsScript) (`kings help`). This skill holds what
the command can't: **the prompt**, the user's review of it, and how the result comes back.

| Step | Who |
|---|---|
| Write the full prompt, show it, wait for the ok | This session |
| Start the daemon, send the run, wait, list the files | `kings open-design run` |
| Look at every file, send them visually, take the decision back | This session |

`kings` not installed, or no `open-design` command (`kings help` doesn't list it) → stop and say
so; never call the daemon's HTTP API by hand.

## 1. Resolve

| Input | From |
|---|---|
| **Project** | The OpenDesign project of the work at hand: what the user named, or the one the project's `AGENTS.md` or `CLAUDE.md` names. None → the repository's name. `kings open-design projects` lists them |
| **References** | Paths of what the design must match: prototype HTML, screenshots, tokens, the current state rendered as images. Copy them into the project only when the run needs to open them |
| **Output** | What comes back and in which format (HTML frames, SVG files, PNG), and where it is copied afterwards |

Before a session of runs, `kings open-design status`: behind `origin` → offer `kings open-design
update` first, the user may want the newest version.

## 2. Write the prompt

OpenDesign's agent knows nothing about the work: **the prompt is the whole brief**. Write it to a
file in the scratchpad from [the template](references/prompt-template.md), in the language the
user works in. A prompt without the "do NOT" section or without real data is not ready — those are
what keep the result from drifting to a generic look.

Show the prompt to the user (the file, not a summary) and wait for the ok. A change asked → edit
and show again. This step is never skipped, not even when the user says there's no need to see it:
a run spends their quota and a weak prompt costs a whole round. Show it anyway, short, and wait.

## 3. Run

```bash
kings open-design run --project "<project>" --prompt <prompt file> [--new-conversation "<title>"]
```

- One subject per run. A follow-up on the same work (adjust what came back) → the same
  conversation (`--conversation <id>` from the last output), so the agent keeps the context.
- Long runs are normal (several minutes). Run it in the background and wait for it to finish;
  never send the same prompt twice because it looked slow.
- Non-zero exit → report the status and the agent's last reply; don't retry blindly.

## 4. Bring it back

- **Look at every file** before saying anything (render HTML to an image if needed).
- **Validate in the final medium**, not in OpenDesign's preview: when the output becomes something
  else (an icon font, a native widget), build it and render it where it will live, and show that
  next to OpenDesign's preview. The browser preview is not the validation.
- Send them to the user **visually** (`SendUserFile`), next to the reference when there is one —
  side by side or stacked, whichever compares better. The user decides by seeing, not by reading.
- In the chat, only what the images don't show: what the agent couldn't do, a choice it made that
  the user must confirm.
- Approved → copy (never move) the files to where they belong; OpenDesign keeps referencing the
  originals.

## What this skill never does

- Send a prompt the user hasn't seen
- Treat OpenDesign's output as final without the user looking at it
- Move or delete files inside OpenDesign's data folder
- Write project decisions (component API, code) into the prompt — the prompt is about the design
