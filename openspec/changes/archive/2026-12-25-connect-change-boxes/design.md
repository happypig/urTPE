## Context

`renderDetail` in `viewer/app.js` places the boxes in a column at the left of the graph (the gutter), one for each record that carries new plan data, in the order of the rows. A box starts at the row of its record and moves down when the box
above it needs the place. The line had one height: the middle of the box, or the first height that touches no label. So the line of a moved box ended at the height of the box and not at the record. The smoke check compared the coordinates of
the line with the other rectangles. It never asked whether the line ends at the node, or whether it can be seen.

The width of the canvas was the width of the graph plus the gutter, and the graph stood in the middle of it. So half of the gutter was taken from the right side, where the labels of the execution dates are. Since those labels name the permit
(`執照…使字第…號`), 92 projects have one that is cut off (75 with the web font).

## Goals / Non-Goals

**Goals:** a reader sees which record a box belongs to, compares sections along a row, and reads every label to its end.

**Non-Goals:** no change of the selection or the values of the boxes, of the list, the table or a data file.

## Decisions

**D1. The line has three parts: along the box to the edge of the gutter, a slope of 28 px, and along the row of the node to its circle.** Nothing else stands between the edge of the gutter and the first track (65 px), and a row holds one node
only, so no part can touch another label. The start is the height of the node when the box covers it, or the nearest height in the box. So lines never cross each other, because boxes and nodes have the same order. *Alternative:* one straight
line to the node. It crosses the labels of the rows between when a box moved far. The old search for a free height goes away.

**D2. The sections are a grid with one row for each label.** The widths of the columns come from the browser (`max-content`). Only the width of the whole box is computed, because an SVG needs it before it is drawn. A header keeps the form of
the badge of its case (`[A1基地]`), as `viewer-related-links` asks. A box with one section stays as it was.

**D3. One measure for the width of a label: 1 em for a full-width character and 0.6 em for any other, plus 12 px.** The longest label of a node and of an execution date gives the right end of the graph. The canvas is the larger of its minimum
width and gutter plus graph, and both stand in the middle of it. *Alternative:* measure in the browser and draw twice. The smoke check and the tests have no browser, so they could not see the result.

**D4. The gazette cycle checks the style, and a frozen fixture checks the sizes.** `viewer_smoke.js` runs after each ingest and stops the publication when it fails. New data can always bring a longer label, and that must not stop a gazette. A
line without a stroke is a fault of the code, so that check may stop it.

## Risks / Trade-offs

- [A box with five sections is about 300 px wider] → such a graph is drawn smaller; the proof counts how many projects get smaller text.
- [Another font is wider than the measure] → 12 px are kept free, and the proof is measured in a browser with and without the web font.

## Migration Plan

Nothing to migrate. Rollback: `git revert`, then `python -m urtpe.viewer`.

## Open Questions

None.
