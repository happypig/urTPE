## MODIFIED Requirements

### Requirement: Callout placement keeps clearance from nodes and labels

Implementation callout boxes SHALL be placed in a reserved gutter column left of the leftmost track
column, one per callout row, in timeline order. Each box starts at its record's row and moves down only
when it would overlap the box above it; boxes never move up. A dashed line that a reader can see SHALL connect
each box to its own node: it starts at the right edge of the box and ends at the circle of the node, also when
the box had to move down. The line SHALL cross no box, label or event of another row. No callout box SHALL overlap any node label, badge strip, event row, other callout box, ghost
anchor, or stage-band chip; stage bands/count chips are not drawn (see the stage-bands removal below),
so nothing else occupies the gutter.

**Reason**: The previous dodging search (8 fixed spots around the node, canvas extension fallback) could
not protect the callout's own node, could clamp a candidate onto that node, underestimated CJK label width,
and never tested lines. Moving callouts out of the graph area removes all four gap classes at once.

#### Scenario: Callout lands inside the gutter

- **WHEN** a project has at least one implementation callout
- **THEN** the graph reserves a callout gutter left of the leftmost track column, and every callout box
  lies fully inside it

#### Scenario: Callouts stack without overlap

- **WHEN** two callouts would overlap in the gutter
- **THEN** the later callout moves down, keeping a small gap, never up; each box's leader still connects
  to its own node circle

#### Scenario: Long values wrap then cut

- **WHEN** a callout value is wider than the gutter box
- **THEN** it wraps to at most 2 lines, the rest is cut with an ellipsis, and the full value is available
  as a tooltip

#### Scenario: Every checkable layout pair is verified

- **WHEN** `scripts/viewer_smoke.js` lays out every project that has a callout
- **THEN** no two placed rectangles intersect, every callout box lies inside the gutter, and no leader
  segment crosses a callout box or a node label

#### Scenario: Callout dodges node labels and events
- **WHEN** a callout's candidate spots near its record would collide with node label boxes, execution events, or previously placed callouts
- **THEN** the placer does not dodge: no further candidate spots are tried and the canvas is never extended; the box stacks downward inside the reserved gutter (the dodging search is removed by this change)

#### Scenario: Node label boxes include their full visual footprint
- **WHEN** collision boxes are computed for placement
- **THEN** each node's box covers its label lines and the badge strip above it, and each event/ghost anchor contributes its own box

#### Scenario: The line of a moved box ends at its node

- **WHEN** a box moved down because of the box above it, and its middle is lower than its node
- **THEN** its line starts at the box, inside its height, and ends at the circle of its own node

#### Scenario: The line has a style

- **WHEN** `scripts/viewer_smoke.js` draws a project that has a callout
- **THEN** it fails when a box has no line, or when the style sheet gives the line no stroke
- **AND** a dataset without any callout passes this check

## ADDED Requirements

### Requirement: No label leaves the canvas

The graph SHALL be drawn on a canvas that is wide enough for the longest label of a node or of an execution date,
with its permit number, beside the callout gutter. The gutter SHALL first take the free space of the minimum
width, so the graph is not made smaller for a box that fits beside it. The gutter and the graph together stay in
the horizontal middle of the canvas.

#### Scenario: An execution date with a permit number

- **WHEN** a project has a callout gutter and an execution date `使照核發日期：2021/10/28　執照110使字第0203號（2021/10/28）`
- **THEN** the whole label is inside the canvas

#### Scenario: A box beside a small graph

- **WHEN** the gutter and the graph with its labels fit in the minimum width
- **THEN** the canvas keeps its minimum width
