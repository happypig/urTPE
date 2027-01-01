# applications-publication Specification

## Purpose
Brings the applications of the district pages to the public page each night: what the case platform is asked, how one published record is made, and when the publisher refuses.
## Requirements
### Requirement: Ask the case platform about the newest case under review

After a good reading of the district pages, the daily run of the pending lane SHALL ask the case platform about the newest case under review of each pending unit. For a project it SHALL use the header, the dates and the plan data that the link cache holds, and it SHALL ask the platform only when the cache does not hold the case.
It SHALL ask for the first answer of a case (the case row with its dates and its present step), and SHALL ask for each of the other three only when it was never read or when its newest answer is older than the last change of the first answer. It SHALL NOT ask about a closed case of a unit.

#### Scenario: A unit with two open cases

- **WHEN** a pending unit has two cases under review
- **THEN** only the newest one is asked about

#### Scenario: Nothing changed on the platform

- **WHEN** the first answer of a case is the same as the last kept one, and the other three are held
- **THEN** one request was made for that case

#### Scenario: The run stops between the first answer and the other three

- **WHEN** the first answer of a case changed and was kept, and the run ended before the other three were asked for
- **THEN** the next run asks for the other three, although the first answer is now the same as the kept one

#### Scenario: A project whose case the cache holds

- **WHEN** the link cache holds the header and the dates of the newest case of a project
- **THEN** the platform is not asked, and the time shown is the time at which the cache was last answered

#### Scenario: The cache holds no plan data of the case, and the lane has an answer

- **WHEN** the link cache holds the header and the dates of the newest case of a project and not its plan or its rewards, and the lane holds an answer of the platform that names the same case
- **THEN** the record takes only the missing part from the answer, with the time of the answer

### Requirement: Keep each answer with its time

The system SHALL keep each answer of the platform as the city gave it, with the number and the question that were asked and with the local time and its offset, in an append-only file of the pending tree. The newest answer of a question SHALL count. A row that the city repeats inside one answer SHALL be kept once, and every row that differs SHALL be kept. A line that is already in the file SHALL NOT be written again. "The platform does not know this number" is an answer and SHALL be kept.
A failed request, an answer that is not JSON, an answer that names another number, and a stopped request SHALL write nothing, and the older answer SHALL stay with its older time. A line that cannot be read SHALL be skipped and counted in the record of the run. The file that was recorded by hand on 2026-12-25 has this form and SHALL be usable without a conversion.

#### Scenario: The platform does not answer

- **WHEN** a request for a case fails that was answered nine days ago
- **THEN** the answer of nine days ago is still used, with its own time

#### Scenario: An unknown number

- **WHEN** the platform says that it does not know the number
- **THEN** this is kept as an answer, and the case is not asked first again on the next day

#### Scenario: The city repeats one row

- **WHEN** the city gives the same row 589 times as the answer to one question
- **THEN** the line of this answer holds that row once

#### Scenario: The city gives another row

- **WHEN** the city gives two rows that differ, and repeats both
- **THEN** the line of this answer holds each of the two rows once, in the order of the city

#### Scenario: The first store

- **WHEN** the recorded file is put in place as the store and the daily run starts
- **THEN** only the cases that it does not hold, the changed cases and the quota of the day are asked about

### Requirement: Spread the questions over the days

The questions of one day SHALL be, in this order: cases without an answer, cases whose newest entry in the change log of the district pages is newer than their newest answer, and then one seventh of all the cases to ask about, the oldest answers first. An answer SHALL NOT expire at a fixed age. After five failures in a row the run SHALL stop asking the platform for that day.
Cases that were not reached SHALL come first by their age on the next day, and SHALL NOT be a failure of the run.

#### Scenario: All answers have the same date

- **WHEN** every answer of the store was read on one day, and seven days have passed
- **THEN** no day asks about more than the new cases, the changed cases and one seventh of all

#### Scenario: The platform is down

- **WHEN** five requests in a row fail
- **THEN** no more questions are asked, the reading of the district pages is used, and the record of the run says how many cases were not reached

#### Scenario: A changed case was not reached

- **WHEN** the row of a case changed yesterday and the run ended before the platform was asked about it
- **THEN** the next run asks about it before the quota of the day, although its row did not change again

### Requirement: Use an answer only for the case that it names

