## MODIFIED Requirements

### Requirement: Report an application that is not printed any more

The system SHALL name every application of the ledger that no row of a reading prints, with its uid and with the case names that the reading prints
under the same `case_id`. It SHALL also name every other `case_id` under which the reading prints the exact same case name, with the uid of that application if it has
one. It SHALL NOT move the uid to one of them.

#### Scenario: The city changes a case name

- **WHEN** an assigned application is printed with a changed case name under the same `case_id`
- **THEN** the application is reported with its uid and the new name, and the new application has no uid

#### Scenario: The city corrects a number that it printed for two cases

- **WHEN** the 敦化449-12 application of `11509011` has a uid, and a later reading prints that exact name under `11510011` and only the 大同393 case under `11509011`
- **THEN** the application is reported with its uid, and the report says that the exact name now stands under `11510011`, which has no uid
- **AND** the name of the 大同393 case is reported as what `11509011` names now
