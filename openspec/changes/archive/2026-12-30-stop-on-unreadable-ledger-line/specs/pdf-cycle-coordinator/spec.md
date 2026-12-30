## ADDED Requirements

### Requirement: The record names a ledger line that stopped the ingest

When the ingest refuses because a line of the correction ledger cannot be read, the coordinator SHALL record the run as refused at the ingest with that exit code, and the reason SHALL hold the message of the ingest with the numbers of the lines. It SHALL run no later step, and the hash SHALL wait for a person as after every other refusal of the ingest.

#### Scenario: The ingest names line 4

- **WHEN** the ingest ends with exit code 8 and its message names line 4 of the ledger
- **THEN** the run is recorded as refused, with the ingest as the failed stage, exit code 8 and a reason that names line 4
- **AND** no later step runs

#### Scenario: The line is repaired

- **WHEN** a person repairs the line and resumes the hash
- **THEN** the cycle starts again at the ingest

#### Scenario: The message is missing

- **WHEN** the ingest ends with exit code 8 and wrote no message
- **THEN** the reason names the step and the exit code, as for every other failed step
