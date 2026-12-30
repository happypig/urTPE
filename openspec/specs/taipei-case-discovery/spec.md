# taipei-case-discovery Specification

## Purpose
Discovers city-platform (臺北市都市更新審議服務平台, gis.uro.taipei) case_ids and
milestone timelines directly from the platform's internal `ashx` JSON APIs —
searching by land parcel (地段小段 + 母號 + 子號) rather than scraping
JavaScript-rendered pages or depending on the national portal — so every
project with a stable parcel basis gets authoritative milestone dates without
manual curation.
## Requirements
### Requirement: Search city cases by land parcel via the Taipei JSON API

The system SHALL discover city-platform case_ids by POSTing to the Taipei
platform's `ashx/Get_updcase_list.ashx` endpoint with the project's 地段小段
and first parcel, extracting numeric detail ids from each result's `details`
URL.

The search SHALL ask for **every parcel of the unit**, not only the first one
the gazette prints. A case the city indexes under a parcel other than the
unit's first is the same unit's case: the 臨沂段三小段412 case is indexed
under parcel 414, and the 復興段一小段3 case is indexed under parcels 7, 7-1
and 20-3. The unit's first parcel SHALL be asked in every run. The other
parcels (the **additional parcels**) SHALL be asked over successive runs, within
a stated limit per run, and a unit SHALL NOT be described as fully searched while
one of them has not been answered.

The limit, the order and the admission rule for additional parcels apply to first
discovery, to the refresh and to the catch-up command. They do not apply to the node
resolver's all-parcel step (`official-link-discovery`), which still asks every
parcel of the node and accepts a case on its name and approval date.

Additional parcels that were never answered SHALL be asked before answered ones,
in an order that spreads over the unit's parcel list: the last parcel, then the
middle of the widest gap between parcels already asked. Neighbouring parcels
usually sit in one zone of a unit and return the same cases (measured 2026-12-23
on 17 multi-zone units: the first parcel alone returns 99 of their 112 cases, the
first and the last together return 111).

The search SHALL ask for **both section forms the unit is known under** when
the gazette's 案名 and 地號 columns disagree. The 案名 says 河堤五小段 and the
地號 cell says 河堤段五小段; the city indexes the 地號 cell's form. A search
that returns nothing under the 案名's form SHALL retry the 地號 cell's form
before the unit is declared unresolved.

The search SHALL ask for **the section form the city uses** when the gazette
omits the 段 from the 段 name. The gazette prints 吳興一小段 where the city
indexes 吳興段一小段. A section that already carries its 段 SHALL NOT gain
another form — the city keeps the 段 the gazette prints (臨沂段三小段), so no
request is spent on an alternative.

The search SHALL continue to the next form while a form yields **no case that
survives the name guard**. A body of another unit's cases is not an answer:
the search for 萬華段一小段 returns five cases of other units, and the unit's
own case lives under the 地號 cell's form.

The name guard SHALL keep a case whose own name declares **any of the unit's
own parcels**, not only the searched one, **and whose declared count passes the
count rule**: the name's `等N筆`, or one of its `原N筆`, SHALL equal the unit's
count at any approval — a count the unit's caches hold or the count of the
unit's own land core. The city indexes a case under whichever parcel it lists
first, and that is not always the unit's first: 臨沂段三小段412's case
10305021 is indexed under 414 while its name declares 412, and its count
matches the unit's, so the guard keeps it. A name that declares an own parcel
and a count the unit never declared SHALL be refused and named in the rejected
evidence: it is the shape of the 54 pairs the count rule refuses (measured
2026-11-24, e.g. 正義段三小段418's neighbour 419等9筆 against the unit's 10).

The name guard SHALL keep the two older forms without a count test: a name that declares
**the searched parcel itself** needs none when the searched parcel is the
unit's first parcel, and the legacy **stem form**
(a name carrying the pre-subdivision stem) needs none either,
because a split unit's own older cases carry that name too. A larger neighbour's
case that it lets in leaves the project again by "A case of another unit leaves
its wrong holder and stays out". A parcel-less name SHALL still be admitted only by
corroboration.

