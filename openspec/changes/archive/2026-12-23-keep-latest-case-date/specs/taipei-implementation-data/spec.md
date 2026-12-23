## MODIFIED Requirements

### Requirement: Emit milestones source map

The project-level `milestones_taipei` SHALL hold, for each stage-milestone label,
the **latest** date that any of the project's own cases holds for it. The order in
which the cases were found or are listed SHALL NOT decide a date, so a case added
later never moves a date back. Dates SHALL be compared as dates; a value that is not
a date SHALL NOT replace one that is. Only the current dates of the cases in the
project's case list count: neither a date that a case no longer holds nor a case the
project has rejected.

While merging, the system SHALL additionally
record which case won each label into an additive optional
`milestones_source` map (label → case_id) attached to the project links. When several
cases hold the winning date, the first case read SHALL have the credit.

The emitted dates and their map SHALL be computed at emission from the per-case dates
that are emitted beside them, so a project cache written under an earlier rule needs no
refresh and SHALL NOT be rewritten for this. When the emission step gets a project's links
in the form an emitted payload holds them, a recorded credit SHALL stay as long as that case holds the
winning date, because the payload does not keep the order of reading. A label that no
case holds SHALL keep its emitted value.
Labels merged from implementation payloads SHALL resolve to the payload's
provenance case_id. The map SHALL be absent when no case provided any
milestone. `schema_version` is unchanged and existing consumers are
unaffected.

#### Scenario: Single carrying case provable for 建照
- **WHEN** only one anchored case's stage milestones contain 建照核發日期
  (e.g. case 10011041 in 金華段四小段513-3, whose four sibling cases carry none)
- **THEN** `milestones_source["建照核發日期"]` equals that case_id even after
  the merge

#### Scenario: Later case overwrites and wins the map entry
- **WHEN** two cases carry different 建照核發日期 values, and either one was read last
- **THEN** `milestones_taipei["建照核發日期"]` is the later of the two dates
- **AND** `milestones_source["建照核發日期"]` names the case that holds it, so the
  viewer can attribute the slot truthfully

#### Scenario: The newest approval is on the card
- **WHEN** a project's cases are listed as `11403002` (核定日期 2026/03/10) and then
  `10906092` (核定日期 2023/10/18), the shape of 吉林段二小段898
- **THEN** the project's 核定日期 is 2026/03/10 and its source is `11403002`

#### Scenario: A found older case moves no date back
- **WHEN** 雙園段二小段505 shows 申請權變日期 2017/06/01, and case `09610232`, which holds
  2014/04/22, is added at the end of its case list
- **THEN** the project still shows 2017/06/01
- **AND** a label that only the added case holds (權變申請聽證日期 2014/08/26) appears

#### Scenario: A project with two zones
- **WHEN** the 權利變換 cases of two zones hold different dates for one label
- **THEN** the project shows the later one, and the source map names its case

#### Scenario: A cache from the earlier rule
- **WHEN** a payload is emitted from a cache whose stored merged date is older than a
  date one of its cases holds
- **THEN** the emitted project, a node without dates of its own and the credited labels
  of an orphan node all use the latest date
- **AND** the cache file is not written

#### Scenario: A second emission changes nothing
- **WHEN** a project is emitted again, from the same cache or from the links that the first
  emission produced
- **THEN** every merged date and every source is the same as before
- **AND** a second rebuild from the same caches writes the same bytes

#### Scenario: No milestones at all
- **WHEN** every case returns empty stage milestones and no implementation
  dates exist
- **THEN** no `milestones_source` map is attached and nothing else changes
