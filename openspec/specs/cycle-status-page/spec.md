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

The page SHALL show a section on when the portals last answered, for the projects in the emitted payload, read from the record of the last answer of each project (`cache-freshness`). For each source it SHALL show the number of projects that the source applies to, the number with a recorded answer, the number without one, the oldest and the median age of the recorded answers in days, and the number 30 or more days old. The search and the reading of dates and headers apply to every project with a cache, the national page to a linked project, the national search to a project that is not linked, and the permit data to a project with a case whose permit data can still change. A project without a recorded answer SHALL be counted as without a record and SHALL NOT get an age from the time of a file. A cache directory whose project is not in the payload SHALL be counted on its own line and SHALL NOT enter the figures. The section SHALL say that an age is the time since the portal last answered and not the time of a file. The page SHALL NOT add a warning banner for this section.

#### Scenario: Old national pages are counted

- **WHEN** the payload has 4 linked projects whose national pages were last answered 3, 40, 100 and 100 days ago
- **THEN** the national figures read 4 projects, 4 with a record, oldest 100, median 70, and 3 at 30 days or more

#### Scenario: A project without a link is not an old page

- **WHEN** a payload project has no `twur_view_id`
- **THEN** it does not count for the national page
- **AND** it counts for the national search

#### Scenario: A stranded directory stays out of the figures

- **WHEN** a cache directory belongs to a project that is not in the payload and its page was answered 90 days ago
- **THEN** the stranded line counts it
- **AND** the oldest age and the 30-day count do not include it

#### Scenario: The Taipei age is the age of the file

- **WHEN** a project's `result.json` was written today and its record says that the headers were last answered 28 days ago
- **THEN** the headers row counts it at 28 days, because the age of the recorded answer has replaced the age of the file
- **AND** a project whose `result.json` was written today and that has no record is counted as without a record

#### Scenario: A page with no cache reading

- **WHEN** the cache directory or the payload cannot be read
- **THEN** the section says that no cache reading is available
- **AND** the rest of the page is unchanged

#### Scenario: A finished project does not wait for a permit

- **WHEN** every approved case of a project has a 使照
- **THEN** the project does not count for the permit data, with or without a record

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

The page SHALL list the newest 60 runs of the pending lane, newest first, read from the lane's own run record: the time, the result, the exit code, the numbers of new, gone and changed applications, whether the dataset was built, and the cause of a refused or failed run. The page SHALL name each row that a run set aside for a wrong case number. A refused or failed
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

#### Scenario: A row was set aside

- **WHEN** a good pending run set the row 517-1 of 北投區 aside
- **THEN** the run keeps its good style, and its explanation names the district, the printed number and the case name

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

### Requirement: The page shows the newest search for new cases and the cases to review

The page SHALL show the newest run of the search for new cases: its time, how many projects it asked of how many, whether the district pages were used and if not why, what ended it early, and the cases it joined with their projects. It SHALL show the review list: each case number, its name, the project it fits, the reason, and the day it was first seen. When the run found more joins or more foreign cases than its limit, the page SHALL say so. The page SHALL read the record and never write it. A missing or unreadable record SHALL give a section that says so, never an error.

#### Scenario: An unclear case is visible in the morning

- **WHEN** the night's run put a case on the review list
- **THEN** the page shows the case with its name, project, reason and first day

#### Scenario: The run ended early

- **WHEN** the newest run stopped after failed requests
- **THEN** the page shows how many of the projects were asked and what ended the run

#### Scenario: A limit was passed

- **WHEN** the newest run selected more foreign cases than it may remove
- **THEN** the page says that none was removed and that a person must look

#### Scenario: No record yet

- **WHEN** the record does not exist or cannot be read
- **THEN** the section says that there is no record, and the rest of the page is unchanged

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

### Requirement: The page names the corrections that matched no row

The page SHALL show the outcome of the correction ledger at the last ingestion of a gazette, read from the record beside the dataset, in the part of the page that belongs to the PDF cycle. When the record lists entries that were not applied, the page SHALL show a warning with their number that names each of them: what the entry does, each of its keys with the approval date and the number of rows that the key matched, and its reason. When the ledger was not applied at that ingestion, the page SHALL show a warning that says so. These warnings are separate from the other warnings of the page.

The page SHALL name the gazette and the time of that ingestion, and SHALL say that an entry that was appended later takes effect at the next ingestion. When every entry was applied, the page SHALL say how many, without a warning.

The generator SHALL only read the record. A missing or damaged record SHALL be shown as no record, without a warning and never as "every entry matched", and the rest of the page SHALL render as before.

#### Scenario: A confirmation lost one of its rows

- **WHEN** the record lists one merge confirmation whose first key matched 0 rows and whose second key matched 1
- **THEN** the page shows a warning that names both keys with their dates and their numbers of rows, and the reason of the entry
- **AND** the other warnings of the page do not change

#### Scenario: Every entry was applied

- **WHEN** the record says that 14 entries were applied and lists none
- **THEN** the page says that 14 were applied at the ingestion of that gazette
- **AND** it shows no warning for the ledger

