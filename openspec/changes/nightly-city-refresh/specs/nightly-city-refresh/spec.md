## Purpose

Defines the job that asks the city again about the cases of every project, a few projects each night, so that a change at the city reaches the reader within 28 days and no fault of the job stops a gazette or a sweep.

## ADDED Requirements

### Requirement: Every project is asked at least once in 28 days

On each of its nights the job SHALL ask the city again about every case that the chosen projects hold: the review dates, the header, and the permit data that can still change. The time when a project was last asked SHALL be the oldest recorded answer among these sources, as far as they apply to the project; a parcel search SHALL NOT count. The job SHALL choose the projects that were asked longest ago, and so many that no project passes 28 days when the following nights ask the same number. After a lost night the number SHALL therefore rise without any state of its own. A project that gave no complete answer on three nights in a row SHALL stand behind the others and SHALL be named in the record.

#### Scenario: A normal night

- **WHEN** 681 projects are spread evenly over the nights and none was lost
- **THEN** the job chooses 29 projects, the ones asked longest ago

#### Scenario: Nights were lost

- **WHEN** the computer was off on five nights in a row
- **THEN** the next nights choose more than 29 projects until no project is late

#### Scenario: A search for new cases asked everybody

- **WHEN** the search for new cases asked the city about all projects last night and read no dates
- **THEN** the order of the projects does not change

#### Scenario: A project never answers

- **WHEN** a request of one project failed on three nights in a row
- **THEN** the other projects are chosen before it, and the record names it

### Requirement: Projects that changed on the district pages come first

The job SHALL put first the projects that hold a case which the change log of the pending lane names with an observation later than the project's last answer. It SHALL match by case number and 行政區. It SHALL take at most 30 such projects in one night, the oldest change first, in addition to the projects that the 28 days need. A named application that no project holds SHALL NOT be asked. The job SHALL read the log and never write it. When the log is missing or cannot be read, the job SHALL choose by age alone and SHALL say so in its record.

#### Scenario: A status changed yesterday

- **WHEN** the change log names a held case with a new status, observed after the project was last asked
- **THEN** that project is asked first

#### Scenario: The project was asked in between

- **WHEN** the refresh of a gazette night asked the project after the change was observed
- **THEN** the change gives it no place

#### Scenario: Many changes on one day

- **WHEN** the change log names cases of 45 projects
- **THEN** 30 of them are asked tonight, the others stay due, and the projects asked longest ago are asked as on any night

#### Scenario: There is no change log

- **WHEN** `pending/changes.jsonl` does not exist
- **THEN** the job asks the projects that were asked longest ago, and the record says that no change log was there

#### Scenario: One number in two districts

- **WHEN** the log names a case number in 大安區 and a project of 松山區 holds the same number
- **THEN** the project of 松山區 gets no place

### Requirement: The job looks for no new case

The job SHALL ask only about cases that a project already holds. It SHALL run no parcel search, SHALL NOT read the 168 list, and SHALL NOT remove a case from any project.

#### Scenario: The city has a new application

- **WHEN** the parcel search of the city would return a case that no project holds
- **THEN** the job does not find it, and the search for new cases of the next gazette night does

### Requirement: A night has a limit and stops when the city does not answer

Before it writes anything, the job SHALL ask the city about a known case, and without an answer it SHALL end as `city_unavailable` with exit 7. It SHALL start no new project 25 minutes after it got the lock of the output tree, SHALL finish the project in hand, and SHALL end a night of normal requests within 30 minutes. After three projects in a row without a complete answer it SHALL ask no more. In each of these cases it SHALL still publish what was answered completely. A project whose request failed SHALL keep its data and its earlier time. A run in which three or more projects gave no complete answer, no project gave one, and nothing is to publish SHALL end as `city_unavailable` with exit 7 too, because `unchanged` counts as a good run.

#### Scenario: The city does not answer at the start

- **WHEN** the known case gives no answer
- **THEN** no cache file and no payload changes, and the run ends with exit 7

#### Scenario: The city is slow

- **WHEN** 25 minutes pass after 18 of 29 projects
- **THEN** the changes of the 18 are published, and the other 11 stand first in the next night's order

#### Scenario: The city stalls in the middle

- **WHEN** three projects in a row end with a failed request
- **THEN** the job asks no other project and publishes the ones before them

#### Scenario: Nobody answers after the known case

- **WHEN** the known case gave an answer, and the first three projects then end with a failed request
- **THEN** the run ends as `city_unavailable` with exit 7, names how many projects were asked, and the payload, the data and the times are the earlier ones

### Requirement: The job waits for the gazette cycle and never runs beside the sweep

The job SHALL wait, for a time that its caller gives, until no gazette cycle runs and no writer holds the output tree. It SHALL never take the lock that a cycle holds. The job and the national-portal sweep SHALL exclude each other for their whole runs, publication included, and each SHALL wait for the other within its own waiting time. When the turn does not come, the job SHALL write nothing but its record, as `lock_held`, and exit 5. The job SHALL run at 03:30 on every day but Wednesday.

#### Scenario: Three jobs start together after a late start

- **WHEN** Windows starts the cycle, the sweep and this job within one minute
- **THEN** the cycle ends first, and the sweep and this job follow one after the other
- **AND** the guard of the sweep meets no change of this job

#### Scenario: The sweep waits between questions and rebuild

- **WHEN** the job has freed the lock of the output tree and has not published yet
- **THEN** the sweep does not start its crawl

#### Scenario: The turn does not come

