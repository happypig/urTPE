## ADDED Requirements

### Requirement: The page shows a failed poll of the 168 list

The page SHALL mark the row of every run whose poll of the 168 list failed, with the outcome of the poll and with its cause when the record holds one, whatever the outcome of the run. The row SHALL keep the style of the run's own outcome. A run that did not poll the list, such as a resumed run or a run that stopped at the gazette page, SHALL NOT be marked.

The page SHALL show the time of the last good poll of the 168 list, in the machine's local time. A good poll that a person started counts. When a run polled the list after that time and the poll failed, the page SHALL show a warning that says since when there is no good poll and how many runs failed. This warning is separate from the other warnings.

The generator SHALL only read the state of the poller. When that state is missing or damaged, the page SHALL use the newest run whose poll was good, and SHALL still render completely.

#### Scenario: A quiet run with a failed 168 poll

- **WHEN** the newest run found nothing new and its poll of the 168 list failed with a cause
- **THEN** the row is shown as quiet and carries the outcome and the cause of the 168 poll
- **AND** the page warns that there is no good poll since the time of the last good one

#### Scenario: A later good poll ends the warning

- **WHEN** a poll of the 168 list is good after three failed ones, in a cycle or started by a person
- **THEN** no 168 warning is shown
- **AND** the three rows keep their mark

#### Scenario: A run that did not ask is not a failed poll

- **WHEN** the newest run stopped at the poll of the gazette page, and the 168 poll of the run before it was good
- **THEN** no row is marked for the 168 list and no 168 warning is shown

#### Scenario: A record without a cause

- **WHEN** a record from before this change reads that the 168 poll failed
- **THEN** its row is marked with the outcome, without a cause

#### Scenario: The state of the poller is damaged

- **WHEN** the state file of the 168 poller is missing or is not valid JSON
- **THEN** the page renders completely, with the time of the newest run whose 168 poll was good
- **AND** the state file is not written

#### Scenario: No good poll is known

- **WHEN** neither the state nor any record names a good poll of the 168 list
- **THEN** the page says so

### Requirement: The page shows a gazette that waits for the city host as waiting

The page SHALL show a run that started no ingest because the city host gave no answer in the style of a transient stop, not as a failure and not as a quiet day, with a label of its own and with the question that had no answer.

#### Scenario: A night without an answer of the city host

- **WHEN** the record of a run says that the city host gave no answer before the ingest
- **THEN** its row is shown as waiting
- **AND** the row says which question had no answer
