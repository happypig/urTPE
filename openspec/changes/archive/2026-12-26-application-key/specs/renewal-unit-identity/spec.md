## RENAMED Requirements

- FROM: `### Requirement: Name an application by its case id and its case name`
- TO: `### Requirement: Name an application by its case id and its district`

## MODIFIED Requirements

### Requirement: Name an application by its case id and its district

The system SHALL give each application of the district pages an `application_id` that depends on its `case_id` and on the district of the page that prints it only, and
SHALL keep the `case_id` as printed, filled to eight digits, as a separate field. The case name SHALL NOT be a part of the `application_id`, and a district SHALL NOT be taken from the case name.
The published fields of the row SHALL be kept as printed.

#### Scenario: One id is printed for two cases

- **WHEN** `11509011` is printed for 大同段一小段393地號等19筆 and for 敦化段二小段449-12地號28筆
- **THEN** there are two applications with two `application_id` values and the same `case_id`

#### Scenario: One case is filed twice

- **WHEN** the same case name is printed under `11409051` and `11501031`
- **THEN** there are two applications

#### Scenario: Two parts of one unit

- **WHEN** `11509014` and `11509015` are printed for 寶清段二小段353-2地號等21筆, and the two names differ only in `(A基地)` and `(B基地)`
- **THEN** there are two applications

#### Scenario: The status changes

- **WHEN** a later reading prints another status, place or applicant for the same id and district
- **THEN** the `application_id` is the same

#### Scenario: The city corrects a case name

- **WHEN** a later reading prints another case name for the same id and district
- **THEN** the `application_id` is the same

#### Scenario: A case name without a district

- **WHEN** the page of 中正區 prints `08911041` for 公館地區都市更新案
- **THEN** the application is named by `08911041` and 中正區

### Requirement: Flag a case id that names two cases

The system SHALL flag every application whose `case_id` is also printed in another district, and the flag SHALL hold the other names.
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

The identity ledger SHALL accept an application, named by its `case_id` and its district, as a member of a unit, under the same rules as an
approval. Each entry SHALL also hold the case name as evidence; the name SHALL NOT be a part of the comparison. A unit SHALL be able to hold several applications. A shared `case_id` SHALL NOT assign an application to a unit.

#### Scenario: Two applications of one unit

- **WHEN** a person assigns the A基地 and the B基地 application to the uid of 寶清353-2
- **THEN** both resolve to that uid, beside the approvals of the unit

#### Scenario: The other side of a conflict

- **WHEN** the 松山區 application of `11509011` has a uid
- **THEN** the 大同區 application of `11509011` has none

#### Scenario: A name that is not in its normal form

- **WHEN** an entry names an application with white space in the case name or with a `case_id` that is not eight digits
- **THEN** the append is refused

#### Scenario: An entry without its evidence

- **WHEN** an entry names an application without a case name, or with a district that is none of the 12
- **THEN** the append is refused

#### Scenario: One application in two units

- **WHEN** an application has a uid, and an entry assigns the same `case_id` and district under another case name to a second uid
- **THEN** the append is refused

### Requirement: Report an application that is not printed any more

The system SHALL name every application of the ledger whose `case_id` no row of a reading prints in its district, with its uid and with the case names that the reading prints
under the same `case_id`. It SHALL also name every other application of the reading that has the exact same case name, by its `case_id` and its district, with its uid if it has
one. It SHALL NOT move the uid to one of them.

#### Scenario: The city changes a case name

- **WHEN** an assigned application is printed with a changed case name under the same `case_id` in the same district
- **THEN** it is not reported as an application that is not printed any more

#### Scenario: The city corrects a number that it printed for two cases

- **WHEN** the 敦化449-12 application of `11509011` has a uid, and a later reading prints that exact name under `11510011` and only the 大同393 case under `11509011`
- **THEN** the application is reported with its uid, and the report says that the exact name now stands under `11510011`, which has no uid
- **AND** the name of the 大同393 case is reported as what `11509011` names now

#### Scenario: The city moves a case to another district

- **WHEN** an assigned application of 大安區 is printed with the same `case_id` and name on the page of 信義區 only
- **THEN** the application is reported with its uid, and the report says that the exact name now stands under that `case_id` in 信義區, which has no uid

### Requirement: Place an application by its land

The system SHALL place an application in a renewal unit when its case name names the same district and section as exactly one emitted project, and either
that project's land core or one of its parcels by the full parcel number, together with a parcel count that the project declared. The number before a hyphen SHALL NOT stand
for a full parcel number, and a parcel that the name states in another section SHALL NOT count.

The system SHALL NOT place an application by its `case_id` or its applicant. It SHALL leave to a person, with the reason: an application that fits
two or more projects; one that fits a project and whose `case_id` is printed for two cases; one whose `case_id` is printed with two case names in its own district; one that shares only the number before the hyphen with a project; one that a project
holds as a case and whose name does not fit that project; and one without a land core. Every other application SHALL be pending.

#### Scenario: A neighbour with the same number before the hyphen

- **WHEN** `11511010` names 文德段二小段232, one project has parcel 232 and another has parcel 232-4, both with 4 parcels
- **THEN** it is placed in the project with parcel 232