- **WHEN** the sweep still runs at the end of the waiting time
- **THEN** the job asks nobody, records `lock_held` with the time it waited, and exits 5

### Requirement: A change of somebody else stops the job before its first request

Before it asks anybody, the job SHALL compare the committed payload with the one that the present caches and the present code give. When they differ in a project that the job itself did not ask, it SHALL ask nobody, SHALL leave every file as it was, SHALL name the projects, and SHALL end as `foreign_change` with exit 1. When an emitted file or a tracked file of the code has an uncommitted change, it SHALL end as `dirty_tree` with exit 6, unless that change is the rest of the job's own broken night: only the two payload files differ, and the difference passes the rule of the publication for the projects that the job noted. When the branch is ahead of the remote with a commit that touches a path other than the two payload files, it SHALL end as `unpushed_work` with exit 1. The comparison SHALL NOT change the payload in the working tree.

#### Scenario: New code is merged and its data step is missing

- **WHEN** a merged change of the code gives seven projects another card and nobody has published them
- **THEN** the job asks nobody, names the seven, and the working tree stays clean

#### Scenario: The change is published

- **WHEN** the seven projects were published during the day
- **THEN** the next night runs as usual without any action by a person

#### Scenario: A merge waits for a word

- **WHEN** `main` holds a merge commit that was not pushed
- **THEN** the job asks nobody, names the commit, and ends as `unpushed_work`

#### Scenario: Somebody else changed the payload by hand

- **WHEN** a payload file has an uncommitted change in a project that the job did not note
- **THEN** the job asks nobody, leaves the file as it is, and ends as `dirty_tree`

### Requirement: A project whose change breaks the rule waits for a person and holds up nobody

The job SHALL test the new payload against the rule of the publication before it publishes. A project that it asked and whose change breaks the rule SHALL get its earlier data back, SHALL be named in the record with the reason, and SHALL keep the time of tonight's answer when the night is not refused. The other projects SHALL be published. When more than 5 projects break the rule in one night, the job SHALL publish nothing.

#### Scenario: One project would lose a case

- **WHEN** 29 projects were asked, three changed, and one of the three would lose a case
- **THEN** two are published, and the third keeps its data and is named with the case number

#### Scenario: A case was emptied

- **WHEN** the city answers with an empty header and no dates for a held case
- **THEN** the project is held back, and no reader sees 無 because of it

#### Scenario: The city empties everything

- **WHEN** 12 of 29 projects would get a case that newly reads 無
- **THEN** nothing is published, and the run ends as `refused` with exit 1

### Requirement: No ending leaves an uncommitted payload

When nothing changed for a reader, the job SHALL NOT write the payload and SHALL NOT publish. When the publication is refused, the job SHALL put back the data of the projects it asked, the times of their answers and the committed payload, SHALL record `refused`, and SHALL exit 1. It SHALL write to the data of a project only while it holds the lock of the output tree. When only the push fails, the commit SHALL stay, and the next run SHALL push it, also when it has nothing new. The job SHALL commit and push nothing itself and SHALL run no command that discards changes of the working tree.

#### Scenario: A quiet night

- **WHEN** 29 projects were asked and the city gave the same data
- **THEN** no emitted file changes, no commit is made, and the record says `unchanged`

#### Scenario: The publication is refused

- **WHEN** the publisher refuses the payload of the night
- **THEN** the emitted files equal the committed ones, and a gazette of the next night does not meet a dirty tree

#### Scenario: The projects of a refused night are asked again

- **WHEN** a night of 29 projects was refused, and one of them had come first because of the change log
- **THEN** the next run chooses the same projects, and that one comes first again

#### Scenario: The push fails

- **WHEN** the commit was made and the push timed out
- **THEN** the run records `publish_failed` with exit 1, and the next run pushes the commit

### Requirement: The projects of a broken night are not forgotten

The job SHALL note each project and what was asked of it before it first writes data of that project. The note SHALL stay until the change is committed or shown to be none. The next run SHALL treat the noted projects as asked, SHALL publish their changes with its own, and SHALL still be able to give them the data of before the broken night.

#### Scenario: The computer goes off in the middle

- **WHEN** Windows ends the job after 12 projects, before the payload was rebuilt
- **THEN** the next run does not end as `foreign_change`, and it publishes the changes of the 12

#### Scenario: The computer goes off between the rebuild and the commit

- **WHEN** the payload in the working tree holds the changes of the broken night and no commit was made
- **THEN** the next run does not end as `dirty_tree`, and it publishes these changes with its own

#### Scenario: A gazette came in between

- **WHEN** a gazette published the changes of the 12 before the next run
- **THEN** the next run finds no difference and empties the note

### Requirement: Every run leaves one record

Each run with valid options that is no dry run SHALL append one record: start, finish, result, exit code, seconds waited; how many projects were due, came first, were asked, answered and failed; the projects that changed; the projects held back with the reason; the projects whose card takes its statistics from another case than before; whether the change log could be read; the age of the oldest answer after the run; and the result of the publication. A record that cannot be written SHALL NOT change the exit code.

#### Scenario: A card moves to another case

- **WHEN** a new permit value makes the card of an asked project take its statistics from another case
- **THEN** the change is published, and the record names the project with both case numbers

#### Scenario: A run that was not told to publish

- **WHEN** a person starts the job without the option to publish, and a project changed
- **THEN** no emitted file changes, the record says `not_published`, and the next run that may publish publishes the change

#### Scenario: A dry run

- **WHEN** a person starts the job with the dry-run option
- **THEN** it prints the projects it would ask and why, sends no request and writes no file
