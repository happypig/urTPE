# pending-dataset Specification

## Purpose
Holds every application of the city's district pages with the unit it belongs to, beside the approved projects and never inside them, so that a person can see what
is under review and decide what the rule leaves.
## Requirements
### Requirement: Use a reading of the district pages whole or not at all

The system SHALL keep a reading of the 12 district pages only when each page is complete, holds the six known columns, and holds case rows of its own district only, and when
the pages list at least nine of ten of the cases that the emitted projects hold in each district. A reading SHALL also be refused when more than 5 applications of one district in the last kept reading are gone; a renamed case is not
gone. A person MAY accept a real drop for one run by naming the district and the number of applications, and the system SHALL record the acceptance; it SHALL waive no other check. A kept reading SHALL state its observation time and the number of rows
of each district, and SHALL be checked again before it is used. When a check fails, the system SHALL name the district and the reason, SHALL write no reading, no change and no dataset, and SHALL
keep the files that exist.

One fault of a single row SHALL NOT stop the reading: a row with all six columns, of its own district, whose name states land and whose case number is not a number of 7 or 8 digits. The system SHALL set such a row aside. It SHALL keep the row
with the reading, apart from the case rows, and SHALL give it no application, no placement and no count. A page with more than 3 such rows, and a row that differs in any other way, SHALL still refuse the reading.

#### Scenario: A page is cut

- **WHEN** one of the 12 pages ends before its end tag
- **THEN** no reading is written, and the district is named

#### Scenario: A row of an unknown form

- **WHEN** a page holds a table row that is not a case row and that is not set aside for its case number alone
- **THEN** the reading is refused and the row is shown

#### Scenario: A case with a wrong number

- **WHEN** the page of 北投區 prints 517-1 as the case number of 振興段四小段656, and every other row is a case row
- **THEN** the reading is used, and the changes of the other applications are kept
- **AND** the row stands apart in the reading, and no application has the number 517-1

#### Scenario: Many wrong numbers on one page

- **WHEN** 4 rows of one page have a wrong case number
- **THEN** the reading is refused, because the form of the page can have changed

#### Scenario: The number of a known case is damaged

- **WHEN** the page prints a wrong number in place of the number of a case that the last reading held
- **THEN** that application is gone, the row is set aside, and the limit for lost applications counts it

#### Scenario: A kept reading was changed

- **WHEN** a kept reading has fewer rows of a district than it states
- **THEN** no dataset is built, and the earlier dataset is unchanged

#### Scenario: A page lost many rows and is still whole

- **WHEN** a page is complete, lists the held cases, and 8 applications of its district are gone
- **THEN** the reading is refused with the district and the number, and the old files stay

#### Scenario: New rows hide the loss

- **WHEN** 8 applications of a district are gone and 8 new ones are printed
- **THEN** the reading is refused

#### Scenario: A person accepts a real drop

- **WHEN** a person starts the run with that district and the number 8
- **THEN** the reading is kept, and the change log and the run record state the acceptance
- **AND** the next run has the limit again

#### Scenario: More rows are gone than the person accepted

- **WHEN** a person accepted 8 and 20 applications of the district are gone
- **THEN** the reading is refused

### Requirement: Hold every application once with its placement

The dataset SHALL hold one entry for each application of the reading: `application_id`, `case_id`, case name, status, district, place and applicant as printed, a mark for the ones under review, the
placement with its evidence, and flags. It SHALL hold the ended applications too. Meeting labels SHALL be left out, and their number SHALL be stated. An assignment in the identity
ledger SHALL decide before the rule, and SHALL be shown beside the rule when the two disagree. It SHALL NOT decide when the reading prints two case names for the application, or a name that does not state the land of the name in the ledger: the entry SHALL then be one for a person,
with the uid and the case name of the ledger beside it, and SHALL have no `project_uid`. 
A uid that stands on no project of the payload SHALL NOT decide the place of an application: the land rule SHALL place it, and the entry SHALL keep the uid. A uid that stands on two or more projects SHALL decide only when the land rule names one of them; otherwise the entry SHALL be one for a person with these projects. When the land rule places an application in a project of another uid, the
entry SHALL state both, and the output of the build SHALL name it as a merge that is due. No entry SHALL state a placement in a unit without a project.

An application with two case names SHALL hold both rows as printed, and SHALL have no application date.

#### Scenario: An ended application

- **WHEN** an application was withdrawn
- **THEN** it has an entry, and the entry is not marked as under review