The name guard SHALL refuse a name that **stands in another section**, whichever of the
three parcel forms (the searched parcel, the stem, an own parcel) it has. A parcel number
names a piece of land only together with its section, and the city's answer to a parcel
search can hold cases of a wide area: the answer for 文林段四小段176 also held
`11106281` and `11501007`, which are 振興段四小段176 (measured 2026-12-25: 258 pairs of a
printed case and a unit of its district had a passing number and another section). A name
stands in another section when it states at least one land section and none of the
sections it states is one of the unit's sections. A **land section** is a 段 name that
stands directly before a parcel number with 地號, so a road (`木新路三段95巷`) is none.
**The unit's sections** are all the section forms that the search asks for: the 案名's,
the 地號 cell's, and the other spellings of both. When the caller names none, the
section of the unit's land core SHALL be the only one. A name that states no land section
SHALL be decided by the other rules alone. A refused case SHALL be named in the rejected
evidence with a reason that names the section.

A case returned **only under an additional parcel** SHALL be admitted by the unit
rule alone: its name's land core matches the unit's at the link threshold, or it
declares the unit's own section, one of the unit's own parcels and a count that
passes the count rule. Neither the searched-parcel form nor the stem form SHALL
admit it, because each additional parcel would widen both (measured 2026-12-23:
the two forms would admit 3 cases of other applications over 17 units, e.g.
`09703171` 21地號等25筆 for 中正段一小段446-1; the unit rule admits none). Such a case
SHALL NOT be admitted when another project holds it, or when the project's own
view gate rejected it. Admission puts the case in the project's case list; which
node it binds to stays the resolver's decision.

A case refused under an additional parcel SHALL be named in the run report and kept
with the project's search record. It SHALL NOT be added to `search_rejected`: that
list is shown on the project and feeds its review flags, and every additional parcel
would add the names of neighbouring units to it.

A case declaring a parcel of a DIFFERENT unit SHALL still be dropped.

A case found under a parcel or a section form other than the node's own SHALL
still be accepted only on the resolver's own name-and-date acceptance test.

When the caller passes no counts, the count rule SHALL fall back to the unit's
own land-core count alone (the narrower rule, the same fallback the §8 gate
uses); this state is a named behaviour, not a silent widening.

#### Scenario: Parcel search returns r_progress cases
- **WHEN** the system searches 玉泉段二小段 with 母號 40
- **THEN** numeric case_ids are extracted from `r_progress_detail.aspx?case_id=<digits>` detail URLs

#### Scenario: Internal codes are not used as detail ids
- **WHEN** an entry's `case_id` field is an internal code but its `details` URL carries a numeric id
- **THEN** the numeric id is used

#### Scenario: Non-progress cases are filtered out
- **WHEN** an entry's details URL does not point at `r_progress_detail.aspx`
- **THEN** it is excluded

#### Scenario: A case indexed under another parcel of the same unit is found
- **WHEN** the unit 臨沂段三小段 declares parcels 412, 412-1, 413, 413-1, 414, 414-1, 415, 415-1, 418, 419, 420 and 421, and the search for 412 returns no case naming 412 while the search for 414 returns case 10305021
- **THEN** the search over the unit's parcels finds case 10305021
- **AND** the case is offered to the resolver for acceptance

#### Scenario: A case indexed under the 地號 cell's section is found
- **WHEN** the 案名 says 河堤五小段 and the 地號 cell says 河堤段五小段, and the search for 河堤五小段 returns nothing while the search for 河堤段五小段 returns case 11005053
- **THEN** the search over the unit's section forms finds case 11005053

