# Flow file format

One JSON file describes a flow. Everything else (the drawing, the checks, the scenario images, the
screen list) is generated from it by `kings user-flow`.

```json
{
  "title": "Flow Demo App - Sign in",
  "screen_width": 520,
  "nodes": {
    "start":  {"type": "start", "title": "Start", "at": [0, 1]},
    "retry":  {"type": "merge", "at": [1, 1]},
    "signin": {"type": "screen", "title": "Sign in", "at": [2, 1],
               "shows": ["Email field", "Password field", "Sign in button"]},
    "api":    {"type": "backend", "title": "Check credentials", "text": "POST /sessions", "at": [3, 1],
               "note": "Five wrong passwords in a row lock the account."},
    "ok":     {"type": "decision", "label": "OK?", "at": [4, 1]},
    "home":   {"type": "screen", "title": "Home", "image": "screens/home.png", "at": [5, 1]},
    "done":   {"type": "end_ok", "title": "End of flow", "text": "The user is signed in", "at": [6, 1]},
    "wrong":  {"type": "dialog", "title": "Wrong password", "shows": ["Button: OK"], "codes": ["AUTH01"],
               "at": [4, 0]}
  },
  "edges": [
    {"from": "start", "to": "retry"},
    {"from": "retry", "to": "signin"},
    {"from": "signin", "to": "api", "label": "Sign in"},
    {"from": "api", "to": "ok"},
    {"from": "ok", "to": "home", "kind": "ok"},
    {"from": "ok", "to": "wrong", "kind": "fail", "exit": "top", "entry": "bottom"},
    {"from": "wrong", "to": "retry", "label": "OK", "exit": "left", "entry": "top"},
    {"from": "home", "to": "done"}
  ],
  "groups": {},
  "paths": {
    "S-1": {"title": "Valid credentials sign the user in", "steps": ["start", "signin", "api", "ok", "home", "done"]},
    "S-2": {"title": "Wrong password allows a retry", "steps": ["signin", "api", "ok", "wrong", "signin"]}
  }
}
```

