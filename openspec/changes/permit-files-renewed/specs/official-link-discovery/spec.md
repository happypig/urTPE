## MODIFIED Requirements

### Requirement: The building-authority permit record witnesses the 使照 date

The system SHALL treat the building authority's 使用執照摘要 open data
(data.taipei, XML, no key — the 歷年 dataset `0f3f9675-8356-4f1a-9908-1ce8892012fa`
and the current-year dataset `74a8b311-906e-44c4-91fb-7f413842d4e1`) as the
third source for the 使照 date, beside the city platform and the national
page. The system SHALL hold one file of each dataset in the archive root and
SHALL read the held files in every run. It SHALL download a dataset in such a
run only when no file of it is held, and SHALL keep the answer only when it is a
readable document with at least one permit. How a newer file replaces a held one
is the requirement "A newer permit file replaces the held one only when nothing
is lost". The system SHALL parse each record's 執照號碼, 發照日期 (ROC `YYYMMDD`), 原核發執照,
開工日期 and 地段號 (`臺北市{區}{段}{號}`), index by (district, section,
full parcel number: 母號, and `-子號` when the 子號 is not zero), and attach per project the 建字-origin permit(s) whose parcel set
overlaps the project's parcel list most. Parcels SHALL be compared by their full
numbers: a parcel of the same 母號 and another 子號 is another parcel, and SHALL
NOT count as an overlap. When no file of a dataset is held and its download
fails, the failure SHALL be reported and SHALL NOT abort discovery: the pipeline
emits without the permit witness.
The permit SHALL NOT replace either portal's 使照 date — it is a witness; the
disagreement flag names it.

A permit whose `執照號碼` or `原核發執照` is not a 建字 permit (雜字 — a 雜項
or second building) SHALL NOT witness the 使照. When several 建字 permits
overlap one project (an area split), each area's permit SHALL attach. When
no permit's parcels overlap the project's parcel list, both portal dates
SHALL stay and the disagreement flag SHALL say so — the permit's absence is
never repaired by inference.

When **more than one** permit matches, the system SHALL choose the witness by
the city's **開工日期**: the permit whose `開工日期` equals the city's 開工日期.
The city's 開工 date SHALL be read from the milestone **source map** (the case
that holds each value), not from the merged milestone dict, because the merged
dict can be stale.

The system SHALL **NOT** choose the permit whose 發照日期 equals the city's 使照
date. The permit witnesses that date; matching it would make the witness copy
the value it exists to check, so a disagreement could never be exposed.

When the 開工 date leaves exactly one permit, that permit is the witness. When
it leaves none or more than one, the system SHALL emit **no single permit**:
`links.permit` SHALL be absent and `links.permit.ambiguous` SHALL carry the
candidate list, so an arbitrary permit is never shown as the project's own.

#### Scenario: The permit confirms the national value
- **WHEN** 吉林811's city 使照核發日期 reads 2013/09/11 and the national
  使用核發日期 reads 2013-11-12, and permit 102使字第0298號 (發照日期
  ROC 1021112 = 2013-11-12) sits on 吉林段三小段811
- **THEN** the project carries `links.permit` `{permit_no: "102使字第0298號",
  date: "2013-11-12"}`
- **AND** the disagreement flag names the permit as confirming the national
  value

#### Scenario: The permit confirms the city value on a large gap
- **WHEN** the city and national 使照 dates disagree by months and the
  permit's 發照日期 equals the city's value (虎林310: permit 111使字第0140號,
  ROC 1111111 = 2022-11-11; the city reads 2022/11/11, the national 2022/01/11)
- **THEN** the flag names the permit as confirming the city value

#### Scenario: A 雜字 permit does not witness
- **WHEN** a project's site carries a 建字 permit and a later 雜字 permit, and
  the two portals each copied one of them (奇岩13, 龍泉712)
- **THEN** the 建字-origin permit is the witness
- **AND** the 雜字 permit does not enter the match

#### Scenario: An area split attaches one permit per area
- **WHEN** an area-split project carries two 建字 permits, one per area
  (懷生931 東區/西區)
- **THEN** both permits attach

#### Scenario: No permit overlaps the parcel list
- **WHEN** a project's two portal dates disagree and no permit's 地段號
  intersects the project's parcel list (榮星306, 德惠573 — the permit sits on
  parcels the gazette lists under another number)
- **THEN** both portal dates stay
- **AND** the disagreement flag reads 無執照佐證

#### Scenario: A failed download does not abort discovery
- **WHEN** no file of a dataset is held and the data.taipei download fails or times out
- **THEN** the run reports the failure
- **AND** discovery proceeds; no project carries a permit witness

#### Scenario: A held file is read and nothing is asked
- **WHEN** both files are held and a run needs the permits
- **THEN** the run reads the two files and sends no request to data.taipei

#### Scenario: A damaged first download is not kept
- **WHEN** no file of a dataset is held and the answer is an error page, a document that breaks off, or a document with no permit
- **THEN** no file is written and the run reports the reason
- **AND** the next run asks again

#### Scenario: The 開工 date picks the project's own permit
- **WHEN** a project's parcel carries four permits and the city's 開工日期 is
  2020-05-06, and exactly one of the four carries that 開工日期
  (寶清57-13: the city's 使照 2025-06-25 and 開工 2020-05-06 both name
  114使字第0094號, the last of the four)
