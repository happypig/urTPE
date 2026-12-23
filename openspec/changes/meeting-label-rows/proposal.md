## Why

Three rows of the city's 大安區 page print a meeting where the case name belongs: `516次審議會` (`11011301`), `511次審議會`
(`11011021`) and `第522次審議會` (`11010261`). They have no applicant and no place, and their case headers repeat the label. Their status
reads as under review, so the screen of 2026-11-19 counted them among the pending applications. A reader of a pending list would see three
projects that do not exist.

Board item O3 asks to keep them out of the project counts and to keep them as labelled rows. The rows are still there on
2026-12-23, five years after their case numbers.

## What Changes

- An application whose whole case name is the label of a council meeting is marked as a meeting label. It keeps its row, its
  `case_id` and its `application_id`.
- One function parts the applications of a reading into three groups: the cases that name their land, the cases that a person must
  place because their name states no land core, and the meeting labels. Every row is in exactly one group.
- A summary states the three counts, so that a count without the labels names how many it leaves out.
- The identity ledger refuses a meeting label as a member of a unit.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `renewal-unit-identity`: 2 requirements added (the label, the parting of a reading).

## Impact

- `urtpe/applications.py`, `urtpe/identity.py`, tests. No request, no change to the payload or the viewer.
- `find-new-cases` already joins no such row, because the name fits no project. It does not change.

## Not in this change

- **The pending dataset that shows the counts** (O6). It must use this parting.
- **What the three cases really are.** Nothing in the row or the header says it.
