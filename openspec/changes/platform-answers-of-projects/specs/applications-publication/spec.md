## MODIFIED Requirements

### Requirement: Ask the case platform about the newest case under review

After a good reading of the district pages, the daily run of the pending lane SHALL ask the case platform about the newest open case of each pending unit, of each project, and about each open case that waits for a person. A case is open when the district pages show it as under review, or when the newest word of the platform for it is a step before a decision and the district pages do not call it approved or in execution. A case on a gazette row SHALL NOT be open.
It SHALL ask about the case of a project also when the link cache holds it. When the answer for the printed number does not name the case, and the project holds the case under another number, it SHALL ask about that number too. It SHALL ask for the first answer of a case (the case row with its dates and its present step), and SHALL ask for each of the other three only when it was never read or when its newest answer is older than the last change of the first answer. It SHALL NOT ask about a closed case of a unit.
A case that only the platform calls open SHALL keep the status and the group of the district pages.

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

- **WHEN** the link cache holds the header and the dates of the newest open case of a project
- **THEN** the platform is asked about it in its turn, as about a case of a pending unit

#### Scenario: The cache holds no plan data of the case, and the lane has an answer

- **WHEN** the link cache holds the header and the dates of the newest case of a project and not its plan or its rewards, and the lane holds an answer of the platform that names the same case
- **THEN** the record takes the missing part from the answer, with the time of the answer

#### Scenario: The list prints the number of another case

- **WHEN** the district pages print a case of 松山區 under `11509011`, the platform has a case of 大同區 under that number, and the project holds the case under `11510011`
- **THEN** the platform is asked about `11510011` too, and the record has the data of that answer

#### Scenario: Only the platform calls a case open

- **WHEN** the district pages print 其他 for the newest case of a project, and the platform states 業已提出申請審查 for it
- **THEN** the platform is asked about this case, its record has the dates, the plan and the rewards, and its status stays 其他

#### Scenario: The platform closed the case after its last answer

- **WHEN** the district pages show a case as withdrawn, and the last answer of the platform still calls it open
- **THEN** the case is asked about in its turn, and it is not open any more after an answer that says 撤回

#### Scenario: The district pages call the case approved

- **WHEN** the district pages show a case as approved, and the platform still states a step before the approval
- **THEN** the case is not open, and the platform is not asked about it

### Requirement: Spread the questions over the days

The questions of one day SHALL be, in this order: cases without an answer, cases of the first round, cases whose newest entry in the change log of the district pages is newer than their newest answer, and then one seventh of all the cases to ask about, the oldest answers first. An answer SHALL NOT expire at a fixed age. After five failures in a row the run SHALL stop asking the platform for that day.
The first round holds the cases that the link cache holds and the lane never asked about. A day SHALL ask about 20 of them at most, and first about those whose plan or rewards the cache does not hold. The others SHALL wait for a later day, and SHALL NOT be counted as not reached.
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

#### Scenario: The first night with the cases of the projects

- **WHEN** the link cache holds 100 cases that the lane never asked about, and 18 of them have no plan and no rewards
- **THEN** the night asks about these 18 and two others, and the next night about 20 more

#### Scenario: After the first round

- **WHEN** each of these cases has an answer
- **THEN** each of them is asked about once in seven days, with one question when nothing changed

#### Scenario: A new case that nobody holds

- **WHEN** the district pages print a new application of a project, and the link cache does not hold it
- **THEN** it is asked about before the first round, and it does not count for its limit

## ADDED Requirements

### Requirement: The newer reading counts

The link cache and the answers of the lane can both hold a case. For the present step, the dates, the plan and the rewards of a record the system SHALL use the newer of the two readings, each part for itself, and SHALL state the time of the one that it used. The times SHALL be compared as times. A reading whose time is not known SHALL be older than one with a time.
The plan and the rewards of a case that no refresh reads again SHALL NOT take the time of the refresh. An answer SHALL count only when it names the same case; an answer that names no case or another one SHALL NOT take away what the cache holds. When the answer names the case with other words, the record SHALL keep both names.

#### Scenario: The platform changed after the last refresh

- **WHEN** the link cache read a case on Monday, and the lane got another step for it on Thursday
- **THEN** the record states the step of Thursday with the time of Thursday, and it is marked when the district pages say something else

#### Scenario: The project was refreshed after the last answer

- **WHEN** the lane asked about a case on Monday, and a gazette night refreshed its project on Thursday
- **THEN** the record has the step and the dates of Thursday, and the plan and the rewards of Monday

#### Scenario: A plan from the day on which the project was first read

- **WHEN** the link cache holds a plan of an open case, a refresh passed over it last night, and the lane has an older answer with a plan
- **THEN** the record has the plan of the lane, with its time

#### Scenario: The platform means another case

- **WHEN** the newest answer for the number names a case on other land, and the link cache holds the case of the project
- **THEN** the record has the data of the link cache only

#### Scenario: The platform does not know the number any more

- **WHEN** the newest answer says that the platform does not know the number, and the link cache holds the case
- **THEN** the record has the data of the link cache with its older time
