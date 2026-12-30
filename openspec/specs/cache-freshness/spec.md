# cache-freshness Specification

## Purpose

How the pipeline notices that a link cache predates the gazette it is emitting
for, and how a targeted refresh re-derives the case milestones such a cache is
missing — so a newly approved case is bound to its record instead of falling to
the positional fallback.
## Requirements
### Requirement: A cache written before the gazette is reported

The system SHALL report, in the run output, how many project caches were last
written before the publication date being emitted for, because such a cache's
case milestones were captured before any approval published since. The signal
SHALL be the cache file's last-write time: a project cache stores no publication
date field (measured 2026-11-02 — none of the 726 caches carries one), so a
requirement phrased on a stored date would be inert on every real cache. The
report SHALL NOT refresh anything: a refresh is an explicit act, separate from
emission.

#### Scenario: Caches predate the gazette being emitted

- **WHEN** an emission runs for a gazette and project caches were last written before that publication date
- **THEN** the run reports how many caches predate it, and names the refresh command
- **AND** the emission proceeds — the report is informational, not a refusal

#### Scenario: A cache was written on or after the gazette

- **WHEN** a project cache was last written on or after the gazette being emitted
- **THEN** it is not counted as predating it

### Requirement: The targeted refresh selects caches awaiting an approval

The refresh pass SHALL select a project cache when at least one of its cases
carries an application-for-approval date, no approval date (`核定日期` /
`權變核定日期` / `概要核准日期`), and a cached status that is not terminal. The
application signal SHALL cover every application track — `申請核定日期` /
`權變申請核定日期` (approval applications) and `申請計畫日期` / `申請權變日期` /
`申請概要核准日期` (plan-change applications) — because a plan-change case
approved after the cache was written leaves the same absence (measured
2026-11-02: 北投區-關渡段二小段-303's 11505020 carries only 申請計畫日期/申請權變日期
in the cache while the API reports 核定日期 2026/09/30). A case whose cached
status is 自行撤回 / 已駁回 / 已失效 / 已撤銷 SHALL NOT make its project a candidate:
such a case was closed without approval and will never gain an approval date
(measured 2026-11-02: 85 of the 176 selected projects carried only such cases).
Nor SHALL a case whose last-read platform header reads `無`, or a case recorded
as superseded by another case: the city re-files an application under a new
case id and leaves the old one with no current state (measured 2026-11-02:
立農段五小段-163-2's 11211211 → 11409026, 虎林段四小段-38's 10806141 → 11510017).
It SHALL re-fetch the milestones for exactly the selected projects, SHALL
preserve every other field the cache already holds, SHALL re-run the national
view-page absorb so the cache gains `view_verified_case_ids` and any case ids
the page names that the parcel search missed, and SHALL report each project's
before/after approval dates so the effect is auditable. It SHALL NOT re-crawl
projects whose cached cases are all resolved.

A successful, non-empty milestone reply SHALL replace the case's cached
milestones, so a date the city has withdrawn leaves the cache (measured
2026-11-02: 士林區-光華段四小段-282's 11408032 kept 申請核定日期 2026/08/18 after the
platform dropped it). Every removed label SHALL be reported per case. A
removed **approval** date SHALL NOT be applied silently: it SHALL be kept and
reported as a conflict, because it decides a node's case binding. An empty
reply or a failed fetch SHALL leave the case's milestones unchanged.

The refresh SHALL also re-derive each refreshed case's status from the
platform's case header (`get_project168_top.ashx` `NAME`) and SHALL report every
status change with its old value, new value and the `NAME` it came from. The
re-derived status SHALL NOT replace a cached later stage (施工中 / 已完工 /
完成成果備查) with the approved state. A header that exists and reads `無` (or has
an empty `NAME`) states that the case has no current state: it SHALL clear a
cached 審查中 or approved-family status (已核准 / 已核定) and SHALL keep a terminal
status (自行撤回 / 已駁回 / 已失效 / 已撤銷) or a later stage, because a withdrawn case
stays withdrawn and clearing it could hide a project's never-approved reason. A
header whose `NAME` holds 撤銷 states a revoked approval and SHALL derive 已撤銷.
A header
that names an unrecognised outcome SHALL keep the cached status, except that a
cached approved-family status on a case whose own milestones carry no approval
date SHALL be cleared. A missing header row is no evidence and SHALL change
nothing. The refresh SHALL record the header `NAME` it read per case in the
cache, so the offline selection can see it, and SHALL record the header's
`uro_chk_date` / `uro_chk_date2` beside the `NAME` when the header carries
them, so the node resolver can read the header as a second approval source
offline (the city's data2 sometimes copies another case's approval date —
玉泉11's 09504263, 吉林705's 09307104).

