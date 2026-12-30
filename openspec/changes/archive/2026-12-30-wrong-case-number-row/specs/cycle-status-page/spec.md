## MODIFIED Requirements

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
