## ADDED Requirements

### Requirement: Place an application by its land

The system SHALL place an application in a renewal unit when its case name names the same district and section as exactly one emitted project, and either
that project's land core or one of its parcels by the full parcel number, together with a parcel count that the project declared. The number before a hyphen SHALL NOT stand
for a full parcel number, and a parcel that the name states in another section SHALL NOT count.

The system SHALL NOT place an application by its `case_id` or its applicant. It SHALL leave to a person, with the reason: an application that fits
two or more projects; one that fits a project and whose `case_id` is printed for two cases; one that shares only the number before the hyphen with a project; one that a project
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

### Requirement: Group pending applications by land core

The system SHALL group the pending applications whose land cores fit by the unit rule into one pending unit, also when the applicant or the parcel count differs. It SHALL mark each
change of the applicant between two filings, with both names as printed. When two different applicants have an application under review at the
same time in one pending unit, the unit SHALL be listed for a person. The number of a filing SHALL be used for the order of the filings only.

#### Scenario: A new applicant files for the same land

- **WHEN** 大陸建設 withdrew an application for 雙連段一小段3 and 皇翔建設 files one later
- **THEN** both are in one pending unit, and the change of the applicant is marked

#### Scenario: Two applicants at once

- **WHEN** two applications for one land core are under review and name two applicants
- **THEN** the pending unit is listed for a person

#### Scenario: Different land of one applicant

- **WHEN** 聖得福建設開發 has three applications under review for the parcels 521, 546-6 and 570 of one section
- **THEN** there are three pending units, and no pair of them is reported as possibly the same

### Requirement: Report a possible same unit

The system SHALL report two pending units of one section as possibly the same when an applicant of the earlier one files the later one, every application of the earlier one was withdrawn,
rejected, expired or revoked, and the later filing is under review. The report SHALL hold the place text of both. The system SHALL NOT join them.

#### Scenario: A rejected case is filed again with another first parcel

- **WHEN** the application for 青年段一小段136 was rejected and the same applicant files one for 136-3 that is under review
- **THEN** the two pending units are reported with both place texts, and they stay two units

#### Scenario: The earlier status is unknown

- **WHEN** an application of the earlier unit has the status 無
- **THEN** the pair is not reported

### Requirement: Compare applicants as evidence only

The system SHALL compare two applicants without regard to the width of a character, white space, 臺 or 台, and the company form, and SHALL keep the printed text. A blank
applicant, or a text which says that none is stated, SHALL be no evidence for or against. An application that is placed or listed for a person SHALL
show whether its applicant is the implementer of the unit's latest approval.

#### Scenario: A blank applicant

- **WHEN** `11508005` prints no applicant
- **THEN** it is placed by its land, and the comparison of the applicant is stated as unknown

#### Scenario: A printed text with a stray character

- **WHEN** `11505026` prints `德運建設股份有限公司 嗎`
- **THEN** the text is kept as printed

## MODIFIED Requirements

### Requirement: Draft only what the evidence rule decides

The system SHALL draft an assignment for an approval only when the land core of its 案名 fits its own project by the unit rule and its
案名 fits no other project of the district. A parcel of another project SHALL count as a fit only when the 案名 states its full number. Every other approval SHALL be listed for a person with the reason. The draft SHALL write nothing
to the ledger. It SHALL NOT draft a new uid for a project that a lost approval of the ledger can be: one with the same land core, or with the
same section and date.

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
