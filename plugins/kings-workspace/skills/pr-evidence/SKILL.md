---
name: pr-evidence
description: Produces the evidence of a pull request — what to capture for each kind of change, checked by the AI first, published as an evidence page on the board and linked in the PR, for the user to review and approve there. Use when a PR needs proof that it works, and when the user says "make the evidence for this PR", "put a screenshot of it working", "record a GIF of the flow", "gera a evidência", "cria a EVD", "evidência do PR". Real people's data never goes into an evidence, not even when the user asks. A project with its own evidence skill starts there, for how to capture its app, and that skill points here for the rest.
---

# Evidence of a PR

The evidence shows the reviewer the change **working**. The AI makes it and checks it; the user reviews it on
the page, next to the PR, and is the only one to approve it.

| Step | Who |
|---|---|
| Capture, and look at every image | This session, with the project's own tools |
| Create the page | `board.py evidence`, through the `board-writer` agent |
| Link it in the PR | `git-delivery`, or the project's git skill |
| Approve it | **Only the user** |

## 1. Capture

| Change | Evidence |
|---|---|
| New or changed component | Every variation in one picture, with the code that makes each one next to it |
| Flow or behaviour | A GIF of the real app, holding about 1 s on each state |
| Change to something that existed | Before and after, as two pictures side by side |
| Refactor with nothing visible | Before and after compared pixel by pixel: the difference must be 0 |
| Nothing on the screen (storage, network) | The flow run in the real app, with its effect captured |

- A table or a paragraph saying that it works is **not** evidence
- **Made-up data only.** A capture with real people's data is never cropped or blurred: it is taken again
- Whether a PR needs evidence at all is the project's rule

Open every image before going on. Wrong, cut or empty → capture again.

## 2. The page

`evidence.json`: `title` (what it shows), `item` (the card) and `body_file`, in the markdown of
[card bodies](../board/references/card-body.md). Hand `evidence evidence.json` to `board-writer`. The page is
published directly, with no preview in the chat, and returns its id and link.

It shows **only the current version**: after a change in the PR, the old images are replaced, never kept above
the new ones.

## 3. Deliver

Link the page in the PR and send the user both links. The page is born waiting; **never** set it as approved, not
even when the user asks for it in the chat: the approval is their click, after seeing it.
