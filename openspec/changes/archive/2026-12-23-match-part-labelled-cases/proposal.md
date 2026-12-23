## Why

The city can file one gazette row as several cases, one for each building or 區段, and writes the part at the end of the
case name. The resolver binds such cases together only when each carries a distinct area suffix, and it knows two
spellings: `-A區` and `(A區段)`. The newest filings use others.

Measured on 2026-12-23, offline, over all 1,457 gazette rows: exactly two rows have no matched case, and both have three
approved cases of the same date in their project.

| Row | Labels of its cases | Why no case binds |
|---|---|---|
| 編號 2, 成功段三小段3 (2026-12-15) | `(成功段區域住宅棟)`, `(臨沂段區域)`, `(成功段區域辦公棟)` | no label is recognised |
| 編號 10, 木柵段三小段623 (2026-11-12) | `(甲區段)(A1基地)`, `(甲區段)A2基地`, `(甲區段)B基地` | all three give the same label, `(甲區段)` |

Both are the current row of their project. The reader sees a row with the flag 節點未能對應平台案件 and three loose
nodes beside it. 寶清段二小段353-2 has the next pair under review: `(A基地及道路用地)` and `(B基地)`.

Part III gives an identity to a unit and its applications, so every row must hold its cases first (board step 7f).

## What Changes

- The label of a case is the whole part text after the last 案 of its name. A note is not a label: 釐正圖冊,
  `(原468地號等58筆)`, 核定公告.
- When a split binds, a case that was not approved on the row's date stays out if others were approved on that date.
- The viewer names each part: `[成功段住宅棟]`, `[臨沂段]`, `[成功段辦公棟]`, and the callout box of a part uses the
  same label as its 北 badge.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-link-discovery`: 2 requirements added: the part label of a case name; and a count in a name is not a parcel
  (the rule that commit `40c555b` corrected on the same day; it had no written requirement).
- `viewer-related-links`: 1 requirement added (a badge and a callout box name the part).

## Impact

- `urtpe/links.py` (`_node_area_suffix`, the name step of `resolve_node_cases`), `viewer/app.js` (`nodeAreaLabel`, the
  callout sections), the payload (two rows gain three cases each, their six orphan nodes go).
- No request, no cache change, no new field.

## Not in this change

- **A second land core in one name** (5 projects, for example 成功段三小段3 and 臨沂段一小段487-2). Every case of these
  projects starts with the project's own core, so none is lost today. Board step 5i owns the question.
  *Corrected 2026-12-23:* that holds for the cases the projects hold. Three cases that start with a second core are held by
  no project (`11412065`, `10002011`, `09703171`); see step 5i of the board.
- **One identity for a part over the years.** 木柵623 wrote `-A區(A1基地)` in 2019 and `(甲區段)(A1基地)` in 2026. The
  基地 name is the token that stays. O1 and O2 can use it; this change does not store it.
