## MODIFIED Requirements

### Requirement: Render per-record implementation callouts

The viewer SHALL render implementation callouts — compact dialogs tail-
attached to their carrying record's node — for a subset of carrying records:
the chronologically FIRST carrying record, and any later carrying record
whose values differ from the nearest earlier carrying record's. Carrying
records whose values are identical to the previous carrier SHALL render no
callout (e.g. 永昌段四小段366-3's three identical 權利變換/1041.0/12.0
records render one callout, on the first). Each callout lists 實施方式，
基地面積， 原戶數， and 土地使用分區 (populated fields only, official Chinese
labels). The 使用分區 row SHALL join the non-empty
Landkind1/2/3 values with `/` after abbreviating each zone: 第N種X區 renders
as the zone abbreviation plus numeral (第三種住宅區 → 住三， 第三種商業區 →
商三)， 第N之一種X區 keeps the sub-numeral (第三之一種住宅區 → 住三之一)，
already-abbreviated forms are kept without their parentheticals (商三特
(原屬第三種住宅區) → 商三特)， X區(特) renders 住特-style, 第N種特定X區
prefixes 特 (第三種特定商業區 → 特商三)， and X用地 drops the 用地 suffix
(道路用地 → 道路)； unknown forms render verbatim. Values that differ from
the nearest earlier carrying record's callout SHALL be highlighted in red.
Every callout SHALL render fully inside the graph viewport — no part clipped
or covered: the placement collision set excludes the callout's own record,
candidate rects are clamped into the viewBox (extending it when needed), and
no callout rect may intersect another record's or label's rect. Records
without an implementation snapshot SHALL render no callout.

A joined node — one anchoring 2+ city cases that each carry an implementation
payload — SHALL render one callout box **per section** (joined-node-section-
callouts, user decision 2026-11-12: 在負載中按案例發出)： the payload's
`implementation_by_case` carries the per-case snapshots keyed by case id,
the box header names the case's area suffix (`[A區]` — parsed from the case
name), and the diff marker compares within a section across nodes, never
across sections. The boxes of one node SHALL stand side by side in one frame,
in the order of the payload: the row labels stand once, at the left, and each
section has one column with its header above its values, so that a reader
compares two sections along a row. A value that one section has and another
has not SHALL show as `—` in the column of the other. A callout row SHALL
render on ONE line whatever the value's length: the box width follows the
content, the graph's gutter takes the widest frame (the former 160 px clamp
is retired, along with the wrap-height model built to predict wrapping that
no longer happens), and the SVG width grows when the gutter and the graph do
not fit in its minimum width. Measured 2026-11-13 on the 675-project payload: 1,426 callouts,
739 of which wrapped under the old cap; the widest value needs ~302 px.

The 基地面積 row of a section whose case states the figure of the whole unit
SHALL show both figures (board step 39, user decision 2027-01-01): the
payload's own whole-unit figure (`base_area.value`) beside the area's own
figure (`implementation_by_area` of the section's area) — 基地面積
21,982（全區合計；A區 15,980） — with a tooltip naming both cases and their
approval dates. The gate is the project: the box case and the area's own
record are cases of one project and name the same area; no per-case parcel
list is read. A box whose case states a figure that is also its area's own
needs no mark (大龍265 A區 5,710).

#### Scenario: First carrying record renders the baseline callout
- **WHEN** the earliest carrying record's snapshot carries 實施方式 = 權利變換，
  基地面積 = 3,056, 原戶數 = 98
- **THEN** a tail-attached callout on that record's node lists those rows

#### Scenario: Identical successors stay silent
- **WHEN** later carrying records report values identical to the previous
  carrier (永昌段四小段366-3: recnos 584 and 246 repeat 761's
  權利變換/1041.0/12.0)
- **THEN** only recno 761 renders a callout; recnos 584 and 246 render none

#### Scenario: 使用分區 row abbreviates and joins
- **WHEN** the snapshot carries Landkind1 = 第三種住宅區 and
  Landkind2 = 第三之一種住宅區 (Landkind3 empty)
- **THEN** the callout's 4th row shows `住三/住三之一`

#### Scenario: Diff-triggered record renders with red values
- **WHEN** a later carrying record reports 實施方式 = 事業計畫及權利變換計畫
  where the previous carrier showed 權利變換 (永昌段四小段366-3 recno 8)
- **THEN** that record renders a callout with the changed value in red

#### Scenario: Callout fully visible at any graph position
- **WHEN** a callout is placed near a record at any graph position
  (including the top row and leftmost column)
- **THEN** the entire callout rect lies inside the viewBox, intersects no
  other record's or label's rect, and its tail reaches the carrying node

#### Scenario: Records without implementation
- **WHEN** no record carries an implementation snapshot
- **THEN** no callout renders and the graph layout is otherwise unchanged

#### Scenario: A joined node renders one box per section
- **WHEN** a node anchors -A區 and -B區 cases whose payloads both exist
  (敦化363-1 node 537: -A 使照 2025/04/29, -B 2025/05/06)
- **THEN** the node renders two callout boxes, one per case, each headed
  with the case's area suffix
- **AND** the two boxes are two columns of one frame, and each row label
  stands once
- **AND** the diff marker compares within a section across nodes, not across
  sections

#### Scenario: A callout row never wraps
- **WHEN** a callout value is wider than the old 160 px cap (the widest
  corpus value needs ~302 px)
- **THEN** the box grows to the value's natural width and the row renders on
  one line
- **AND** the graph's gutter grows with the box, and the SVG width when both
  do not fit in it

#### Scenario: A section without a value that its neighbour has
- **WHEN** a node holds the sections A and B, and only A states 原戶數
- **THEN** the row 原戶數 shows the value of A and `—` for B

#### Scenario: The whole-unit figure shows marked, with the area's own figure
- **WHEN** 玉成166's node 92 anchors the cases 11412012 (A區) and 11412011
  (B區), whose records state 21,982 — the figure of the whole unit — and the
  own records of the areas state 15,980 and 6,002 (cases 10901211 and
  10901212 of 2021)
- **THEN** each section's 基地面積 row reads 21,982（全區合計；A區 15,980）
  and 21,982（全區合計；B區 6,002）
- **AND** the tooltip names the whole-unit case and the area's own case with
  their approval dates

#### Scenario: A box whose figure is the area's own stays as it is
- **WHEN** 大龍265's node anchors the case 11411016 (A區), whose record states
  5,710, and `base_area` is 5,710 of A區
- **THEN** the 基地面積 row reads 5,710, without a mark
