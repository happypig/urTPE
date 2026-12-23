## MODIFIED Requirements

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

The name guard SHALL keep the two older forms unchanged: a name that declares
**the searched parcel itself** needs no count test when the searched parcel is the
unit's first parcel, and the legacy **stem form**
(a name carrying the pre-subdivision stem) SHALL keep its current behaviour,
because a split unit's own older cases carry that name too. A larger neighbour's
case that it lets in leaves the project again by "A case of another unit leaves
its wrong holder and stays out". A parcel-less name SHALL still be admitted only by
corroboration.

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
- **WHEN** the searched parcel is the unit's first parcel, and a case's name declares it with a count the unit never declared
- **THEN** the case is kept (the count rule does not widen to the exact form)

#### Scenario: The stem form keeps its behaviour
- **WHEN** a case's name carries the pre-subdivision stem of the searched parcel (e.g. 大龍段一小段265地號 while the unit is 265-7), with or without a passing count
- **AND** the searched parcel is the unit's first parcel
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

## ADDED Requirements

### Requirement: A case of another unit leaves its wrong holder and stays out

A project SHALL lose a case when all of these hold: another project of the payload holds the case; the case's name fails the unit rule for this project; the name passes the unit rule for that other project; and this project's own national page does not name the case. A case without a name in any store, and a project without a parcel list, SHALL NOT be decided. The removal SHALL take the case's dates, status, execution data and rewards with it, SHALL derive the project's merged dates again, and SHALL be recorded with the case's name and its owner. The other project's data SHALL NOT change, and the time at which the project's cases were last read SHALL NOT change.

A recorded case SHALL NOT be added to the project again by a parcel search, the fast-track list, the national page, a sibling walk, an offered case or an older cache directory of the same project. When the city's name for the case passes the unit rule for the project, the record SHALL be lifted and the case SHALL join.

The daily refresh SHALL apply the rule over all projects of the payload after it has read them. When it finds more than ten such cases in one run it SHALL remove none and SHALL say so. The emitted payload SHALL carry the record, and SHALL NOT carry a review flag about a case that the project no longer holds.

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
- **WHEN** a case's name does not fit its holder, and no other project holds it or the name does not fit that project either
- **THEN** nothing is removed

#### Scenario: A renamed case returns
- **WHEN** a case is recorded as foreign for a project and a later search returns it with a name that passes the unit rule for that project
- **THEN** the record is lifted and the case joins the project

#### Scenario: Too many at once is a fault, not a finding
- **WHEN** the rule selects eleven cases at the end of one refresh
- **THEN** none is removed, and the run names the count and the command that shows them

### Requirement: A person can name a case that no search returns

A command SHALL admit a case id that a person names for a project. The case SHALL join only when its own case header names a case, that name passes the unit rule for the project, no other project holds the case, and the project has not recorded it as foreign or as rejected. It SHALL join with its status, dates, execution data and rewards, or not at all. The command SHALL show what it would do, and issue no request, unless it is told to apply.

#### Scenario: A case that is under no parcel of its unit
- **WHEN** a person names `10405042` for 玉成段二小段253-1地號等16筆, no parcel search returns it, and its header reads 擬訂…253-1地號等16筆…
- **THEN** the case joins the project and its gazette row of 2022-01-04

#### Scenario: A named case of another unit is refused
- **WHEN** a person names a case for a project and the case header names another unit
- **THEN** the case does not join, and the command names the reason and exits with a failure
