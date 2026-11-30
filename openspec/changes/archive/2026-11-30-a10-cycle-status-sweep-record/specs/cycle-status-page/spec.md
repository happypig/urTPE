## ADDED Requirements

### Requirement: The page shows the recent nightly sweep runs from the sweep record

The page SHALL also list the most recent runs of the nightly national-portal sweep, newest first and at most 14, read from the sweep's own record. For each run it SHALL show the start time, the finish time when there is one, the status word, the number of projects updated, the rebuild result, the publication result, and the publisher's exit code when the publication failed. A run whose publication failed, or whose rebuild failed, SHALL be visibly different from a run that finished or found nothing to do. A run that found the lock held SHALL be shown as waiting, not as a failure. A run that updated no project SHALL be shown as quiet. A record written before the publication field existed SHALL be shown without a failure mark.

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

- **WHEN** the sweep record holds 20 runs
- **THEN** the page lists the newest 14, newest first

### Requirement: The page warns when the sweep has stopped

The page SHALL show a warning when no sweep record is newer than the expected interval of 36 hours, separate from the warning about the cycle record. The warning SHALL be computed again when the page is opened, because a stopped schedule writes no new page. Sweep times carry no time zone and SHALL be read as the machine's local time.

#### Scenario: The sweep has stopped

- **WHEN** the newest sweep record started more than 36 hours ago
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

### Requirement: Reading the sweep record changes nothing

The generator SHALL only read the sweep record. It SHALL NOT write, rewrite or delete the sweep record or any file beside it. A missing, unreadable or partly damaged sweep record SHALL give a page that still renders completely, with the damaged lines skipped, and SHALL NOT change the cycle table, the cycle warning or the result of the cycle that generated the page. The page SHALL still make no network request and SHALL still be written outside the repository.

#### Scenario: Generating the page leaves the sweep record unchanged

- **WHEN** the page is generated
- **THEN** the sweep record is byte-for-byte unchanged
- **AND** the only file written is the page itself

#### Scenario: A damaged line is skipped

- **WHEN** one line of the sweep record is not valid JSON
- **THEN** that line is skipped and the other runs are listed

#### Scenario: A missing sweep record does not break the cycle table

- **WHEN** the sweep record does not exist
- **THEN** the cycle table and the cycle warning render as they did before this change

#### Scenario: The page still makes no external request

- **WHEN** the page is generated with sweep runs in it
- **THEN** it contains no external script, stylesheet or font