#### Scenario: A case indexed under the section form the city uses is found
- **WHEN** the 案名 says 吳興一小段 and the city indexes 吳興段一小段, and the search for 吳興一小段 returns nothing while the search for 吳興段一小段 returns case 10611051
- **THEN** the search finds case 10611051

#### Scenario: A section that already carries its 段 is asked once
- **WHEN** the section is 臨沂段三小段
- **THEN** the search asks for 臨沂段三小段 only

#### Scenario: The walk continues past a body the guard empties
- **WHEN** the search for 萬華段一小段 parcel 519-2 returns five cases whose names declare other parcels, and the search for the 地號 cell's form 萬大段一小段 returns case 10903061
- **THEN** the search finds case 10903061

#### Scenario: A case naming another of the unit's own parcels is kept
- **WHEN** the search for 臨沂段三小段 parcel 414 returns case 10305021, whose name declares parcel 412, and 412 is one of the unit's own parcels, and the name's declared count equals a count the unit declared at one of its approvals
- **THEN** the case is kept

#### Scenario: A case of another unit is still dropped
- **WHEN** the search for 吳興一小段 parcel 330 returns a case whose name declares 58, and 58 is not one of the unit's parcels
- **THEN** the case is dropped and named in the rejected evidence

#### Scenario: An own-parcel name with an undeclared count is refused
- **WHEN** the search for 正義段三小段 parcel 418 returns case 09810291, whose name declares parcel 419 (one of the unit's own parcels) with the count 等九筆 (9), and the unit's counts at every approval are 10
- **THEN** the case is refused with a reason naming the count, and is recorded in `search_rejected`
- **AND** the refusal does not depend on which parcel the search asked for

#### Scenario: A count of an earlier approval passes the guard
- **WHEN** a case's name declares one of the unit's own parcels with a count the unit declared at an earlier approval (a count its cache holds), as 華興段一小段8's case 09708111 does with 13
- **THEN** the case is kept

#### Scenario: The searched parcel itself needs no count
- **WHEN** the searched parcel is the unit's first parcel, and a case's name declares it in one of the unit's sections with a count the unit never declared
- **THEN** the case is kept (the count rule does not widen to the exact form)

#### Scenario: The stem form keeps its behaviour
- **WHEN** a case's name carries the pre-subdivision stem of the searched parcel (e.g. 大龍段一小段265地號 while the unit is 265-7), with or without a passing count
- **AND** the searched parcel is the unit's first parcel
- **AND** the name states one of the unit's sections
- **THEN** the guard's verdict is the one it gives today, whichever way it falls (a neighbour's case that it lets in is removed over all projects, not refused here)

#### Scenario: No counts passed falls back to the land-core count
- **WHEN** the caller passes the unit's parcels without counts and the case name declares an own parcel with a count equal to the unit's land-core count
- **THEN** the case is kept
- **AND** when the count differs from the land-core count, the case is refused

#### Scenario: A zone listed only under another parcel is found
- **WHEN** the unit is 大安區-懷生段二小段-16 with parcels 16, 17-1, 17-5, 44, 45 and 45-2, the search for 16 does not return `09503209` or `11301131`, and the search for 45-2 returns both with names declaring 16地號等6筆
- **THEN** both cases join the unit

#### Scenario: The last parcel is asked first
- **WHEN** no additional parcel of a unit with parcels 463, 466, 471, 499 and 500 was ever asked, and a run may ask two
- **THEN** the run asks 463, then 500, then 471

#### Scenario: Another application on part of the land is refused
- **WHEN** the search for an additional parcel 21-1 returns `09703171`, whose name declares 21地號等25筆, and the unit never declared 25 parcels
- **THEN** the case is not admitted, although its name carries the searched parcel's stem
- **AND** it is named in the run report and in the search record, and `search_rejected` is unchanged

#### Scenario: An additional parcel is asked under the cell's section too
- **WHEN** the 案名 and the 地號 cell name different sections, and the search for an additional parcel under the 案名's section returns only cases the unit rule refuses
- **THEN** the same parcel is asked under the 地號 cell's section before it is recorded as answered

