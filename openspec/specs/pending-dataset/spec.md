# pending-dataset Specification

## Purpose
Holds every application of the city's district pages with the unit it belongs to, beside the approved projects and never inside them, so that a person can see what
is under review and decide what the rule leaves.
## Requirements
### Requirement: Use a reading of the district pages whole or not at all

The system SHALL keep a reading of the 12 district pages only when each page is complete, holds the six known columns, and holds case rows of its own district only, and when
the pages list at least nine of ten of the cases that the emitted projects hold in each district. A kept reading SHALL state its observation time and the number of rows
of each district, and SHALL be checked again before it is used. When a check fails, the system SHALL name the district and the reason, SHALL write nothing, and SHALL
keep the files that exist.

#### Scenario: A page is cut

- **WHEN** one of the 12 pages ends before its end tag
- **THEN** no reading is written, and the district is named

#### Scenario: A row of an unknown form

- **WHEN** a page holds a table row that is not a case row
- **THEN** the reading is refused and the row is shown

#### Scenario: A kept reading was changed

- **WHEN** a kept reading has fewer rows of a district than it states
- **THEN** no dataset is built, and the earlier dataset is unchanged

### Requirement: Hold every application once with its placement

The dataset SHALL hold one entry for each application of the reading: `application_id`, `case_id`, case name, status, district, place and applicant as printed, a mark for the ones under review, the
placement with its evidence, and flags. It SHALL hold the ended applications too. Meeting labels SHALL be left out, and their number SHALL be stated. An assignment in the identity
ledger SHALL decide before the rule, and SHALL be shown beside the rule when the two disagree.

#### Scenario: An ended application

- **WHEN** an application was withdrawn
- **THEN** it has an entry, and the entry is not marked as under review

#### Scenario: A person decided

- **WHEN** the ledger assigns the 大安區 application of `11510016` to the uid of 仁愛五480
- **THEN** its entry states that uid and that project, with the identity ledger as the reason
- **AND** the 信義區 application of `11510016` is still pending

#### Scenario: The ledger and the name disagree

- **WHEN** the ledger assigns an application to one unit and its name fits another project
- **THEN** the entry follows the ledger and names the other project

### Requirement: Group the pending applications without a durable identity

The dataset SHALL list the pending units with their `application_id`s, the land core of the latest application as the display name, and the marks of the grouping, and SHALL list the pairs that
are possibly the same unit with both place texts. A pending unit SHALL NOT have a `project_uid`, and the dataset SHALL NOT give it a number or an id.

#### Scenario: A pending unit

- **WHEN** three applications for 雙連段一小段3 fit no project
- **THEN** one pending unit lists the three `application_id`s and has no uid

#### Scenario: The other spelling of the city

- **WHEN** two names for 仁愛段四小段114 differ in 台北市 and 臺北市
- **THEN** both applications are in one pending unit, and each entry keeps the printed name

### Requirement: State an application date only when the payload holds it

The entry SHALL state the application date that an emitted project holds for the same case. When there is none, the field SHALL be empty and the entry SHALL be flagged. The
system SHALL NOT request a case header, and SHALL NOT derive a date from the `case_id`.

#### Scenario: A pending application

- **WHEN** no project holds the case
- **THEN** its date is empty and flagged

#### Scenario: The number is held for another case

- **WHEN** a project holds `11510016` for the 大安區 case with a date
- **THEN** the 信義區 application of `11510016` has no date

### Requirement: Name the inputs of the dataset

The dataset SHALL state the observation time of the reading, the reading, the commit and the digest of the payload, its gazette date, and the number of ledger entries that were read. The commit SHALL be empty when
the payload differs from the committed one.

#### Scenario: The payload has an uncommitted change

- **WHEN** the dataset is built from a payload that differs from its commit
- **THEN** the commit is empty and the digest is stated

### Requirement: Write only in a tree of its own

The system SHALL write the readings and the dataset only under the pending tree, under a lock of that tree, and only when a person starts the command. It SHALL NOT write under `data/` or `viewer/` or to
a ledger. A second run at the same time SHALL be refused.

#### Scenario: Another run is active

- **WHEN** a build starts while another run holds the lock of the pending tree
- **THEN** it ends with exit code 5 and writes nothing

