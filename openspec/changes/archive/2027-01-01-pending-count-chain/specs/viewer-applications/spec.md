## ADDED Requirements

### Requirement: The page explains its counts

With application data, the page SHALL have a block that is closed at first and that shows how the printed rows of the city become the applications, the projects, the units and the cases under review of the page. The block SHALL open with a mouse, with the keyboard and with a tap.
Every number from the applications down SHALL come from the rows that the page draws. The cases under review SHALL be shown in three parts: those that the gazette already approved, the others in approved projects, and those in units without an approval.
The block SHALL NOT draw a chain that does not add up: it SHALL give both numbers and say that they differ. It SHALL NOT stop the page or change another part of it. Without application data there SHALL be no block.

#### Scenario: The numbers agree with the header

- **WHEN** a reader opens the block
- **THEN** its applications and its cases under review are the numbers of the header, and each line is the sum of its parts

#### Scenario: The file and the page hold different applications

- **WHEN** the file states more applications than it holds
- **THEN** the block names both numbers and draws no chain

#### Scenario: A file without the row counts

- **WHEN** the daily file states no number of printed rows
- **THEN** the block says so, and shows the lines from the applications down

#### Scenario: A gazette is newer than the daily file

- **WHEN** the payload no longer has the project of an application
- **THEN** the block counts the application among the units, as the list shows it, and the chain adds up

#### Scenario: No application data

- **WHEN** the page has the approvals only
- **THEN** there is no block, and the page is the same as before
