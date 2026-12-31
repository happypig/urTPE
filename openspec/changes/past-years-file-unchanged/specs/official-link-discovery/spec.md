## ADDED Requirements

### Requirement: An unchanged file of the past years is not loaded again

When the command that renews a pair of files (use permits, building licences) needs the file of the past years and holds a readable one, it SHALL look at the header of the answer first. When the header states the length of the held file, and a file name whose last year is the year of the newest entry of the held file, the command SHALL
NOT read the body and SHALL take the held file as the answer. It SHALL send one request for the file and not two.

In each other case it SHALL load the file and judge it as before: when the header gives no length or no year, when a length or a year differs, and when the held file states no year. The file of the current year SHALL be loaded each time. The rule about lost facts SHALL NOT change. When a run is refused after such a look, its
cause SHALL say that the file of the past years did not change.

#### Scenario: The past years do not hold the old year yet

- **WHEN** the current file starts again with 2027, and the served file of the past years has the held length and the name `Taipei02_90年至114年.xml`, and the newest held permit of the past years is of 2025
- **THEN** the body is not read, both held files stay, and the report says `refused` and that the file of the past years did not change

#### Scenario: The publisher added a year

- **WHEN** the name says `90年至115年`, and the newest entry of the held file is of 114
- **THEN** the file is loaded, also when the length is the same

#### Scenario: Another length

- **WHEN** the name states the held year and the length differs
- **THEN** the file is loaded

#### Scenario: The header says nothing

- **WHEN** the header has no length, no file name, or a name without a year
- **THEN** the file is loaded

#### Scenario: The held file states no year

- **WHEN** no entry of the held file has a readable day
- **THEN** the file is loaded

#### Scenario: The building licences

- **WHEN** the command runs for the building licences
- **THEN** the same rule holds for their file of the past years
