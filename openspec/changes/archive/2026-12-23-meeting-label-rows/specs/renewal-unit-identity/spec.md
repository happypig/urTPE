## ADDED Requirements

### Requirement: Mark a row that names a meeting and not a case

The system SHALL mark an application as a meeting label when its whole case name is the number of a council meeting (`N次審議會`, with or without
`第`). The row SHALL be kept with its `case_id` as printed. A case name that has no land core, or that only contains such words, SHALL NOT be
marked. The identity ledger SHALL refuse a meeting label as a member of a unit.

#### Scenario: The three rows of 大安區

- **WHEN** a reading holds `516次審議會`, `511次審議會` and `第522次審議會`
- **THEN** the three applications are marked and are still in the reading

#### Scenario: A real case without a parcel

- **WHEN** a reading holds 擬訂臺北市萬華區崇仁新村土地都市更新事業計畫及權利變換計畫案
- **THEN** it is not marked

#### Scenario: A person assigns a label

- **WHEN** an entry names `516次審議會` as a member of a unit
- **THEN** the append is refused

### Requirement: Keep meeting labels out of the counts of projects

The system SHALL part the applications of a reading into cases that name their land, cases that a person must place because their name has no land
core, and meeting labels. Each application SHALL be in exactly one group. Meeting labels SHALL NOT be in a count of applications or of
projects, and a summary that leaves them out SHALL state how many it left out.

#### Scenario: A reading is counted

- **WHEN** a reading holds 10 applications that name their land, 8 without a land core and 3 meeting labels
- **THEN** the summary states 18 applications, 8 of them for a person, and 3 meeting labels left out

#### Scenario: Two sides of a conflict

- **WHEN** a `case_id` is printed for two cases
- **THEN** both applications are counted