#### Scenario: The resolver still asks every parcel
- **WHEN** a node is unresolved after its first three steps and its unit has 12 parcels
- **THEN** the resolver's all-parcel step may ask all 12, whatever the limit for additional parcels is

#### Scenario: A case another project holds is not taken
- **WHEN** the search for an additional parcel returns a case that passes the unit rule and another project holds it
- **THEN** the case is not added to this unit
- **AND** the report names the case and the project that holds it

#### Scenario: The same parcel number in another section is refused
- **WHEN** the search for 文林段四小段 parcel 176 returns `11501007`, whose name declares 振興段四小段176地號等22筆
- **THEN** the case is refused with a reason naming the section, and is recorded in `search_rejected`
- **AND** the unit's own case `10601042` (文林段四小段176地號等13筆) of the same answer is kept

#### Scenario: Another section refuses the stem form and the own-parcel form too
- **WHEN** a unit of 吉林段四小段 has the first parcel 63-1 and the search returns a case of 長安段二小段63地號等14筆
- **THEN** the case is refused, although 63 is the stem of the searched parcel
- **AND** a case of another section that names one of the unit's own parcels with a count of the unit is refused as well

#### Scenario: A name in the 地號 cell's section is kept
- **WHEN** a unit's 案名 says 玉成段二小段 and its 地號 cell says 玉成段一小段, and the search returns a case whose name declares the unit's first parcel in 玉成段一小段
- **THEN** the case is kept

#### Scenario: A name with two sections is kept when one is the unit's
- **WHEN** a case's name declares parcels in 中正段一小段 and in 臨沂段二小段, and the unit's section is 中正段一小段
- **THEN** the section rule does not refuse the case

#### Scenario: A road is not a section
- **WHEN** a case's name reads 木新路三段95巷南側地區 and states no parcel with 地號
- **THEN** the section rule does not decide it, and corroboration alone does

#### Scenario: The walk goes on past a body of another section
- **WHEN** the search under the 案名's section returns only cases that stand in another section, and the search under the 地號 cell's section returns the unit's own case
- **THEN** the search finds the unit's own case

### Requirement: Fetch milestone timelines per case via the Taipei JSON API

The system SHALL fetch each case's 階段辦理過程 timeline by POSTing its case_id
to `ashx/Get_project168_second.ashx`, mapping response fields to labelled
milestones via the fixed field map, skipping empty values, and normalising ISO
datetimes to dates.

#### Scenario: Milestones resolve for a known case
- **WHEN** the timeline for case_id 10110181 is fetched
- **THEN** labelled milestones including 核定日期 2020/11/17 are returned

#### Scenario: Empty fields produce no milestones
- **WHEN** a response row has empty date fields
- **THEN** those labels are omitted

#### Scenario: Error or malformed response yields empty dict
- **WHEN** the API errors after retries or returns non-JSON
- **THEN** the milestone dict is empty and discovery continues

### Requirement: Handle compressed responses

The system SHALL detect gzip-compressed HTTP bodies via magic bytes and
decompress before decoding.

#### Scenario: Gzipped body is decompressed
- **WHEN** a body starts with gzip magic bytes
- **THEN** it is decompressed before UTF-8 decoding

### Requirement: A second id source, confirmed by the case header

The system SHALL discover city-platform case ids from a **second source** when
the parcel search does not return them: the city's 168 list
(`ashx/Get_project168.ashx`), whose entries name the case ids of the 168
fast-track programme.

A case id from that list SHALL enter the project's case ids only when its own
case header (`ashx/get_project168_top.ashx`) confirms it: the header SHALL
return a row that names the case and carries its 案名. A header that returns
nothing SHALL NOT confirm the id, and the id SHALL NOT enter the case list.

The header confirmation exists because the list is a register of cases, not of
the project's cases: an id can name a case in another unit. The 案名 the header
carries is the city's own name for the case, and it is what the resolver's
name step matches against.

