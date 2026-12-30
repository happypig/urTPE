## ADDED Requirements

### Requirement: The daily file names the uid of each project

The daily file SHALL hold the `project_uid` of each project of the committed payload that has exactly one, also of a project that has no application and of a project whose newest approval has no entry in the identity ledger yet. It SHALL hold each retired uid with the uid that holds its unit now. The uids SHALL come from the same content of the
identity ledger that the dataset was built with. The list SHALL have one project on each line, in an order that a new gazette does not change. A project without a uid SHALL NOT be in the list, and no uid SHALL be made for it.

#### Scenario: A project without an application

- **WHEN** the ledger holds the uid of a project, and the city's list prints no application of it
- **THEN** the daily file names the project and its uid

#### Scenario: A known unit gets a new approval

- **WHEN** a gazette adds an approval to a project, the ledger holds the older approvals only, and the lane publishes
- **THEN** the file names the project under its new `project_id` with the same uid

#### Scenario: The operator appends the uid of a new project

- **WHEN** the operator appends an entry for a project, and the next daily run is good
- **THEN** the published file names that uid, although no application and no payload changed

#### Scenario: Two units were merged

- **WHEN** the ledger merged `u-aaaaaaaaaa` into `u-bbbbbbbbbb`, and later `u-bbbbbbbbbb` into `u-cccccccccc`
- **THEN** the file names `u-cccccccccc` for both retired uids

#### Scenario: A day without a change of the ledger

- **WHEN** neither the ledger nor the payload changed since yesterday
- **THEN** no line of the list changes in the commit

### Requirement: A doubtful uid is left out and named

When the approvals of one project carry two uids, or when one uid stands on two or more projects, the daily file SHALL hold no uid for these projects. The publication SHALL go on with every application and with every other uid. The record of the run SHALL name the projects that were left out, three of them at most with the number of all, and the status page
SHALL show this text in the row of the run. When nothing was left out, the record SHALL say nothing about it. The system SHALL NOT choose between two uids.

#### Scenario: One uid on two projects

- **WHEN** a gazette parts one unit into two projects, and both hold approvals of the same uid
- **THEN** the file names no uid for the two, and it holds the uids of all other projects and all applications
- **AND** the run is good, its publication is `published`, and its row on the status page names the two projects

#### Scenario: Two uids in one project

- **WHEN** a project holds approvals of two uids that nobody merged
- **THEN** the file names no uid for it, and the record of the run names the project

#### Scenario: A doubt on a day whose push fails

- **WHEN** a uid is in doubt and the push does not land
- **THEN** the record of the run gives the error first

#### Scenario: Nothing is in doubt

- **WHEN** each uid stands on one project
- **THEN** the row of the run has no text about uids
