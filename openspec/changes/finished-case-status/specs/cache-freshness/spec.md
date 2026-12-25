## ADDED Requirements

### Requirement: A header that says finished gives a finished status

The status derived from a case header SHALL be 已完工 when the header says 已完工, and 完成成果備查 when it says 完成成果備查.
A header that holds 備查 in another form SHALL still derive 施工中. A header that states a closing or an outcome of the
review (駁回, 撤回, 失效, 撤銷, 核定) SHALL derive that state first, as before.

A refresh SHALL store a derived finished status in place of 施工中, of an approved status and of no status. The permit data
of such a case SHALL NOT be read again; a 使照 date that the city adds after it calls the case finished does not arrive
(the user's decision, 2026-12-25). The header itself SHALL still be read, so a later word of the city wins.

#### Scenario: The result of the project is filed

- **WHEN** the header of a case that reads 施工中 says 執行階段_更新案完成成果備查
- **THEN** its status is 完成成果備查

#### Scenario: The building is complete

- **WHEN** the header of a case without a status says 執行階段_更新案已完工
- **THEN** its status is 已完工

#### Scenario: Under construction stays under construction

- **WHEN** the header says 執行階段_更新案施工中
- **THEN** the status is 施工中

#### Scenario: Another form of 備查

- **WHEN** a header holds 備查 and not 完成成果備查
- **THEN** the status is 施工中

#### Scenario: No request for the permit data of a finished case

- **WHEN** a refresh reads a header that says 完成成果備查 for a case with an approval date, a held permit entry and no 使照 date
- **THEN** the refresh sends no request for the permit data of that case, in the same run and later

#### Scenario: The city takes the word back

- **WHEN** a case reads 已完工 and its header says 執行階段_更新案施工中 at the next refresh
- **THEN** its status is 施工中

### Requirement: Held statuses are corrected from the held headers

The system SHALL provide a command that gives each finished case of the payload's projects the status that its held header
states. It SHALL send no request. It SHALL change nothing but the status of these cases, and SHALL keep the last-write time
of each file. It SHALL leave a case alone whose status is 無 or a closing status.

Without `--apply` the command SHALL write nothing and SHALL print the cases that it would change. With `--apply` it SHALL
hold the single-writer lock and SHALL copy each file that it changes to a dated backup first. A held lock SHALL end it with
exit 5.

#### Scenario: A look

- **WHEN** the command runs without `--apply` over a cache with three wrong statuses
- **THEN** it names the three, and no file changes

#### Scenario: The correction

- **WHEN** the command runs with `--apply`
- **THEN** the three cases have the word of their header, every other field and case is as it was, and the file times are kept
- **AND** a backup holds the files as they were

#### Scenario: A second run

- **WHEN** the command runs again after a correction
- **THEN** it finds nothing to change

#### Scenario: A case that the city emptied

- **WHEN** a case has the status 無 and its held header still says 已完工
- **THEN** its status stays 無

#### Scenario: Another run holds the lock

- **WHEN** the lock of the tree is held and the command runs with `--apply`
- **THEN** it ends with exit 5 and changes no file
