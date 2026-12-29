## ADDED Requirements

### Requirement: The page follows the order of the schedule and shows 10 records at a time

The page SHALL show its sections in the order in which the jobs run: the PDF cycle with its search for new cases, the pending lane, the national-portal sweep, and then the age of the caches. Each table of runs SHALL hold at most the newest 60 runs. When a table of runs or the review list holds more than 10
records, the opened page SHALL show 10 at a time, newest first for the runs, with controls for the previous and the next page, the number of the page and the number of records. Each table SHALL have pages of its own. The file SHALL hold every listed record, so that all of them are visible when no script runs.

#### Scenario: The order of the sections

- **WHEN** the page is generated
- **THEN** the cycle comes first, then the search for new cases, the pending lane, the sweep and the cache age

#### Scenario: A table with 34 records

- **WHEN** the cycle record holds 34 runs and the page is opened
- **THEN** the newest 10 are visible, and the controls say page 1 of 4
- **AND** the next page shows the following 10, and the other tables do not move

#### Scenario: A short table

- **WHEN** a table holds 10 records or fewer
- **THEN** all are visible and the table has no controls

## MODIFIED Requirements

### Requirement: The page shows the recent nightly sweep runs from the sweep record

The page SHALL also list the most recent runs of the national-portal sweep, newest first and at most 60, read from the sweep's own record. For each run it SHALL show the start time, the finish time when there is one, the status word, the number of projects updated, the rebuild result, the publication result, and the publisher's exit code when the publication failed. A run whose publication failed, or whose rebuild failed, SHALL be visibly different from a run that finished or found nothing to do. A run that found the lock held SHALL be shown as waiting, not as a failure. A run that updated no project SHALL be shown as quiet. A record written before the publication field existed SHALL be shown without a failure mark.

#### Scenario: A failed publication is easy to see

- **WHEN** the newest sweep record reads publication failed with exit code 2
- **THEN** that night is shown as stopped, with the publication result and the exit code 2

#### Scenario: A failed rebuild is easy to see

- **WHEN** a sweep record reads rebuild failed
- **THEN** that night is shown as stopped

#### Scenario: A productive published night is shown as finished

- **WHEN** a sweep record reads 13 projects updated, rebuild ok and publication published
- **THEN** that night is shown as finished with 13 updated

#### Scenario: A night that found nothing is a quiet night

- **WHEN** a sweep record reads no candidates and no project updated
- **THEN** that night is shown as quiet and not as a failure

#### Scenario: A held lock is shown as waiting

- **WHEN** a sweep record reads that another writer held the lock
- **THEN** that night is shown as waiting and not as stopped

#### Scenario: A record from before the publication field is not a failure

- **WHEN** a sweep record has no publication field
- **THEN** that night is shown without a failure mark and with an empty publication cell

#### Scenario: Only the newest 14 nights are listed

- **WHEN** the sweep record holds 70 runs
- **THEN** the page lists the newest 60, newest first, and no older one

### Requirement: The page warns when the sweep has stopped

The page SHALL show a warning when no sweep record is newer than 8 days (192 hours), because the sweep runs once a week, separate from the warning about the cycle record. The warning SHALL be computed again when the page is opened, because a stopped schedule writes no new page. Sweep times carry no time zone and SHALL be read as the machine's local time.

#### Scenario: The sweep has stopped

- **WHEN** the newest sweep record started more than 8 days ago
- **THEN** the page shows a warning that no sweep has been recorded since that time
- **AND** the warning about the cycle record is unaffected

#### Scenario: A fresh sweep shows no warning

- **WHEN** the newest sweep record started 8 hours ago
- **THEN** no sweep warning is shown

#### Scenario: A sweep time without a time zone is read as local time

- **WHEN** a sweep record time reads 2026-11-29T00:30:05 with no offset
- **AND** the machine's local time zone is UTC+8
- **THEN** the page treats it as 00:30 local time and not as 00:30 UTC

#### Scenario: No sweep record at all

- **WHEN** the sweep record is missing or empty
- **THEN** the sweep table says there is no run record
- **AND** the sweep warning is shown

#### Scenario: The day before the next weekly sweep

- **WHEN** the newest sweep record started 7 days ago
- **THEN** no sweep warning is shown