For a case whose header reads `無`, the refresh SHALL record which case
superseded it when exactly one other case of the project has the identical
header case name, a numerically greater case id, and the same date for every
application date the `無` case carries (`申請核定日期` / `權變申請核定日期` /
`申請計畫日期` / `申請權變日期` / `申請概要核准日期`), the `無` case carrying at
least one application date and at least three dated labels. Other dates MAY
differ, because a re-filed case re-runs later steps (measured 2026-11-02:
雅祥段一小段-227-4's 11009142 → 11510001 held its public exhibition again;
吉林段四小段-705-3's 10410012 → 11503012 records a different 召開幹事會日期); the
report SHALL name every dated label of the `無` case whose date the successor
does not share. When several cases qualify the refresh SHALL report the case
as ambiguous and record nothing. A `無` case with no qualifying case SHALL be
reported by name as having no successor found.

Before re-reading its cases, the refresh SHALL repeat the parcel search the
project's discovery used — the anchor record's 地段, first 地號 and 案名, with the
same name guard — and SHALL append every case id it returns that the cache
does not hold to the end of the cache's case list, without re-ordering the
existing ids. Each added case SHALL be re-read like the others and reported
with its search status and header. A failed search SHALL be reported as a failure of that project, not as a search
that found nothing; a project with no anchor 地段 / 地號 SHALL be reported as not
searched. The refresh's added cases and the resolver's probe/search finds
share one rule: a case id is appended, never inserted, and a later emission
binds nodes to cases by the resolver's name-and-date steps, not by list
position.

The run report SHALL list cases closed without approval, cases superseded (with
their successor), `無` cases with no successor found, ambiguous cases, and added
cases, each separately from cases still awaiting approval.

#### Scenario: A project's case has since been approved

- **WHEN** a cached case holds 申請核定日期 but no 核定日期， and the city's API now
  reports a 核定日期 for it
- **THEN** the refresh updates that case's milestones in place
- **AND** reports the project with the old and new approval dates
- **AND** every other cached field is preserved

#### Scenario: A plan-change application has since been approved (303 shape)

- **WHEN** a cached case holds only 申請計畫日期 / 申請權變日期 with no approval date,
  and the API now reports 核定日期 for it
- **THEN** the refresh selects the project and updates the case's milestones in place

#### Scenario: A project's cases are all resolved

- **WHEN** every cached case carries an approval date
- **THEN** the project is not selected and is not re-fetched

#### Scenario: A project's case is still awaiting approval

- **WHEN** a cached case holds an application date, no approval date, and the API still
  reports none
- **THEN** the case's approval state is unchanged
- **AND** the project is reported as still awaiting approval

#### Scenario: The refresh backfills the view-verified case list

- **WHEN** the refresh runs on a cache whose `view_verified_case_ids` is absent (a
  cache predating the field) and the project has a national view page
- **THEN** the refreshed cache carries `view_verified_case_ids` — the case ids the
  page's 相關連結 block names
- **AND** any named case the parcel search missed is added to `city_case_ids` with its
  milestones fetched

#### Scenario: A project whose awaiting cases were all closed is not selected

- **WHEN** a project's only awaiting cases are cached as 自行撤回, 已駁回 or 已撤銷
  (南海段一小段-687 11012301, 信義段二小段-142 11105301, 三玉段一小段-672 09812232)
- **THEN** the project is not selected and is not re-fetched

#### Scenario: One open awaiting case keeps the project selected

- **WHEN** a project has one awaiting case cached as 自行撤回 and another awaiting
  case cached as 審查中
- **THEN** the project is selected

#### Scenario: A date the city withdrew leaves the cache

- **WHEN** a cached case holds 申請計畫日期 and 申請核定日期， and the API now reports
  only 申請計畫日期 (光華段四小段-282 shape)
- **THEN** the refreshed case holds only 申請計畫日期
- **AND** the report names 申請核定日期 as removed for that case

#### Scenario: A withdrawn approval date is a conflict, not an edit

- **WHEN** a cached case holds 核定日期 and the API's non-empty reply lacks it
- **THEN** the cached 核定日期 is kept
- **AND** the report names the case and the date as a conflict

#### Scenario: An empty reply changes nothing

- **WHEN** the API returns no milestones for a cached case, or the fetch fails
- **THEN** the case's cached milestones are unchanged

#### Scenario: An in-review case's stale approved status is corrected

- **WHEN** a cached case's status is 已核准， it has no approval date, and its header
  `NAME` is `權利變換計畫階段─申請報府核定中` (中正段一小段-68 10406283)
- **THEN** its refreshed status is 審查中
- **AND** the report names the case, 已核准 → 審查中 and the `NAME`

#### Scenario: A 無 header clears an in-review status

- **WHEN** a cached case's status is 審查中 and its header `NAME` is `無`
  (立農段五小段-163-2 11211211)
- **THEN** its status is cleared, and the report names the change and the `NAME`

#### Scenario: A 無 header clears an approved status

- **WHEN** a cached case's status is 已核准 and its header `NAME` is `無`
  (虎林段四小段-38 10806141)
- **THEN** its status is cleared

#### Scenario: A 無 header keeps a terminal status

- **WHEN** a cached case's status is 自行撤回 (or 已駁回 / 已失效 / 已撤銷) and its header
  `NAME` is `無`
- **THEN** its status stays 自行撤回

#### Scenario: A missing header row changes nothing

- **WHEN** the header call returns no row for a case
- **THEN** its cached status is unchanged and no header is recorded

#### Scenario: An outcome-less NAME keeps a consistent cached status

- **WHEN** a cached case's status is 審查中 and its header `NAME` names no recognised
  outcome (not `無` — a `無` header clears it, see above; this scenario's archived
  form used 立農段五小段-163-2 11211211, whose `無` was later measured to mean a
  superseded copy)
- **THEN** its status stays 審查中

#### Scenario: An outcome-less NAME clears a contradicted approved status

- **WHEN** a cached case's status is 已核准， its own milestones carry an application
  date and no approval date, and its header `NAME` names no recognised outcome
- **THEN** its status is cleared, and the report names the change

#### Scenario: A re-filed case is recorded as superseded

- **WHEN** a case's header reads `無`， and one other case of the project has the same
  header case name, a greater case id, and milestones containing all of the first
  case's dated labels with the same dates (11211211 → 11409026)
- **THEN** the cache records 11211211 as superseded by 11409026
- **AND** the report lists 11211211 as superseded by 11409026, not as awaiting

#### Scenario: A different case name is not a successor

- **WHEN** a `無` case's milestones are contained in another case's, but the header
  case names differ
- **THEN** no successor is recorded and the case is reported as having none

#### Scenario: Two qualifying successors are ambiguous

- **WHEN** two cases qualify as the successor of one `無` case
- **THEN** no successor is recorded and the case is reported as ambiguous

#### Scenario: A re-filed case whose later steps were re-run is recorded as superseded

- **WHEN** a case's header reads `無`， and one other case of the project has the same
  header case name, a greater case id and the same 申請計畫日期 / 申請權變日期， but
  different 公告公展日期 (11009142 → 11510001)
- **THEN** the cache records 11009142 as superseded by 11510001
- **AND** the report names 公告公展日期 among the dates that differ

#### Scenario: A different application date is not a successor

- **WHEN** a `無` case and a same-named, newer case differ in 申請計畫日期
- **THEN** no successor is recorded

#### Scenario: A case without an application date is not matched

- **WHEN** a `無` case carries no application date
- **THEN** no successor is recorded

#### Scenario: A sparse case is not matched

- **WHEN** a `無` case carries fewer than three dated labels
- **THEN** no successor is recorded

#### Scenario: A 無 or superseded case does not make its project a candidate

- **WHEN** a project's only awaiting case has a recorded header `無`， or is recorded
  as superseded
- **THEN** the project is not selected

#### Scenario: The refresh finds a case filed after the cache was written

- **WHEN** the parcel search for 虎林段四小段 38 returns 11510017, which the cache
  does not hold
- **THEN** 11510017 is appended after the existing case ids, in their old order
- **AND** its milestones and header are read, its status is 審查中
- **AND** 10806141 is recorded as superseded by 11510017
- **AND** the report lists 11510017 as added

#### Scenario: A failed search is a failure

- **WHEN** the parcel search raises for a selected project
- **THEN** the project is reported as failed, and its cache is unchanged

#### Scenario: A later cached stage is never downgraded

- **WHEN** a cached case's status is 施工中 (or 已完工 / 完成成果備查) and its header
  `NAME` is `事業計畫階段─業經本府核定`
- **THEN** its status stays 施工中

#### Scenario: The production refresh re-derives the status

- **WHEN** the refresh runs with its default platform adapters (no fetcher injected)
- **THEN** the case status is re-derived from the case header, not only the milestones
- **AND** the parcel search runs, so a newly filed case id is appended

#### Scenario: The report separates closed cases from awaiting ones

- **WHEN** a selected project's refreshed case header reads `…實施者自行撤回`
- **THEN** the run report lists that case as closed without approval, not as still
  awaiting approval

#### Scenario: The refresh stores the header's approval dates beside the NAME

- **WHEN** the header fetch returns a row whose `uro_chk_date` is 2013-08-20 while
  the case's data2 核定日期 reads 2008/05/15 (玉泉11's 09504263)
- **THEN** the refreshed cache records the header dates for that case
- **AND** the node resolver can bind the case by the header date on the next
  emission, without a request

#### Scenario: A revoked case derives 已撤銷 from its header

- **WHEN** a case's header `NAME` reads 業經本府撤銷核准 (measured 2026-11-10:
  7 corpus cases, e.g. 中山57's 09801092/09801094, 美仁800's 09707196)
- **THEN** the case's derived status is 已撤銷
- **AND** it is not 無 (the emptied-case rule does not touch a state header)
  and not 已核准 (the word is 核准, not 核定)

### Requirement: The refreshed binding replaces the positional fallback for the affected nodes

After a refresh, an emission SHALL bind each affected node to the case whose
approval date matches the node's own date, and SHALL NOT bind it to the
positional fallback, because the previously-missing approval date is now present.

#### Scenario: A newly approved case's node is bound by date

