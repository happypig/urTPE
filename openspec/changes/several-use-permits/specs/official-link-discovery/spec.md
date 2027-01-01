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
never repaired by inference. A permit that names a
building licence of the project is no inference, and the next paragraphs govern
it.

After the licences of each project exist, the system SHALL collect the
project's **own** use permits: every 建字 permit whose `原核發執照` names a
licence in `links.licences`, beside the permits the parcel match attached. A
permit that another project's own permit or the guard of the neighbour
(`most_held` with the later licence) removed from the parcel match SHALL NOT
come back through the licences: the licence of the neighbour is not in the
project's `links.licences` (福和165 and 福和10-1). `links.permit.permits` SHALL
hold each own permit as a record `{no, date, by, licence}` in the order of their days; `licence` is the permit's
`原核發執照`. `by`
SHALL be `licence` when the permit's building licence is the project's by that licence's own parcels, and `parcels`
when only the parcel match of use permits supports the record. The list
SHALL be derived and assigned on every run that reads the permit files, so a
value of a reloaded payload never survives a rebuild that found a different
list (rebuild-renews-cached-values).

Of the own permits the system SHALL name at most one the **lead**: the one
permit whose day equals the city's 使照核發日期 when exactly one does; else the
one whose 開工日期 equals the city's 開工日期 when exactly one does; else the
witness the parcel match chose when it is an own permit; else none. Both city
dates SHALL be read from the milestone **source map** (the case that holds each
value), as the 開工 rule does, not from the merged milestone dict. When there is
a lead, `links.permit` SHALL carry its `permit_no` and `date`; when there is
none, `links.permit` SHALL carry no `permit_no`. The key `ambiguous` SHALL NOT
be written: every own permit shows with its day, so the word 無法確定 states
nothing the list does not show better.

The lead is what the page and the dashboard read. The **disagreement flag**
SHALL be derived from every own permit, never from the lead alone: a lead named
by the city's own 使照 date could not disagree with that date by construction.
When each portal value is confirmed by a different own permit, the flag SHALL
name each confirming permit. The 開工 date rule and the parcel match keep their
place in the lead choice above.

The system SHALL **NOT** let the city's 使照 date choose the **witness** of the
disagreement flag or take part in the parcel match. It names at most the lead,
and the flag reads every own permit, so a disagreement always surfaces.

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
  intersects the project's parcel list, and none names a licence of the project (the permit of 榮星306 sits on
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
- **WHEN** a project's parcel carries several own permits and the lead rules
  name none (萬隆463: three permits, two share the city's 使照 day and no
  開工 date matches)
- **THEN** `links.permit` carries no `permit_no` and no `ambiguous` key
- **AND** `links.permit.permits` holds each own permit with its day
- **AND** no permit shows as the project's own beyond the others

#### Scenario: The 使照 date never chooses the permit
- **WHEN** a project holds several own permits and the city's 使照 day names
  one of them the lead (懷生931: 105使字第0086號 of 2016-05-17, beside
  104使字第8588號 of 2015-05-22 and 105使字第0011號 of 2016-01-11)
- **THEN** the disagreement flag is derived from every own permit, never from
  the lead alone
- **AND** the flag names 105使字第0086號 as confirming the city value and
  105使字第0011號 as confirming the national value

#### Scenario: The permit lies on another 子號 of the same 母號
- **WHEN** a project holds 雙連段二小段 233-2 and 233-20, and the only permit on 母號 233 states 0233-0000 (雙連208, 110使字第0179號)
- **THEN** the permit does not match and the project carries no `links.permit`

#### Scenario: The neighbour's permit shares more 母號 than the project's own
- **WHEN** a project holds 南港段一小段 384, 523 to 526 and their named 子號, one permit states 0384-0000, and a later one states 0525-0003, 0526-0002, 0526-0004 and 0527-0000 (南港384)
- **THEN** `links.permit` names the permit on 0384-0000

#### Scenario: A 子號 of zero is the 母號 itself
- **WHEN** the gazette prints parcel 384 and the permit states 0384-0000
- **THEN** they are the same parcel

#### Scenario: The plots have one new number
- **WHEN** no permit shares a parcel with the project, the project holds the
  licence 101建字第0053號, and one permit on another parcel number names that
  licence (吉林705: the permit is on parcel 923)
- **THEN** `links.permit` names that permit
- **AND** `links.licences` is the same as without it

#### Scenario: Several permits name the licences
- **WHEN** a project's licences are named by two or three permits (敦化363-1:
  114使字第0058號 and 114使字第0062號; 圓環103-2: three permits, and the parcel
  match found none)
- **THEN** `links.permit.permits` holds each of them with its day, in the order
  of their days
- **AND** `links.permit` names the lead the lead rules choose, or no `permit_no`
  when they name none

#### Scenario: The licence of a neighbour brings no permit
- **WHEN** a permit names a licence that is not in the project's `links.licences`
  (福和165 and the licence of 福和10-1)
- **THEN** the project takes neither the lead nor a list entry from that permit

#### Scenario: The flag follows the permit
- **WHEN** the two portal dates differ and the permit is found through the licence
- **THEN** the flag names that permit, and no flag with 無執照佐證 stays

#### Scenario: Each portal value is confirmed by a different own permit
- **WHEN** a project holds two own permits, one of the city's day and one of
  the national portal's day (奇岩13: 103使字第0151號 of 2014-06-19 and
  101使字第0158號 of 2012-06-08; the city reads 2014/06/19, the national
  101.06.08)
- **THEN** the disagreement flag names each confirming permit
- **AND** the lead is the permit of the city's day

#### Scenario: A second permit of the same licence
- **WHEN** a project holds two own permits that name the same licence (奇岩13,
  南港566: 113使字第0093號 of 2024-05-31 and 114使字第0136號 of 2025-08-29)
- **THEN** both records stand in `links.permit.permits`
- **AND** the lead is the permit of the city's 使照 day

#### Scenario: The lead follows the 開工 date of the project
- **WHEN** a project holds two own permits, the city states no 使照 day, and
  exactly one own permit carries the city's 開工日期 (大龍265: 115使字第0213號
  starts 2022-04-27, 115使字第0063號 starts 2022-06-14, the city's 開工 is
  2022/04/27)
- **THEN** `links.permit` names 115使字第0213號

#### Scenario: The list renews itself on every run
- **WHEN** a reloaded payload carries an own-permit list of an earlier run, and
  the permit files name a different list for the project
- **THEN** the emission holds the new list, and no record of the old list
  survives when its permit is no own permit any more

#### Scenario: One own permit of two buildings of a site
- **WHEN** a project holds two own permits of two licences, and the parcel match
  chose the one of the other building because it was its only candidate
  (懷生931 before this change: 104使字第8588號)
- **THEN** the lead is the permit of the city's 使照 day, not the parcel
  candidate
- **AND** `links.permit.permits` holds both permits of the site's buildings with
  their days
