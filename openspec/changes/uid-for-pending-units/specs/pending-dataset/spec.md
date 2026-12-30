## RENAMED Requirements

- FROM: `### Requirement: Group the pending applications without a durable identity`
- TO: `### Requirement: Group the pending applications`

## MODIFIED Requirements

### Requirement: Group the pending applications

The dataset SHALL list the pending units with their `application_id`s, the land core of the latest application as the display name, and the marks of the grouping, and SHALL list the pairs that
are possibly the same unit with both place texts. A pending unit SHALL have a `project_uid` only when the identity ledger holds one for it, and the dataset SHALL NOT give it a number or an id of its own.
The applications that the ledger holds under one uid SHALL be one pending unit, also when their land differs. An application without a uid SHALL join a unit by the land rule, and the land of a unit with a uid SHALL include the case names that the ledger holds for it, also of a number that is not printed any more. An application whose land fits two units with a uid SHALL stand in a unit of its own that is
marked for a person. Without a uid of a pending unit in the ledger, the groups and the file SHALL be the same as without a ledger.

#### Scenario: A pending unit

- **WHEN** three applications for 雙連段一小段3 fit no project
- **THEN** one pending unit lists the three `application_id`s, and it has no uid when the ledger holds none for them

#### Scenario: The other spelling of the city

- **WHEN** two names for 仁愛段四小段114 differ in 台北市 and 臺北市
- **THEN** both applications are in one pending unit, and each entry keeps the printed name

#### Scenario: A pending unit with a uid

- **WHEN** the ledger holds the three applications under one uid, and the city prints a fourth one for the same land
- **THEN** one pending unit lists the four, with that uid

#### Scenario: Land that fits two units with a uid

- **WHEN** a person split a unit into two uids of the same land, and the city prints a new application for it
- **THEN** the new application stands in a unit of its own, marked for a person, and the two units stay as they are

### Requirement: Hold every application once with its placement

The dataset SHALL hold one entry for each application of the reading: `application_id`, `case_id`, case name, status, district, place and applicant as printed, a mark for the ones under review, the
placement with its evidence, and flags. It SHALL hold the ended applications too. Meeting labels SHALL be left out, and their number SHALL be stated. An assignment in the identity
ledger SHALL decide before the rule, and SHALL be shown beside the rule when the two disagree. It SHALL NOT decide when the reading prints two case names for the application, or a name that does not state the land of the name in the ledger: the entry SHALL then be one for a person,
with the uid and the case name of the ledger beside it, and SHALL have no `project_uid`. 
A uid that stands on no project of the payload SHALL NOT decide the place of an application: the land rule SHALL place it, and the entry SHALL keep the uid. A uid that stands on two or more projects SHALL decide only when the land rule names one of them; otherwise the entry SHALL be one for a person with these projects. When the land rule places an application in a project of another uid, the
entry SHALL state both, and the output of the build SHALL name it as a merge that is due. No entry SHALL state a placement in a unit without a project.

An application with two case names SHALL hold both rows as printed, and SHALL have no application date.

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

#### Scenario: A uid without an approval

- **WHEN** the ledger holds three applications of a unit that no gazette has approved
- **THEN** the three are pending, in one pending unit with that uid

#### Scenario: The gazette approved the unit and the ledger does not know it yet

- **WHEN** a gazette adds a project of the same land, and nobody has appended its approvals
- **THEN** the three applications stand in that project, as they would without an entry

#### Scenario: One uid on two projects

- **WHEN** a gazette parts a unit into two projects of one uid, and an application of that uid fits one of them by its land
- **THEN** it stands in that project; an application that fits neither is one for a person, with both projects
