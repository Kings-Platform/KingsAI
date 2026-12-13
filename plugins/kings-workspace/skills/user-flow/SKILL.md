---
name: user-flow
description: Maps a feature as a user flow and draws it — every screen, decision, backend call, error code, retry and end — from one data file, in a fixed visual style. Works before any prototype exists (screens become labelled frames, ready to brief a designer) and after it (the same drawing with the real screenshots), and draws the path of each BDD test scenario on its own. Use when the user says "draw the flow of this screen", "map this feature before the prototype", "BPMN of this", "which paths does this feature have", "desenha o fluxo", "faz o fluxo dessa tela", "mapeia os caminhos", "fluxo pro designer", "coloca as telas no fluxo", or when test scenarios need to come from the flow. Also checks an existing flow for dead ends and for paths no scenario covers. Not for architecture, class or data diagrams.
---

# User flow

One JSON file per feature is the source; the drawings are generated from it and never edited by hand.
A change in the feature is a change in the file, then everything is drawn again.

| Output | Command | For |
|---|---|---|
| Flow without screens | `draw --no-screens` | Thinking the feature through before a prototype |
| Screen list | `screens` | Briefing the designer: each screen, what it shows, how the user gets there |
| Flow with screens | `draw` | The official version, once images exist |
| One path per scenario | `paths` | The page of each test scenario |
| Dead ends, uncovered paths | `check` | Before showing anything |

```bash
kings user-flow <command> flow.json --out <folder>
```

`check` and `screens` take no `--out`.
The PNG export is retried once on failure (the desktop app can fail once and work on the next call).

> [!IMPORTANT]
> Before starting, check both tools and tell the user at once what is missing:
>
> - **`kings user-flow version`** must print `1` or more. The command lives in
>   [KingsScript](https://github.com/Kings-Platform/KingsScript): not found → install it or update the clone
> - **The [draw.io desktop app](https://github.com/jgraph/drawio-desktop/releases)** exports the images (macOS:
>   `brew install --cask drawio`). Without it only the editable `.drawio` files come out, with no image to
>   look at

## 1. Start from the problem, not from the screen

Before any node, write down, from the user, the card or the docs:

1. **The problem the feature solves**, in one sentence. It decides which paths matter most
2. **The rules** that make the result right (what is included, what is summed, limits)
3. **What the user does** and what the app answers, failures included

A flow drawn only from the code repeats what the code does and hides what it lacks. Use the code to
confirm a behaviour or an error code, and tell the user when it differs from the rules. What nobody
defined is a **question for the user**, all of them at once, never an invented step.

## 2. Write the flow file

Format: [`references/flow-format.md`](references/flow-format.md). Example:
[sign in](https://github.com/Kings-Platform/KingsScript/blob/main/Scripts/Design/UserFlow/examples/sign-in/flow.json). Text in the user's language.

- The happy path is one row, left to right. Errors above, exits and side actions below
- After a failure, ask **what was on screen**: an empty screen and a screen with data are two paths
- An action that leaves the user on the same screen returns to the choice; an end is only where the
  flow is over
- Actions of the same screen go in one group, with one return. Requests that run at the same time are
  two cards of one `parallel` group, entered once and left once
- A rule goes in the `note` of the step where it applies (drawn beside it, with a dotted line); never a
  loose note, and never one that repeats what an arrow's label says
- A plain yes/no answer after a decision is coloured for you (green, red); write `kind` only to change it
- Error codes that several screens can show go once on the red arrow that produces them (`codes` on the
  edge); a code of one screen goes on that screen. Label every exit of a diamond with more than one exit. Arrows that meet go through small merge diamonds first; a node with many exits sends each area
  through one diamond. `check` warns when a node has more than two arrows arriving or three leaving, an exit has no label, or two screens carry the same codes
- Fill `shows` on **every** screen, even the ones with an image: it is the designer's briefing

## 3. Check, draw, look

Run `check` and fix every error. Draw, then **open the image** and follow each path with your eyes.
An arrow crossing a node, a label on the wrong line, a path that can't be followed → change `at`,
`via`, `exit` or `entry` in the file. The style is fixed
([`references/style.md`](references/style.md)): don't restyle one flow. Before placing nodes read its
"Layout recipes": column widths, error exits, hubs, compact groups and returns decide most of what
looks wrong.

Show the user the flow and wait for their ok before writing scenarios from it.

## 4. One drawing per scenario

Each path that proves something different is one scenario, the ones about the problem in step 1
first. A path shows where the user goes, not whether the result is right: rules need scenarios of their
own, with concrete data, even when they walk the same steps.

With the flow **and** the scenario list approved, hand them to the `flow-scenarios` agent: the flow file,
the list (under the project's own ids), this skill's folder and the output folder. It fills `paths`, draws
each scenario and checks the drawing against the text, without touching the approved flow. Several flows →
one agent each, in parallel.

What it reports goes to the user: a scenario the flow can't show means a gap in the flow or in the app,
and an arrow no scenario walks is a missing scenario or a path that isn't worth a test. The flow changed
→ call it again, with only the affected ids.

## 5. Put the screens in

Add `image` to the nodes; placeholders and images have the same size, so nothing moves. Capture from
the running app with test data, never real customer data. In a scenario, `images` shows **the data that
scenario talks about**: a generic screen that contradicts the text is worse than a placeholder.