A small complete flow (no images) is in [KingsScript](https://github.com/Kings-Platform/KingsScript/blob/main/Scripts/Design/UserFlow/examples/sign-in/flow.json).

## Top level

| Key | Meaning |
|---|---|
| `title` | Name of the flow, shown in the tab of the full drawing. |
| `screen_width` | Width in px of every screen, dialog and loading item. Default 520. The height follows the first image found (default ratio 1080x752), so placeholders and real screenshots have the same size. |
| `nodes` | Object keyed by node id. |
| `edges` | List of arrows. |
| `groups` | Object keyed by group id (optional). |
| `paths` | Object keyed by scenario id (optional, but `check` reports every edge no scenario walks). |
| `gap_x`, `gap_y` | Optional space in px between columns and rows (default 100 and 90). The defaults are already tight: a labelled arrow, a question or a code block widens its own gap, so don't set these unless one flow needs more air; lanes need about 90 at least. |
| `col_gaps`, `row_gaps` | Optional `{"9": 300}`: minimum space in px after that column or row. Corridors already widen by themselves when arrows need lanes; use this only for room the engine can't know about. |

## Nodes

`type` is one of:

| Type | Drawn as |
|---|---|
| `start` | Green circle. One per entry point. |
| `screen` | A screen the user sees. |
| `dialog` | A screen dimmed behind a dialog (error, confirmation). |
| `loading` | A screen in a waiting state. |
| `decision` | Yellow diamond. |
| `merge` | Small empty diamond where paths meet. It grows when many arrows reach it. Never drawn in scenario images. |
| `backend` | Blue card: bold `title`, route in `text`. |
| `component` | Teal card for a system or SDK piece (file window, clipboard). |
| `step` | Grey card for an internal step with no screen. |
| `end_ok` / `end_bad` | Green / red end card. |
| `return` | Dashed grey connector card: a pointer to a place drawn elsewhere, instead of a long arrow. `title` says where (`Back to Settings`, `Goes to Connect`), `text` says what stays the same or what the action produced. It ends the drawing of its branch; add a `hidden` edge from it to the target so scenarios can go on. Use it for returns that do not end the flow (a cancel, an action that leaves the user on the same screen), keeping green and red ends for the real end of the flow and for failures. |

Fields (all optional except `type` and `at`):

| Field | Meaning |
|---|---|
| `at` | `[column, row]`, integers. Column widths and row heights come from the largest item, so nothing overlaps. Two nodes cannot share a cell, except the members of a parallel group. |
| `title` | Name. Used in the drawing, the `check` report and the `screens` table. |
| `text` | Second line of a card. |
| `shows` | List of what a screen or dialog contains. Drawn as bullets in the placeholder and listed by `screens`. |
| `image` | PNG path relative to the JSON. Without it, or with `--no-screens`, a placeholder with the same size is drawn. |
| `codes` | Error codes, drawn as small purple tags beside the node. Use it for codes that belong to one screen or dialog. Codes that several screens can show belong on the arrow that produces them (`codes` on an edge, below), shown once. In scenario images a screen shows its codes whenever the scenario reaches it, and the path's `codes` choose which ones. On a decision (other node types) the tags appear only when the scenario takes a `fail` arrow out of it. |
| `codes_at` | Where the tags go: `below` (default), `above`, `left`, `right`. Keep the side free of arrows. |
| `question` | Text beside a decision, the question the user or the system answers. |
| `question_at` | `above` (default), `below`, `left`, `right`. |
| `label` | Short text inside a diamond (`OK?`). |
| `note` | A rule that explains this step. Drawn as a small card beside it, joined by a thin dotted line. There are no loose notes: what an arrow does is said by its label. |
| `note_at` | `below` (default), `above`, `left`, `right`. Scenario images do not repeat it: the scenario has its own `note`. |

## Edges

| Field | Meaning |
|---|---|
| `from`, `to` | Node ids, or a group id: the arrow then ends at (or leaves from) the box of the group. |
| `exit`, `entry` | `left`, `right`, `top`, `bottom`: the side where the arrow leaves and arrives. Default: left to right on a row, top to bottom on a column. |
| `label` | Short text on the arrow. Use the button name when the user triggers it, or the answer (`Yes`, `No`) after a decision. |
| `kind` | `normal` (grey), `ok` (green), `fail` (red), `special` (purple), `restart` (grey, dashed: goes back to the start from outside the flow). Without `kind`, the arrows of a decision whose label is a plain yes (`Yes`, `Sim`) or no (`No`, `Não`) are green and red. A `kind` you write always wins. |
| `exit_at`, `entry_at` | A number from 0 to 1: the point of the side where the arrow leaves or arrives, as a fraction of that side from its top (`left`, `right`) or its left (`top`, `bottom`). The other arrows of the side keep their own places. Use it to put a new exit above or below an arrow that arrives on the same side, so the two never cross. |
| `via` | Points `[column, row]` the line must pass through. Fractions are allowed: `[9, 2.5]` is the corridor between rows 2 and 3, `[14.5, 2]` the corridor right of column 14. |
| `codes` | Error codes this arrow produces, drawn once as purple tags beside it: put them on the red arrow from the `OK?` diamond to the decision that follows, so it reads "this line produces these errors" instead of repeating the list under every error screen. A scenario draws only the ones its path names (`codes` of the path, keyed by the node the arrow leaves) or all of them. `check` warns when two screens carry the same list. |
| `hidden` | `true`: the edge exists for scenarios and checks but is not drawn. Use it for "back on the same screen" returns that would only add a loop to the picture. |

### Gathering and splitting

Arrows that end at the same node meet first in a small `merge` diamond, a chain of them when they come
from different places, so that **at most two arrows arrive** at any node. In the same way a node with
many exits sends **at most three** arrows out: each area's exits start from a small merge diamond that
the node feeds with one arrow (a hub that leads to "Save" and "Copy" through one diamond, to "Start over"
and "Clear" through another, and straight to the end). `check` prints a warning, not an error, naming
any node that has more than two arrows arriving or more than three leaving (drawn arrows only; `hidden`
ones don't count).

A diamond (decision or merge) with more than one exit labels **every** exit (an arrow that goes into an end node needs no label): `check` warns about an exit
with no `label`. The only exception is the green and red exit of an `OK?` diamond (a decision with a `label`),
whose colour is the label. To split one choice among four actions, send the extra ones through a second diamond
and name the arrow that leads to it (`Save or copy`).

Without `via` the router finds an orthogonal path around the nodes, keeping crossings and bends to a
minimum. Every arrow gets its own line:

- Arrows on the same side of a node leave from separate points, 26 px apart. The arrow whose other end
  is level with the node takes the middle point and stays straight.
- Lines that run along the same corridor use separate lanes, at least 24 px apart. When a corridor is
  too narrow for its lanes, it is widened automatically.
- Lines meet only at the node or merge they reach. The one exception: arrows of the same colour that go
  to the same node, on the same side, share its entry point and join right before it. Arrows of
  different colours never share it.
- Lines may cross at a right angle; the router keeps those to a minimum.

## Groups

```json
"groups": {
  "actions": {"title": "Actions with the result on screen", "nodes": ["tab_a", "tab_b", "copy", "back"]},
  "par": {"title": "In parallel", "parallel": true, "nodes": ["call_a", "call_b"],
          "note": "Both must answer before the flow goes on."}
}
```

A light box with a tab, drawn behind its nodes. Actions available from the same screen go in one
group, and all of them end in a single `merge` node inside it, which has the one return arrow.

A group with `"compact": true` and an `"anchor"` (the id of one of its nodes) lays its own members out in a small grid of its own, so its rows and columns are sized by its members alone and not by the tall screens that share their `at` rows in the main grid. The `at` of its members only say how they sit in relation to each other; the box is put in the main grid on the row of the anchor, starting at the column of its first member (the columns it spans must hold nothing else). Optional `gap_x` and `gap_y` of the group tighten it further. Several compact groups can sit in the same columns: each is left-aligned on the first of them, they never overlap (a block is pushed down only by the members that really collide with the ones above it), and members of different compact groups may share an `at`. `"beside": "<group id>"` puts a compact group right after the named one, on the same left edge as any other group beside it, so short lanes can share rows with a long one instead of stacking under it. `"frame": false` draws a group with no box, tab or padding: use it to give each lane of a flow its own column widths, so that the screens of one lane don't stretch the diamonds of another.

A group can be the end of an arrow (`{"from": "loading", "to": "par"}`): the arrow reaches the box once
and, with `{"from": "par", "to": "check"}`, leaves it once. For `check`, an arrow into a group goes to
the members that nothing inside the group leads to, and an arrow out of it leaves from the members that
lead nowhere inside it.

`"parallel": true` is for requests (or anything else) that run at the same time. Its nodes all take
the **same `at`** and are stacked, one above the other, in that cell. A parallel group can be a step of a
scenario (`"steps": ["loading", "par", "check"]`): it is drawn as the box with its cards inside.
A group may also have a `note` and `note_at`, like a node.

## Paths (scenarios)

```json
"paths": {
  "ID-1": {
    "title": "What the scenario proves",
    "steps": ["screen_a", "loading", "api", "ok", "screen_b"],
    "images": {"screen_b": "screens/other.png"},
    "codes": {"ok": ["NET01"]},
    "note": "A rule that explains the scenario."
  }
}
```

- `steps`: node ids in order (or the id of a parallel group). A path starts where the scenario needs it: from `start` only when the
  opening matters, otherwise from the screen where the user already is. Merges may be omitted: the
  script follows the edge through them and keeps the colour and the last label on the way (the most specific: `Save or copy` then `Save` shows `Save`). A node can appear twice.
- `images`: a different image for a node in this scenario. When the node appears more than once, a list
  gives one image per appearance, in order (`null` keeps the node's own image). Use it to show the data
  the scenario talks about, not a generic screen.
- `codes`: which codes to show, keyed by the node the failing arrow leaves (default: all the codes of that
  arrow, or of the decision's own `codes`). A screen's own codes are chosen by the screen's id.
- `note`: a note attached to the last step of the scenario, beside it, with the dotted line.

## Commands

```
kings user-flow check   flow.json
kings user-flow draw    flow.json --out DIR [--no-screens]
kings user-flow paths   flow.json --out DIR [--only ID,ID] [--no-screens]
kings user-flow screens flow.json
```

`check` exits 1 on errors (unknown references, a step that cannot be reached from a start, a step
with no way out that is not an end, a decision with fewer than two exits, a `codes` that is not a list, consecutive steps of a path
with no edge between them, a missing image file, a bad `at`, a `note` node left over from the old format) and lists the edges that no scenario
goes through, plus the crowding warnings above, diamond exits with no label and screens that repeat the same codes (they don't change the exit code). `draw` and `paths` stop on those errors. `screens` prints the markdown briefing for
whoever designs the screens.
