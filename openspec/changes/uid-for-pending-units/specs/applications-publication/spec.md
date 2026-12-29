## ADDED Requirements

### Requirement: The daily file names the uid of a unit

The daily file SHALL name the uid of each unit without a project for which the identity ledger holds one. A unit without a uid SHALL have no field for it. A uid SHALL stand on one row only: when it stands on a project, no unit SHALL have it. When the only application of a uid is one for a person, because the city prints other land under its number, its row SHALL keep the uid. The publication SHALL be refused when a uid would stand twice, or when an
application has a placement and no project.

When a uid that stands on no project waits for a merge into the uid of a project, or when the applications of a project without a uid carry two such uids, the record of the run SHALL say so, and the publication SHALL go on.

#### Scenario: A unit under review

- **WHEN** the operator appended a uid for a unit of three applications, and the next daily run is good
- **THEN** the file holds one unit with the three applications and the uid

#### Scenario: No unit has a uid

- **WHEN** the ledger holds uids of projects only
- **THEN** the file is the same, byte by byte, as before this change

#### Scenario: A merge is due

- **WHEN** a project has a uid, and an application that the land rule places in it has a uid without a project
- **THEN** the application stands in the project, the publication is good, and the row of the run on the status page names the project and both uids

## MODIFIED Requirements

### Requirement: The daily file names the uid of each project

The daily file SHALL hold the `project_uid` of each project of the committed payload that has exactly one, also of a project that has no application and of a project whose newest approval has no entry in the identity ledger yet. It SHALL hold each retired uid with the uid that holds its unit now. The uids SHALL come from the same content of the
identity ledger that the dataset was built with. The list SHALL have one project on each line, in an order that a new gazette does not change. A project without a uid SHALL NOT be in the list, and no uid SHALL be made for it. One exception: when the applications that stand in such a project carry exactly one uid that stands on no
project, the list SHALL name the project with this uid, because the gazette approved the unit and the operator has not appended its approvals yet.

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

#### Scenario: The gazette approved a unit with a uid

- **WHEN** a gazette adds the project of a unit whose applications have a uid, and its approvals are not appended yet
- **THEN** the file names the project with that uid, and no unit has it