- **WHEN** a node's date equals the approval date the refresh recovered for its case
- **THEN** the node's anchored case is that case
- **AND** the graph's row order for the family follows the nodes' dates ascending

### Requirement: The emitted payload carries the view-verified case list

The pipeline SHALL emit `links.view_verified_case_ids` — the case ids the
project's own national view page names in 相關連結， identity-verified by the
portal itself — into the payload at project level beside `case_schedules`, so
the viewer can distinguish cases the national page asserts from cases only
the parcel search returned. A discovery result without the field (legacy
cache) emits without the key.

#### Scenario: The view page names a case

- **WHEN** 北投區-關渡段二小段-303's national view page view/621 names cases 10803151
  and 10105152 in its 相關連結 block
- **THEN** the payload's `links.view_verified_case_ids` contains both ids

#### Scenario: A legacy cache without the field

- **WHEN** a project's cache predates the field and carries no
  `view_verified_case_ids`
- **THEN** the payload emits without the key and nothing fails

### Requirement: The emitted payload carries the replaced-case map

The pipeline SHALL emit `links.superseded_by` — `{old case_id: new case_id}` as
the refresh recorded it — at project level beside `case_schedules`, and SHALL
carry it unchanged through a `--from-js` reload, because the payload is both the
viewer's input and the next run's input. A result without the map emits without
the key.

#### Scenario: A superseded case reaches the payload

- **WHEN** a project's cache records 11211211 as superseded by 11409026
- **THEN** the payload's `links.superseded_by` is `{"11211211": "11409026"}`

#### Scenario: The map survives a reload

- **WHEN** a payload carrying `links.superseded_by` is reloaded with `--from-js` and
  emitted again
- **THEN** the second payload carries the same `links.superseded_by`

#### Scenario: A legacy cache without the map

- **WHEN** a cache carries no `superseded_by`
- **THEN** the payload emits without the key and nothing fails

### Requirement: The refresh verifies view-verified ids by the city's own case name

The refresh SHALL verify every id in the cache's `view_verified_case_ids` against the city's own case name for that id (get_project168_top `CASE_NAME`, persisted per case), deciding by the land core at `LINK_THRESHOLD = 0.7` against the unit's land core (the core that the project id spells when the id is a unit id, otherwise the cache's own land core): match → keep; no match → remove the id from `view_verified_case_ids` and record it in `view_rejected` with its reason (shape A / shape B); the 相關連結 label is compared only for the reason text, and a label mismatch with a matching city name SHALL NOT reject. A missing city name SHALL NOT reject. The verification SHALL run on the cache of every payload project that holds `view_verified_case_ids`, whether or not its cases await an approval, because the defect does not depend on the awaiting state. The pass over the caches SHALL skip a folder that belongs to no project of the payload, and its run report SHALL give the number of the folders that it skipped.

A city name whose land core does not match SHALL still be kept when it declares the **same district and section** as the unit's land core, one of the unit's **own parcels** (the parcels of the unit's 地號 cell, the former parcels that its latest 案名 names, and the first parcels of its earlier approvals, see `taipei-case-discovery`), **and** a declared parcel count that passes the count rule below. The gazette prints two parcel lists for one unit and they can start with different parcels, so the land core, which keys on the first parcel, can differ while the case belongs to the unit. A name in the same section that declares none of the unit's own parcels is another unit and SHALL still be rejected. When the refresh has no list of the unit's own parcels, the land-core rule alone decides, as before.

The **count rule**: a name passes when its declared count (`等N筆`), or one of its `原N筆` values, equals the unit's count at any approval of the unit. The unit's counts are the cache's `own_counts` together with the unit's own land-core count. The count rule guards the own-parcel form only; a name whose land core matches the unit's at `LINK_THRESHOLD` is kept without it. When the cache holds no `own_counts`, the unit's land-core count is the only count, so the narrower rule decides, and the refresh SHALL name the ids it decided that way.

#### Scenario: A fully-approved cache is still verified

- **WHEN** the cache of a payload project holds `view_verified_case_ids` but no case awaits an approval (the awaiting-approval selector would skip it)
- **THEN** the view-verified verification still runs on it

#### Scenario: A folder outside the payload is not verified

- **WHEN** the folder 中山區-萬慶段一小段-95地號等15筆, which is no project of the payload, holds the view-verified id 11010082, and the payload project 文山區-萬慶段一小段-95地號等15筆 holds the same case
- **THEN** the pass sends no request for that folder, changes no file in it and offers none of its cases
- **AND** the project's cache does not record the folder in `adopted_from_view`
- **AND** the run report gives the number of skipped folders

#### Scenario: Shape B rejection is recorded

- **WHEN** the city's own case name for a view-verified id names another project while the label matches (09511211 on 大安區-大安段一小段-557)
- **THEN** the id leaves `view_verified_case_ids`
- **AND** `view_rejected[09511211]` records reason "label is right, id is wrong (shape B)"

#### Scenario: The verification does not depend on the awaiting state

- **WHEN** the refresh runs on a cache whose only defect is a foreign view-verified id
- **THEN** the id is verified and recorded even though no milestone changed

#### Scenario: A case that names another of the unit's own parcels is kept

- **WHEN** the project 萬華區-華中段一小段-247地號等26筆 (cell parcels `247、248、201-2、…、366-13`) has view-verified ids 09305081 and 09407302, and the city names them `…華中段一小段201-2、352地號等26筆…-A區` and `…-B區` (land core `201-2`, similarity 0.45)
- **THEN** both ids stay in `view_verified_case_ids`
- **AND** neither id is recorded in `view_rejected`

#### Scenario: A case in the same section that names none of the unit's parcels is rejected

- **WHEN** the national page of the project 南港區-中南段二小段-861地號等1筆 names id 09611231, and the city names it `…南港區中南段二小段859地號等1筆…` (a case of the project 南港區-中南段二小段-859地號等1筆, in the same section and with the same count), and `859` is not one of the unit's own parcels
- **THEN** the id leaves `view_verified_case_ids`
- **AND** `view_rejected[09611231]` records reason "label and city name name another project (shape A)"

#### Scenario: A case of the same parcel in another district is rejected

- **WHEN** a view-verified id's city name carries one of the unit's own parcel numbers but names another district or another section
- **THEN** the id is rejected, because the section check fails first

#### Scenario: Without a parcel list the land-core rule alone decides

- **WHEN** the refresh runs without the unit's own parcel list and the city name's land core scores below 0.7
- **THEN** the id is rejected exactly as before this change

#### Scenario: A wrong land core in the cache does not decide a case

- **WHEN** the project 大同區-市府段二小段-220-2地號等54筆 has a cache whose land core reads 中正區市府段二小段220-2地號等54筆, and view-verified id 09609301 has the city name `…大同區市府段二小段220-2地號等54筆…`
- **THEN** the id stays in `view_verified_case_ids`, because the unit's land core is the one the project id spells
- **AND** the id is not recorded in `view_rejected`

#### Scenario: A drifted name with an equal declared count is kept

- **WHEN** the project 萬華區-華中段一小段-247地號等26筆 holds `own_counts` containing 26 and the city names view-verified id 09305081 `…201-2、352地號等26筆…-A區`
- **THEN** the id stays in `view_verified_case_ids`

#### Scenario: A name with a count the unit never had is rejected

- **WHEN** a view-verified id's city name declares the unit's own district, section and one of its own parcels, and a count (`等N筆`, and any `原N筆`) that is none of the unit's counts at any approval
- **THEN** the id leaves `view_verified_case_ids` and is recorded in `view_rejected`

#### Scenario: A count the unit had at an earlier approval passes

- **WHEN** the city names the id with one of the unit's own parcels and a count that the unit's earlier approval declared, and the unit's latest count differs
- **THEN** the id is kept

#### Scenario: No counts means the equal-count rule, and the report says so

- **WHEN** the cache holds no `own_counts` and a view-verified id is decided by the own-parcel form
- **THEN** only the unit's land-core count counts as equal
- **AND** the report names the ids decided without `own_counts`

#### Scenario: A case under the unit's former parcel is kept

- **WHEN** the project 文山區-萬隆段二小段-623地號等1筆, whose latest 案名 reads `623地號1筆(原519地號等23筆)`, holds the view-verified id 10303241 and the city names it `…萬隆段二小段519地號等23筆…`
- **THEN** the id stays in `view_verified_case_ids`, because 519 is a former parcel of the unit and 23 is one of its counts

#### Scenario: A rejection ends when the unit's earlier first parcel is known

- **WHEN** the cache of 信義區-犁和段一小段-102地號等3筆 holds the case 09608220 and a `view_rejected` record of the gate for it, the city names the case `…犁和段一小段165地號等20筆…`, and the unit's approval of 2009 was `165地號等20筆`
- **THEN** the refresh removes the record and names the id as lifted
- **AND** the project keeps the case and its dates

### Requirement: The refresh records CASE_NAME per case

The refresh SHALL persist the header row's `CASE_NAME` (the city's own case name, distinct from the `NAME` state field) into the refreshed cache per case, so the view-verified verification and the offer step can decide offline after the run.