The platform knows one case for each number, and the district pages can print one number for two cases. The system SHALL use an answer for an application only when the two case names are the same after normalisation, or when the section and the first parcel of the name in the list stand in the platform's name, also as a former (原) parcel.
Otherwise the application SHALL be marked as "another case", and no date, step or plan data of the answer SHALL be shown for it.

#### Scenario: One number, two cases

- **WHEN** the platform answers `11510016` with a case of 大安區 and the list prints that number for a case of 信義區
- **THEN** the 信義區 application has no data from the platform and says so

#### Scenario: The parcel was renumbered

- **WHEN** the list prints 404地號 and the platform prints 413(原404)地號 in the same section
- **THEN** the answer is used, and the name of the platform is kept beside the name of the list

### Requirement: Keep the whole run inside one clock

All limits of the daily run SHALL count from one start. No question to the platform SHALL start after 300 seconds, and none SHALL wait longer than 20 seconds or be repeated. The reading of the district pages SHALL end at 420 seconds, and each try for a page SHALL get only the time that is left.
The publication SHALL NOT start after 420 seconds and SHALL end at 510 seconds. Its Git commands SHALL have limits that add up to 80 seconds at most, and its checks SHALL get the time that is left before them, 10 seconds at least. A publication that has no time left SHALL be recorded as skipped, and the published files SHALL stay as they are.

#### Scenario: The city is slow

- **WHEN** the city needs 5 seconds for each answer
- **THEN** the list is read, fewer cases are asked about, the applications are published, and the run ends before the limit of its task

#### Scenario: A page starts just before the limit

- **WHEN** the last page is asked for at 419 seconds and the city does not answer
- **THEN** the reading ends as failed at 420 seconds and not after three more tries

#### Scenario: The link cache is on a cold disk

- **WHEN** the reading and the questions took two minutes, and the checks of the publisher need 25 seconds
- **THEN** the applications are published

#### Scenario: No time for the publication

- **WHEN** the dataset is ready after 420 seconds
- **THEN** nothing is published, the run is good, and its record says that the publication was skipped

### Requirement: Make every published record in one way

One function SHALL make the published record of an application. Its application date SHALL be the date of the plan kind that the case name states, and it SHALL be empty when that date is not held; the earliest of several dates SHALL NOT take its place, and no date SHALL come from the case number.
A status of the district pages, the header, the dates and the plan data SHALL each state the time at which they were read. The record SHALL NOT state which circle of the graph belongs to the application, because the page finds it. A pending unit SHALL be published without an identifier until it has a durable one.

#### Scenario: Two dates

- **WHEN** a case is a change of the rights transformation plan and the platform holds the dates of both plans
- **THEN** the record has the date of the rights transformation plan

### Requirement: Publish each application once

The daily file SHALL hold every application of the dataset that the committed payload does not hold, with its project when it has one, and the pending units. The two files SHALL be compared by the shown case number and the 行政區, as the page compares them. No job writes applications into the payload, so the daily file holds all of them. A payload that holds some nevertheless SHALL NOT make one stand twice. Before the publication the system SHALL compare both files with the dataset, and SHALL refuse when an application is missing or stands twice.
When the city corrected the number of a case that a project holds under the old number, one record SHALL be published, with the number that the project holds and with the new number named in it.

#### Scenario: The payload has no applications

- **WHEN** the payload holds no application, as every payload of the gazette cycle
- **THEN** the daily file holds every application of the dataset

#### Scenario: A project gets a new application

- **WHEN** the city prints a new application of a project after the last gazette
- **THEN** the application stands in the daily file and names that project

#### Scenario: A corrected number

- **WHEN** the list prints a new number for a case that a project holds under the old one, with the same name in the same district
- **THEN** the page shows one application, and it names both numbers

#### Scenario: A corrected number that the payload holds already

- **WHEN** the payload holds the application under the old number, and the city corrected the number after the last gazette
- **THEN** the application stands only in the payload, and the check does not count it as missing

### Requirement: Publish only when asked, and only after a good day

The publication SHALL be off unless the command is asked for it. It SHALL refuse, change no published file and commit nothing when one of these is true: the last run of the lane was not good or its dataset is not the newest; the dataset was built with another payload than the committed one; the gazette cycle or a writer of the
emitted data holds its lock; the checkout is not on `main` or a merge is in progress; a tracked file under `urtpe/` or `scripts/` has an uncommitted change; local `main` and the `main` of the remote differ by anything other than earlier commits of the two published files. It SHALL only look at the locks and SHALL NOT take them.

