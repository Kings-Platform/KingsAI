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
| Decision | diamond `#FFEEBB`, border `#D6C78C`; short text inside (`OK?`, at most about five characters) or the question beside it | A branch. An empty diamond joins paths that meet |
| Backend call | card `#BDE3FF`: name in bold, route below | Every request |
| System component or SDK | card `#AFF4E3` | File window, clipboard |
| Internal step with no screen | card `#E6E6E6` | Processing |
| Error code | small tag `#E4CBFF`, only the code | Once, beside the red arrow that produces the errors. A code that only one screen can show sits beside that screen |
| Note | small white card, grey border, short text, joined to its step by a thin dotted line | A rule that explains that step. It exists only attached to a step, right beside it |
| Group | light box with a tab holding its name | Steps of one module, actions of one screen, or requests that run at the same time ("In parallel"): the arrow enters the box once and leaves it once |
| Connector (return or jump) | dashed grey card, bold destination (`Back to Settings`) and what stays the same or was produced on the second line | A return or a jump that would need a long arrow, and an action that leaves the user on the same screen. Never a green or red end |
| Good end | green rectangle `#AFF4C6`: "End of flow" in bold and where it goes | |
| Bad or interrupted end | light red rectangle `#FFC7C1`: same text | |

**Two diamond sizes only**: one for decisions (with text or question) and one smaller for connectors (merge and split diamonds). A hub or a split is a connector, never a size of its own. A long text goes beside the diamond as the `question`, or on the arrow that leads to it.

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
- **Naming.** Every exit of a diamond that has more than one carries its label, written near where the arrow
  starts. Only the green and red exits of an `OK?` diamond go without: their colour is the label.
- **Splitting.** A node with many exits doesn't fan out by itself. One arrow goes from it to a small merge
  diamond that serves the exits of one area (above or below the node); an exit that ends the flow goes
  straight to its end. At most three arrows leave any node. A hub stays the size of a normal merge.

## Composition

- The happy path is a straight line from left to right.
- Errors go up; exits and parallel actions go down.
- A retry is an arrow back to an empty diamond before the screen where the user starts again.
- Every path ends at an explicit end or returns to a point of the flow. Nothing is left loose. One green end for the whole flow; returns and cancels use the connector card, red only for a real failure. An arrow into an end carries no label.
- A group of actions with its own rows is `compact`: it takes the size of its members, not of the tall screens in the same rows.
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

## Layout recipes

Rules the router cannot guess; each one fixes a drawing that came out wrong.

- **One arrow length.** The arrow between two neighbouring cards on a row (a step into the next step)
  is the reference length, and every arrow between cards keeps it: it grows only where a card, a code tag
  or an arrow's label would otherwise overlap something. Long gaps around a diamond mean a wide item
  sits in its column on another row; the engine packs each row by its own items, so check the image and
  move the item rather than accept the gap.
- **Columns are as wide as their widest item.** A screen or dialog in a column that also holds a diamond
  or a card makes the whole column screen-wide, and the canvas grows (a flow came out 3.8:1). Put error
  screens and side outcomes in columns that already hold a screen (above or below one), and keep
  diamonds, merges and cards in columns of their own. Target width at most about 3.3 times the height.
- **Error above, result below.** A red exit that goes to a screen far away: `exit: top`, `entry: left`
  or `right` (the line goes up, then sideways). A "No" that goes to a screen in a later column:
  `exit: bottom`, `entry: left`. With several such exits in a row of diamonds, the nearest diamond goes
  to the nearest row, so the lines never cross.
- **Free side first.** A diamond with two exits to different places uses a free side (a short step to the
  left and then down) before sending both from the same side. A new exit on a screen goes above or below
  the arrow that arrives on that side (`exit_at`), never across it.
- **Text beside a diamond.** `question_at` is the side opposite to the arrow that leaves that side
  (question above when an exit goes down). A label sits next to where its arrow starts.
- **Variants of one state** (several reasons for the same blocked screen): one screen with the reasons
  in a `note`, and `images` in each scenario to show the variant. Not one screen per reason.