#### Scenario: Only the number before the hyphen fits

- **WHEN** a name states parcel 57 and the only project of the section that it resembles has parcel 57-2 and the same count
- **THEN** it is not placed, and it is listed for a person with that project

#### Scenario: Two units own the parcel

- **WHEN** an application names 福和段一小段10-1, and the projects 福和10-1 and 福和165 both own parcel 10-1 with the declared count
- **THEN** it is listed for a person with both projects

#### Scenario: A number that is printed for two cases

- **WHEN** `11510016` is printed for a 信義區 case and a 大安區 case, and a 大安區 project holds that number
- **THEN** the 大安區 application is listed for a person with that project
- **AND** the 信義區 application is pending

#### Scenario: A parcel count is no parcel

- **WHEN** `11510012` names 228-5地號等21筆, and a project of the section has a parcel 21 and 21 parcels
- **THEN** it is pending

#### Scenario: The name starts in another section

- **WHEN** a project has parcels in a second section, and an application names a parcel of that second section only
- **THEN** it is not placed in that project

#### Scenario: Two names in one district

- **WHEN** the page of 內湖區 prints `11511010` for 文德段二小段232 and for land that fits no project
- **THEN** the application is listed for a person with the project of 文德232, and it is not placed

## ADDED Requirements

### Requirement: Flag two case names under one number and one district

When a reading prints two different case names under one `case_id` and one district, the system SHALL hold them as one application that keeps every row, SHALL flag it, and SHALL leave it to a person. Neither the placement rule nor
an entry of the identity ledger SHALL give it a unit, and no draft SHALL hold it. White space and the width of a character SHALL NOT make a different name. It SHALL be under review when one of its rows is. The other applications of the reading SHALL be used as before.

#### Scenario: Two names in one district

- **WHEN** the page of 大安區 prints `10900001` for two different cases
- **THEN** there is one application, it is flagged, and it holds both rows as printed
- **AND** it is listed for a person, and every other application is placed as before

#### Scenario: The ledger holds the number

- **WHEN** the ledger assigns that `case_id` and district to a unit
- **THEN** the application has no uid in the dataset, and its entry shows the uid and the name of the ledger

#### Scenario: The names differ in a space

- **WHEN** two rows of one `case_id` and one district differ only in white space or in the width of a character
- **THEN** the application is not flagged

#### Scenario: A meeting label beside a case

- **WHEN** one `case_id` is printed in one district for `516次審議會` and for a case
- **THEN** the application is flagged and is not left out as a meeting label

### Requirement: Keep the uid of an application while its name states the same land

When the printed case name of an application differs from the one in its latest standing entry of the ledger, the application SHALL keep its uid only when both names state the same land by the land-core rule. White space and the width of a
character SHALL NOT count as a difference. In every other case the system SHALL leave the application to a person, SHALL show the uid and the case name of the ledger, and SHALL NOT give the application a uid. A draft SHALL list it for a person and SHALL NOT hold
it.

A person SHALL be able to draft an entry that assigns such an application to the same unit under its new name. That entry SHALL have no reason, and an append SHALL refuse it until a reason is written. After the append the new name SHALL be the one that is compared.

#### Scenario: A new stage of the same land

- **WHEN** the ledger holds an application as 擬訂…文德段二小段232地號等4筆…事業計畫案, and the page prints 變更…文德段二小段232地號等5筆…權利變換計畫案 for it
- **THEN** the application keeps its uid

#### Scenario: The city uses a number again

- **WHEN** an application has a uid, and the page prints a case of another section under the same `case_id` in the same district
- **THEN** the application is listed for a person with the uid and the name of the ledger, and it has no uid in the dataset

#### Scenario: Another first parcel

- **WHEN** the name in the ledger states parcel 232 and the printed name states parcel 232-4
- **THEN** the application is listed for a person

#### Scenario: A name without a land core changes

- **WHEN** the name in the ledger or the printed name has no land core, and the two names differ
- **THEN** the application is listed for a person

#### Scenario: A person confirms the case

- **WHEN** a person drafts that application for the project of its uid, writes the reason and appends the entry
- **THEN** the application has its uid again, and the older entry is still in the file

### Requirement: Read an entry that names an application without its district

The reader SHALL accept a member that holds a `case_id` and a case name and no district, and SHALL take the one district that the case name states. When the case name states none or more than one, the reader SHALL stop and name the line. It SHALL NOT change the
line. Every entry that the system writes SHALL hold the district in a field of its own.

#### Scenario: The entries of 2026-12-24

- **WHEN** the ledger holds an entry of the old form for `11509011` and 敦化段二小段449-12 of 松山區
- **THEN** the 松山區 application of `11509011` has the uid of that entry, also after the city corrects the name on the same land
- **AND** the file is byte-identical after the read

#### Scenario: Old and new entries in one file

- **WHEN** an entry with a district is appended to a ledger of old entries
- **THEN** all of them are read, and only the new line holds a district

#### Scenario: An old entry without a clear district

- **WHEN** an entry of the old form names 公館地區都市更新案
- **THEN** the reader stops and names the line number