#### Scenario: CASE_NAME reaches the cache

- **WHEN** the header fetch returns a row whose `CASE_NAME` is the city's case name
- **THEN** the refreshed cache carries it for that case id
- **AND** a later `--from-js` reload preserves it

### Requirement: A rejected view-verified id is offered to its own project

After the verification pass, for each rejected id whose city-name land core matches the cache land core of exactly one other project of the emitted payload at `LINK_THRESHOLD = 0.7`, the system SHALL add the id to that project's `city_case_ids` (appended, never re-ordered — the positional fallback binds by index), fetch its milestones when the target cache does not hold them, and record the move as `adopted_from_view[cid] = source_project_id` on the target cache, with the source recording the rejection. When no other project of the payload matches, the id stays only in `view_rejected`. When more than one project matches, the system SHALL NOT guess — the same rule `data/project_aliases.json` applies to ambiguous pairs: no cache is modified, the id stays only in `view_rejected` with the reason that the verification wrote, and the run report SHALL name the id, the source project and each project that fits. The move SHALL happen under the same single-writer lock and in the same run that writes the source cache. Matching SHALL use the land core, never 編號 or `project_id` (both churn).

The candidates SHALL be the projects of the payload, each read through the cache folder that its id resolves to, so a project whose cache stands in the folder of its former identity is a candidate too. A cache folder that belongs to no project of the payload SHALL never receive an id. Such a folder counts in one way only: when `data/project_aliases.json` names it as a former identity of a payload project, a match with it counts as a match with that project when the system decides whether the owner is ambiguous. This holds for the source project too: when a former identity of its own matches beside another project, the case can be the source's own, so the owner is ambiguous, and the run report SHALL say which of the named projects is the source. Such a folder SHALL NOT make a project the target by itself.

When only folders outside the payload match, no cache is modified. The run report SHALL then name the id, the source project, each of these folders, and the payload project whose former identity the folder is, where there is one. Without a readable payload that holds at least one project, the pass SHALL stop with a non-zero exit before its first request.

#### Scenario: A rejected id lands on its owning project

- **WHEN** rejected id 10202065's city name (大安區辛亥段一小段163地號等5筆) matches the cache land core of exactly one other project of the payload
- **THEN** 10202065 is appended to that cache's `city_case_ids`
- **AND** the target records `adopted_from_view["10202065"] = "中山區-中山段一小段-254地號等13筆"`
- **AND** the run report names the move for both projects

#### Scenario: An id the target already holds is not duplicated

- **WHEN** the offered id is already in the target cache's `city_case_ids` (09807161 → 內湖區-康寧段二小段-262 already holds it)
- **THEN** the id is not appended twice
- **AND** the target still records `adopted_from_view` and the report names the move

#### Scenario: An ambiguous owner is not guessed

- **WHEN** a rejected id's city-name land core matches two or more other projects of the payload
- **THEN** no cache is modified
- **AND** the id stays in the source's `view_rejected` with the reason that the verification wrote
- **AND** the run report names the id, the source and each project that fits

#### Scenario: No matching project

- **WHEN** a rejected id's city-name land core matches no other cache, inside the payload or outside it
- **THEN** the id stays only in `view_rejected`

#### Scenario: Only a folder outside the payload fits

- **WHEN** the project 信義區-犁和段一小段-102地號等3筆 has rejected id 09608220, whose city name (信義區犁和段一小段165地號等20筆) matches only the folder 信義區-犁和段一小段-165地號等20筆, and that folder is no project of the payload
- **THEN** no cache is modified, and the id stays in the source's `view_rejected` with the reason that the verification wrote
- **AND** the run report names the id, the source and the folder, and says that the folder is the former identity of 信義區-犁和段一小段-102地號等3筆

#### Scenario: A folder outside the payload does not hide the owner

- **WHEN** a rejected id's city name (大同區大龍段二小段15地號等2筆) matches the project 大同區-大龍段二小段-15地號等2筆 and also the folder 大同區-大龍段二小段-15地號等7筆, which is no project of the payload and no former identity of one
- **THEN** the id is offered to 大同區-大龍段二小段-15地號等2筆

#### Scenario: The former identity of another project makes the owner ambiguous

- **WHEN** a rejected id's city name matches one project of the payload, and also a folder outside the payload that `data/project_aliases.json` names as the former identity of another project of the payload
- **THEN** no cache is modified, because two projects of the payload fit

#### Scenario: The former identity of the source makes the owner ambiguous

- **WHEN** (as in the payload of `c15fab5`, before the two were joined) the project 文山區-萬隆段二小段-623地號等1筆 has rejected id 09611281, whose city name (文山區萬隆段二小段519地號等56筆) matches the project 文山區-萬隆段二小段-519地號等56筆 and also the folder 文山區-萬隆段二小段-519地號等23筆, the former identity of the source
- **THEN** no cache is modified
- **AND** the run report names both projects and says that 文山區-萬隆段二小段-623地號等1筆 is the source

#### Scenario: A project whose cache stands under its former identity is a candidate

- **WHEN** the only match is a payload project whose cache still stands in the folder of its former identity
- **THEN** the id is appended to the cache in that folder, and the move names the payload's project id
- **AND** no new cache folder is created

#### Scenario: The payload cannot be read

- **WHEN** the payload is missing, is not readable or holds no project
- **THEN** the pass stops with a non-zero exit, sends no request and modifies no cache

#### Scenario: Every former identity of a project is known

- **WHEN** 文山區-萬隆段二小段-623地號等1筆 has two former identities, 519地號等56筆 and 519地號等23筆, and the rejected id of another project matches only the folders of these two
- **THEN** no cache is modified
- **AND** the run report names 文山區-萬隆段二小段-623地號等1筆 beside each of the two folders

### Requirement: The report names every rejection and offer