#### Scenario: Not asked

- **WHEN** the daily command runs without the option
- **THEN** no file outside the pending tree is written and Git gets no commit

#### Scenario: A gazette night

- **WHEN** the lane is ready to publish and the gazette cycle still runs
- **THEN** nothing is published on that day, and the record names the lock

#### Scenario: Another session has a commit that is not pushed

- **WHEN** local `main` holds a commit with other files that the remote does not have
- **THEN** the publication refuses, so that this commit does not become public with it

#### Scenario: The push of yesterday failed

- **WHEN** local `main` is ahead only by commits of the two published files
- **THEN** the publication goes on, and its push sends those commits too

### Requirement: Publish two files and nothing else

The publication SHALL write and commit `viewer/applications.data.js` and `viewer/applications.stamp.js`, in one commit that names these two paths, and SHALL push `main` and ask the remote afterwards if it holds the commit. A file that another session staged SHALL stay staged and SHALL NOT be committed. No Git command SHALL ask for a credential.
The two files SHALL be named in the list of published artifacts, and SHALL NOT be among the paths whose uncommitted change stops the gazette cycle. The data file SHALL have one application on each line, and its records SHALL have a fixed order, so that a day with few changes is a small commit.

#### Scenario: Another session has staged a file

- **WHEN** the publication commits while a third file is staged
- **THEN** the commit holds the two files, and the third file is still staged

#### Scenario: A day without a change

- **WHEN** no application changed since yesterday and the run was good
- **THEN** only the stamp changes, and it states the new time of the reading

#### Scenario: A failed publication and the next gazette

- **WHEN** a publication left one of the two files uncommitted
- **THEN** the next gazette cycle does not stop because of it

### Requirement: A failed publication leaves a good reading good

The record of the run SHALL say if the publication was done, skipped, refused or failed, and why. A refused or failed publication SHALL give the command exit code 1 and SHALL NOT change the result of the reading, its files or its age. The next good day SHALL publish the newest state without a repair by hand.
A failure of the publication SHALL NOT stop or change the gazette cycle or the sweep.

#### Scenario: The push fails

- **WHEN** the reading is good and the push does not land
- **THEN** the run is recorded as a good reading with a failed publication, and the command ends with exit code 1

### Requirement: The page loads the time before the data

The viewer SHALL load the stamp first, in a way that a copy in a cache is at most one hour old, and SHALL then load the data file that the stamp names by its digest, so that a new time never stands over older data. When the stamp or the data file is missing or cannot be read, the page SHALL still show the projects, with the applications that the payload holds. When the payload holds none, it SHALL be the page without application data.

#### Scenario: The files are missing

- **WHEN** the page is opened, the two files do not exist, and the payload holds no applications
- **THEN** the projects are shown as before, and no part of the page speaks about applications

#### Scenario: The files are missing and the payload holds applications

- **WHEN** the two files do not exist and the payload holds the applications of its projects
- **THEN** these applications are shown with the time of the payload, and no unit is shown

#### Scenario: A new publication

- **WHEN** a reader opens the page two hours after a publication
- **THEN** the page shows the new time and the data that belongs to it

### Requirement: The daily file names the uid of each project

The daily file SHALL hold the `project_uid` of each project of the committed payload that has exactly one, also of a project that has no application and of a project whose newest approval has no entry in the identity ledger yet. It SHALL hold each retired uid with the uid that holds its unit now. The uids SHALL come from the same content of the
identity ledger that the dataset was built with. The list SHALL have one project on each line, in an order that a new gazette does not change. A project without a uid SHALL NOT be in the list, and no uid SHALL be made for it. One exception: when the applications that stand in such a project carry exactly one uid that stands on no
project, the list SHALL name the project with this uid, because the gazette approved the unit and the operator has not appended its approvals yet.

#### Scenario: A project without an application

- **WHEN** the ledger holds the uid of a project, and the city's list prints no application of it
- **THEN** the daily file names the project and its uid

#### Scenario: A known unit gets a new approval

- **WHEN** a gazette adds an approval to a project, the ledger holds the older approvals only, and the lane publishes
- **THEN** the file names the project under its new `project_id` with the same uid

#### Scenario: The operator appends the uid of a new project

