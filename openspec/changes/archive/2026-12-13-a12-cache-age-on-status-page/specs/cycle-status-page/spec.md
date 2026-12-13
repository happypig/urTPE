## ADDED Requirements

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