The run report SHALL name every rejected view-verified id with its reason and shape, every id offered to another project with both project ids, and every label error accepted under decision-table row 4, each with counts, the same way truncated records are named and counted — a rejection that vanished silently would read as a complete dataset.

#### Scenario: The report names the three §8 rejections

- **WHEN** the pass runs over the 2026-11-04 corpus
- **THEN** the report names 10202065, 09511211 and 09807161 as rejected with their shapes
- **AND** names 10906092 as accepted with a label error

#### Scenario: Every offer is named

- **WHEN** an id is offered to another project's cache
- **THEN** the report names the source project, the target project and the id

### Requirement: Case refresh records 無 / empty 目前辦理情形 as readable state

When 基本資料 / 目前辦理情形 reads 無, the refresh SHALL set the case's schedule
state to 「無」, and when the header row exists and 目前辦理情形 is empty, the
refresh SHALL set the state to 「NA」. The refresh SHALL keep these instead of
clearing the cached state to "". A missing header row ({}/None) remains "no
evidence" and SHALL keep the cached state.

**Reason**: 無 and empty are honest platform readings; clearing them hides
information that belongs on the per-case badge.

#### Scenario: 無 reading is stored as 「無」

- **WHEN** the case header NAME reads 無
- **THEN** case_schedules[cid] = 「無」 after refresh

#### Scenario: Empty reading is stored as 「NA」

- **WHEN** the case header row exists and NAME reads ""
- **THEN** case_schedules[cid] = 「NA」 after refresh

#### Scenario: Missing header keeps cached state

- **WHEN** the header fetch returns no row ({} / None)
- **THEN** case_schedules[cid] is unchanged

### Requirement: The emitted payload carries the national page's own name

The pipeline SHALL store the project's national view page `<title>` 案名 as `twur_name` in the cache and the emitted payload, parsed from the cached `view.html` at absorb time (re-parse, no request). The title is the portal's own name for the project — its first 擬訂 case — and the viewer labels the 國 entry with it (C10: 452 of 632 projects with a cached page showed the wrong name under the current-node rule). A cache without `view.html` emits without the key.

#### Scenario: twur_name reaches the payload
- **WHEN** a project's cached `view.html` `<title>` reads "擬訂臺北市中山區吉林段四小段705地號等47筆土地都市更新事業計畫案-都更查詢-內政部國土管理署都市更新入口網"
- **THEN** `links.twur_name` carries "擬訂臺北市中山區吉林段四小段705地號等47筆土地都市更新事業計畫案"

#### Scenario: A cache without a view page emits without the key
- **WHEN** the cache holds no `view.html`
- **THEN** the payload carries no `twur_name` key for the project

### Requirement: The whole-corpus refresh runs in resumable slices

The system SHALL provide a whole-corpus refresh that brings every project
cache to the current state — new-case discovery (B1), status re-derivation
(B5), a cleared status kept as a value (B6), the view-page absorb (C2), and
the per-case headers (§7 4.1) — running in slices of about 100 projects
(user decision 2026-11-04). Each slice SHALL take the single-writer lock,
write into `data/.link_cache/` only, record a checkpoint naming its
finished projects, and release the lock. A project SHALL count as finished only
when no source that was asked for it failed; a project that failed SHALL be named,
SHALL be asked again by a re-run, and SHALL make the run end with a non-zero exit. The tracked datasets
(`projects.json`, `viewer/projects.data.js`) SHALL be emitted once, after
the last slice, through the standing emission path. A re-run SHALL skip the
projects the checkpoint records as finished.

A new pass SHALL be possible: on request the tool SHALL put the old checkpoint aside
under a dated name, under the lock, and start with every project. A dry run SHALL
change nothing. The given delay SHALL separate any two requests of the run, a
retry included. The 168 list SHALL be read once in a run.

The refresh SHALL ask the parcel search, and the dates and the header of every
case, for every project. A finished case (已完工 / 完成成果備查, or a 使照 date)
SHALL skip its permit data only. The national page is asked on request, or when no
copy of it is stored. It is one request for a project, so the tool SHALL compare the content of the page and
not its 資料更新日期: on 2026-12-13 the date had moved on 27 of 30 pages and the
data on one. A reply that is not such a page SHALL change no copy and no date.
Every skip SHALL be counted in the run report per source, so "not asked" never
reads as "asked and empty". The refresh SHALL reuse the standing `refresh_project`
per project. Each slice SHALL run under the coverage guard; when the guard finds a
loss, the run SHALL stop with a non-zero exit and SHALL record no checkpoint for
that slice.

#### Scenario: A slice is resumable

- **WHEN** the whole-corpus refresh is interrupted during slice 4 of 7
- **THEN** a re-run skips the projects slices 1–3 finished
- **AND** it resumes from slice 4's first unfinished project

#### Scenario: Each slice takes the lock

- **WHEN** a slice refreshes its projects
- **THEN** the single-writer lock is held for the slice's writes and released after
- **AND** the tracked datasets are not touched by the slice

#### Scenario: The emission happens once, after the last slice

- **WHEN** the checkpoint records every payload project as finished
- **THEN** the standing `--from-js` emission path produces the tracked datasets once
- **AND** the emission-fault check and the coverage guard run over the final state

#### Scenario: A finished case skips its header fetch

- **WHEN** a case's status is 已完工 or 完成成果備查, or its permit data carries a 使照 date
- **THEN** the refresh sends no request for its permit data, and the report counts it as skipped
- **AND** its header is read, because its status can still change

#### Scenario: A moved page re-absorbs

- **WHEN** the tool is asked to read national pages again and the live page of a project names another date or another case than the cache
- **THEN** the cache holds the dates of the live page, both copies of the page are the live one, and any case id the page newly names is fetched
- **AND** the report names each difference

#### Scenario: The report counts every skip

- **WHEN** the refresh completes
- **THEN** the report prints fetched / skipped-unchanged / failed per source
- **AND** a failure names the project, never silently dropped

#### Scenario: A new pass after a finished one

- **WHEN** the checkpoint names every project and the tool is started with a reset
- **THEN** the old checkpoint is kept under a dated name and every project is refreshed

#### Scenario: A project that failed is not finished

- **WHEN** the city stalls while the tool reads a header of one project of a slice
- **THEN** the checkpoint does not name that project, the report does, and the run ends with a non-zero exit
- **AND** a re-run asks for that project again

#### Scenario: A slice that loses coverage stops the run

- **WHEN** a project of the slice loses its national dates
- **THEN** the run stops with a non-zero exit, records no checkpoint for that slice, and starts no other slice

#### Scenario: A block page in place of a national page

- **WHEN** the national portal answers a page request with a page that has no project title
- **THEN** both stored copies and the dates in the cache stay as they were, and the project is named as failed

### Requirement: The refresh re-derives the merged milestone projection

After the per-case pass, the refresh SHALL re-derive the project's merged
milestone projection from the cases' own per-case milestones over the project's
case ids, and SHALL write that projection and its per-label source map into the
cache. For each label the projection holds the latest date that one of those cases holds,
whatever the order of the ids (`taipei-implementation-data`, "Emit milestones source map").
The refresh previously rewrote each case's milestones and left the
merged projection as it was, so the two drifted apart: measured on 2026-11-06,
85 of the 719 caches that hold per-case milestones diverged from a merge over
their own case ids, 84 lost or altered a label, 66 carried a conflicting
value, and 14 projects emitted no construction date that a case actually holds
(`松山區-寶清段四小段-599地號等27筆` showed no 建照核准 date while its cache held
`2006/05/12` under case `09303270`).

