## MODIFIED Requirements

### Requirement: Each project is placed in one of four stages by its furthest recorded construction milestone

The dashboard SHALL place every project in exactly one stage, decided in this
order from the project's own records as a whole:

1. 已完工 — the project carries a completion date: a 使照核發日期 among its
   case milestones or its own city milestones (`links.milestones_taipei`), the
   implementation record's use-permit date (`Ulic_Date`),
   the national portal's 使用核發日期, or the day of an own use permit of the
   project — each record of `links.permit.permits`, falling back to the
   witness's `links.permit.date` when the payload holds no record list.
2. 施工中 — no completion date, but a construction-start date: a 開工日期
   among its case milestones or its own city milestones, or the implementation
   record's `Eng_Start_Date`.
3. 已領建照未開工 — neither, but a 建照核發日期 among its case milestones.
4. 已核定未領建照 — none of the above.

The project's own city milestones are the dates that its page shows. They hold
the date of a plan case also when another case supplies the statistics, so the
dashboard and the page SHALL NOT disagree on whether a project has started or is
completed.

When the city's use-permit dates (使照核發日期 and `Ulic_Date`) and the national
portal's 使用核發日期 all state the same day, that day is the project's
completion date, and a use-permit witness of another day that the parcels
matched is not one of its completion dates: two independent records of the
project outweigh a permit matched to it by parcel. A use permit that names a
building licence that is the project's by that licence's own parcels
(`by: licence`) is a record of the project's own building; its day is a completion date also when the portals state an earlier
day, because the unit is complete when its last building finished. The dates
are compared as days, not as text.

A licence is a building. When a project's own use permits name their licences and `links.licences` holds a licence that
none of them names, a building is open: the project has **no completion date**, whatever day a portal or a record states.
The days of its use permits still count as recorded activity. A project without a use permit record, or with records that
name no licence, is not touched by this rule.

A project's completion date is the latest of its completion dates; its start
date and its permit date are the earliest of each. The stage SHALL read from
the project level, never from the stage label of its latest approval node,
because an approval's stage names a planning step (擬訂 / 變更), not a
construction state. In English the four stages read "Approved, no building
permit", "Permit issued, not started", "Under construction", "Completed".

#### Scenario: A completion date decides the stage

- **WHEN** a project carries a use-permit date from any of the four completion sources, with or without a start date
- **THEN** its stage is 已完工

#### Scenario: A start date without a completion date

- **WHEN** a project carries a construction-start date and no completion date
- **THEN** its stage is 施工中, whatever its building-permit dates

#### Scenario: A building permit without a start

- **WHEN** a project carries a 建照核發日期 and neither a start date nor a completion date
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

#### Scenario: A building without a use permit

- **WHEN** a project has a start date, three licences, and use permits that name two of them (木柵623)
- **THEN** it has no completion date and its stage is 施工中

#### Scenario: A portal date does not close an open building

- **WHEN** the city states a 使照核發日期 and one licence has no use permit among the records
- **THEN** the project has no completion date

#### Scenario: The second building finishes later

- **WHEN** a project's portals state 2024/05/31, and its own use permits are 113使字第0093號 of 2024-05-31 and 114使字第0136號 of 2025-08-29 (南港566)
- **THEN** its completion date is 2025-08-29 and its stage is 已完工
- **AND** the completion date does not move past 2025-08-29 for a permit of a building that is not the project's own
