## ADDED Requirements

### Requirement: The release-diff report explains its difference from the viewer's counts

When the report's own read of a gazette and the emitted dataset of the same gazette differ in projects or in records, the
report SHALL state both pairs of counts. It SHALL name the projects that exist only because of a recovered row, and SHALL
count separately the recovered rows that joined a project the read already holds.

The report SHALL recognise a record on both sides by the same identity: its approval date and the land core of its 案名, with
the 地號 cell for a 案名 that states no land core. A recovered row that the report's read holds too SHALL NOT be counted.

When recovery does not explain the whole difference, the report SHALL state the part that it does not explain, and SHALL NOT
attribute that part to recovery.

#### Scenario: The projects made by recovery equal the difference

- **WHEN** the dataset holds four recovered rows that the read lacks, two of them alone in their project and two in a project that the read holds
- **THEN** the report names the two projects as made by recovery
- **AND** it counts two rows as joined to existing projects
- **AND** the two projects equal the difference between the two project counts

#### Scenario: The cell is printed another way

- **WHEN** a record's 案名 gives the same land core on both sides and its 地號 cell differs in spacing or in one character
- **THEN** its project is not named as made by recovery

#### Scenario: The read holds a recovered row

- **WHEN** another archived gazette prints a recovered row in full, so the report reads it too
- **THEN** the row is not counted as a part of the difference

#### Scenario: Two approvals share an identity

- **WHEN** two rows of one date and one land core are in the dataset, one of them recovered, and the read holds one row of that identity
- **THEN** the recovered row counts as absent from the read

#### Scenario: Recovery does not explain everything

- **WHEN** the difference in projects or records is not equal to what the recovered rows account for
- **THEN** the report states the size of the unexplained part
- **AND** it does not name recovery as its cause

#### Scenario: No difference

- **WHEN** both counts agree and every recovered row is in the read
- **THEN** the report prints no sentence about recovery
