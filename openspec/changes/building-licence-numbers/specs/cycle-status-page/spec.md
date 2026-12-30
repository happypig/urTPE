## ADDED Requirements

### Requirement: The status page shows the licence files and a file that stands still

The row of a run SHALL show the result of the renewal of the licence files beside the one of the use-permit files: how many licences are new, or the word and the cause when the held files stayed. A record without that result SHALL
show nothing about it.

The page SHALL warn when the newest entry of a held pair is more than 100 days older than the day of the page: the authority updates the current-year file each month, so an older pair means that it no longer comes from there. The warning
SHALL name the pair and the day of its newest entry. The page SHALL read that day from the records of the runs and SHALL NOT read the files.

#### Scenario: Nine new licences
- **WHEN** the record of a run says `renewed` with 9 new licences
- **THEN** its row says so, apart from the use permits

#### Scenario: A new dataset for the new year
- **WHEN** the newest licence of the last record is of 2026-11-27 and the day of the page is 2027-04-01
- **THEN** the page warns and names the licence files and 2026-11-27

#### Scenario: An old record
- **WHEN** a record was written before this change
- **THEN** its row stays as it was, and it causes no warning
