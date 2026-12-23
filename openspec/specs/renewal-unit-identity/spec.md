# renewal-unit-identity Specification

## Purpose
Gives each renewal unit one durable identity (`project_uid`) that survives a changed `project_id`, a new gazette and a corrected
decision, so that approvals and applications can point to the same unit.
## Requirements
### Requirement: Name a renewal unit by a durable uid

The system SHALL identify a renewal unit by a `project_uid` that is made once and recorded. The uid SHALL be opaque: it SHALL NOT be
derived from `project_id`, `case_id`, 編號 or a parcel, and a uid that was made SHALL NOT be used for another unit, also after the
entry that made it is withdrawn.

#### Scenario: The project id moves

- **WHEN** an approval of a unit was assigned to a uid, and a later gazette adds an approval that changes the unit's `project_id`
- **THEN** the project is reported with the same uid

#### Scenario: A uid is mistyped

- **WHEN** a person appends an assignment to a uid that no entry made, and does not state that the unit is new
- **THEN** the append is refused and the ledger is unchanged

#### Scenario: A withdrawn uid

- **WHEN** the entry that made a uid is withdrawn, and a later entry states the same uid for a new unit
- **THEN** the append is refused

### Requirement: Record identity in an append-only ledger

The system SHALL keep identity decisions in an append-only file that is separate from the correction ledger and outside the
repository, with an override for its location. Each entry SHALL carry its own id, the action, the uid, the approvals, the evidence, the
reason, the author and the time. An entry without an author or a reason SHALL be refused. A mistake SHALL be corrected by an
entry that supersedes or withdraws the wrong one; no line SHALL be rewritten.

A set of entries SHALL be appended as a whole or not at all, after the complete ledger was checked with them.

#### Scenario: A wrong assignment is corrected

- **WHEN** a person appends an entry that supersedes an assignment and names other approvals
- **THEN** only the approvals of the new entry point to the uid
- **AND** the superseded entry is still in the file

#### Scenario: One entry of a set is wrong

- **WHEN** a person appends ten entries and one of them assigns an approval that already has another uid
- **THEN** none of the ten is written and the refused entry is named

#### Scenario: A line cannot be read

- **WHEN** the ledger holds a line that is not a valid entry
- **THEN** the reader stops and names the line number, and no unit is reported as new

#### Scenario: No ledger exists

- **WHEN** the report is made and the ledger file does not exist
- **THEN** every project is reported as having no uid
- **AND** no file and no folder is made

### Requirement: Match an approval by land core and approval date

The system SHALL name an approval in the ledger by the land core of its 案名 and its approval date. When the 案名 has no land core, the
地號 cell SHALL take its place. 編號, `project_id` and `case_id` SHALL NOT be part of the name.

#### Scenario: The city prints a cut 地號 cell in full

- **WHEN** an approval was assigned while its 地號 cell was cut, and a later gazette prints the whole cell under the same 案名 and date
- **THEN** the approval still has its uid

#### Scenario: The 編號 shifts

- **WHEN** a new gazette puts five approvals before an assigned one
- **THEN** the approval still has its uid

### Requirement: Merge and split units

The ledger SHALL accept an entry that merges one unit into another, and an entry that splits named approvals of a unit into a new unit.
After a merge, every approval of the merged unit SHALL resolve to the surviving uid. A merge that would lead back to its own unit, a split
of an approval that the unit does not hold, and an assignment to a merged uid SHALL be refused.

#### Scenario: Two uids are one unit

- **WHEN** a person merges unit A into unit B
- **THEN** the approvals of A and of B resolve to B

#### Scenario: A merge was wrong

- **WHEN** a person withdraws the merge of A into B
- **THEN** the approvals of A resolve to A again

#### Scenario: A split

- **WHEN** a person splits one of three approvals of a unit into a new unit
- **THEN** that approval resolves to the new uid and the other two keep theirs

#### Scenario: A circle of merges

- **WHEN** A is merged into B, and a person merges B into A
- **THEN** the append is refused

### Requirement: Report how the ledger and the projects agree

The system SHALL compare the ledger with the emitted projects without a change to either, and SHALL name: the projects whose
approvals all have one uid; those with one uid and further approvals without one; those with no uid; those with two or more uids;
the uids that are on two or more projects; and the ledger approvals that no emitted record matches. It SHALL NOT choose between two uids.

#### Scenario: A project holds two uids

- **WHEN** the approvals of one project point to two uids
- **THEN** the project is reported with both, and no entry is drafted for it

#### Scenario: The merge parts a unit

- **WHEN** approvals with one uid are in two projects
- **THEN** the uid is reported with both projects

#### Scenario: An approval disappears

- **WHEN** an approval of the ledger matches no emitted record
- **THEN** it is reported by its land core and date with its uid

### Requirement: Draft only what the evidence rule decides

The system SHALL draft an assignment for an approval only when the land core of its 案名 fits its own project by the unit rule and its
案名 fits no other project of the district. Every other approval SHALL be listed for a person with the reason. The draft SHALL write nothing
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

#### Scenario: The key of a known unit changed

- **WHEN** an approval of the ledger matches no record, and a project with no uid has a record of the same section and date
- **THEN** the project is listed for a person with the uid it can be, and no new uid is drafted

