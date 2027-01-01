## MODIFIED Requirements

### Requirement: Each project is placed in one of four stages by its furthest recorded construction milestone

The pipeline SHALL calculate one stage for each project and publish it as
`links.stage`, one of 已完工 / 施工中 / 已領建照未開工 / 已核定未領建照. The
dashboard SHALL read the field and SHALL NOT calculate a stage of its own
(decision O-D28, 2026-12-31: one rule for both pages; the graph's list badge and
the 計畫與執行 filter read the same field, so the pages can never disagree). The
pipeline decides, in this order, from the project's own records as a whole:

1. 已完工 — the project carries a completion date: a 使照核發日期 among its
   case milestones or its own city milestones (`links.milestones_taipei`), the
   implementation record's use-permit date (`Ulic_Date`),
   the national portal's 使用核發日期, or the date of the use-permit witness
   the pipeline selected for it (`links.permit.date`). A unit with own use
   permits is complete only when each of its licences has one (step 8z part 2).
2. 施工中 — no completion date, but a construction-start date: a 開工日期
   among its case milestones or its own city milestones, or the implementation
   record's `Eng_Start_Date`.
3. 已領建照未開工 — neither, but a 建照核發日期 among its case milestones,
   **or a building licence of the unit** (`links.licences`).
4. 已核定未領建照 — none of the above.

The project's own city milestones are the dates that its page shows. They hold
the date of a plan case also when another case supplies the statistics, so the
dashboard and the page SHALL NOT disagree on whether a project has started or is
completed.

When the city's use-permit dates (使照核發日期 and `Ulic_Date`) and the national
portal's 使用核發日期 all state the same day, that day is the project's
completion date, and a use-permit witness of another day is not one of its
completion dates: two independent records of the project outweigh a permit
matched to it by parcel. The dates are compared as days, not as text.

A project's completion date is the latest of its completion dates; its start
date and its permit date are the earliest of each. The stage SHALL read from the
project level, never from the stage label of its latest approval node,
because an approval's stage names a planning step (擬訂 / 變更), not a
construction state. In English the four stages read "Approved, no building
permit", "Permit issued, not started", "Under construction", "Completed".

**A split unit** (two or more records in `implementation_by_area`) shows the
state of its current areas, and its permits and licences do not decide its
stage, because no field links a licence to an area and a parcel-matched permit
can name yesterday's building on tomorrow's land:

1. any case of the unit reads 施工中 → the stage is 施工中 (the city's live word
   for a site on the unit's land, also when the word belongs to an older case:
   大龍265's `10908271`);
2. otherwise 已完工 only when **every area's own case reads a finished word**
   (已完工 or 完成成果備查);
3. otherwise 已核定未領建照 — the current areas stand at their own word
   (懷生16, 萬慶6, 敦化363-1).

An old `施工中` word of a case does not block a single-area unit: its use permit
is the harder fact (長春764, the O24 review).

**A start date that stands before the building permit is kept, never corrected**
(仁愛687 `10411031`, 敦化1 `09308061`). The pipeline names each in
`links.stage_note`; the pages mark them when 檢查模式 exists (step 33, O-D35).

The stage is assigned on every run (`rebuild-renews-cached-values`): the loader
restores optional fields, so a conditional write would keep an old stage.

#### Scenario: A completion date decides the stage

- **WHEN** a project carries a use-permit date from any of the four completion sources, with or without a start date
- **THEN** its stage is 已完工

#### Scenario: A start date without a completion date

- **WHEN** a project carries a construction-start date and no completion date
- **THEN** its stage is 施工中, whatever its building-permit dates

#### Scenario: A building permit without a start

- **WHEN** a project carries a 建照核發日期 and neither a start date nor a completion date
- **THEN** its stage is 已領建照未開工

#### Scenario: A licence without a city date

- **WHEN** a project carries no 建照核發日期 and no start date, and `links.licences` holds a licence matched by parcels (敦化693, `115建字第0078號`)
- **THEN** its stage is 已領建照未開工

#### Scenario: Approved only

- **WHEN** a project carries approval nodes and none of the construction dates above
- **THEN** its stage is 已核定未領建照

#### Scenario: The node's stage label does not decide

- **WHEN** a project's latest approval node is a 變更 of a 權利變換計畫 and the project carries no construction date
- **THEN** its stage is still 已核定未領建照

#### Scenario: Both portals agree and the use permit is of another day

- **WHEN** the city states 2016/01/26 and the national portal states 105.01.26, and the project's use-permit witness is dated 2021-05-20
- **THEN** the completion date is 2016-01-26, the total time to completion ends on it, and the last recorded activity does not move to 2021-05-20

#### Scenario: The portals disagree

- **WHEN** the city and the national portal state different use-permit days
- **THEN** the completion date is the latest of all the project's completion dates, the use-permit witness included

#### Scenario: Only one portal states a date

- **WHEN** one portal states a use-permit day, the other states none, and the use-permit witness is later
- **THEN** the completion date is the latest of all the project's completion dates, the use-permit witness included

#### Scenario: The start stands only in the project's own milestones

- **WHEN** a project's `links.milestones_taipei` holds a 開工日期, no case milestone and no implementation record holds one, and no completion date exists
- **THEN** its stage is 施工中, and the start counts as recorded activity

#### Scenario: The statistics come from a record without dates

- **WHEN** a split unit's implementation record is the one of the whole unit and holds no `Eng_Start_Date`, and its `links.milestones_taipei` holds the 開工日期 of an area
- **THEN** its stage is 施工中

#### Scenario: A split unit with a site word

- **WHEN** a split unit's current areas read 已核定 and a case of the unit reads 施工中 (大龍265)
- **THEN** its stage is 施工中, whatever its use permits say

#### Scenario: A split unit with every area finished

- **WHEN** every area of a split unit reads 已完工 or 完成成果備查
- **THEN** its stage is 已完工

#### Scenario: A split unit at its areas' word

- **WHEN** a split unit's areas read 已核定 or 已核准, no case reads 施工中, and its use permits name the licences of the old buildings (懷生16)
- **THEN** its stage is 已核定未領建照

#### Scenario: An old site word does not block a single-area unit

- **WHEN** a single-area unit holds a use permit for its one licence and an older case reads 施工中 (長春764)
- **THEN** its stage is 已完工

#### Scenario: A start before the building permit is kept and named

- **WHEN** a project's merged start stands before its building permit and both are the city's own dates of one case (敦化1, `09308061`)
- **THEN** its stage reads the dates as facts, both stay, and `links.stage_note` names the case and both dates
