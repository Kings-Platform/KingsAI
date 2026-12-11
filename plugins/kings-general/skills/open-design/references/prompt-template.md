# Prompt template

Every section is required unless marked optional. Fill it with the real content of the work —
a section with a placeholder left in it means the prompt is not ready.

```markdown
# <What to design, in one line>

## Context
What the product is, who uses it and on which platform (desktop app, web, mobile), and why this
piece of design is being made now. Two to five sentences.

## Reference
The files the result must match, with their paths or attached images, and what to take from each
(palette, spacing, type, icon style). When a design system exists: its tokens (colors with hex,
type scale, radii, spacing) written out, not just named.

## What to make
The exact list of deliverables: each screen, state, component or asset, with its size.
- States, not one screen: initial, filled, loading, empty, error, confirmation — every one the
  design has to solve.
- Assets: format, grid, stroke, naming (e.g. "24×24 SVG, 1.5 px stroke, round caps, one file per
  icon named <name>.svg").

## Final medium
What the deliverable will be turned into after OpenDesign, and what that changes: an icon font
(strokes scale with size, no `vector-effect`), a Qt or native widget (no CSS effects, no hover
transitions the toolkit lacks), a print size. Ask it to test in that medium when it can (e.g. build
the font and preview it) — a browser preview can hide exactly the problem the medium creates.

## Real data
The real text, numbers and names the design will show, with their real lengths. Never let it
invent "Lorem" or "Order #1": the layout lies about column widths without real data.

## Measurements
Ask for spacing, sizes and widths annotated on the frames, the values implementation will use.

## Do NOT
What the result must avoid — the section that matters most. Default pulls to name and forbid
when they don't fit: Material Design, cards, drop shadows, gradients, large rounded corners,
decorative illustrations, extra screens not asked for, changing the given palette or fonts.

## Output
Where to save (file names), and what to say back: one line per deliverable, plus anything it could
not do.
```