- **WHEN** the operator appends an entry for a project, and the next daily run is good
- **THEN** the published file names that uid, although no application and no payload changed

#### Scenario: Two units were merged

- **WHEN** the ledger merged `u-aaaaaaaaaa` into `u-bbbbbbbbbb`, and later `u-bbbbbbbbbb` into `u-cccccccccc`
- **THEN** the file names `u-cccccccccc` for both retired uids

#### Scenario: A day without a change of the ledger

- **WHEN** neither the ledger nor the payload changed since yesterday
- **THEN** no line of the list changes in the commit

#### Scenario: The gazette approved a unit with a uid

- **WHEN** a gazette adds the project of a unit whose applications have a uid, and its approvals are not appended yet
- **THEN** the file names the project with that uid, and no unit has it

### Requirement: A doubtful uid is left out and named

When the approvals of one project carry two uids, or when one uid stands on two or more projects, the daily file SHALL hold no uid for these projects. The publication SHALL go on with every application and with every other uid. The record of the run SHALL name the projects that were left out, three of them at most with the number of all, and the status page
SHALL show this text in the row of the run. When nothing was left out, the record SHALL say nothing about it. The system SHALL NOT choose between two uids.

#### Scenario: One uid on two projects

- **WHEN** a gazette parts one unit into two projects, and both hold approvals of the same uid
- **THEN** the file names no uid for the two, and it holds the uids of all other projects and all applications
- **AND** the run is good, its publication is `published`, and its row on the status page names the two projects

#### Scenario: Two uids in one project

- **WHEN** a project holds approvals of two uids that nobody merged
- **THEN** the file names no uid for it, and the record of the run names the project

#### Scenario: A doubt on a day whose push fails

- **WHEN** a uid is in doubt and the push does not land
- **THEN** the record of the run gives the error first

#### Scenario: Nothing is in doubt

- **WHEN** each uid stands on one project
- **THEN** the row of the run has no text about uids

### Requirement: State how a person joined an application

The published record of an application that a person joined with a strength SHALL state in one field of its own: the strength, whether the printed applicant is an implementer of one of the approvals of the project (same, different, or unknown when the list names none),
the parcel count of the case name when it has one, the parcel counts of the project, and whether the case number is later than the first number of the project, without its last digit. The field SHALL NOT be the one that names a doubt for a person, because here a person has decided. It SHALL
hold no name of an applicant. A joined case that stands in no project of the payload SHALL NOT have the field.

#### Scenario: A withdrawn outline of a larger unit

- **WHEN** a case with 42 parcels and no printed applicant is joined to a project with 34 and 35 parcels
- **THEN** its record states the strength, 42 beside 34 and 35, and that the applicant is unknown
- **AND** it does not wait for a person

#### Scenario: Two numbers that differ in the last digit only

- **WHEN** the joined case is `09608222`, and the first number of the project is `09608220`
- **THEN** the record does not call the case later

#### Scenario: An implementer of an earlier approval

- **WHEN** the applicant of a joined case is the implementer of the first approval of the project and not of the latest one
- **THEN** the record says that the applicant is the same

#### Scenario: No joined case

- **WHEN** no entry of the ledger states a strength
- **THEN** the published file is the same as before this change, byte by byte

### Requirement: The daily file names the uid of a unit

The daily file SHALL name the uid of each unit without a project for which the identity ledger holds one. A unit without a uid SHALL have no field for it. A uid SHALL stand on one row only: when it stands on a project, no unit SHALL have it. When the only application of a uid is one for a person, because the city prints other land under its number, its row SHALL keep the uid. The publication SHALL be refused when a uid would stand twice, or when an
application has a placement and no project.

When a uid that stands on no project waits for a merge into the uid of a project, or when the applications of a project without a uid carry two such uids, the record of the run SHALL say so, and the publication SHALL go on.

#### Scenario: A unit under review

- **WHEN** the operator appended a uid for a unit of three applications, and the next daily run is good
- **THEN** the file holds one unit with the three applications and the uid

#### Scenario: No unit has a uid

- **WHEN** the ledger holds uids of projects only
- **THEN** the file is the same, byte by byte, as before this change

#### Scenario: A merge is due

- **WHEN** a project has a uid, and an application that the land rule places in it has a uid without a project
- **THEN** the application stands in the project, the publication is good, and the row of the run on the status page names the project and both uids

