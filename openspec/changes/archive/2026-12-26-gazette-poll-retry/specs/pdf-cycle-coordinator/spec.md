## ADDED Requirements

### Requirement: A cycle that stops at the gazette poll says how often the poll asked

When the poll of the gazette page fails and the cycle stops there, the record of the run SHALL name the cause that the poll gave and the number of tries that the poll made. The coordinator SHALL start the poll once in a run. The tries belong to the poll, and the coordinator SHALL NOT start it again after a failure.

When the poll did not end in time, gave an answer that the coordinator cannot read, or did not say how often it asked, the record SHALL NOT state a number of tries.

#### Scenario: The poll failed every try

- **WHEN** the poll of the gazette page exits non-zero and says that it made three tries
- **THEN** the cycle stops with that poll as the failed stage
- **AND** the reason in the record holds the number three and the cause
- **AND** the poll was started once

#### Scenario: A poll that was ended

- **WHEN** the coordinator ends the poll of the gazette page at its time limit
- **THEN** the reason says that the poll timed out, and it states no number of tries
