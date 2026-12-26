## MODIFIED Requirements

### Requirement: Hold every application once with its placement

The dataset SHALL hold one entry for each application of the reading: `application_id`, `case_id`, case name, status, district, place and applicant as printed, a mark for the ones under review, the
placement with its evidence, and flags. It SHALL hold the ended applications too. Meeting labels SHALL be left out, and their number SHALL be stated. An assignment in the identity
ledger SHALL decide before the rule, and SHALL be shown beside the rule when the two disagree. It SHALL NOT decide when the reading prints two case names for the application, or a name that does not state the land of the name in the ledger: the entry SHALL then be one for a person,
with the uid and the case name of the ledger beside it, and SHALL have no `project_uid`. An application with two case names SHALL hold both rows as printed, and SHALL have no application date.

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

#### Scenario: The number of the ledger names other land

- **WHEN** the ledger assigns `11511010` of 內湖區 to a unit, and the reading prints it for land of another section
- **THEN** its entry is one for a person and has no `project_uid`, and it states the uid and the case name of the ledger
- **AND** the output of the build names it

#### Scenario: Two case names under one number and one district

- **WHEN** the reading prints one `case_id` for two cases on the page of one district
- **THEN** the dataset has one entry for it, for a person, with a flag and both rows

### Requirement: Log what changed between two kept readings

For each kept reading that has a predecessor, the system SHALL append one line to a change log that names both readings and their times, and lists the applications that are new, the ones that are gone, and the ones with a
changed status, applicant, place, district or name, with the old and the new value. An application SHALL be named by its `application_id`. A changed case name SHALL be one change of that application. When the
two names do not state the same land by the land-core rule, the change SHALL be marked for a person. When the exact name of an application that is gone or has another name is new under
another `case_id`, the system SHALL name the other number at both. When a `case_id` is gone in one district and new in another, the system SHALL report one application gone and one new, each with the other district. It SHALL NOT join a gone and a new application. Lines SHALL only be appended. A line that a stopped run did not write SHALL be written by the next run.

#### Scenario: A status moves on

- **WHEN** an application is printed with another status
- **THEN** the log has one changed application with the old and the new status

#### Scenario: A renamed case

- **WHEN** the name under a `case_id` changed in one district and states the same land
- **THEN** the log has one changed application with both names, without a mark, and no gone or new one

#### Scenario: One of two cases under a conflicting number changes

- **WHEN** `11510016` names a case in 大安區 and one in 信義區, and only the 信義區 case has another status
- **THEN** the log has one changed application, and it is the 信義區 one

#### Scenario: The city corrects a conflicting number

- **WHEN** the 松山區 case of `11509011` is printed as `11510011` with the same name
- **THEN** the log has the application of `11509011` as gone and the one of `11510011` as new, and each names the other number
- **AND** the 大同區 case of `11509011` is not in the log

#### Scenario: A run stopped between the reading and the log

- **WHEN** the newest kept reading has a predecessor and no line in the log
- **THEN** the next run appends that line once, before it reads the pages

#### Scenario: A number is used for another case

- **WHEN** `10900001` of 大安區 is printed for a case of another section, and its old case is printed under `11512001`
- **THEN** the log has `10900001` as changed with the mark for a person and with the number `11512001`, and `11512001` as new with the number `10900001`

#### Scenario: A case moves to another district

- **WHEN** a `case_id` is not printed in 大安區 any more and is printed in 信義區
- **THEN** the log has one application gone and one new, and each names the district of the other