The re-derivation SHALL project the cases **exactly**: a label whose value no
case carries any more SHALL be dropped from the projection, because the city
withdrew or re-dated it (`士林區-光華段四小段-282地號等2筆`'s 審議通過日期 reads
`2026/09/23` today, not the stored `2026/03/18`). The withdrawn-approval rule
(the per-case conflict rule) still governs the per-case layer and is unchanged
by this requirement.

The re-derivation SHALL NOT displace the implementation layer's dates: those
are added at emission time from the data3 payload, not from the merged
projection.

#### Scenario: A case appended after the merge reaches the projection

- **WHEN** a project's cache holds cases `11011241` and `11011242`, whose merged
  projection says `召開幹事會日期 = 2022/11/15`, and the case id `11508023` is
  appended with `召開幹事會日期 = 2026/10/02`
- **THEN** the refreshed projection holds `召開幹事會日期 = 2026/10/02`
- **AND** the source map names the case that won the label

#### Scenario: An older case appended after the merge moves no date

- **WHEN** a refresh appends a case whose date for a label is earlier than the date the
  projection holds, and the case that holds the projection's date is unchanged
- **THEN** the refreshed projection keeps its date and its source for that label

#### Scenario: A withdrawn label leaves the projection

- **WHEN** a project's merged projection holds `公告公展日期 = 2011/01/10` and no
  case carries that label any more (`大同區-市府段二小段-220-2地號等54筆` shape)
- **THEN** the refreshed projection does not hold `公告公展日期`

#### Scenario: A re-dated label carries the new value

- **WHEN** a project's merged projection holds `審議通過日期 = 2026/03/18` and its
  case now reads `2026/09/23`
- **THEN** the refreshed projection holds `審議通過日期 = 2026/09/23`
- **AND** a case re-dated to an earlier day gives the projection that earlier day, unless
  another case holds a later one: the stored projection is never an input

#### Scenario: A project whose cases did not move keeps its projection

- **WHEN** the cases' per-case milestones are unchanged by the refresh, and the stored
  projection was written under the same rule
- **THEN** the refreshed projection equals the stored one

### Requirement: The refresh re-fetches the implementation layer per case

The refresh SHALL re-fetch the implementation payload (the 執行階段 endpoint) and
the rewards payload (the 獎勵資料 endpoint) for every **live** case that
carries an approval date and has no implementation entry, and SHALL store the
replies per case. The refresh previously fetched only the milestones endpoint
and the case header, so a project whose implementation payload was empty stayed
empty: `文山區-實踐段二小段-641地號等1筆` had no 開工 and no 使照 while the live
implementation endpoint for its case `09009032` holds `2004/09/24` and
`2007/10/31`.

The selection SHALL be per case, not per project: a project whose payload
holds entries for other cases still needs the missing one (`萬華區-青年段一小段-130地號等3筆`
holds payload entries for two of its three cases, and the missing one is the one
that carries the dates).

The refresh SHALL also read the implementation payload again for a live case that
has an entry, while the case can still change: it carries an approval date, its
status is not closed and not 無, its entry has no 使照 date, and its status is not
已完工 or 完成成果備查. On 2026-12-24, 334 cases were under construction with no 使照
date, and no job asked for them again. The rewards payload SHALL NOT be read again.
A reply with data SHALL replace the entry, and the report SHALL name every date
that came, changed or went.

A second reading SHALL NOT put the refresh at risk. When it fails, or when its reply
is empty or no answer, the entry SHALL stay, the report SHALL name the case, and the
project SHALL NOT fail for it. The second readings of one run, or of one slice of the
whole-corpus refresh, SHALL share a limit on failures, and in the gazette cycle also on
time; what the limit left out SHALL be counted.

An empty reply for a case without an entry SHALL leave it without one, and SHALL
NOT be stored as an empty entry.

#### Scenario: A case with no implementation entry gains one

- **WHEN** a live case carries `核定日期` and the cache holds no implementation entry for it, and the endpoint returns `{"Eng_Start_Date": "2004/09/24"}`
- **THEN** the refreshed cache holds that entry for the case
- **AND** the project's merged projection is unchanged by the fetch

#### Scenario: A case that already has an implementation entry is not re-fetched

- **WHEN** a live case carries `核定日期` and the cache already holds an implementation entry for it that can no longer change: the entry has a 使照 date, or the status is 已完工 or 完成成果備查
- **THEN** the refresh issues no implementation request for that case

#### Scenario: An empty reply stores nothing

- **WHEN** the implementation endpoint returns no fields for a selected case
- **THEN** a case without an implementation entry still has none
- **AND** a case with an entry keeps it as it was

#### Scenario: The use permit of a building under construction arrives

- **WHEN** a live case holds `Eng_Start_Date = 2023/05/02` and no 使照 date, and the endpoint now returns `Ulic_Date = 2026/12/01` too
- **THEN** the refreshed cache holds both dates, and the report names the new one
- **AND** the next refresh issues no implementation request for that case

#### Scenario: A stalled second reading does not stop the cycle

- **WHEN** the endpoint fails for a case whose entry the cache holds
- **THEN** the entry stays, the other cases and projects are refreshed, and the refresh step of the cycle ends with exit 0

#### Scenario: The limit of the second readings is reached

- **WHEN** three second readings of a run failed
- **THEN** the run asks for no more held permits, goes on with everything else, and says how many it left out

### Requirement: A case the city emptied is labelled 無

When the refresh reads an **empty** header row **and** empty milestones for a
case, the refresh SHALL record the case's state as 無, and SHALL NOT keep the
stale state the cache held. Two empty sources in the same refresh are the
measured shape of a case the city moved (`萬華區-青年段一小段-130地號等3筆`'s
`11501041` → `11510008`; `信義區-虎林段四小段-38地號等138筆`'s `11410001` →
`11502012`).

The label SHALL NOT claim a removal: the case keeps its id, it stays in the
project's case list, it keeps its cached data, and no successor is recorded for
it. The city states nothing about a removal, so the pipeline must not claim
one. The parcel search is not part of the rule — the search omits approved ids
for known reasons, so its absence is no evidence.

A case whose header reads a **state** — including a revoked one — SHALL NOT be
labelled 無. `美仁800`'s `09707196` reads 業經本府撤銷核准 and is not this shape:
its header is not empty, so the rule does not touch it.

The refresh report SHALL name every case it labels 無.

#### Scenario: An emptied case is labelled 無

- **WHEN** a case's header row is empty and its milestones are empty, and the cache holds its state as 已核准
- **THEN** the refreshed cache records the case's state as 無
- **AND** the case keeps its id and its entry in the project's case list

#### Scenario: A revoked case is not labelled 無

- **WHEN** a case's header names 業經本府撤銷核准
- **THEN** the case's state is not 無
- **AND** the case's cached data is unchanged

#### Scenario: One empty source is not enough

- **WHEN** a case's header row is empty but its milestones are not
- **THEN** the case's state is not labelled 無 by this rule

#### Scenario: The report names every labelled case

- **WHEN** the refresh labels cases 無
- **THEN** the report names each of them with its case id

### Requirement: An aliased cache directory is merged, not shadowed

When a project's current cache directory exists and an **aliased** directory
(the project's former identity, per `data/project_aliases.json`) also exists,
the system SHALL **merge** the aliased directory's content into the current
one rather than ignoring it. A project can have more than one former identity, and
the system SHALL merge the directory of each. A project without a current directory
is read from the directory of a former identity: when more than one exists, from the
one whose line stands last in the table.

The merge SHALL add the aliased directory's case ids and per-case milestones
that the current directory lacks, and SHALL keep the current directory's own
content on a conflict. The current directory's identity fields (its own
`project_id` and `land_core`) SHALL NOT be overwritten — the current id is the
one the dataset holds.

