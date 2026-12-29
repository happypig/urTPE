## ADDED Requirements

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
