## ADDED Requirements

### Requirement: The page shows the runs of the nightly city refresh

The page SHALL show a section for the nightly city refresh, after the pending lane and before the sweep, read from the job's own record. It SHALL list at most the newest 60 runs, newest first, each with its start, its result, the number of projects asked, changed and held back, and the reason when the run was not good. A run that published or found nothing new is good. A run that found a lock held or a city that did not answer SHALL be shown as waiting. Any other run SHALL be shown as stopped. The section SHALL name each project that is held back at present, with its reason, and each project that gave no complete answer on three nights in a row. It SHALL show the age of the oldest answer of the city. Reading the record SHALL change nothing, and a missing or damaged record SHALL give an empty table and no error.

#### Scenario: A project waits for a person

- **WHEN** the newest run held back one project because it would lose a case
- **THEN** the page names the project and the case, and the run is shown as finished

#### Scenario: A held-back project was settled

- **WHEN** a later run asked that project and published it, or found no difference
- **THEN** the page does not name it any more

#### Scenario: Somebody else's change stopped the night

- **WHEN** the newest record reads `foreign_change` with seven projects
- **THEN** the run is shown as stopped, and the page names the projects

#### Scenario: The city did not answer

- **WHEN** the newest record reads `city_unavailable`
- **THEN** the run is shown as waiting and not as stopped

#### Scenario: No record yet

- **WHEN** the record does not exist
- **THEN** the section says that there is no run, and the rest of the page is unchanged

### Requirement: The page warns when the city was not asked in time

The page SHALL show a warning when no good run of the nightly city refresh is newer than 60 hours, because the night of Wednesday has no run. It SHALL compute this warning again when the page is opened. It SHALL show a second warning when a project of the payload has an answer of the city that is older than 28 days, with the number of such projects. The second warning SHALL count the same sources as the job does.

#### Scenario: The night of Wednesday

- **WHEN** the newest good run started on Tuesday at 03:30 and the page is opened on Thursday at 03:00
- **THEN** no warning is shown

#### Scenario: The task has stopped

- **WHEN** the newest good run is 61 hours old
- **THEN** the first warning is shown with the time of that run

#### Scenario: Runs that did not get their turn

- **WHEN** the runs of the last three nights read `lock_held`
- **THEN** they do not count as good, and the first warning is shown

#### Scenario: A late project

- **WHEN** the headers of four projects were last answered 30 days ago
- **THEN** the second warning says that four projects are late