#### Scenario: A person decided

- **WHEN** the ledger assigns the 大安區 application of `11510016` to the uid of 仁愛五480
- **THEN** its entry states that uid and that project, with the identity ledger as the reason
- **AND** the 信義區 application of `11510016` is still pending

#### Scenario: The ledger and the name disagree

- **WHEN** the ledger assigns an application to one unit and its name fits another project
- **THEN** the entry follows the ledger and names the other project

#### Scenario: The number of the ledger names other land

- **WHEN** the ledger assigns `11511010` of 內湖區 to a unit, and the reading prints it for land of another section
- **THEN** its entry is one for a person and has no `project_uid`, and it states the uid and the case name of the ledger
- **AND** the output of the build names it

#### Scenario: Two case names under one number and one district

- **WHEN** the reading prints one `case_id` for two cases on the page of one district
- **THEN** the dataset has one entry for it, for a person, with a flag and both rows

#### Scenario: A uid without an approval

- **WHEN** the ledger holds three applications of a unit that no gazette has approved
- **THEN** the three are pending, in one pending unit with that uid

#### Scenario: The gazette approved the unit and the ledger does not know it yet

- **WHEN** a gazette adds a project of the same land, and nobody has appended its approvals
- **THEN** the three applications stand in that project, as they would without an entry

#### Scenario: One uid on two projects

- **WHEN** a gazette parts a unit into two projects of one uid, and an application of that uid fits one of them by its land
- **THEN** it stands in that project; an application that fits neither is one for a person, with both projects

### Requirement: State an application date only when the payload holds it

The entry SHALL state the application date that an emitted project holds for the same case. When there is none, the field SHALL be empty and the entry SHALL be flagged. The
build of the dataset SHALL make no request, and SHALL NOT derive a date from the `case_id`. The daily command MAY ask the case platform after the reading (`applications-publication`). Those answers SHALL stand in a file of their own in the pending tree and SHALL NOT fill this field, because this field says what the payload holds.

#### Scenario: A pending application

- **WHEN** no project holds the case
- **THEN** its date is empty and flagged

#### Scenario: The number is held for another case

- **WHEN** a project holds `11510016` for the 大安區 case with a date
- **THEN** the 信義區 application of `11510016` has no date

#### Scenario: The platform gave a date

- **WHEN** the case platform answered with an application date for a case that no project holds
- **THEN** the field in the dataset is still empty and flagged, and the date stands with the answer of the platform

### Requirement: Name the inputs of the dataset

The dataset SHALL state the observation time of the reading, the reading, the commit and the digest of the payload, its gazette date, the digest of the identity ledger, and the number of ledger entries that were read. The commit SHALL be empty when
the payload differs from the committed one.

#### Scenario: The payload has an uncommitted change

- **WHEN** the dataset is built from a payload that differs from its commit
- **THEN** the commit is empty and the digest is stated

#### Scenario: The ledger gets an entry

- **WHEN** an entry is appended to the identity ledger after a build
- **THEN** the digest in the dataset differs from that of the ledger, and the next daily run builds again

### Requirement: Write only in a tree of its own

The system SHALL write the readings, the change log, the run log, the answers of the case platform and the dataset only under the pending tree, under a lock of that tree. A person or the daily task of the pending lane starts a command; the gazette cycle and the nightly sweep SHALL NOT start one. It SHALL NOT write under `data/` or to
a ledger. Under `viewer/` it SHALL write only the two published files of the applications, and only when it was asked to publish (`applications-publication`). A second run at the same time SHALL be refused. The record of a refused second run is the only line that is written without the lock. A failure of the pending lane SHALL NOT stop or change the gazette cycle.

#### Scenario: Another run is active

- **WHEN** a build starts while another run holds the lock of the pending tree
- **THEN** it ends with exit code 5 and writes nothing

#### Scenario: The pending lane fails

- **WHEN** a daily run fails
- **THEN** no file outside the pending tree is written, and the next gazette cycle runs as before

#### Scenario: A run that was not asked to publish

- **WHEN** a daily run is good and was not asked to publish
- **THEN** no file outside the pending tree is written

### Requirement: Do one day of the pending lane with one command

The system SHALL provide one command that reads the 12 district pages, compares them with the last kept reading, builds the dataset when it is needed, and records the run. The dataset SHALL be built when there is none,
or when the reading, the emitted payload or the identity ledger differs from the one that the dataset names. When none differs, the command SHALL NOT write the dataset. A build that failed SHALL be tried
again by the next run, also when the pages did not change in between.

