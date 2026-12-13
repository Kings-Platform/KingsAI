---
name: board
description: Generic board operations on the user's work board — create an epic and its items, link parent and child, set the stage, status and PR link, mark an item blocked, close the epic when its children close, and draw or redraw the epic's flow diagram. Use when the user says "create these cards", "cria a épica", "move the card to in progress", "link the PR to the card", "mark it blocked", "close the epic", "redesenha o fluxo", "update the board", or when the tpo skill hands over an approved breakdown. Resolves the board through the KINGS_BOARD named path; every tool-specific detail comes from that profile.
---

# Board

This skill holds **the order and the generic operations**. Which tool the board is, its ids,
fields, statuses and where the diagram is stored live in the **board profile** (`KINGS_BOARD`).
Nothing tool-specific is written here.

**Who does what:**

| Step | Who |
|---|---|
| Resolve the profile, decide values, plan the operations | This session |
| Executing the operations and reading them back | The `board-writer` agent |
| Generating the flow diagram | `scripts/flow.py` |

## 1. Resolve the board

`KINGS_BOARD`, by the "Named paths" order of the global instructions: the project's `CLAUDE.md` /
`CLAUDE.local.md` override wins, then this machine's override, then the default. Nothing resolves
→ **stop and ask**; never guess another board or tool.

Read the profile's index and the pages the operation touches: tool, ids, fields, statuses, the
stage field and where the flow diagram lives. The profile wins on every tool-specific detail.

## 2. Operations

Resolve every value (ids, field names, option names) from the profile **before** calling the agent.

| Operation | Notes |
|---|---|
| Create an epic | Title, scope; stages and diagram added after the children exist |
| Create an item | Type, stage, parent epic, scope, acceptance criteria |
| Link parent / child | Both directions the profile supports |
| Set stage | The stage is its own field; never encode it in the status |
| Set status | Generic statuses only: to do, in progress, done and what the profile maps |
| Link a PR | The PR url on the item |
| Mark blocked / blocking | On both items; says which item blocks which |
| Close the epic | Only when **every** child is done or discarded; otherwise report what is open |
| Discard | Only when told, with the reason |
| Search | Read-only; before any create, to avoid a duplicate |

Order for a new breakdown: **epic → children → links, stages, dependencies → diagram**. Show the
user the resolved plan of operations when it creates more than one item.

## 3. The flow diagram

One Mermaid flowchart per epic, stored where the profile says. Map each card's status to `done`,
`in progress` or `to do` with the profile's status map (a board's own words never reach the script),
build the input and run the script:

```bash
echo '<json>' | python3 "${CLAUDE_PLUGIN_ROOT}/skills/board/scripts/flow.py"
```

```json
{
  "stages": [
    {"id": "s3", "label": "3 Prototype"},
    {"id": "d",  "label": "Decision", "kind": "decision"},
    {"id": "s4", "label": "4 Design System", "skipped": true}
  ],
  "edges": [{"from": "s3", "to": "d"}, {"from": "d", "to": "s4", "label": "go"}],
  "cards": [{"id": "KB-12", "stage": "s3", "status": "in progress"}]
}
```

- One node per stage the epic uses; a decision is a rhombus with go/stop exits
- A stage's status is derived from its cards: all done → done (green); any in progress → in
  progress (blue); none started → to do (grey); skipped → dashed
- Nodes list their card ids
- **Redraw after any status change**, then hand the output to the agent to store

## 4. Execute and verify

Hand the agent the resolved operations. It reads each one back after writing. A mismatch or
anything unexpected → it stops and returns; decide here what to do, never retry blindly.

## Avoid

- Never delete: trash or discard only when the user said so
- Never create without searching the board first
- Never close an epic with open children
- Never write a tool detail (an id, a field name) into this skill or a card: it comes from the profile
