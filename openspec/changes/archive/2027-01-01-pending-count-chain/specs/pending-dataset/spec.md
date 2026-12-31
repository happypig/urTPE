## ADDED Requirements

### Requirement: Count the rows that the city printed

The dataset SHALL state how many rows the 12 district pages printed, how many of them were set aside for a wrong case number, how many name a council meeting and no case, and how many repeat an application that another row already gave. Each of these SHALL be
counted where it happens, and none SHALL be computed as the remainder of the others. The daily file SHALL carry them. The schema version of the readings SHALL stay, so that every kept reading can still be used.

#### Scenario: Every row has its place

- **WHEN** the pages print ten rows, of which one has a wrong case number, two name a council meeting and one repeats an application
- **THEN** the dataset states ten printed rows, one set aside, two meeting rows, one repeated row and six applications

#### Scenario: A row is lost on the way

- **WHEN** a fault drops a row between the reading and the applications
- **THEN** the counts do not add up, and no count hides it

#### Scenario: An older reading

- **WHEN** the dataset is built from a reading that was kept before this change
- **THEN** the build succeeds and states the same counts as for a new reading with the same rows
