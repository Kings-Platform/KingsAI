---
name: board
description: Generic board operations on the user's work board — create an epic and its items, link parent and child, set the stage, status and PR link, mark an item blocked, close the epic when its children close, draw or redraw the epic's flow diagram, and review a whole project's cards for what is missing, wrong or out of date. Use when the user says "create these cards", "cria a épica", "move the card to in progress", "link the PR to the card", "mark it blocked", "close the epic", "redesenha o fluxo", "update the board", "review the board of project X", "fill in the empty cards", "revisa o board", "padroniza os cards", or when the tpo skill hands over an approved breakdown. Resolves the board through the KINGS_BOARD named path; every tool-specific detail comes from that profile.
---

# Board

This skill holds **the order and the generic operations**. Which tool the board is, its ids,
fields, statuses and where the diagram is stored live in the **board profile** (`KINGS_BOARD`).
Nothing tool-specific is written here.

**Who does what:**

| Step | Who |
|---|---|
| Resolve the profile, decide values, plan the operations | This session |
| Executing the operations (one `board.py` command each) | The `board-writer` agent |
| Generating the flow diagram | `board.py flow`, which uses `scripts/flow.py` |

## 1. Resolve the board

`KINGS_BOARD`, by the "Named paths" order of the global instructions: the override in the
project's `AGENTS.md` or `CLAUDE.md` wins (or in `CLAUDE.local.md`, only where the project uses `CLAUDE.md`:
that file makes Claude Code ignore `AGENTS.md`), then this machine's override, then the default. Nothing
resolves → **stop and ask**; never guess another board or tool.

Read the profile's index and the pages the operation touches. The profile wins on every
tool-specific detail. Next to its README it keeps a machine-readable `board.json` (schema in
section 5); `board.py` reads it through `--profile <path>` or the `KINGS_BOARD_FILE` environment
variable, so export it (or pass the path) in every command.

## 2. Commands

`scripts/board.py` (Python 3, standard library only) is the only way the `board-writer` agent touches the board.
Every command prints lines prefixed `+` created, `~` changed, `=` unchanged or skipped, `!` refused or
failed, and ends with `STATUS: OK` or `STATUS: ERROR`. Items and epics are referenced by their human id
(`KTK-123`, `FT-4`), never by title.

