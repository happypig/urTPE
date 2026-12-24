## ADDED Requirements

### Requirement: Draft the applications of a unit

When a reading of the district pages is given, the system SHALL draft the applications of each drafted unit in an entry of their own, apart from its approvals. It SHALL draft an application only when it is placed in the unit by its land core. It SHALL list for a
person, with the applicant and the implementer of the unit's latest approval: every application that the placement leaves to a person and that fits the unit; one that fits by a
parcel only; one whose exact name a project holds under another `case_id` while its own is not held; and every application of a unit that has no single uid. It SHALL
NOT draft a pending application.

A person SHALL be able to draft one such application for a unit that has a uid. That entry SHALL have no reason, and an append SHALL refuse it until a reason is written.

#### Scenario: The applications of a new unit

- **WHEN** a unit without a uid is drafted with a reading that prints three applications for its land core
- **THEN** one entry makes the unit with its approvals, and a second one assigns the three applications to the same uid

#### Scenario: A number that is printed for two cases

- **WHEN** the reading prints `11509011` for the 敦化449-12 case and for another case
- **THEN** the 敦化449-12 application is listed for a person with its applicant, and no entry holds it

#### Scenario: The name stands under a second number

- **WHEN** a project holds the exact name of `11505026` under `11510009` and does not hold `11505026`
- **THEN** `11505026` is listed for a person with `11510009`, and `11510009` is drafted

#### Scenario: A person decides

- **WHEN** a person drafts `11509011` for 敦化449-12, which has a uid
- **THEN** the entry assigns that application to the uid without a reason, and the append refuses it as it is

## MODIFIED Requirements

### Requirement: Draft only what the evidence rule decides

The system SHALL draft an assignment for an approval only when the land core of its 案名 fits its own project by the unit rule and its
案名 fits no other project of the district. A parcel of another project SHALL count as a fit only when the 案名 states its full number. Every other approval SHALL be listed for a person with the reason. The draft SHALL write nothing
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

- **WHEN** a person drafts 福和段一小段10-1 only, and its approvals also fit 福和165, which is not named
- **THEN** no other project has an entry, and those approvals are listed for a person with 福和165

#### Scenario: A mistyped project

- **WHEN** a person names a project that is not emitted
- **THEN** the draft is refused
