## MODIFIED Requirements

### Requirement: The page shows the recent nightly sweep runs from the sweep record

The page SHALL also list the most recent runs of the national-portal sweep, newest first and at most 60, read from the sweep's own record. For each run it SHALL show the start time, the finish time when there is one, the status word, the number of projects updated, the rebuild result, the publication result, and the publisher's exit code when the publication failed. A run whose publication failed, or whose rebuild failed, SHALL be visibly different from a run that finished or found nothing to do. A run that found the lock held SHALL be shown as waiting, not as a failure. A run that had projects to ask and asked none, or whose every search ended in an error, SHALL be shown as stopped. Any other run that updated no project SHALL be shown as quiet. A record without a number of errors SHALL be read as one with none. A record written before the publication field existed SHALL be shown without a failure mark.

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

#### Scenario: The portal was down

- **WHEN** a sweep record reads status ok, 5 projects processed, 5 errors and no project updated
- **THEN** that run is shown as stopped and not as quiet

#### Scenario: A run that asked nobody

- **WHEN** a sweep record reads status ok, 25 candidates, 0 skipped and 0 processed
- **THEN** that run is shown as stopped and not as quiet

### Requirement: The page warns when the sweep has stopped

The page SHALL show a warning when no **good** sweep is newer than 8 days (192 hours), because the sweep runs once a week, separate from the warning about the cycle record. A sweep is good when the table shows it as finished or as quiet. A run that found a lock held, that asked nobody although it had projects to ask, whose every search ended in an error, whose rebuild failed or whose publication failed SHALL NOT count, and neither SHALL a run with a status that the page does not know. The page SHALL name the time of the newest good sweep. The warning SHALL be computed again when the page is opened, because a stopped schedule writes no new page. Sweep times carry no time zone and SHALL be read as the machine's local time.

#### Scenario: The sweep has stopped

- **WHEN** the newest good sweep started more than 8 days ago
- **THEN** the page shows a warning that no good sweep has been recorded since that time
- **AND** the warning about the cycle record is unaffected

#### Scenario: A fresh sweep shows no warning

- **WHEN** the newest sweep record is good and started 8 hours ago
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

- **WHEN** the newest sweep record is good and started 7 days ago
- **THEN** no sweep warning is shown

#### Scenario: A run that found the lock held does not clear the warning

- **WHEN** the newest record of 1 day ago reads `lock_held` and the newest good sweep started 8 days and 1 hour ago
- **THEN** the sweep warning is shown and names the time of that good sweep
- **AND** the table still lists the run of 1 day ago as waiting

#### Scenario: A portal outage does not clear the warning

- **WHEN** the newest record of 1 day ago reads 5 projects processed and 5 errors, and the newest good sweep started 8 days and 1 hour ago
- **THEN** the sweep warning is shown

#### Scenario: Records exist and none is good

- **WHEN** every record reads that a lock was held or that the run failed
- **THEN** the sweep warning is shown and the page says that there is no good run
