## MODIFIED Requirements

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
