## MODIFIED Requirements

### Requirement: Draft only what the evidence rule decides

The system SHALL draft an assignment for an approval only when the land core of its 案名 fits its own project by the unit rule and its
案名 fits no other project of the district. A parcel of another project SHALL count as a fit only when the 案名 states its full number. The parcels of a project SHALL be the ones that "Place an application by its land" names. Every other approval SHALL be listed for a person with the reason. The draft SHALL write nothing
to the ledger. It SHALL NOT draft a new uid for a project that a lost approval of the ledger can be: one with the same land core, or with the
same section and date.

The draft SHALL accept a list of projects and SHALL then hold entries and approvals for a person of these projects only. It SHALL still compare them with every project. A name that is
no emitted project SHALL be refused.

#### Scenario: An approval that fits one project

- **WHEN** a project has no uid and its approvals fit it by land core and fit no other project
- **THEN** one entry for a new unit is drafted with those approvals and the evidence `land_core`

#### Scenario: A new approval of a known unit

- **WHEN** a project has one uid and a new gazette adds an approval that fits it by land core only
- **THEN** an assignment of that approval to the existing uid is drafted

#### Scenario: An approval that fits two projects

- **WHEN** the 案名 of an approval also fits a second project
- **THEN** it is listed for a person with both projects, and no entry holds it

#### Scenario: A neighbour with the same number before the hyphen

- **WHEN** the 案名 of an approval names parcel 232, and a neighbour of the section owns 232-4 and declares the same count
- **THEN** the neighbour makes no doubt, and the approval is drafted

#### Scenario: The key of a known unit changed

- **WHEN** an approval of the ledger matches no record, and a project with no uid has a record of the same section and date
- **THEN** the project is listed for a person with the uid it can be, and no new uid is drafted

#### Scenario: Named units only

- **WHEN** 萬隆519 and 萬隆623 are two projects, as in the payload of 2026-12-17, a person drafts 萬隆623 only, and its approvals of 2017 and 2022 also fit 萬隆519
- **THEN** no other project has an entry, and those approvals are listed for a person with 萬隆519

#### Scenario: A neighbour had the parcel in an earlier approval

- **WHEN** the approvals of 福和10-1 state parcel 10-1 and 26 parcels, and 福和165 had both in 2007 and not in its latest approval
- **THEN** the neighbour makes no doubt, and the approvals are drafted

#### Scenario: A mistyped project

- **WHEN** a person names a project that is not emitted
- **THEN** the draft is refused

### Requirement: Place an application by its land

The system SHALL place an application in a renewal unit when its case name names the same district and section as exactly one emitted project, and either
that project's land core or one of its parcels by the full parcel number, together with a parcel count that the project declared. The number before a hyphen SHALL NOT stand
for a full parcel number, and a parcel that the name states in another section SHALL NOT count.

The parcels of a project SHALL be the unit's own parcels as `taipei-case-discovery` lists them: the parcels of its latest approval, the former parcels that the 案名 of that approval
states, and the first parcel of each earlier approval. Any other parcel of an earlier approval SHALL NOT count, because it can belong to a neighbour today. The counts SHALL be the counts of all
approvals.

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

- **WHEN** 萬隆519 and 萬隆623 are two projects, as in the payload of 2026-12-17, and an application names 萬隆段二小段519地號等23筆, which is a parcel of the first and the `(原519地號等23筆)` of the latest 案名 of the second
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

#### Scenario: A neighbour had the parcel in an earlier approval

- **WHEN** `10212172` names 福和段一小段10-1地號等26筆, and 福和165 had the parcel 10-1 and the count 26 in 2007, and its latest approval does not hold the parcel
- **THEN** it is placed in 福和10-1

#### Scenario: The first parcel of an earlier approval

- **WHEN** a unit began at another parcel in an earlier approval, and an application names that parcel with a count of the unit
- **THEN** it is placed in that unit
