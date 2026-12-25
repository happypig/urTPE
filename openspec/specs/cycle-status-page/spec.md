# cycle-status-page Specification

## Purpose
Shows the operator the recent runs of the PDF-cycle coordinator on one local page, so a stopped cycle or a new gazette is visible without reading the record file.
## Requirements
### Requirement: The page shows the recent cycles from the record

The system SHALL generate a page from the coordinator's cycle record. The page SHALL list the most recent runs, newest first, with for each run: the time, the outcome word, the last stage reached, the failed stage when there was one, and the exit code. A run that stopped SHALL be visibly different from a run that finished or found nothing. The page SHALL show the time of the newest record, and SHALL show a warning when no record is newer than the expected interval, so a stopped schedule is visible.

#### Scenario: A stopped cycle is easy to see

- **WHEN** the newest run stopped at the refresh step with exit 5
- **THEN** that run is shown as stopped, with the refresh as the failed stage and 5 as the exit code

#### Scenario: A quiet day is shown as a quiet day

- **WHEN** the newest run found nothing new
- **THEN** it is shown with that outcome and its time, and not as a failure

#### Scenario: The schedule has stopped

- **WHEN** the newest record is older than the expected interval
- **THEN** the page shows a warning that no run has been recorded since that time

### Requirement: The page is read-only, local and self-contained

The generator SHALL read the cycle record and write only its own output file. It SHALL NOT write under the emitted output tree, the archive or the viewer, SHALL NOT start a cycle, and SHALL make no network request. The page SHALL open from the local file system with no external script or stylesheet. The page SHALL NOT be written to a folder that GitHub Pages publishes, and its output path SHALL be ignored by git, so an operational log is not published by accident.

#### Scenario: Generating the page changes nothing else

- **WHEN** the page is generated
- **THEN** the only file written is the page itself
- **AND** the cycle record is unchanged

#### Scenario: The page is not published

- **WHEN** the repository is committed and pushed to the branch Pages serves
- **THEN** the page is not among the committed files
- **AND** no served path reaches it

#### Scenario: The page works offline

- **WHEN** the page is opened from the local file system with no network
- **THEN** it renders completely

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

### Requirement: The page shows how old the national and the Taipei caches are

The page SHALL show a section for the age of the link caches, for the projects in the emitted payload. For the national portal it SHALL show the number of linked projects, the number with a cached national page, the oldest and the median age of that page in days, and the number 30 or more days old. For the Taipei platform it SHALL show the number of projects with a cache file, the oldest and the median age of that file in days, and the number 30 or more days old. A cache directory whose project is not in the payload SHALL be counted on its own line and SHALL NOT enter the age figures. The section SHALL say that an age is the time of the last write of the file and not proof that the city or the portal was checked at that time. The page SHALL NOT add a warning banner for this section.

#### Scenario: Old national pages are counted

- **WHEN** the payload has 4 linked projects whose cached national pages are 3, 40, 100 and 100 days old
- **THEN** the national figures read 4 linked, 4 cached, oldest 100, median 70, and 3 at 30 days or more

#### Scenario: A project without a link is not an old page

- **WHEN** a payload project has no `twur_view_id`
- **THEN** it is counted as not linked
- **AND** it is not counted as a cached national page of any age

#### Scenario: A stranded directory stays out of the figures

- **WHEN** a cache directory belongs to a project that is not in the payload and its page is 90 days old
- **THEN** the stranded line counts it
- **AND** the oldest age and the 30-day count do not include it

#### Scenario: The Taipei age is the age of the file

- **WHEN** a project's `result.json` was last written 28 days ago
- **THEN** the Taipei figures count it at 28 days
- **AND** the section states that the age is the last write

#### Scenario: A page with no cache reading

- **WHEN** the cache directory or the payload cannot be read
- **THEN** the section says that no cache reading is available
- **AND** the rest of the page is unchanged

### Requirement: Reading the cache changes nothing

The generator SHALL only read the cache directory and the payload. It SHALL NOT write, rewrite, touch or delete any file there. A missing, unreadable or partly damaged cache SHALL give a page that still renders completely, with the damaged entries skipped, and SHALL NOT change the cycle table, the sweep table, their warnings or the result of the cycle that generated the page. The page SHALL still make no network request and SHALL still be written outside the repository.

#### Scenario: Generating the page leaves the cache unchanged

- **WHEN** the page is generated
- **THEN** every file under the cache directory keeps its bytes and its modification time
- **AND** the only file written is the page itself

#### Scenario: A damaged result file is skipped

- **WHEN** one `result.json` is not valid JSON
- **THEN** that project is skipped and the other projects are counted

#### Scenario: The cycle and sweep tables are as they were

- **WHEN** the freshness section is present
- **THEN** the cycle table and the sweep table render exactly as they did without it

### Requirement: The page shows the recent runs of the pending lane

The page SHALL list the newest 60 runs of the pending lane, newest first, read from the lane's own run record: the time, the result, the exit code, the numbers of new, gone and changed applications, whether the dataset was built, and the cause of a refused or failed run. A refused or failed
run SHALL be visibly different from a good one, a day without a change SHALL be shown as quiet, and a held lock as waiting. The page SHALL show when the data was last confirmed, its age when the page was written, and when its reading was first observed. The generator SHALL only read the record. A missing, unreadable or partly
damaged record SHALL give a page that still renders completely, and SHALL NOT change the other sections or the result of the cycle that generated the page.

#### Scenario: A failed run is easy to see

- **WHEN** the newest pending run failed because the city did not answer
- **THEN** it is shown as stopped, with exit code 1 and the cause

#### Scenario: A day without a change is quiet

- **WHEN** the newest pending run found no change
- **THEN** it is shown as quiet and not as a failure

#### Scenario: The record is damaged

- **WHEN** one line of the record is not valid JSON
- **THEN** that line is skipped, and the other runs and sections are shown

#### Scenario: No record

- **WHEN** the record does not exist
- **THEN** the section says so, and the cycle and sweep tables are as they were

### Requirement: The page warns when the pending lane has no good run

The page SHALL show a warning of its own when no good run of the pending lane is newer than 36 hours. A run without a change is good; a refused, failed or locked run is not. The warning SHALL be computed again when the page is opened. The daily task of the pending lane SHALL write
the page again after its run, so that a page that was written before the run of the day does not warn in the evening.

#### Scenario: Two failed days

- **WHEN** the newest good run is 46 hours old and two failed runs are newer
- **THEN** the warning is shown

#### Scenario: An evening after a good morning

- **WHEN** the run of 03:00 was good, the page was written after it, and the page is opened at 20:00
- **THEN** no pending warning is shown

#### Scenario: The other warnings

- **WHEN** the pending lane has no good run and the cycle and the sweep are fresh
- **THEN** only the pending warning is shown

