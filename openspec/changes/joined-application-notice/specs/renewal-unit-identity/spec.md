## MODIFIED Requirements

### Requirement: Draft the applications of a unit

When a reading of the district pages is given, the system SHALL draft the applications of each drafted unit in an entry of their own, apart from its approvals. It SHALL draft an application only when it is placed in the unit by its land core. It SHALL list for a
person, with the applicant and the implementer of the unit's latest approval: every application that the placement leaves to a person and that fits the unit; one that fits by a
parcel only; one whose exact name a project holds under another `case_id` while its own is not held; and every application of a unit that has no single uid. It SHALL
NOT draft a pending application by itself.

A person SHALL be able to draft one such application for a unit that has a uid. A person SHALL also be able to draft one that the placement leaves outside, as "Join an application that declares another parcel count" says. That entry SHALL have no reason, and an append SHALL refuse it until a reason is written.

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

## ADDED Requirements

### Requirement: Join an application that declares another parcel count

A person SHALL be able to draft an application for a project that has a uid, when the case is printed in the district of the project and its name states, in the section of the project, the full number of a parcel that one of the approvals holds. The person SHALL state one of three strengths: `parcels_most` (most of
the asked parcels, and a similar count), `parcels_part` (some of them, and another count) or `parcel_named` (only the parcel of the case name). The strength SHALL be the evidence of the entry. One entry SHALL hold one application, and it SHALL have no reason, as any entry that a person drafts.

The draft SHALL be refused, and SHALL name the cause, when the name states no such parcel; when the land rule takes the case by itself, for this project or for another one; when the name declares a parcel count that an approval of the project declared; when the number is printed with two case names in the district; and when the application has a uid. When the parcel is also one of another project, the
command SHALL say so. The land rule itself SHALL NOT change: without an entry the application stays outside.

When the city prints a joined case with a name of other land and a person confirms it for the same unit, the new entry SHALL keep the strength, unless the person states another one or the new name fits the project by the land rule.

#### Scenario: The outline of a larger unit

- **WHEN** a person drafts `10202232` (振興段四小段168-3, 42 parcels) for 振興166-2, whose approvals all hold 168-3 and declare 34 and 35, with the strength `parcels_most`
- **THEN** one entry assigns the application to the uid of the project with that evidence and without a reason

#### Scenario: No strength is stated

- **WHEN** a person drafts the same case without a strength
- **THEN** the draft is refused as before, and the message names the option

#### Scenario: A parcel that the latest approval lost

- **WHEN** the case names a parcel that only an earlier approval of the project holds
- **THEN** the draft is made

#### Scenario: A mistyped project

- **WHEN** a person drafts a case for a project of the same section that has no such parcel
- **THEN** the draft is refused

#### Scenario: Only the number before the hyphen

- **WHEN** the case names parcel 232, and the approvals hold 232-4 and not 232
- **THEN** the draft is refused

#### Scenario: One number in two districts

- **WHEN** a number is printed for two cases in two districts, and only one of them names a parcel of the project
- **THEN** the entry holds the application of the district of the project

#### Scenario: The rule places the case

- **WHEN** a person states a strength for a case that the land rule places in that project or in another one
- **THEN** the draft is refused and names the project

#### Scenario: The case declares a count of the project

- **WHEN** the rule leaves a case to a person because its name has no land core, and the name declares a parcel count of an approval of the project
- **THEN** the draft with a strength is refused

#### Scenario: The city corrects the name of a joined case

- **WHEN** a joined case is printed with other land, and a person drafts it again for the same project without a strength
- **THEN** the new entry has the strength of the old one

#### Scenario: The corrected name fits by itself

- **WHEN** a joined case is printed with the first parcel and a parcel count of the project, and a person drafts it again
- **THEN** the new entry has no strength