**Reason:** the current directory can be a stub. A run that wrote a fresh
directory under a project's new identity, before the old directory's content
was carried over, left the richer directory unreadable — `resolve_cache_dir`
returned the current directory whenever it existed, so the alias was never
consulted. The result was silent: two nodes kept the flag
`節點未能對應平台案件` although the case and its milestones were in the cache
all along (南港566: case `10708311`, 核定 2019-11-20, and `10006032`, 核定
2016-02-25).

#### Scenario: A stub and a richer aliased directory are merged

- **WHEN** a project's current cache directory holds one case id and an aliased
  directory holds three
- **THEN** the current directory holds all three case ids
- **AND** the current directory's own `project_id` and `land_core` are unchanged

#### Scenario: A conflict keeps the current directory's value

- **WHEN** both directories carry milestones for the same case id and they
  differ
- **THEN** the current directory's value is kept

#### Scenario: No aliased directory changes nothing

- **WHEN** a project has no aliased directory
- **THEN** the cache is read and written exactly as before

#### Scenario: The merge is reported

- **WHEN** a merge added case ids or milestones to a project's cache
- **THEN** the run names the project and what was added

#### Scenario: A project with two former identities

- **WHEN** `data/project_aliases.json` names 文山區-萬隆段二小段-519地號等56筆 and
  文山區-萬隆段二小段-519地號等23筆 as former identities of 文山區-萬隆段二小段-623地號等1筆, and both directories exist
- **THEN** the current directory gets what it lacks from both of them
- **AND** nothing is written when it lacks nothing

### Requirement: A recorded rejection is re-decided under the current rule

A rejection in `view_rejected` SHALL stand only while the current verification rule still rejects the id. On each refresh, an id recorded in `view_rejected` whose city name is held SHALL be re-decided before the view page's ids are absorbed. When the current rule keeps it, the refresh SHALL remove the id from `view_rejected`, so the absorb adds it back to `view_verified_case_ids` and `city_case_ids` and fetches its milestones. An id the current rule still rejects SHALL keep its record and SHALL NOT be fetched again. A rejection with no held city name SHALL stand, because the refresh has no evidence to change it.

#### Scenario: A rejection from the old rule is lifted

- **WHEN** the cache of 華中247 records 09305081 and 09407302 in `view_rejected` (shape A, written by the land-core-only rule) and the current rule keeps both
- **THEN** both leave `view_rejected`
- **AND** both appear in `view_verified_case_ids` and `city_case_ids`
- **AND** each has its milestones fetched

#### Scenario: A rejection the current rule still holds is not re-fetched

- **WHEN** a cache records 09511211 in `view_rejected` and the current rule still rejects it
- **THEN** the record stays
- **AND** no milestone request is made for it

#### Scenario: A rejection with no held city name stands

- **WHEN** an id is in `view_rejected` and the cache holds no city name for it
- **THEN** the record stays

### Requirement: The refresh heals a cache land core that disagrees with its project id

A unit's project id is the slug of its land core: `{district}-{section}-{first parcel}地號等{count}筆`. When the project id has that shape and the cache's land core differs from the core the id spells, the refresh SHALL use the id's core for every decision that compares a case name with the unit (the re-decision of a recorded rejection and the view-verified verification), SHALL write the id's core into the cache, and SHALL name the project in its report with the old and the new core. A cache whose land core already equals the id's core SHALL report nothing. A project id that does not have the unit-id shape (a `-N` twin, a `未解析-N` id, an id with an unknown count) SHALL keep the cache's own land core and SHALL be healed of nothing. A cache whose land core is empty SHALL be healed from a unit id.

#### Scenario: A wrong district is healed in one refresh

- **WHEN** the refresh runs on the cache of 大同區-市府段二小段-220-2地號等54筆 whose land core reads 中正區…
- **THEN** the cache's land core reads 大同區市府段二小段220-2地號等54筆 afterwards
- **AND** the report names the project with the old and the new core

#### Scenario: A correct land core reports nothing

- **WHEN** the refresh runs on a cache whose land core equals the core its project id spells
- **THEN** the report names no healed land core

#### Scenario: A twin id keeps the cache's land core

- **WHEN** the project id is 大同區-市府段二小段-220-2地號等54筆-2
- **THEN** the refresh keeps the cache's own land core and heals nothing

#### Scenario: An empty land core is filled from the id

- **WHEN** a cache of a unit id has an empty land core
- **THEN** the refresh writes the core the id spells

### Requirement: The cache carries the unit's declared counts

