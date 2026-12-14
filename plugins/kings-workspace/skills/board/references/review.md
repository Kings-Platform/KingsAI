# Reviewing the cards of a project

For a board that grew without a standard, or cards brought from somewhere else. The goal is to **organise, never
to erase**: the history a card has stays in it.

## Order

1. **Audit.** `board.py audit --project <page id>`: missing summary, type, project or icon, an item in another
   project than its epic, an epic and children that disagree, an empty page, a delivered card without its delivery
   section. An empty page is reported only when work started. The rest needs reading: a status that doesn't match what happened, text that went stale.
2. **Direct fixes, one approval.** What a source proves goes to the user as one short table. Check each one against
   the board and the repository as they are now, since a list ages while it waits.
3. **Decisions, one at a time.** Only what no source answers, each with a suggestion. Look it up before asking.
4. **Missing text.** A card's body and delivery, then the epics' pages and diagrams, which depend on the cards.
5. **Audit again**, and show what is left and why.

## Writing the missing text

With many cards, one agent checks the sources and writes a **proposal file**; this session reviews the text and
applies it: `set` for fields, `body` for text that goes at the end. `board.py` doesn't edit text that is already
on a page: a corrected passage, a ticked box or a callout on top is this session's job, one block at a time, through
the tool the profile names (for Notion, the `notion-manage` skill) and after the user's approval. Tell the agent:

- The standard first: the template, [card-body.md](card-body.md), the board profile, and two or three good cards of
  the same project as an example
- Open every pull request it cites: it exists, it was merged, and it is about that card. A search for an id also
  returns pull requests that only mention it
- What it can't find is a question in the report, never a sentence in the card
- No "done when" written after the work is finished
- A card with text gets only what is missing. A stale passage is corrected alone, with the source that proves it

## What usually appears

| Found | Becomes |
|---|---|
| A study that ended in "we won't use it" | The status for a finished study, with a callout on top: why not, and the path chosen instead |
| Something built and removed right after | Discarded, with the reason |
| A card with several pull requests | The delivery table lists them all; the single PR field stays empty |
| "Pending", or an unticked list, in something delivered | That passage, corrected with the pull request that proves it |
| Only ideas left in an epic | An idea for later (`optional_types`): still linked, no longer holding the epic |
| Work that stopped but may come back | The profile's paused status, with where it stopped. Not done, and not discarded |

Keep a copy of every value before changing it, and read back what was written.
