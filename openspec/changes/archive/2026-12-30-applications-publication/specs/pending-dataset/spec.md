## MODIFIED Requirements

### Requirement: State an application date only when the payload holds it

The entry SHALL state the application date that an emitted project holds for the same case. When there is none, the field SHALL be empty and the entry SHALL be flagged. The
build of the dataset SHALL make no request, and SHALL NOT derive a date from the `case_id`. The daily command MAY ask the case platform after the reading (`applications-publication`). Those answers SHALL stand in a file of their own in the pending tree and SHALL NOT fill this field, because this field says what the payload holds.

#### Scenario: A pending application

- **WHEN** no project holds the case
- **THEN** its date is empty and flagged

#### Scenario: The number is held for another case

- **WHEN** a project holds `11510016` for the 大安區 case with a date
- **THEN** the 信義區 application of `11510016` has no date

#### Scenario: The platform gave a date

- **WHEN** the case platform answered with an application date for a case that no project holds
- **THEN** the field in the dataset is still empty and flagged, and the date stands with the answer of the platform

### Requirement: Write only in a tree of its own

The system SHALL write the readings, the change log, the run log, the answers of the case platform and the dataset only under the pending tree, under a lock of that tree. A person or the daily task of the pending lane starts a command; the gazette cycle and the nightly sweep SHALL NOT start one. It SHALL NOT write under `data/` or to
a ledger. Under `viewer/` it SHALL write only the two published files of the applications, and only when it was asked to publish (`applications-publication`). A second run at the same time SHALL be refused. The record of a refused second run is the only line that is written without the lock. A failure of the pending lane SHALL NOT stop or change the gazette cycle.

#### Scenario: Another run is active

- **WHEN** a build starts while another run holds the lock of the pending tree
- **THEN** it ends with exit code 5 and writes nothing

#### Scenario: The pending lane fails

- **WHEN** a daily run fails
- **THEN** no file outside the pending tree is written, and the next gazette cycle runs as before

#### Scenario: A run that was not asked to publish

- **WHEN** a daily run is good and was not asked to publish
- **THEN** no file outside the pending tree is written
