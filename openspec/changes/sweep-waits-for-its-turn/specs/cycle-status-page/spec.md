## MODIFIED Requirements

### Requirement: The page warns when the sweep has stopped

The page SHALL show a warning when no **good** sweep is newer than 8 days (192 hours), because the sweep runs once a week, separate from the warning about the cycle record. A sweep is good when it finished or found nothing to do. A run that found a lock held, whose rebuild failed or whose publication failed SHALL NOT count, and neither SHALL a run with a status that the page does not know. The page SHALL name the time of the newest good sweep. The warning SHALL be computed again when the page is opened, because a stopped schedule writes no new page. Sweep times carry no time zone and SHALL be read as the machine's local time.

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

#### Scenario: Records exist and none is good

- **WHEN** every record reads that a lock was held or that the run failed
- **THEN** the sweep warning is shown and the page says that there is no good run