- **THEN** `links.permit` names 114使字第0094號
- **AND** `links.permit.date` is 2025-06-25, the project's own 使照

#### Scenario: An unresolved tie is marked ambiguous
- **WHEN** a project's parcel carries several permits and the city's 開工日期
  matches none of them, or matches more than one
- **THEN** the project carries no `links.permit`
- **AND** `links.permit.ambiguous` names the candidate permits
- **AND** no permit is shown as the project's own

#### Scenario: The 使照 date never chooses the permit
- **WHEN** a project's parcel carries several permits and exactly one carries
  the city's 使照 date, but the city's 開工 date matches none of them
- **THEN** the project carries no `links.permit`
- **AND** the candidate list names that permit among the candidates

#### Scenario: The permit lies on another 子號 of the same 母號
- **WHEN** a project holds 雙連段二小段 233-2 and 233-20, and the only permit on 母號 233 states 0233-0000 (雙連208, 110使字第0179號)
- **THEN** the permit does not match and the project carries no `links.permit`

#### Scenario: The neighbour's permit shares more 母號 than the project's own
- **WHEN** a project holds 南港段一小段 384, 523 to 526 and their named 子號, one permit states 0384-0000, and a later one states 0525-0003, 0526-0002, 0526-0004 and 0527-0000 (南港384)
- **THEN** `links.permit` names the permit on 0384-0000

#### Scenario: A 子號 of zero is the 母號 itself
- **WHEN** the gazette prints parcel 384 and the permit states 0384-0000
- **THEN** they are the same parcel

## ADDED Requirements

### Requirement: A newer permit file replaces the held one only when nothing is lost

The system SHALL offer a command that asks data.taipei for the permit file of the current year and compares it with the held files. It
SHALL ask for the file of the past years only when the held file of the past years with the new file of the current year does not hold
every held fact, or when no readable file of the past years is held.

A held fact is a permit number of the held files, and for each of its day, its building licence, its parcels and its start of
construction whether the held record states it. The system SHALL replace held files only when each answer is a readable document with at
least one permit and every held fact stands in the two files together afterwards. Otherwise it SHALL leave both held files as they are.
A value that differs in a permit that is still there SHALL NOT be a loss. A held file that is damaged SHALL hold no fact. When a held file
is there and the computer does not give its content, for example because another program has it open, the command SHALL report `failed`,
SHALL ask nothing and SHALL replace nothing: its permits are held, and nobody can compare them.

The system SHALL write no held file before every answer is complete and checked. When both files change, the file of the past years SHALL
take its place first, so that a run that breaks off between the two leaves every held permit in the files.

The command SHALL report one word: `renewed`, `unchanged` when the answers equal the held files byte for byte, `refused` when a held fact
would be lost, or `failed`. With `renewed` it SHALL report how many permit numbers are new, and SHALL name them, at most 100. With
`refused` and `failed` it SHALL report the cause, and a refusal SHALL name missing permits and their count. Other bytes alone SHALL NOT be
reported as a new permit.

A person SHALL be able to run the command by hand. Without an explicit option it SHALL write nothing. A person SHALL be able to accept the
loss of permits by naming each number; a loss that is not named SHALL still be refused.

#### Scenario: New permits arrive

- **WHEN** the current file holds every held permit and 36 more
- **THEN** it replaces the held one, and the report says `renewed` with 36 new numbers
- **AND** the file of the past years is not asked for

#### Scenario: Only the order of the parcels changed

- **WHEN** the new file holds the same permits, and some name their parcels in another order
- **THEN** the report says `renewed` with 0 new numbers

#### Scenario: Nothing changed

- **WHEN** the answer equals the held file byte for byte
- **THEN** the report says `unchanged` and no file is written

#### Scenario: The current file starts again before the past years are complete

- **WHEN** the new current file holds permits of 2027 only, and the served file of the past years ends in 2025
- **THEN** both held files stay byte for byte, and the report says `refused` with the number of missing permits

#### Scenario: The current file starts again and the past years are complete

- **WHEN** the new current file holds permits of 2027 only, and the served file of the past years holds every permit of 2026
- **THEN** both files are replaced, and no held permit is missing

#### Scenario: The run breaks off between the two files

- **WHEN** both files change and the run ends after the first replacement
- **THEN** the two files in the folder still hold every held permit

#### Scenario: The publisher changes the form of a field

- **WHEN** the new file holds every held number, and its parcels cannot be read any more
- **THEN** the report says `refused` and the held files stay

#### Scenario: An answer that is no permit file

- **WHEN** the answer is an error page, a document that breaks off, or a document with no permit
- **THEN** the report says `failed` with the cause and the held files stay

#### Scenario: A person accepts a withdrawn permit

- **WHEN** the served files lack two held permits and a person names one of them as an accepted loss
- **THEN** the report says `refused` and names the other one
- **AND** with both named, the files are replaced

#### Scenario: A look writes nothing

- **WHEN** a person runs the command without the option that allows writing
- **THEN** the report says what a run would do, and no file changes

#### Scenario: Another program has a held file open

- **WHEN** the command cannot open the held file of the current year, and the publisher serves a file that starts again
- **THEN** the command reports `failed` with the cause and sends no request to data.taipei
- **AND** both held files stay as they are