The id SHALL be **appended** to the project's case list, never inserted — the
positional fallback binds by index, so the existing ids keep their positions.

#### Scenario: A case the parcel search omitted is confirmed and added

- **WHEN** the parcel search for a project returns no case id, and the 168 list
  names an id whose header returns a row with the case's 案名
- **THEN** the id is appended to the project's case list
- **AND** the id's milestones are read like every other case's

#### Scenario: An unconfirmed id is not added

- **WHEN** an id from the 168 list has no header row
- **THEN** the id does not enter the project's case list
- **AND** the case is named in the refresh report as unconfirmed

#### Scenario: An id the search already returned is not added twice

- **WHEN** the 168 list names an id the parcel search already returned
- **THEN** the id is not appended a second time

#### Scenario: The existing ids keep their positions

- **WHEN** an id is appended to a project's case list
- **THEN** the ids already in the list keep their order

### Requirement: A third id source, the national portal's title search

The system SHALL discover city-platform case ids from a **third source** when
the parcel search and the 168 list both return nothing: the national portal's
own search (`twur.nlma.gov.tw/zh/urban/rebuild/0?title=<段小段>&city_id=2`),
whose result pages name the unit's view id and whose 相關連結 block names the
city case ids.

The 懷生段一小段928 case is not indexed by the parcel search under any
section form the gazette prints. The portal's title search finds it, and the
page's 相關連結 names case 10002141.

The portal's title search returns **every unit in the 段小段**, not the one
asked for: 臨沂段三小段's page names four units (412, 318, 370, …) and
懷生段一小段's names four (928, 121-4, 32, 931). A row of another unit is
not this project's case, so a row SHALL be scoped by the unit's own parcel —
the same scope the 168 list uses, and for the same reason.

An id read from a portal page SHALL enter the project's case ids only when
the case's own header (`ashx/get_project168_top.ashx`) confirms it: the header
SHALL return a row that names the case and carries its 案名. A header that
returns nothing SHALL NOT confirm the id.

The id SHALL be **appended** to the project's case list, never inserted.

#### Scenario: A case the parcel search does not index is found by the portal

- **WHEN** the parcel search for 懷生段一小段 parcel 928 returns nothing under
  every section form the gazette prints, and the national portal's title
  search returns a view page whose 相關連結 names case 10002141
- **THEN** the id is read from the page
- **AND** the header for 10002141 returns a row naming the case, so the id is
  appended to the project's case list

#### Scenario: A row of another unit is not read

- **WHEN** the national portal's title search for 懷生段一小段 returns a page
  for parcel 931, and the unit's own parcel is 928
- **THEN** that page's ids are not read, and its view id is not recorded

#### Scenario: A portal id without a header confirmation is not added

- **WHEN** the national portal's title search returns a view page whose
  相關連結 names an id whose header returns no row
- **THEN** the id does not enter the project's case list
- **AND** the case is named in the refresh report as unconfirmed

#### Scenario: The portal's own view id is recorded too

- **WHEN** the national portal's title search returns a view page for the unit
- **THEN** the view id and its URL are recorded on the project
- **AND** the national milestones read from that page are recorded

### Requirement: The parcels already searched are recorded per project

The system SHALL record, for each project, which additional parcels the city
platform answered and on which date, keyed by section and parcel. A parcel that
returned no case SHALL be recorded as answered. A search that failed SHALL NOT be
recorded, so a later run asks again. An answer that is not a case list, such as a
block page or an error page, SHALL count as a failed search and never as an empty one. The record SHALL be kept apart from the
project's cached cases: a search that adds no case SHALL leave the cached cases'
last-write time unchanged, because that time is how a run reports caches that
predate the gazette and how the status page reports cache age. A project with no
record SHALL be treated as one whose additional parcels were never asked. A
missing or unreadable record SHALL cost repeated searches only, never a case.

