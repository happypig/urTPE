## ADDED Requirements

### Requirement: The figures of a split unit come from the record of the whole unit

A unit is split when the city files its areas as cases of their own: the text after the last 案 of a case name names the area (`-A區`, `-北區`, `(A1基地)`, `(成功段區域住宅棟)`). A record SHALL count as the record of the whole unit when its 基地面積 equals the sum of the 基地面積 of two or more different areas of the project, one record for each area, of any date, to 0.03 m². The name of that record decides nothing: the city writes whole figures also under the name of one area.

Where a project has such a record, its `implementation` object SHALL be that record, whole and unmerged. Among several the newest approval SHALL win, then the most fields, then the highest case number. A field that the record does not state SHALL stay absent; no figure of an area fills it. The cases that may not supply a card SHALL not count, neither as the whole nor as an area.

The choice SHALL NOT change `milestones_taipei`, `milestones_source`, `rewards` or a node.

#### Scenario: One card shows an area today
- **WHEN** 懷生段二小段16 holds A區 3,914 and B區 1,127 in many records, and the outline `09503200` states 5,041 with 14 fields
- **THEN** the `implementation` object is `09503200`, and it has no 原戶數

#### Scenario: The newest record wins a tie
- **WHEN** 木柵段三小段623 holds `10804122` (2021) and `11502011` (2026), which both state 7,174.86 = A1基地 + B基地
- **THEN** the `implementation` object is `11502011`, with 原戶數 63

#### Scenario: Areas that never add up to a record
- **WHEN** a project's areas state 1,557 and 1,600 and no record states 3,157
- **THEN** the `implementation` object is the payload with the most fields, as before

#### Scenario: Two values of one area are no split
- **WHEN** a project's records state 1,000 and 1,500 for A區 and 2,500 for the unit, and no other area exists
- **THEN** no record of the whole unit is found

#### Scenario: The dates of the page stay
- **WHEN** the record of the whole unit holds no 開工日期 and the plan case of an area holds one
- **THEN** `milestones_taipei` and `milestones_source` are the same as before

### Requirement: Each area of a unit keeps its own record in the payload

A project with two or more areas SHALL carry `implementation_by_area`: one entry for each area, in the order of their names, with the area (`area`), the case (`case_id`), its approval date (`approved`) and the fields of that one record. The record of an area SHALL be its newest approved one that does not repeat the 基地面積 of the whole unit. A name that joins two areas (`A1、B基地`) is no area of its own.

The project SHALL also carry `base_area`: the figure of the project list (`value`) and what it belongs to (`of`):

1. With a record of the whole unit: its 基地面積. `of` names the areas whose current figures add up to it, otherwise 整個單元.
2. Otherwise, where the current figures of all areas add up to the land of the owners (private, state and city) in one of the project's records: that sum, and all areas.
3. Otherwise: the area of the case of the `implementation` object, with the 基地面積 of that area's current record. It is 整個單元, with the 基地面積 of the `implementation` object, when that case names no area, when all areas state that same figure, or when a record without an area states it and the current record of the named area does not.

A sum SHALL never be shown without such a record of the city. Both fields are optional. A reload without a link run SHALL keep them, and a link run SHALL always write them anew, so that no old value stays.

#### Scenario: The areas add up
- **WHEN** a record states 5,041 and the current figures are A區 3,914 and B區 1,127
- **THEN** `base_area` is 5,041 of A區 and B區

#### Scenario: Only some areas add up
- **WHEN** 木柵段三小段623 has A1基地, A2基地 and B基地, and the record of the unit states A1基地 + B基地
- **THEN** `base_area` is 7,174.86 of A1基地 and B基地

#### Scenario: An area became smaller
- **WHEN** 雙園段二小段505 states 3,758.12 for the unit, and its current areas add up to 3,409.12
- **THEN** `base_area` is 3,758.12 of 整個單元

#### Scenario: The land of the owners confirms the sum
- **WHEN** the areas state 1,557 and 1,600, and a record states 3,157 of private land
- **THEN** `base_area` is 3,157 of A區 and B區, and the `implementation` object stays as it was

#### Scenario: The areas do not add up
- **WHEN** the areas state 5,710 and 3,689 and every record states 9,972 or more of land
- **THEN** `base_area` is 5,710 of A區