#### Scenario: The ledger was switched off

- **WHEN** the record says that the ledger was not applied
- **THEN** the page shows a warning that says so

#### Scenario: No record

- **WHEN** the record is missing, is not valid JSON or has another shape
- **THEN** the page says that there is no record of the ledger and shows no warning for it
- **AND** the rest of the page renders completely

#### Scenario: Only the page is written

- **WHEN** the page is generated
- **THEN** the record is byte-for-byte unchanged and the only file written is the page

#### Scenario: Text of the ledger is shown as text

- **WHEN** the reason of an entry holds markup
- **THEN** the page shows it as text and does not interpret it

### Requirement: The page shows the publication of the applications

The table of the pending lane SHALL show for each run if its applications were published, skipped, refused or failed, and the reason when they were not published. A refused or failed publication SHALL be visibly different from a good run, although its reading was good, and a skipped one SHALL be shown as waiting. The section SHALL state the time of the newest publication.
It SHALL show a warning of its own when publication is in use and no publication is newer than 36 hours. A record from before the publication existed, and a run that was not asked to publish, SHALL be shown without a word about it.

#### Scenario: A good reading that was not published

- **WHEN** the newest run read the pages well and its push failed
- **THEN** its row is marked, and it names the failed push

#### Scenario: Two gazette nights

- **WHEN** the lane was good but gave way to the cycle, and the newest publication is 40 hours old
- **THEN** the page warns that the public applications are old, and it does not say that the lane has stopped

#### Scenario: Publication is off

- **WHEN** no run was asked to publish
- **THEN** the section is the same as before this change

### Requirement: The page names a ledger line that cannot be read

Each time the page is generated, the generator SHALL read the correction ledger. When a line cannot be read, the page SHALL show a warning in the part of the PDF cycle that names every such line by its number and the reason, and says that no gazette is ingested before the line is repaired. The warning is separate from the other warnings of the page.

When every line can be read, or when there is no ledger, the page SHALL be the same as without this requirement. A ledger that cannot be opened SHALL be shown as such. The generator SHALL NOT write the ledger.

#### Scenario: A line is damaged before a gazette comes

- **WHEN** the page is generated while line 4 of the ledger cannot be read
- **THEN** the page shows a warning that names line 4 and the reason
- **AND** the ledger is byte-for-byte unchanged

#### Scenario: The ledger is readable

- **WHEN** every line can be read
- **THEN** the page shows no warning about a line and nothing else on it changes

#### Scenario: Text of the ledger is shown as text

- **WHEN** the reason holds markup from the damaged line
- **THEN** the page shows it as text and does not interpret it

### Requirement: The page names a known unit that the payload splits or joins

Each time the page is generated, the generator SHALL compare the emitted payload with the identity ledger. When one uid stands on two or more projects, the page SHALL show a warning that names the uid and each of these projects. When one project holds approvals of two or more uids, the page SHALL show a warning that names the project and each of these uids. A merged uid SHALL count as the uid that survives. The warning is separate from the other warnings of the page and stands in the part of the PDF cycle.

A uid that stands on no project, and a project without a uid, SHALL NOT be named as a split or a join.

When the comparison finds neither, the page SHALL say so without a warning, with the number of compared projects and the time of the payload. When the identity ledger cannot be read, the page SHALL show a warning with the reason. When there is no ledger, or the payload cannot be read, the page SHALL say that nothing was compared, and never that no unit is split. In each of these cases the rest of the page SHALL render completely.

The generator SHALL NOT write the payload or the identity ledger, and SHALL NOT send a request.

#### Scenario: An ingest parted a known unit

- **WHEN** the approvals of one uid stand in two projects of the payload
- **THEN** the page shows a warning that names the uid and both projects

#### Scenario: One project holds two units

- **WHEN** one project of the payload holds approvals of two uids
- **THEN** the page shows a warning that names the project and both uids

#### Scenario: The operator merged the two uids

- **WHEN** one project holds approvals of two uids, and an entry merged one into the other
- **THEN** the page shows no warning about this project

#### Scenario: Units under review have a uid

- **WHEN** the ledger holds uids that only applications have, and no project holds one of them
- **THEN** the page does not name them and shows no warning for them

#### Scenario: Nothing is split

- **WHEN** no uid stands on two projects and no project holds two uids
- **THEN** the page says how many projects were compared and the time of the payload, without a warning

#### Scenario: The identity ledger cannot be read

- **WHEN** a line of the identity ledger is damaged
- **THEN** the page shows a warning with the reason, and it does not say that no unit is split
- **AND** the rest of the page renders completely

#### Scenario: There is nothing to compare

- **WHEN** the identity ledger is missing, or the payload is missing or damaged
- **THEN** the page says that nothing was compared, without a warning
- **AND** the rest of the page renders completely

#### Scenario: Only the page is written

- **WHEN** the page is generated
- **THEN** the payload and the identity ledger are byte-for-byte unchanged, and the only file written is the page

#### Scenario: Names are shown as text

- **WHEN** a project id or the reason holds markup
- **THEN** the page shows it as text and does not interpret it