The system SHALL persist, in each project's cache beside the unit's own parcels, the declared parcel counts the unit had at every approval (each record's land count and original count), as a sorted list of distinct integers. Discovery SHALL write it on a new cache and SHALL bring a cached result's list up to the payload's, writing only on change. A cache written before the field existed SHALL load with an empty list. An empty list SHALL be a named state in the refresh report, never a silent fallback.

#### Scenario: A new cache carries the counts

- **WHEN** discovery runs for a project whose records declared 4 and 13 parcels
- **THEN** the cache's counts are `[4, 13]`

#### Scenario: A cached result follows the payload

- **WHEN** discovery finds a cache whose counts are empty or differ from the project's
- **THEN** it writes the project's counts and writes nothing when they are equal

#### Scenario: An old cache loads

- **WHEN** a cache written before the field existed is loaded
- **THEN** its counts are an empty list and loading raises no error

### Requirement: The refresh searches additional parcels without risk to the run

After the refresh repeats the project's first-parcel search, it SHALL also search
additional parcels of the unit, up to a number per project that is a setting of the run.
The whole-corpus refresh, which a person starts, SHALL use 2. The targeted refresh SHALL
take the number from its operator, and its default SHALL be 0, because the daily cycle runs
it with the default and publishes the result with no person looking, and because it selects
few of the projects that miss a case (1 of the 8 found on 2026-12-23): the command that
searches every project's parcels reaches the others, with a person looking. The rules for the first-parcel search do not change: its
failure is still a failure of that project.

A failed search of an **additional** parcel SHALL NOT be a failure of the project or
of the run: the project's other cases SHALL still be re-read, the parcel SHALL be
reported as not answered, and the exit code SHALL be the one the run would have had
without it. The same SHALL hold for a failed read of a case found under an additional
parcel, and for such a case whose header names no case: the case SHALL leave no trace in
the cache, and its parcel SHALL be asked again later.

After 3 failed additional searches, or after 5 minutes spent on additional searches, the
run SHALL ask for no more additional parcels, SHALL say so once and name the reason, and
SHALL continue with the rest of its work. The time SHALL count answered searches too: a
search that answers only at its last attempt takes more than a minute and is not a failure.
In the whole-corpus refresh both limits apply to one slice. The limits exist because the
refresh is a step of the daily cycle, which has a time limit and stops at the first non-zero
exit.

The run report SHALL state how many additional parcels were asked, how many were not
answered, and which cases were found under one, so an incomplete search never reads as a
complete one. When the number is 0 it SHALL say that the additional searches are off.

#### Scenario: The unattended refresh asks for the first parcel only
- **WHEN** the daily cycle runs the targeted refresh with no number given
- **THEN** each selected project is searched under its first parcel only, and no search record is written
- **AND** the report says that the additional searches are off

#### Scenario: The refresh finds a case listed under another parcel
- **WHEN** the refresh runs with 2 additional parcels per project, a selected project's first-parcel search returns no new case, and one of the additional parcels returns a case of the unit that the cache does not hold
- **THEN** the case is appended after the existing ids, and its milestones and header are read
- **AND** the report names the case and the parcel that returned it

#### Scenario: A stalled additional parcel does not stop the cycle
- **WHEN** the search for an additional parcel times out for one project and everything else succeeds
- **THEN** that project's cases are refreshed, the parcel is reported as not answered
- **AND** the refresh exits 0

#### Scenario: A found case that cannot be read does not stop the cycle
- **WHEN** an additional parcel returns a new case of the unit, and the read of that case's milestones, header, implementation or rewards times out
- **THEN** the case is not in the cache, the project's held cases are refreshed, and the refresh exits 0
- **AND** the parcel is reported as not answered and is asked again by a later run

#### Scenario: A held case that cannot be read is still a failure
- **WHEN** the read of a case the cache already held times out
- **THEN** the project is reported as failed and its cache is unchanged

#### Scenario: A failed first-parcel search is still a failure
- **WHEN** the search for the unit's first parcel raises
- **THEN** the project is reported as failed, its cache is unchanged, and no additional parcel is asked

#### Scenario: The third failure ends the additional searches
- **WHEN** 3 additional searches have failed in one run and more projects remain
- **THEN** the remaining projects are refreshed with their first parcel only
- **AND** the report says that additional searches stopped, and how many projects had none

#### Scenario: Slow answers end the additional searches
- **WHEN** no additional search has failed, 5 minutes have been spent on additional searches, and more projects remain
- **THEN** the remaining projects are refreshed with their first parcel only, and the refresh exits 0
- **AND** the report names the time limit as the reason

#### Scenario: A unit with one parcel costs nothing more
- **WHEN** a selected project's unit has one parcel
- **THEN** the refresh issues the same requests as before

### Requirement: A header that says finished gives a finished status

The status derived from a case header SHALL be 已完工 when the header says 已完工, and 完成成果備查 when it says 完成成果備查.
A header that holds 備查 in another form SHALL still derive 施工中. A header that states a closing or an outcome of the
review (駁回, 撤回, 失效, 撤銷, 核定) SHALL derive that state first, as before.

A refresh SHALL store a derived finished status in place of 施工中, of an approved status and of no status. The permit data
of such a case SHALL NOT be read again; a 使照 date that the city adds after it calls the case finished does not arrive
(the user's decision, 2026-12-25). The header itself SHALL still be read, so a later word of the city wins.

#### Scenario: The result of the project is filed

- **WHEN** the header of a case that reads 施工中 says 執行階段_更新案完成成果備查
- **THEN** its status is 完成成果備查

#### Scenario: The building is complete

- **WHEN** the header of a case without a status says 執行階段_更新案已完工
- **THEN** its status is 已完工

#### Scenario: Under construction stays under construction

- **WHEN** the header says 執行階段_更新案施工中
- **THEN** the status is 施工中

#### Scenario: Another form of 備查

- **WHEN** a header holds 備查 and not 完成成果備查
- **THEN** the status is 施工中

#### Scenario: No request for the permit data of a finished case

- **WHEN** a refresh reads a header that says 完成成果備查 for a case with an approval date, a held permit entry and no 使照 date
- **THEN** the refresh sends no request for the permit data of that case, in the same run and later

#### Scenario: The city takes the word back

- **WHEN** a case reads 已完工 and its header says 執行階段_更新案施工中 at the next refresh
- **THEN** its status is 施工中

### Requirement: Held statuses are corrected from the held headers

The system SHALL provide a command that gives each finished case of the payload's projects the status that its held header
states. It SHALL send no request. It SHALL change nothing but the status of these cases, and SHALL keep the last-write time
of each file. It SHALL leave a case alone whose status is 無 or a closing status.

Without `--apply` the command SHALL write nothing and SHALL print the cases that it would change. With `--apply` it SHALL
hold the single-writer lock and SHALL copy each file that it changes to a dated backup first. A held lock SHALL end it with
exit 5.

#### Scenario: A look

- **WHEN** the command runs without `--apply` over a cache with three wrong statuses
- **THEN** it names the three, and no file changes

#### Scenario: The correction

- **WHEN** the command runs with `--apply`
- **THEN** the three cases have the word of their header, every other field and case is as it was, and the file times are kept
- **AND** a backup holds the files as they were

#### Scenario: A second run

- **WHEN** the command runs again after a correction
- **THEN** it finds nothing to change

#### Scenario: A case that the city emptied

- **WHEN** a case has the status 無 and its held header still says 已完工
- **THEN** its status stays 無

#### Scenario: Another run holds the lock

- **WHEN** the lock of the tree is held and the command runs with `--apply`
- **THEN** it ends with exit 5 and changes no file

### Requirement: The last answer of each source is recorded for each project

The system SHALL keep, for each project cache, the time when a portal last answered,
separately for the parcel search, the review dates, the headers, the permit data, the
national page and the national title search. Every job that asks a portal for a whole
project SHALL write it: the refresh, first discovery, the search for new cases and the
national sweep, and the repair tools that ask one of these questions.

A time SHALL be written only when the portal answered every request of that source for
that project in that run. A stored copy of a page, a failed request, and a reply that is
not an answer of the service (a block page) SHALL NOT write one. An answer that says
"nothing" is an answer. The time SHALL NOT be later than the answer.

The record SHALL be a file of its own. Writing it SHALL NOT change `result.json` or its
last-write time, and SHALL NOT create a cache directory. A missing or damaged record
SHALL read as "no record". No time SHALL be derived from the time of a file.

#### Scenario: A refresh records what answered

- **WHEN** a refresh asked the parcel search, the dates and the headers of all three cases of a project, and every request was answered
- **THEN** the record holds the time of this run for the search, the dates and the headers
- **AND** the other sources keep their earlier times

#### Scenario: Two of three cases answered

- **WHEN** the request for the header of the third case fails
- **THEN** the times of the dates and the headers stay as they were

#### Scenario: A block page is not an answer

- **WHEN** the city answers a request for review dates with a page that is not data
- **THEN** the time of the dates stays as it was

#### Scenario: A stored page is not an answer

- **WHEN** a refresh reads the national page from its stored copy
- **THEN** the time of the national page stays as it was

#### Scenario: The city says that there is nothing

- **WHEN** the parcel search answers that it has no case
- **THEN** the time of the search is the time of this run

#### Scenario: A sweep that found no page

- **WHEN** the sweep reads every result list for a project and no page matches
- **THEN** the time of the national search is recorded
- **AND** a search that ended in an error records none

#### Scenario: A look writes nothing

- **WHEN** the search for new cases runs without `--apply`
- **THEN** no record is written

### Requirement: The 168 list is read once in a run

The refresh of the gazette cycle and the whole-corpus refresh SHALL download the 168 list
once in a run and use it for every project. An empty list is the known failure of the service, so it SHALL NOT be
kept as the answer; the run SHALL ask again for it, three times at most.

#### Scenario: The refresh of a gazette night

- **WHEN** the cycle refreshes 103 projects
- **THEN** the 168 list is downloaded once

#### Scenario: The service answers with an empty list

- **WHEN** the first download returns no row and the second one returns the list
- **THEN** the second one is used for every later project

