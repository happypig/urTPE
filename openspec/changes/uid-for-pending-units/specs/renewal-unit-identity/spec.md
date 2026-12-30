## ADDED Requirements

### Requirement: Draft a uid for each unit under review

On request, the system SHALL draft an entry for each pending unit that has an application under review and no uid. The entry SHALL make a new uid and SHALL hold every application of the unit, the closed ones too. For a unit that has a uid, the entry SHALL assign only the applications that have none. A unit without an application under review and without a uid SHALL get none.
The draft SHALL read a reading of the district pages and the ledger, SHALL write nothing to the ledger, and SHALL NOT change what the other drafts give.

The draft SHALL list a unit for a person, with the reason, and SHALL NOT hold it when one of its numbers is printed for two cases, when two applicants have an application under review at once, when the ledger holds its land for a unit that stands on a project, in a case name or in an approval, when only an approval states it for a unit that the gazette dropped, or when its land fits two units that stand on none. A person SHALL be able to draft one unit by one of its
case numbers, and to state the uid of the unit that it belongs to. Such an entry SHALL have no reason, and an append SHALL refuse it until a reason is written.

#### Scenario: A unit with a closed and an open case

- **WHEN** 福和段二小段60-19 has a withdrawn outline and a plan under review, and neither has a uid
- **THEN** one entry for a new unit holds both applications

#### Scenario: A unit whose cases are all closed

- **WHEN** every application of a pending unit was withdrawn, and it has no uid
- **THEN** no entry holds it

#### Scenario: A new application of a known unit

- **WHEN** a pending unit has a uid, and the city prints one more application for the same land
- **THEN** one entry assigns that application to the uid, and no new uid is made

#### Scenario: The city corrects a number

- **WHEN** the only application of a unit with a uid is not printed any more, and the list prints a new number for the same land
- **THEN** the new number is drafted for the same uid

#### Scenario: A joined case under a new number

- **WHEN** a person joined a case of another parcel count to a project, and the list prints the same land under a new number that fits no project
- **THEN** the unit is listed for a person with the uid of the ledger, and no new uid is drafted

#### Scenario: Land that only an older approval states

- **WHEN** a gazette gave a project another name and other parcels, and the list prints a case for the land of its first approval, which no project holds any more
- **THEN** the unit of that case is listed for a person with the uid of the project, and no new uid is drafted

#### Scenario: The gazette dropped the project

- **WHEN** a uid holds approvals only, the gazette does not print them any more, and a case for the same land is under review
- **THEN** its unit is listed for a person with that uid, and a person can draft the case for it

#### Scenario: A number of two cases

- **WHEN** the number of an application is printed for a case of another district too
- **THEN** its unit is listed for a person, and a person can draft it by hand

### Requirement: Draft a merge of a unit without a project

A person SHALL be able to draft the merge of a unit that stands on no project into the unit of a project, or into another unit that stands on none. The entry SHALL have no reason, and an append SHALL refuse it until a reason is written. The draft SHALL be refused when the ledger does not know the uid, when it was merged away, or when it stands on another project. A draft of the applications of a project SHALL
name each application whose uid waits for such a merge.

#### Scenario: The gazette widens a project

- **WHEN** a project has a uid, and after a new gazette the land of a unit with its own uid fits it
- **THEN** the draft of the applications names the case and both uids, and a person can draft the merge

#### Scenario: A uid of another project

- **WHEN** a person states the uid of another emitted project
- **THEN** the draft is refused and names that project

## MODIFIED Requirements

### Requirement: Draft only what the evidence rule decides

The system SHALL draft an assignment for an approval only when the land core of its 案名 fits its own project by the unit rule and its
案名 fits no other project of the district. A parcel of another project SHALL count as a fit only when the 案名 states its full number. The parcels of a project SHALL be the ones that "Place an application by its land" names. Every other approval SHALL be listed for a person with the reason. The draft SHALL write nothing
to the ledger. It SHALL NOT draft a new uid for a project that a lost approval of the ledger can be: one with the same land core, or with the
same section and date.

It SHALL also compare a project without a uid with the units of the ledger that stand on no project, by the case names of their applications. When exactly one of them fits the project by the land core and fits no other project, the draft SHALL assign the approvals to its uid. When two of them fit, when one fits by one of its parcels only or fits two
projects, or when it has approvals that no record matches, the project SHALL be listed for a person with the uid or uids. The draft SHALL NOT make a new uid in any of these cases, also when a person drafts the project by hand without stating the uid.

The draft SHALL accept a list of projects and SHALL then hold entries and approvals for a person of these projects only. It SHALL still compare them with every project. A name that is
no emitted project SHALL be refused.

#### Scenario: An approval that fits one project

- **WHEN** a project has no uid, its approvals fit it by land core and fit no other project, and no unit of the ledger without a project states its land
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

- **WHEN** 萬隆519 and 萬隆623 are two projects, as in the payload `46d58b4`, a person drafts 萬隆623 only, and its approvals of 2017 and 2022 also fit 萬隆519
- **THEN** no other project has an entry, and those approvals are listed for a person with 萬隆519

#### Scenario: A neighbour had the parcel in an earlier approval

- **WHEN** the approvals of 福和10-1 state parcel 10-1 and 26 parcels, and 福和165 had both in 2007 and not in its latest approval
- **THEN** the neighbour makes no doubt, and the approvals are drafted

#### Scenario: A mistyped project

- **WHEN** a person names a project that is not emitted
- **THEN** the draft is refused

#### Scenario: The gazette approves a unit that has a uid

- **WHEN** the ledger holds three applications for 福和段二小段60-19 under one uid, and a gazette adds a project of the same land core
- **THEN** the approvals are drafted for that uid, and no new uid is made

#### Scenario: Two units with a uid fit one project

- **WHEN** the ledger holds 振興段四小段166-2 and 168-3 as two units without a project, and a gazette adds the project that holds both parcels
- **THEN** the project is listed for a person with both uids, and no entry holds its approvals

#### Scenario: A person drafts such a project by hand

- **WHEN** a person drafts that project by its name and states no uid
- **THEN** the draft is refused and names the uids; with one of them stated, the approvals are drafted for it