#### Scenario: Nothing changed

- **WHEN** the pages, the payload and the identity ledger are those of the dataset
- **THEN** the dataset and the readings are byte-identical after the run
- **AND** the run is recorded as unchanged with exit code 0

#### Scenario: A new payload and the same pages

- **WHEN** the emitted payload changed and the pages did not
- **THEN** no reading is kept, and the dataset is built again from the last kept reading
- **AND** the record names the payload as the reason

#### Scenario: A build fails after the reading was kept

- **WHEN** a run keeps a reading and the identity ledger cannot be read
- **THEN** the old dataset stays and the run is recorded as refused
- **AND** the next run with a readable ledger builds the dataset, although the pages did not change again

### Requirement: Keep a reading only when an application differs

The system SHALL keep a new reading only when at least one application is new, gone or printed differently from the last kept reading. The order of the rows SHALL NOT count as a difference. The first reading of a
tree SHALL be kept as the start of the comparison and SHALL NOT be reported as new applications.

#### Scenario: The city prints the rows in another order

- **WHEN** a page holds the same rows in another order
- **THEN** no reading is kept

#### Scenario: The first reading

- **WHEN** the tree holds no reading
- **THEN** the reading is kept, and the change log gets no line

### Requirement: Log what changed between two kept readings

For each kept reading that has a predecessor, the system SHALL append one line to a change log that names both readings and their times, and lists the applications that are new, the ones that are gone, and the ones with a
changed status, applicant, place, district or name, with the old and the new value. An application SHALL be named by its `application_id`. A changed case name SHALL be one change of that application. When the
two names do not state the same land by the land-core rule, the change SHALL be marked for a person. When the exact name of an application that is gone or has another name is new under
another `case_id`, the system SHALL name the other number at both. When a `case_id` is gone in one district and new in another, the system SHALL report one application gone and one new, each with the other district. It SHALL NOT join a gone and a new application. Lines SHALL only be appended. A line that a stopped run did not write SHALL be written by the next run.

#### Scenario: A status moves on

- **WHEN** an application is printed with another status
- **THEN** the log has one changed application with the old and the new status

#### Scenario: A renamed case

- **WHEN** the name under a `case_id` changed in one district and states the same land
- **THEN** the log has one changed application with both names, without a mark, and no gone or new one

#### Scenario: One of two cases under a conflicting number changes

- **WHEN** `11510016` names a case in 大安區 and one in 信義區, and only the 信義區 case has another status
- **THEN** the log has one changed application, and it is the 信義區 one

#### Scenario: The city corrects a conflicting number

- **WHEN** the 松山區 case of `11509011` is printed as `11510011` with the same name
- **THEN** the log has the application of `11509011` as gone and the one of `11510011` as new, and each names the other number
- **AND** the 大同區 case of `11509011` is not in the log

#### Scenario: A run stopped between the reading and the log

- **WHEN** the newest kept reading has a predecessor and no line in the log
- **THEN** the next run appends that line once, before it reads the pages

#### Scenario: A number is used for another case

- **WHEN** `10900001` of 大安區 is printed for a case of another section, and its old case is printed under `11512001`
- **THEN** the log has `10900001` as changed with the mark for a person and with the number `11512001`, and `11512001` as new with the number `10900001`

#### Scenario: A case moves to another district

- **WHEN** a `case_id` is not printed in 大安區 any more and is printed in 信義區
- **THEN** the log has one application gone and one new, and each names the district of the other

### Requirement: Record every run of the daily command

The system SHALL append one record for each run of the daily command: the times of its start and end, the result, the exit code, the cause when it was refused, failed or locked, the numbers of new, gone and changed applications, whether a reading was kept
and the dataset was built, and the age of the data. The age SHALL be measured from the last time when the pages were read and agreed with the reading of the dataset; the record SHALL also state when that reading was first
observed. A run that was refused, that failed for any reason, or that found the lock held SHALL be recorded and SHALL NOT be recorded as a day without a change. A run that did not compare two readings SHALL state no numbers, and a run that was refused for lost applications SHALL state the numbers that it found.
The record SHALL name each row that was set aside for its case number, on every day on which the pages print it, also when no application changed and when the run was refused for another reason.

#### Scenario: The city does not answer

- **WHEN** a request fails or breaks off
- **THEN** the run is recorded as failed with exit code 1 and the cause
- **AND** the readings, the change log and the dataset are unchanged, and the age of the data grows

