## MODIFIED Requirements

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