#### Scenario: Every area states the figure of the unit
- **WHEN** 北區 and 南區 both state 4,008
- **THEN** `base_area` is 4,008 of 整個單元, and never 8,016

#### Scenario: An old record holds the figure of the unit under the name of an area
- **WHEN** the case of the `implementation` object is 東區 with 9,244.79, a record without an area states 9,244.79 too, and the current record of 東區 states 1,462.12
- **THEN** `base_area` is 9,244.79 of 整個單元

#### Scenario: The list and the table agree
- **WHEN** the case of the `implementation` object is A區 with 2,598 of 2017, and the current record of A區 states 2,595.6
- **THEN** `base_area` is 2,595.6 of A區

#### Scenario: A project without areas
- **WHEN** no case name of a project names an area, or all name the same one
- **THEN** the project has neither field

### Requirement: The execution card shows the areas side by side

The 執行階段 card of a project with `implementation_by_area` SHALL be a table: the fields from top to bottom, one column for each area from left to right. Its first rows SHALL name the case (資料來源案件) and the approval date (核定日期) of each column. A field that no column states SHALL have no row; a field that one column does not state SHALL read "—" there. The table SHALL show no total and no column for the whole unit, because many figures of the city do not add up. A wide table SHALL scroll inside the card.

The labels SHALL be the ones of the card without areas. The `review_flags` of the payload SHALL stay in the payload and SHALL have no row: a difference between two areas is no conflict, and the table shows both values. A project without that field SHALL show the card as before.

#### Scenario: Two areas
- **WHEN** the page of 懷生段二小段16 opens, with A區 `11301131` (原戶數 130) and B區 `11301151` (原戶數 35)
- **THEN** the card has the columns A區 and B區, the row 資料來源案件 with both case numbers and the row 原戶數 with 130 and 35

#### Scenario: A field of one area only
- **WHEN** only A區 states 公益設施面積
- **THEN** the row shows the value under A區 and "—" under B區

#### Scenario: A project without areas
- **WHEN** a project has an `implementation` object and no `implementation_by_area`
- **THEN** its card is the same as before

## MODIFIED Requirements

### Requirement: An application that is not approved supplies a card last

A case whose status is 審查中, 自行撤回, 已駁回, 已失效 or 已撤銷 SHALL supply the project's `implementation` object, its construction dates or its `rewards` object only when no other case of the project has a non-empty payload of that kind. The rule SHALL be applied to each object on its own. Among the cases that may supply it, the payload with the most fields SHALL win, as before; for the `implementation` object, a record of the whole unit SHALL win over it where one exists ("The figures of a split unit come from the record of the whole unit"). A case without a status SHALL rank with the approved cases, and a 無 case SHALL supply nothing, as before.

The rule SHALL apply even when the remaining payload is smaller. The conflict flags SHALL still name the disagreeing values of a case that supplies nothing.

#### Scenario: An application under review does not replace the approved rewards
- **WHEN** 文德段二小段232 holds `11511010` (審查中) with 24 reward fields and F 1,104.19, and `10311011` (施工中) with 20 fields and F 4,965.93
- **THEN** the emitted rewards come from `10311011`, with F 4,965.93
- **AND** a flag names the other value of F

#### Scenario: A withdrawn application does not outrank a case without a status
- **WHEN** 文林段四小段176 holds `11106281` (自行撤回) with 26 reward fields and `10601041`, which has no status, with 20
- **THEN** the emitted rewards come from `10601041`

#### Scenario: Only the application has figures
- **WHEN** a project's approved case has an empty rewards payload and its application under review has a filled one
- **THEN** the rewards come from the application

#### Scenario: Each card on its own
- **WHEN** the approved case has rewards and no execution data, and the application under review has both
- **THEN** the rewards come from the approved case and the execution data from the application

#### Scenario: A short answer of the approved case stands
- **WHEN** the approved case has one execution field and the application under review has 28
- **THEN** the execution data come from the approved case

#### Scenario: A rejected plan case supplies no construction date
- **WHEN** a rejected 擬訂 case and an approved 擬訂 case both hold 開工日期, with different values
- **THEN** the project shows the date of the approved case, and that case is its source
