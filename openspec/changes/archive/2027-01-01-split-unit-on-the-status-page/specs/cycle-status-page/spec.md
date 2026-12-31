## ADDED Requirements

### Requirement: The page names a known unit that the payload splits or joins

Each time the page is generated, the generator SHALL compare the emitted payload with the identity ledger. When one uid stands on two or more projects, the page SHALL show a warning that names the uid and each of these projects. When one project holds approvals of two or more uids, the page SHALL show a warning that names the project and each of these uids. A merged uid SHALL count as the uid that survives. The warning is separate from the other warnings of the page and stands in the part of the PDF cycle.

A uid that stands on no project, and a project without a uid, SHALL NOT be named as a split or a join.

When the comparison finds neither, the page SHALL say so without a warning, with the number of compared projects and the time of the payload. When the identity ledger cannot be read, the page SHALL show a warning with the reason. When there is no ledger, or the payload cannot be read, the page SHALL say that nothing was compared, and never that no unit is split. In each of these cases the rest of the page SHALL render completely.

The generator SHALL NOT write the payload or the identity ledger, and SHALL NOT send a request.

#### Scenario: An ingest parted a known unit

- **WHEN** the approvals of one uid stand in two projects of the payload
- **THEN** the page shows a warning that names the uid and both projects

#### Scenario: One project holds two units

- **WHEN** one project of the payload holds approvals of two uids
- **THEN** the page shows a warning that names the project and both uids

#### Scenario: The operator merged the two uids

- **WHEN** one project holds approvals of two uids, and an entry merged one into the other
- **THEN** the page shows no warning about this project

#### Scenario: Units under review have a uid

- **WHEN** the ledger holds uids that only applications have, and no project holds one of them
- **THEN** the page does not name them and shows no warning for them

#### Scenario: Nothing is split

- **WHEN** no uid stands on two projects and no project holds two uids
- **THEN** the page says how many projects were compared and the time of the payload, without a warning

#### Scenario: The identity ledger cannot be read

- **WHEN** a line of the identity ledger is damaged
- **THEN** the page shows a warning with the reason, and it does not say that no unit is split
- **AND** the rest of the page renders completely

#### Scenario: There is nothing to compare

- **WHEN** the identity ledger is missing, or the payload is missing or damaged
- **THEN** the page says that nothing was compared, without a warning
- **AND** the rest of the page renders completely

#### Scenario: Only the page is written

- **WHEN** the page is generated
- **THEN** the payload and the identity ledger are byte-for-byte unchanged, and the only file written is the page

#### Scenario: Names are shown as text

- **WHEN** a project id or the reason holds markup
- **THEN** the page shows it as text and does not interpret it
