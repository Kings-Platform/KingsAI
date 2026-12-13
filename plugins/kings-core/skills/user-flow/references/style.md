# Visual style

Goal: anyone understands the flow without an explanation, just by looking at the screens and
following the colours. The same colours always mean the same thing, so a flow never has a legend.

## Pieces

| Piece | Look | Use |
|---|---|---|
| Frame | background `#FBFBFB`, light grey border, rounded corners; the title sits in a `#CEC2C4` tab at the top-left corner, outside the frame | One per drawing: "Flow <app> - <name>". In scenario images the tab holds the scenario id and title |
| Start | circle `#AFF4C6`, border `#66B98A` | One per entry point |
| Screen | the real screenshot with a soft shadow, or the placeholder | Every state the user sees |
| Dialog | the screen dimmed with the dialog in front | Error, confirmation |
| Loading | the screen in its waiting state | Waiting |
| Decision | diamond `#FFEEBB`, border `#D6C78C`; short text inside (`OK?`) or the question beside it | A branch. An empty diamond joins paths that meet |
| Backend call | card `#BDE3FF`: name in bold, route below | Every request |
| System component or SDK | card `#AFF4E3` | File window, clipboard |
| Internal step with no screen | card `#E6E6E6` | Processing |
| Error code | small tag `#E4CBFF`, only the code | Beside the screen or dialog that shows the error, next to the arrow that arrives there. Never on the decision that detects it |
| Note | small white card, grey border, short text, joined to its step by a thin dotted line | A rule that explains that step. It exists only attached to a step, right beside it |
| Group | light box with a tab holding its name | Steps of one module, actions of one screen, or requests that run at the same time ("In parallel"): the arrow enters the box once and leaves it once |
| Good end | green rectangle `#AFF4C6`: "End of flow" in bold and where it goes | |
| Bad or interrupted end | light red rectangle `#FFC7C1`: same text | |

## Placeholder (a screen with no image yet)

It must look intentional, because it is what a designer receives before any prototype exists. A
light window frame with a title bar and three dots, the screen title in bold and what it shows as
bullets. A dialog is the same frame dimmed, with skeleton bars behind and a small white dialog in
front. A loading screen has a simple spinner mark. It has exactly the size of the real screen, so
replacing it later moves nothing.

## Arrows

- Grey `#B4B4B4`: a normal step. When it depends on a user action, the label is the button name.
- Green `#14AE5C`: a positive answer or success. A plain "yes" after a decision is green.
- Red `#E5512E`: a negative answer or failure. A plain "no" after a decision is red, failure or not.
- Purple `#9747FF`: a special detour.
- Dashed grey: back to the start from outside the flow.
- Orthogonal lines with rounded corners, open arrowhead, 3 px stroke. No arrow crosses a node. A
  label interrupts its own line and never sits on another arrow.
- Every arrow has its own line. Several arrows on one side of a node leave from separate points;
  lines in the same corridor run in parallel lanes with a visible gap (24 px or more). Lines meet only at
  the node or merge they arrive at, or when they have the same colour and the same target, joining right
  before it. Crossings at a right angle are fine and kept to a minimum.
- What an arrow does is said by its label, never by a loose note.
- **Gathering.** Arrows that end at the same node meet first in a small merge diamond (a chain of them
  when they come from different places). No node has several arrowheads on one side, and no two lines
  meet with a jog before a node: at most two arrows arrive at any node.
- **Splitting.** A node with many exits doesn't fan out by itself. One arrow goes from it to a small merge
  diamond that serves the exits of one area (above or below the node); an exit that ends the flow goes
  straight to its end. At most three arrows leave any node. A hub stays the size of a normal merge.

## Composition

- The happy path is a straight line from left to right.
- Errors go up; exits and parallel actions go down.
- A retry is an arrow back to an empty diamond before the screen where the user starts again.
- Every path ends at an explicit end or returns to a point of the flow. Nothing is left loose.
- Plenty of white space between pieces. Screens are the largest element and readable in the full
  image; keep the canvas compact (width at most about three times the height).
- Actions available from the same screen go in one group, with a single return arrow, not one per
  action. Two requests that run together are two cards in one "In parallel" group, with one arrow in
  and one arrow out.
- A note is attached to a step, right beside it, with a dotted line. A note that floats on the canvas, or
  that repeats what an arrow's label already says, is removed.
- Bring the actions of the result screen up: their box starts level with the happy path or just below it,
  and the return goes by the shortest side, not over the whole canvas.
- Text is at least 16 px on the canvas, with accents.

## Scenario images

- The steps of one path in a straight line from left to right, wrapping into rows after about five
  items or a fixed width; the arrow that wraps goes around the items.
- Arrows keep their colour and label. A decision shows its question, and the arrow that leaves it
  carries the answer taken. Error codes show only where the scenario takes the failure.
- Merges are not drawn. The scenario id and title are in the tab. Readable when shown at 1200 px wide.