| Need | Command |
|---|---|
| Look before creating | `board.py find [--epic FT-n] [--open] [--title TEXT] [--epics]` |
| New epic | `board.py epic epic.json --check`, then `board.py epic epic.json` |
| New item | `board.py item item.json --check`, then `board.py item item.json` |
| New evidence page of a PR | `board.py evidence evidence.json` (the `pr-evidence` skill says what goes in it) |
| Change an item | `board.py set KTK-n field=value ...` (status, stage, pr, branch, version, blocked, blocked_reason, parent, epic, type, summary, priority, project — `epic=FT-n` links an existing item to an epic; `project=<page id>` also gives the project's icon to a page without one); an epic takes status, summary and project |
| Add text to an existing page | `board.py body KTK-n body.md --check`, then without `--check` (goes after what is there; a section that already exists is refused) |
| What is missing or wrong | `board.py audit --project <page id>` or `--epic FT-n` (read only; `--no-body` skips reading the pages) |
| Redraw the diagram | `board.py flow FT-n --stages stages.json` |
| Can the epic close? | `board.py close-check FT-n` (reports only; closing is the user's call) |

- `epic.json`: `title`, `project` (page id, **per item, never a default**), `summary`, optional `status`.
- `item.json`: `title`, `type`, `project`, `summary`, optional `status`, `stage`, `epic` (FT-n),
  `parent` (KTK-n), `priority`, `blocked`, `blocked_reason`, `pr`, `branch`, `version`, and the body
  as `body_file` (markdown, relative to the JSON) or `body`.
- `evidence.json`: `title`, `item` (KTK-n) and the body. It takes the icon of the card's project and the
  profile's default status; a `status` in the file is refused, because only the user approves an evidence.
- `--check` validates required fields, allowed types and statuses, and that the epic and parent exist,
  without writing. It also refuses when an **open** item with the same title (exact match) already
  exists under the same epic, and prints it.
- Statuses and types must be the profile's own words.
- A body is markdown, with callouts, pictures, toggles and checklists:
  [references/card-body.md](references/card-body.md). When the `kings-general` plugin is installed
  its `notion_blocks.py` converts the rest (headings, tables, lists); otherwise every line becomes a
  plain paragraph.
- Never run a create command twice: a timeout may have applied. `find` first.

Order for a new breakdown: **epic, then children, then links and stages, then the diagram**. Show the
user the resolved plan when it creates more than one item.

## 3. The flow diagram

One Mermaid flowchart per epic, stored on the epic page under the profile's flow heading (the block is
replaced in place; the heading and block are created when missing; nothing else on the page is touched).
`stages.json` holds only the layout:

```json
{
  "stages": [
    {"id": "s3", "label": "3 Prototype"},
    {"id": "d",  "label": "Decision", "kind": "decision"},
    {"id": "s4", "label": "4 Design System", "skipped": true}
  ],
  "edges": [{"from": "s3", "to": "d"}, {"from": "d", "to": "s4", "label": "go"}]
}
```

`board.py flow` reads the epic's items, matches each item's stage text to a stage `id` or `label`
(unmatched ones are reported with `!`), maps statuses through the profile's `status_map`, and renders
with `scripts/flow.py`:

- A stage's status comes from its cards: all done is green, any in progress is blue, none started is
  grey; a stage whose cards are all skipped (or marked `skipped`) is dashed
- A decision is a rhombus with go/stop exits; nodes list their card ids
- **Redraw after any status change**

`flow.py` also runs alone: `echo '<json>' | python3 "${CLAUDE_PLUGIN_ROOT}/skills/board/scripts/flow.py"`
with `stages`, `edges` and `cards` (`{"id", "stage", "status"}` with `done`, `in progress`, `to do`).

## Reviewing a whole project

Cards that are incomplete, in the wrong place or out of date: follow
[references/review.md](references/review.md). It starts with `audit`, and nothing is written before the user
sees the list.

## 4. Card body and status rules

The body follows `templates/item.md`: a **Why** callout (**The problem** for a bug), a **Done when**
callout, a context line, the sections of the item's kind, **To decide**, and a **Delivery** table
(PR | Evidence). Which sections each kind has, how pictures are arranged and the markdown the body takes
are in [references/card-body.md](references/card-body.md): read it before writing one. Fill the
placeholders; drop a section that has nothing in it, never leave a placeholder in a card.

| Moment | Status |
|---|---|
| Item created | Backlog, or the first status of the profile |
| The branch opens | in progress (set `branch`) |
| The PR opens | code review (set `pr`) |
| Merge confirmed **on GitHub** and the user's ok | done, with the version when released |
| An item with several PRs | closes with the **last** PR |
| A spike | closes when its written conclusion is delivered |
| The parent epic | closes only with the user's confirmation, after `close-check` shows every child done or skipped; leftover backlog is discarded, detached or made an idea for later (`optional_types`) first |
| Dropped work | discarded with `blocked_reason` saying why; never deleted |

A board may have **more than one done status** (delivered work and a study that only ended, for
instance). Which one a card takes is the profile's rule: read it before closing a card, and never
assume the first value of `status_map.done`.

GitHub automations can close a card too early (a merged PR of a multi-PR item, for instance):
recheck the status after a merge, and reopen it or set the right done status.

## 5. The board profile: `board.json`

The board profile keeps a `board.json` next to its README. Another board writes its own; `board.py`
fails clearly on a `tool` it does not implement (today only `"notion-ntn"`: Notion through the `ntn`
CLI). Property types supported: `title`, `rich_text`, `select`, `status`, `relation`, `checkbox`, `url`.

```json
{
  "tool": "notion-ntn",
  "board_page": "<page id of the board's own page>",
  "epic": {
    "source": "<data source id>", "id_property": "ID", "id_prefix": "FT",
    "required": ["title", "project", "summary"],
    "properties": {
      "title":   {"name": "<property name>", "type": "title"},
      "status":  {"name": "...", "type": "status", "default": "Backlog", "values": ["..."]},
      "project": {"name": "...", "type": "relation"},
      "summary": {"name": "...", "type": "rich_text"}
    }
  },
  "item": {
    "source": "<data source id>", "id_property": "ID", "id_prefix": "KTK",
    "required": ["title", "type", "project", "summary"],
    "properties": {
      "title": {}, "type": {}, "status": {}, "stage": {}, "epic": {}, "project": {}, "parent": {},
      "blocked": {}, "blocked_reason": {}, "pr": {}, "branch": {}, "version": {}, "summary": {},
      "priority": {}
    }
  },
  "status_map": {"done": ["..."], "in progress": ["..."], "to do": ["..."], "skipped": ["..."]},
  "flow": {"heading": "Flow", "language": "mermaid"}
}
```

- Each property entry is `{name, type, default?, values?}`; `values` lists the allowed options of a
  select or status
- `item` properties are the concepts above (each entry has the shape shown for `epic`); an epic keeps
  only the concepts its base has
- `id_property` is a unique-id property, `id_prefix` its prefix; they turn `KTK-12` into a query
- `evidence` is optional, a third base shaped like `epic`, with `title`, `status` and `item` (relation to the
  card); a board without it has no `evidence` command
- `item.optional_types` (optional): types that stay linked to an epic with no commitment to do them, such as an
  idea for later; `close-check` and `audit` don't let them hold the epic
- `item.delivery` (optional): `{"heading": "Delivery", "statuses": ["Delivered"]}`, the section that `audit`
  expects in a card with one of those statuses
- `status_map` decides open (not done, not skipped) and the diagram colours; every status of the board
  must appear in it
- `project` is never defaulted: each item names its own
- A new epic or item takes the icon of its project's page; a project without an icon leaves it empty

## Avoid

- Never delete: discard with a reason only when the user said so
- Never create without `find` first (`--check` also refuses an open exact-title twin)
- Never close an epic: report `close-check` and wait for the user
- Never write a tool detail (an id, a field name) into this skill or a card: it comes from the profile
