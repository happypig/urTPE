## ADDED Requirements

### Requirement: New cases of every project are looked for after a gazette

The system SHALL provide a command that looks for city cases that no fitting project holds. It SHALL use two sources: the city's district case pages, and the parcel search with the first parcel of every project of the payload. The district pages SHALL be found from the links of the entry page. They SHALL be used only as a complete set: when a district gives no case row, or lists fewer than nine of ten of the cases that the projects hold in it, no row of any page is used in that run, the record says why, and the parcel search still runs.

The case's own header SHALL decide, not the row or the search entry that named it. A case SHALL join a project only when the name in its header fits exactly one project of the payload by the unit rule of the view-page gate, and the city shows the case as approved or later, or as under review with an application date after the date of the project's newest gazette row. It SHALL join with every layer a refresh reads. A project that holds the case although the name does not fit it SHALL NOT keep the case from joining, and the rule for foreign cases SHALL be applied after the joins.

A case that fits but is unclear SHALL go to a review list with its reason, its project and the day it was first seen: the header states no status, the name fits several projects, the application is older than the newest approval or has no date, or the project's own national page was refused for it. A case that the city shows as withdrawn, rejected, lapsed or revoked SHALL be counted and SHALL NOT join. A number whose header is empty or names no unit of the payload SHALL be counted as out of date.

#### Scenario: A new application of a quiet project joins

- **WHEN** a project holds no case that waits for an approval, and the city lists a 變更 case under review whose name fits this project only and whose application date is after its newest gazette row
- **THEN** the case joins the project with its header, dates, execution and rewards data
- **AND** the record names the case, the project and the source

#### Scenario: A page row is out of date

- **WHEN** the page prints `11509011` for 敦化段二小段449-12 and the header of `11509011` names 大同段一小段393
- **THEN** the case joins no project on the word of the row
- **AND** it is counted as out of date and is not on the review list

#### Scenario: An application from before the approval is listed

- **WHEN** a case is under review, its name fits one project, and its application date is before that project's newest gazette row
- **THEN** it does not join
- **AND** the review list shows it with that reason

#### Scenario: The city states no status

- **WHEN** the header of a fitting case reads 無
- **THEN** it does not join, also when the case has an approval date, and the review list shows it

#### Scenario: The name fits two projects

- **WHEN** the name of a case fits two projects of the payload
- **THEN** it joins neither, and the review list names both

#### Scenario: A neighbour took the case first

- **WHEN** the refresh let a case into a project that its name does not fit, and the name fits one other project
- **THEN** the case joins that other project
- **AND** the wrong holder loses it in the same run and records it as foreign

#### Scenario: A cut page adds nothing

- **WHEN** one district page lists fewer than nine of ten of the cases held in that district
- **THEN** no row of any page is used, the record names the district, and the parcel search runs

### Requirement: The search for new cases is limited, recorded and never stops a gazette

The command SHALL write nothing without its apply flag. With it, the command SHALL take the single-writer lock, and SHALL finish every request that decides a join before it writes the first cache. It SHALL copy each cache it changes into a dated backup directory first, and the cache file SHALL keep its last-write time. When more cases would join than the limit of one run, none SHALL join and the review list SHALL show them all.

The command SHALL end its requests at a time limit counted from its start, or after a fixed number of failed requests. A body that is not an answer of the case server SHALL count as a failed request, never as an empty answer or as a finding. A run that ended early SHALL keep its results, say what ended it, and exit 0. The next run SHALL ask the projects first that were asked longest ago. A held lock SHALL be exit 5 with nothing written.

Each run SHALL be recorded in one file beside the caches: its time, what each source gave, the joined, listed, closed and out-of-date cases, the foreign cases removed or over their limit, and what ended it. Each case on the review list SHALL be read again by the next run and SHALL leave the list when it joined, closed or went out of date.

#### Scenario: The city stalls

- **WHEN** the number of failed requests reaches the limit during the parcel search
- **THEN** the command stops asking, joins what is already decided, records what ended it and exits 0

#### Scenario: A partial run is continued

- **WHEN** a run ended at the time limit after some of the projects
- **THEN** the next run asks the others before it asks those again

#### Scenario: Too many joins

- **WHEN** more cases than the limit of one run would join
- **THEN** no cache changes, and the record and the review list say so

#### Scenario: A look

- **WHEN** a person runs the command without the apply flag
- **THEN** it prints what it would do and writes no file

#### Scenario: A listed case is settled later

- **WHEN** a case is on the review list and its header now shows it as withdrawn
- **THEN** the next run takes it off the list
- **AND** a case that is still unclear keeps the day it was first seen