#### Scenario: The next run continues where the last one stopped
- **WHEN** one run answered parcels 500 and 471 of a unit with parcels 463, 466, 471, 499 and 500, and a second run may ask two more
- **THEN** the second run asks 463, 466 and 499

#### Scenario: A failed search is asked again
- **WHEN** the search for an additional parcel times out
- **THEN** the parcel is not recorded, and a later run asks for it again

#### Scenario: An empty answer is an answer
- **WHEN** the platform answers a parcel search with no case
- **THEN** the parcel is recorded as answered on that date

#### Scenario: A block page is not an empty answer
- **WHEN** the platform answers a search for an additional parcel with a page that is not a case list
- **THEN** the search counts as failed, the parcel is not recorded, and a later run asks for it again

#### Scenario: A search that finds nothing does not make a cache look fresh
- **WHEN** a run searches additional parcels of a project last written before the gazette's date, and no case joins
- **THEN** the project is still counted among the caches that predate the gazette

#### Scenario: A project's parcels change
- **WHEN** a new approval adds a parcel to a unit whose other parcels were all answered
- **THEN** the new parcel is the first additional parcel the next run asks for

### Requirement: A command searches the parcels no refresh reaches

The system SHALL offer a command that searches additional parcels for every
project in the payload, whether or not one of its cases awaits an approval. It
SHALL run as a dry run unless told to apply: the dry run SHALL issue no request,
write no file, and report how many projects and parcels were never answered.

When applied, it SHALL work in rounds: one never-answered parcel for each project,
then a second one, so a run that stops early has covered many projects. The next run SHALL
finish that round before it asks any project for a further parcel. It SHALL stop
at a stated number of searches or after a stated time, SHALL wait between requests,
and SHALL stop after 3 failed searches. It SHALL hold the single-writer lock and write nothing when
another run holds it. It SHALL copy a project's cached cases to a dated backup
before it changes them. It SHALL add a case by the rule for additional parcels, append-only, with its
name, schedule, header, milestones, implementation and rewards, and it SHALL NOT
re-read, remove or re-decide a case the project already holds. A case whose reads fail,
or whose header names no case, SHALL NOT be added, and its parcel SHALL stay unanswered;
an added case with no milestones SHALL be named in the report. It SHALL NOT emit or
commit the dataset; it SHALL name the rebuild command when it added a case.

#### Scenario: The dry run is offline
- **WHEN** the command runs without being told to apply
- **THEN** it reports the projects and parcels never answered, issues no request and writes no file

#### Scenario: A round covers every project before any project gets a second parcel
- **WHEN** 600 projects have an unanswered additional parcel and the limit is 600 searches
- **THEN** each of the 600 projects is searched once

#### Scenario: A run that stopped inside a round is finished first
- **WHEN** a run stops after 417 of 600 projects, one of them without an answer, and the command runs again
- **THEN** it asks for one parcel of that project and of each of the other 183 before any other project gets a second one

#### Scenario: A resolved project that no refresh selects is reached
- **WHEN** every cached case of 文山區-萬隆段二小段-463 is approved, and `09210152` is listed only under 466, 471 and 500
- **THEN** the command's first round asks for 500 and adds `09210152`

#### Scenario: A stalling platform ends the run
- **WHEN** a third search fails in one run
- **THEN** the command issues no further search, keeps what it already found and recorded, and reports that it stopped early

#### Scenario: A block page does not become an empty case
- **WHEN** the search returns a new case of the unit and the read of its header returns no case name
- **THEN** the case is not added, and a later run asks for its parcel again

#### Scenario: A held case is left alone
- **WHEN** the command adds a case to a project
- **THEN** every case the project already held keeps its place, dates and status

#### Scenario: A second run repeats nothing
- **WHEN** every additional parcel of every project has been answered and the command is applied again
- **THEN** it issues no request