- **Hub with many actions.** The result screen's hub sends one arrow, labelled (`Use the result`), to an
  action diamond with at most three exits; a fourth action is nested in a split diamond of the group
  and the label of the arrow that reaches it names it (`Save or copy`). Give the hub a `hidden` edge to
  each result screen so scenarios can start from the hub, and list the action diamond in the paths
  that go through it.
- **Start circle: one short word.** The circle doesn't grow with its text, so a long title spills over its
  edge. Use `Início` / `Start`; the flow's title already says which screen or feature it is.
- **Short branch beside tall screens.** Cards that split off a diamond (a "No" card under the "Yes" card)
  inherit the height of a row that holds screens and end up far away. Put them in a frameless `compact`
  group anchored on the first card, so the branch sits right under it.
- **Returns with the data kept.** A failure that leaves the filled form untouched (data errors shown on
  the form, a dialog whose button only closes it) returns to a "Formulário preenchido" / "Form filled" step
  card between the form screen and the request, never to the form's entry: going back before the screen
  reads as an empty form. The send action is a plain grey arrow labelled with the button (`OK`) from that
  card. The return from above leaves the error screen on its left and enters the card's top; the one from
  below leaves on the left and enters its bottom. These returns may make three arrows arrive at that card:
  accept the `check` warning there instead of adding merges.
- **Outcome screens hug their decision.** The screens of a decision's failures sit centred right above
  and right below it, each at one short arrow's distance (about the reference length), with the red arrow
  straight into the centre of their bottom or top edge. When they would touch the next screen on the row,
  that screen moves right (a longer "Sim" arrow), never the outcome screens away. Until the engine packs
  rows by themselves, set `row_gaps` (negative is fine) and `col_gaps` for that, and look at the image.
- **Two starts.** Two circles, one per starting state, each in front of its own screen, the screens in two
  rows with one empty row between them. The diamond that joins them sits in that middle row (it ends up
  exactly centred because the rows are equal), the upper screen enters it at the top and the lower at the
  bottom (`exit: right`, `entry: top` / `bottom`). One arrow leaves it to the right into the diamond that
  carries the exits of the flow, placed in the same row and on the column of the splits above and below it,
  so that each exit is a straight vertical arrow. Keep the notes that name the starts beside the circles.
- **Horizontal first.** The macro flow reads left to right, one row per lane, with the error screens under
  the chain they belong to. Never stack the lanes in a column of blocks: that reads as a list, not a flow.
  When a drawing is too wide, shorten the arrows (own column widths, fewer cells between two steps) instead
  of rearranging the lanes. Put diamonds on one vertical line whenever they are connected, so that the
  arrow between them is straight.
- **Lanes with their own widths.** Columns are shared by every row, so a screen in one row widens the
  diamonds of another. Give each group of rows that belong together a frameless `compact` group (a lane of
  chains with their error screens, or the cluster of a split's actions) so its columns are sized by its own
  members; keep the spine (starts, entry diamond, splits) in the main grid. Groups start on the same column
  right of the spine and sit one under the other where they have their own rows; a lane that was beside
  another in the sketch (a short action left of the long chain's error screens) uses `"beside"` and shares
  the rows, instead of being stacked under it.
- **Compact group.** Its members are laid out from the anchor: the box starts at the anchor's column
  and row and grows right and down, so nothing else may sit in the columns it spans. Its single return
  arrow leaves the last merge of the group, by the shortest side. Merges join in a chain, because only
  two arrows may arrive at one node.
- **Returns and searches again.** A return card ends the drawing of its branch; give it a `hidden`
  edge to the screen it points to. A `hidden` edge (labelled) also covers "the user acts again from
  this screen" without adding a loop to the picture. A retry that goes back to a merge leaves the
  screen on its left and enters the merge from the top.
- **Codes.** Tags of an arrow sit above its first horizontal run; a path's `codes` apply to every
  appearance of the node, so two failures with different codes need two scenarios.

## Scenario images

- The steps of one path in a straight line from left to right, wrapping into rows after about five
  items or a fixed width; the arrow that wraps goes around the items.
- Arrows keep their colour and label. A decision shows its question, and the arrow that leaves it
  carries the answer taken. Error codes show only where the scenario takes the failure, beside that arrow.
- Merges are not drawn. The scenario id and title are in the tab. Readable when shown at 1200 px wide.