#### Scenario: Many days without a change

- **WHEN** the pages are read well and did not change for ten days
- **THEN** the record states that the reading was observed ten days ago and that the data was confirmed by this run

#### Scenario: Another run is active

- **WHEN** the daily command finds the lock of the pending tree held
- **THEN** the run is recorded as locked with exit code 5, and nothing else is written

#### Scenario: A wrong number stands on the page for many days

- **WHEN** the pages did not change and one of them still prints 517-1 as a case number
- **THEN** the run is a good run, no reading is kept, and its record names the district, the number, the name and the state of the row

### Requirement: Stop a read that takes too long

The command SHALL stop asking the city when 7 minutes have passed since the first page was asked for, and SHALL then record the run as failed with that cause. A stopped read SHALL keep nothing, and the old files SHALL stay.

#### Scenario: The city answers very slowly

- **WHEN** 7 minutes have passed and pages are still to be read
- **THEN** no further page is asked for, the run is recorded as failed, and its cause names the limit
- **AND** the readings, the change log and the dataset are unchanged

### Requirement: Count the rows that the city printed

The dataset SHALL state how many rows the 12 district pages printed, how many of them were set aside for a wrong case number, how many name a council meeting and no case, and how many repeat an application that another row already gave. Each of these SHALL be
counted where it happens, and none SHALL be computed as the remainder of the others. The daily file SHALL carry them. The schema version of the readings SHALL stay, so that every kept reading can still be used.

#### Scenario: Every row has its place

- **WHEN** the pages print ten rows, of which one has a wrong case number, two name a council meeting and one repeats an application
- **THEN** the dataset states ten printed rows, one set aside, two meeting rows, one repeated row and six applications

#### Scenario: A row is lost on the way

- **WHEN** a fault drops a row between the reading and the applications
- **THEN** the counts do not add up, and no count hides it

#### Scenario: An older reading

- **WHEN** the dataset is built from a reading that was kept before this change
- **THEN** the build succeeds and states the same counts as for a new reading with the same rows

### Requirement: Hold the strength of a case that a person joined

When the entry of the identity ledger that gives an application its unit states a strength, the entry of the dataset SHALL hold that strength beside the placement. An entry with other evidence SHALL add nothing. When the entry does not decide, because the reading prints two
names or other land, the dataset SHALL hold no strength for the application.

#### Scenario: A joined case

- **WHEN** the ledger assigns `09511191` to the uid of 振興166-2 with the strength `parcels_most`
- **THEN** its entry is in that project, with the identity ledger as the reason and with that strength

#### Scenario: The entries of today

- **WHEN** the ledger holds only entries with the evidence `land_core` or `manual`
- **THEN** the dataset is the same as before this change

#### Scenario: The city prints other land under the number

- **WHEN** a joined case is printed with a name of another section
- **THEN** it is one for a person, and it has no strength

### Requirement: Group the pending applications

The dataset SHALL list the pending units with their `application_id`s, the land core of the latest application as the display name, and the marks of the grouping, and SHALL list the pairs that
are possibly the same unit with both place texts. A pending unit SHALL have a `project_uid` only when the identity ledger holds one for it, and the dataset SHALL NOT give it a number or an id of its own.
The applications that the ledger holds under one uid SHALL be one pending unit, also when their land differs. An application without a uid SHALL join a unit by the land rule, and the land of a unit with a uid SHALL include the case names that the ledger holds for it, also of a number that is not printed any more. An application whose land fits two units with a uid SHALL stand in a unit of its own that is
marked for a person. Without a uid of a pending unit in the ledger, the groups and the file SHALL be the same as without a ledger.

#### Scenario: A pending unit

- **WHEN** three applications for 雙連段一小段3 fit no project
- **THEN** one pending unit lists the three `application_id`s, and it has no uid when the ledger holds none for them

#### Scenario: The other spelling of the city

- **WHEN** two names for 仁愛段四小段114 differ in 台北市 and 臺北市
- **THEN** both applications are in one pending unit, and each entry keeps the printed name

#### Scenario: A pending unit with a uid

- **WHEN** the ledger holds the three applications under one uid, and the city prints a fourth one for the same land
- **THEN** one pending unit lists the four, with that uid

#### Scenario: Land that fits two units with a uid

- **WHEN** a person split a unit into two uids of the same land, and the city prints a new application for it
- **THEN** the new application stands in a unit of its own, marked for a person, and the two units stay as they are