#### Scenario: The lock is held
- **WHEN** another run holds the single-writer lock
- **THEN** the command exits with the lock code and writes nothing

### Requirement: A case of another unit leaves its wrong holder and stays out

A project SHALL lose a case when the case's name fails the unit rule for this project, this project's own national page does not name the case, and one of these two proofs holds:

- **another holder**: another project of the payload holds the case, and the name passes the unit rule for that other project;
- **another section**: the name states at least one land section, and none of the sections it states is one of this project's sections, as the search guard reads both. No other project needs to hold the case, because the other place can have no approval yet.

A case without a name in any store, and a project without a parcel list, SHALL NOT be decided. The proof of another section SHALL NOT be used for a project whose section forms the caller does not give. The removal SHALL take the case's dates, status, execution data and rewards with it, SHALL derive the project's merged dates again, and SHALL be recorded with the case's name and its owner. The recorded owner SHALL be empty when the proof is another section and no holder fits, and a report SHALL then say that the case stands in another section. The other project's data SHALL NOT change, and the time at which the project's cases were last read SHALL NOT change.

A recorded case SHALL NOT be added to the project again by a parcel search, the fast-track list, the national page, a sibling walk, an offered case or an older cache directory of the same project. When the city's name for the case passes the unit rule for the project, the record SHALL be lifted and the case SHALL join.

The daily refresh SHALL apply the rule over all projects of the payload after it has read them. When it finds more than ten such cases in one run, by both proofs together, it SHALL remove none and SHALL say so. The emitted payload SHALL carry the record, and SHALL NOT carry a review flag about a case that the project no longer holds.

#### Scenario: A larger neighbour's cases leave the unit that was split from it
- **WHEN** 大龍段一小段265-7 (2筆, earlier 8筆) and 265地號等30筆 both hold `11411016`, whose name declares 265地號等30筆(原27筆)
- **THEN** the case leaves 265-7 and stays with 265地號等30筆
- **AND** 265-7 shows 核定日期 2012/04/26, the date of its own case

#### Scenario: The next search does not bring it back
- **WHEN** the search for parcel 265-7 returns the six recorded cases and the five own cases
- **THEN** the project holds the five own cases, and none of the six is reported as added

#### Scenario: A case that the national page names stays
- **WHEN** 萬隆段二小段623 holds `09611281`, whose name declares 519地號等56筆, and the national page of 623 names that case
- **THEN** the case stays with both projects

#### Scenario: A case without a fitting owner stays
- **WHEN** a case's name does not fit its holder, the name does not stand in another section, and no other project holds the case or the name does not fit that project either
- **THEN** nothing is removed

#### Scenario: A renamed case returns
- **WHEN** a case is recorded as foreign for a project and a later search returns it with a name that passes the unit rule for that project
- **THEN** the record is lifted and the case joins the project

#### Scenario: Too many at once is a fault, not a finding
- **WHEN** the rule selects eleven cases at the end of one refresh
- **THEN** none is removed, and the run names the count and the command that shows them

#### Scenario: A case of another section leaves without a second holder
- **WHEN** 文林段四小段176 holds `11106281` and `11501007`, whose names declare 振興段四小段176地號等22筆, and no other project holds them
- **THEN** both cases leave the project, and the records hold their names and no owner
- **AND** no merged date of the project comes from either case

#### Scenario: A case in the 地號 cell's section stays
- **WHEN** the 案名 and the 地號 cell of a project name different sections, and the project holds a case whose name states the cell's section
- **THEN** the proof of another section does not hold

#### Scenario: Unknown sections decide nothing
- **WHEN** the caller gives no section forms for a project, and the project holds a case whose name states another section than its land core
- **THEN** the case leaves only by the proof of another holder

### Requirement: A person can name a case that no search returns

A command SHALL admit a case id that a person names for a project. The case SHALL join only when its own case header names a case, that name passes the unit rule for the project, no other project holds the case, and the project has not recorded it as foreign or as rejected. It SHALL join with its status, dates, execution data and rewards, or not at all. The command SHALL show what it would do, and issue no request, unless it is told to apply.

