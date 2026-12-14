# The body of a card

One markdown file, in the language of the board, starting from [the template](../templates/item.md).

## Sections, by kind

Titles are translated to the board's language. Keep the order; a section with nothing to say is left out.

| Kind | Sections, in order |
|---|---|
| Prototype | What the screen must solve · Prototype · States (one toggle each) · Measures · What the design system lacks · Decisions |
| Design system | What already exists · one toggle per piece (picture, how it is used, how it behaves) · Out of scope |
| Implementation | Prototype · Behaviour per state · Technical context · Test scenarios (id and expected result) · Out of scope |
| Bug | Bug (one block per bug, see below) · How to reproduce · Cause |
| Study | What is known · Options · Answer · What becomes a card |
| Task | What to do · Where · Out of scope |

- Screen work is three cards, in this order: prototype, design system, implementation
- An implementation that doesn't fit one reviewable PR is split by **something that can be seen working**,
  never by layer
- **An open question blocks the card**: one ❓ callout each, and nobody starts the card until it is answered.
  Never guess to fill a section

## Bugs

**A bug is shown, then told:** the picture on the left, what is wrong on the right. One block per bug, so a
card with several reads as a numbered list (`## Bug 1: short name`, `## Bug 2: ...`).

```markdown
## Bug

<side>
![Settings, sheets table](rename-button.png)

**What happens:** the button reads "Rena..." in every row

**Expected:** "Rename", whole, like the other buttons

**Where:** Settings, sheets table, actions column
</side>
```

- The picture is of the real app, cut to the part that matters, with a red outline on the problem
- No real customer data in it: take it again with made-up data
- A bug nobody can see on a screen (a wrong calculation, a test, CI) has no picture: the same three lines,
  without `<side>`
- **Cause** only says what was confirmed; a guess is written as a guess

## Pictures

- **One large picture**, of the main screen, outside any toggle
- **The other states in toggles**, each with its table and its picture right below
- **Several pictures** side by side, always with a caption, always inside a toggle
- A card whose screen has a prototype shows the prototype, never only a link to another card

## What the markdown takes

Headings, lists, tables, bold and links, plus:

| Want | Write |
|---|---|
| Callout | `> [!🎯 blue]`, then lines starting with `>` |
| Picture | `![caption](main.png)` alone on its line; path relative to the JSON file, or an `https` address |
| Pictures side by side | Picture lines one right after the other: two a row |
| Picture beside its text | `<side>` · one picture line · its text or lists · `</side>` |
| Toggle | `<details>` · `<summary>Title</summary>` · content · `</details>`, one inside the other if needed |
| Toggle with the size of a section | The same, with `<summary>## Title</summary>` |
| Checklist | `- [ ] item` / `- [x] item` |
| Code | A fenced block, with its language |

`--check` refuses a missing picture and a toggle, side or code block left open. It warns (`!`, without refusing)
when the "done when" callout is missing and when there are open questions.
