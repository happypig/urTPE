## ADDED Requirements

### Requirement: Name an application by its case id and its case name

The system SHALL give each application of the district pages an `application_id` that depends on its `case_id` and its case name only, and
SHALL keep the `case_id` as printed, filled to eight digits, as a separate field. White space and the width of a character SHALL NOT make a
different application; a suffix such as `(A基地)` SHALL. The published fields of the row SHALL be kept as printed.

#### Scenario: One id is printed for two cases

- **WHEN** `11509011` is printed for 大同段一小段393地號等19筆 and for 敦化段二小段449-12地號28筆
- **THEN** there are two applications with two `application_id` values and the same `case_id`

#### Scenario: One case is filed twice

- **WHEN** the same case name is printed under `11409051` and `11501031`
- **THEN** there are two applications

#### Scenario: Two parts of one unit

- **WHEN** two rows of 寶清段二小段353-2地號等21筆 differ only in `(A基地)` and `(B基地)`
- **THEN** there are two applications

#### Scenario: The status changes

- **WHEN** a later reading prints another status, place or applicant for the same id and name
- **THEN** the `application_id` is the same

### Requirement: Flag a case id that names two cases

The system SHALL flag every application whose `case_id` is also printed with a different case name, and the flag SHALL hold the other names.
For a flagged application the system SHALL list the other case ids under which the emitted projects hold the exact same case
name. It SHALL NOT change a `case_id`, choose one side of the conflict, or list an id for a name that is only similar.

#### Scenario: Both sides are flagged

- **WHEN** `11510016` is printed for a 信義區 case and for a 大安區 case
- **THEN** both applications are flagged, each with the name of the other

#### Scenario: The projects hold the case under another id

- **WHEN** the 松山區 case of `11509015` is held by a project under `11510015` with the exact same name
- **THEN** the application lists `11510015` as evidence
- **AND** its `case_id` is still `11509015`

#### Scenario: The held name differs by a suffix

- **WHEN** a project holds the A基地 case as `(A基地及道路用地)` and the row prints `(A基地)`
- **THEN** no id is listed for the application

#### Scenario: The city corrects its id

- **WHEN** a later reading prints each of the two cases under an id of its own
- **THEN** no application is flagged

### Requirement: Assign an application to a unit

The identity ledger SHALL accept an application, named by its `case_id` and its case name, as a member of a unit, under the same rules as an
approval. A unit SHALL be able to hold several applications. A shared `case_id` SHALL NOT assign an application to a unit.

#### Scenario: Two applications of one unit

- **WHEN** a person assigns the A基地 and the B基地 application to the uid of 寶清353-2
- **THEN** both resolve to that uid, beside the approvals of the unit

#### Scenario: The other side of a conflict

- **WHEN** the 松山區 application of `11509011` has a uid
- **THEN** the 大同區 application of `11509011` has none

#### Scenario: A name that is not in its normal form

- **WHEN** an entry names an application with white space in the case name or with a `case_id` that is not eight digits
- **THEN** the append is refused

### Requirement: Report an application that is not printed any more

The system SHALL name every application of the ledger that no row of a reading prints, with its uid and with the case names that the reading prints
under the same `case_id`. It SHALL NOT move the uid to one of them.

#### Scenario: The city changes a case name

- **WHEN** an assigned application is printed with a changed case name under the same `case_id`
- **THEN** the application is reported with its uid and the new name, and the new application has no uid