#### Scenario: A case that is under no parcel of its unit
- **WHEN** a person names `10405042` for 玉成段二小段253-1地號等16筆, no parcel search returns it, and its header reads 擬訂…253-1地號等16筆…
- **THEN** the case joins the project and its gazette row of 2022-01-04

#### Scenario: A named case of another unit is refused
- **WHEN** a person names a case for a project and the case header names another unit
- **THEN** the case does not join, and the command names the reason and exits with a failure

### Requirement: A unit's own parcels include the former parcels its name states

The list of a unit's own parcels SHALL hold the parcels of its latest approval's 地號 cell, the first parcel first, and after them the former parcels that the 案名 of that approval states after 原 (`(原519地號等23筆)`, `274地號(原215-2地號)`). A former parcel SHALL be added only when the section in force at that place of the name is the unit's own section. A count after 原 (`(原35筆)`) SHALL NOT be read as a parcel, and a parcel SHALL NOT be listed twice.

The list SHALL then hold the **first parcel** of each earlier approval of the unit, because the city names a case by the first parcel that the unit had at that time and does not rename it. Such a parcel SHALL be added only when that approval lies in the unit's own section and its own 地號 cell holds the parcel. No other parcel of an earlier approval SHALL be added: a parcel that left the unit can be the first parcel of a neighbour today. A node that is no approval of the gazette SHALL NOT add a parcel. The order of these parcels SHALL NOT depend on the order of the records.

Every rule and every search that uses the unit's own parcels SHALL use this list. The count rule SHALL apply to a former parcel, and to the first parcel of an earlier approval, as it does to any other own parcel. The first-parcel search SHALL NOT change.

#### Scenario: A unit renamed after a parcel merger
- **WHEN** the latest 案名 of a unit in 萬隆段二小段 reads `461地號1筆…(原468地號等58筆)` and its 地號 cell holds 461 only
- **THEN** the unit's own parcels are 461 and 468
- **AND** the city's case `…468地號等58筆…` passes the unit rule, because 58 is one of the unit's counts

#### Scenario: A former parcel of another section
- **WHEN** a unit in 中正段一小段 is named `中正段一小段44地號1筆(原5筆)及臨沂段二小段227地號等3筆(原224-1地號等18筆)`
- **THEN** 224-1 is not added to its own parcels

#### Scenario: A count is not a parcel
- **WHEN** a 案名 reads `689地號(原726地號)等40筆(原35筆)`
- **THEN** 726 is a former parcel and 35 is not

#### Scenario: A former parcel with a foreign count
- **WHEN** a case names the unit's section, a former parcel of the unit, and a count that the unit never had
- **THEN** the case is refused, as for any other own parcel

#### Scenario: A unit that an earlier approval names by another first parcel
- **WHEN** a unit in 犁和段一小段 was approved in 2009 as `165地號等20筆`, with 165 in its 地號 cell, and its latest approval reads `102地號等3筆` with the cell 102, 159, 161
- **THEN** the unit's own parcels are 102, 159, 161 and 165
- **AND** the city's case `…165地號等20筆…` passes the unit rule, because 20 is one of the unit's counts

#### Scenario: A parcel that left the unit
- **WHEN** the approval of 福和段一小段 165地號等26筆 of 2007 holds the parcel 10-1 in its 地號 cell, the latest approval does not, and 10-1地號等26筆 is another unit today
- **THEN** 10-1 is not one of the own parcels of the unit 165
- **AND** the case `…10-1地號等26筆…` is refused for it, although 26 is one of its counts

#### Scenario: A misprinted first parcel
- **WHEN** an earlier 案名 reads `木柵段三小段385地號等5筆` and the 地號 cell of the same row holds 389, 390, 391, 398 and 412
- **THEN** 385 is not added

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

