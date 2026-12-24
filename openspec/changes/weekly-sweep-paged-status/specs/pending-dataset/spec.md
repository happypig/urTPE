## ADDED Requirements

### Requirement: Stop a read that takes too long

The command SHALL stop asking the city when 7 minutes have passed since the first page was asked for, and SHALL then record the run as failed with that cause. A stopped read SHALL keep nothing, and the old files SHALL stay.

#### Scenario: The city answers very slowly

- **WHEN** 7 minutes have passed and pages are still to be read
- **THEN** no further page is asked for, the run is recorded as failed, and its cause names the limit
- **AND** the readings, the change log and the dataset are unchanged
