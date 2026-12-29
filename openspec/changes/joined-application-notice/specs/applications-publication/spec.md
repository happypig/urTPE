## ADDED Requirements

### Requirement: State how a person joined an application

The published record of an application that a person joined with a strength SHALL state in one field of its own: the strength, whether the printed applicant is an implementer of one of the approvals of the project (same, different, or unknown when the list names none),
the parcel count of the case name when it has one, the parcel counts of the project, and whether the case number is later than the first number of the project. The field SHALL NOT be the one that names a doubt for a person, because here a person has decided. It SHALL
hold no name of an applicant. A joined case that stands in no project of the payload SHALL NOT have the field.

#### Scenario: A withdrawn outline of a larger unit

- **WHEN** a case with 42 parcels and no printed applicant is joined to a project with 34 and 35 parcels
- **THEN** its record states the strength, 42 beside 34 and 35, and that the applicant is unknown
- **AND** it does not wait for a person

#### Scenario: An implementer of an earlier approval

- **WHEN** the applicant of a joined case is the implementer of the first approval of the project and not of the latest one
- **THEN** the record says that the applicant is the same

#### Scenario: No joined case

- **WHEN** no entry of the ledger states a strength
- **THEN** the published file is the same as before this change, byte by byte
