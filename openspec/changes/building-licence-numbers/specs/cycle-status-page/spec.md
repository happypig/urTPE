## ADDED Requirements

### Requirement: The status page shows the licence files and a file that stands still

The row of a run SHALL show the result of the renewal of the licence files beside the one of the use-permit files: how many licences are new, or the word and the cause when the held files stayed. A record without that result SHALL
show nothing about it.

The page SHALL warn when the last run with a good result (`renewed` or `unchanged`) for a pair found a newest entry that was more than 100 days older than the day of that run: the authority updates the current-year file each month, so
an older one means that new entries no longer come from there. The warning SHALL name the pair and the day of its newest entry. The page SHALL read both days from the record and SHALL NOT read the files. A `refused` run SHALL cause no
such warning.

#### Scenario: Nine new licences
- **WHEN** the record of a run says `renewed` with 9 new licences
- **THEN** its row says so, apart from the use permits

#### Scenario: A new dataset for the new year
- **WHEN** a run of 2027-03-25 says `unchanged`, and the newest licence is of 2026-11-27
- **THEN** the page warns and names the licence files and 2026-11-27

#### Scenario: The weeks after New Year
- **WHEN** each run since New Year says `refused`, and the last good run was on 2026-12-31 with a newest licence of 2026-11-27
- **THEN** the page shows no such warning, and the rows say `refused` with the cause

#### Scenario: An old record
- **WHEN** a record was written before this change
- **THEN** its row stays as it was, and it causes no warning
