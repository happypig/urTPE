# official-link-discovery Specification

## Purpose

Discovers the official web links for every project — the national portal
(內政部國土管理署都市更新入口網) view page and the Taipei City 都市更新審議服務平台
case_id(s) it cross-references — by crawling the portals and joining on the same
land-identity core the merge step uses, so the pipeline can attach authoritative
records to each project without manual curation.
## Requirements
### Requirement: Crawl the national portal for each project's view page

The system SHALL treat the national portal as a **supplementary** source: after
Taipei resolution, the system SHALL look up the project's land-identity core in
the cached bulk portal index (falling back to curated mappings when absent) to
attach the `twur.nlma.gov.tw/zh/urban/rebuild/view/<id>` URL and 推動歷程, and
SHALL continue with Taipei results regardless of national-portal failures.
City case_ids SHALL NOT be scraped from portal view pages.

#### Scenario: Land-identity core resolves a unique case
- **WHEN** the join looks up the core `玉泉段二小段40地號等29筆` in the portal index
- **THEN** it resolves exactly one case and records its twur view URL as a supplementary link

#### Scenario: Initial-vs-latest stage mismatch does not break matching
- **WHEN** the project's anchor name is a later-stage approval (變更…) but the portal names the initial approval (擬訂…)
- **THEN** matching still succeeds because both the Taipei parcel search and the portal index use land identity (section + first parcel), not full titles

#### Scenario: No portal case exists
- **WHEN** the core has no entry in the portal index
- **THEN** discovery falls back to curated mappings for a twur view_id, and otherwise proceeds with whatever Taipei resolution produced
- **AND** the missing twur URL does not affect city case_ids or milestones

#### Scenario: Ambiguous core matches multiple portal cases
- **WHEN** the core matches more than one portal index entry
- **THEN** the project is flagged for review rather than guessed
- **AND** no twur link is attached

### Requirement: Extract the city-platform case links from the view page

The system SHALL parse each resolved view page's 縣市政府案件連結 block and SHALL
record every `gis.uro.taipei/r_progress_detail.aspx?case_id=<id>` URL it embeds.

#### Scenario: One view page embeds multiple city case_ids
- **WHEN** a view page lists separate 事業計畫 and 權利變換 case_ids (e.g. 10110211 and 10810271)
- **THEN** all of them are recorded against that project

#### Scenario: View page has no city link
- **WHEN** a view page has no 縣市政府案件連結 block
- **THEN** only the national-portal link is recorded, and the omission is noted in the crawl log

### Requirement: Join links to projects by land-identity core

The system SHALL attach discovered links to projects and to individual record
nodes by the same land-identity key the merge step anchors on, so each node can
carry the case link for its own approval stage. Date-based node anchoring SHALL
match the node's 核定日期 against the case's approval milestone — which for the
事業計畫/權利變換 tracks is 核定日期/權變核定日期, and for the 事業概要 track is
**概要核准日期** (a 概要 case has no 核定日期; omitting this label silently
degrades 概要-node anchoring to the positional fallback). The date matcher SHALL
accept ROC (`97/1/2`), slash-Gregorian (`2008/01/02`) and ISO (`2008-01-02`)
forms — the PDF pipeline passes raw ROC dates.

A node the date matcher cannot place SHALL be bound by the 4-step resolver,
in order, never by list position:

1. **案名 match over the cached cases** — tier 1 exact (spaces ignored),
   tier 2 loose (等, `(原N筆)`, 擬定↔擬訂, `案及`→`及`, the area suffix,
   `權利變換案`→`權利變換計畫案`), tier 3 stage-with-ordinal + plan type
   (ignoring `(含釐正圖冊)`). Cases whose schedule is 自行撤回 / 已駁回 / 已失效 / 已撤銷
   SHALL NOT bind. 已撤銷 is the revoked state — a case the header names
   業經本府撤銷核准 was approved and then withdrawn by the government (measured
   2026-11-10: 7 corpus cases; a revoked approval is never gazetted, so no
   gazette node claims one today — the guard is for the same-name binding a
   future cache could create). A 無 case SHALL yield to an approved same-name sibling.
   When every live match in the tier carries a distinct area suffix
   (`-A區` / `-北區` / `(A區段)` …), the node is an area split and **all** its
   cases SHALL bind to the node (one gazette row, several city cases).
2. **Same-day id probe** — the case ids `<first 7 digits>0–9` derived from
   every id the project holds. Case ids are a city-wide daily serial (ROC
   filing date + one digit), so a probed id SHALL be accepted only when the
   city's own `CASE_NAME` matches the node's 案名 **and** the header's
   approval date matches the node's date. An accepted id SHALL join the
   cache (appended to `city_case_ids`, milestones fetched, name recorded).
3. **Header approval date** — a cached case whose header
   (`uro_chk_date`/`uro_chk_date2`) approves on the node's date SHALL bind
   even when the case's data2 milestones carry another case's date. A header
   date within 10 days of the node's date SHALL bind when the case's stage
   equals the node's stage-with-ordinal.
4. **All-parcel search** — the parcel search SHALL run on every parcel of
   the node, not only the first, and a result SHALL be accepted on its 案名
   matching the node plus an approval date matching the node's date.

A node every step misses SHALL be named in the run report and flagged on its
record — never silently unbound, never bound by position. The positional
fallback (binding `city_case_ids[0/1]` by track) SHALL be removed.

The land-identity comparison SHALL accept the forms the two sides print for the
same unit, and SHALL NOT reject a pair the gazette's own cells agree on:

- **Section forms.** Two sections name the same unit when they carry the same
  小段 suffix and the same 段 name, with a trailing 段 optional on either side.
  The gazette prints 吳興一小段 where the city prints 吳興段一小段.
- **Section reading.** A core's section is cut at both its first 段 and its
  last, and either reading may match. 河堤段五小段 reads as a section name and
  not as section 河堤段 with parcel 五小段399.
- **Parcel set.** The city's declared parcel matches the node when it equals
  the node's first parcel or is one of the node's own parcels. The 吳興街二期
  unit's first parcel is 163-2; the city declares 247.
- **Either cell's core.** A node's land core may be built from the 地號 cell's
  section as well as the 案名's. The gazette's 案名 says 河堤五小段 and its 地號
  cell says 河堤段五小段; the city indexes the cell's form.

The comparison SHALL remain a **superset** of its former strictness: a pair it
accepted before it SHALL accept now. The district and the land count keep
their existing weight, so a count mismatch still costs the count term exactly
as before.

#### Scenario: Per-stage city links land on the right node
- **WHEN** a project family contains both a 事業計畫 and a 權利變換 approval
- **THEN** the city case_id for each approval attaches to the corresponding node
- **AND** the shared national-portal link attaches at project level

#### Scenario: 概要 case anchors to its node via 概要核准日期
- **WHEN** a node's date is 2026-03-31 and the family's 概要 case carries
  `概要核准日期 = 2026/03/31` (no 核定日期 — the 概要 track)
- **THEN** the case anchors to that node (previously it fell to the positional
  fallback or stayed unanchored — 延吉段三小段727 shape, operations log §6.14)

#### Scenario: ROC gazette dates anchor correctly in the PDF pipeline
- **WHEN** the PDF pipeline passes the node date as a ROC string (`97/1/2`) and
  the case's 核定日期 is `2008/01/02`
- **THEN** the matcher normalizes both to ISO and anchors the case

#### Scenario: An area split binds every case of the split
- **WHEN** a node's 案名 matches cached cases 11011241 (`…-A區…`) and 11011242
  (`…-B區…`) at the same tier, each carrying a distinct area suffix, and both
  are live (吉林508 recno 259)
- **THEN** both case ids bind to the node in `links.taipei`
- **AND** neither case is left as an orphan node for the date the gazette printed

#### Scenario: A 無 case yields to an approved same-name sibling
- **WHEN** a node's 案名 matches a case whose header reads 無 (no milestones,
  no approval) and another case with the identical name that is approved
  (東湖34 recno 73: 11302181 vs 11502008)
- **THEN** the node binds the approved case 11502008
- **AND** the 無 case does not bind to that node

#### Scenario: A withdrawn case never binds by name
- **WHEN** a node's 案名 exactly matches a case whose schedule is 自行撤回
  (吉林705 recno 1370: 09307103) and another same-name case that is approved
  (09307104)
- **THEN** the node binds 09307104
- **AND** the withdrawn case stays an orphan node with its own city name as label

#### Scenario: A same-day id is accepted only on CASE_NAME and date
- **WHEN** the probe reads a header for id 10203252 whose CASE_NAME names
  中山段一小段111 (a different project — case ids are a city-wide daily
  serial) while the probed node belongs to 犁和302
- **THEN** 10203252 does not bind to the node
- **AND** when a sibling id's CASE_NAME names the node's unit (犁和302's
  10203253, `Uro_Chk_Date2` 2023/12/28 = the node's date), that id binds and
  joins the cache

#### Scenario: A header approval date overrides a copied data2 date
- **WHEN** a cached case's data2 核定日期 reads 2008/05/15 (the plan case's
  date) but its header `uro_chk_date` reads 2013-08-20 and the node's date is
  2013-08-20 (玉泉11 recno 1180 → 09504263)
- **THEN** the node binds 09504263 by the header date

#### Scenario: A bounded header-date drift binds on a matching stage
- **WHEN** a cached case's header approves 2016-11-12, the node's date is
  2016-11-02, and the case's stage equals the node's 變更(第二次) (康寧626
  recno 1019 → 09712204)
- **THEN** the node binds 09712204

#### Scenario: The parcel search runs on every parcel of the node
- **WHEN** a node's parcels are 566 and 567, the first-parcel search returns
  only the newest case, and the parcel-567 search returns the 2016 擬訂 case
  10006032 with an approval date equal to the node's (南港566 recno 1063)
- **THEN** 10006032 binds to the node and joins the cache

#### Scenario: A node no step resolves is reported
- **WHEN** every resolver step misses for a node
- **THEN** the run report names the node's project, 案名 and date
- **AND** the record carries a review flag naming the miss
- **AND** the node is not bound to any case by list position

#### Scenario: Unresolvable projects are counted
- **WHEN** discovery completes over all projects
- **THEN** the review report lists the number and identities of projects with no resolved link

#### Scenario: A node binds to its city's case when the section forms differ

- **WHEN** the node's 案名 is 變更(第三次)臺北市中正區河堤五小段399地號等3筆土地都市更新權利變換計畫案, its 地號 cell says 河堤段五小段, and the city's case 11005053 is named 變更(第三次)臺北市中正區河堤段五小段399地號等3筆土地都市更新權利變換計畫案 with 權變核定日期 2024-10-29
- **THEN** the node binds to case 11005053

#### Scenario: A node binds when the city declares another parcel of the unit

- **WHEN** the node's unit declares parcels 163-2 and 247, its first parcel is
  163-2, and the city's case 10405235 is named 變更(第二次)臺北市信義區吳興段二小段247地號等2筆土地(原吳興街二期整宅地區)都市更新事業計畫及變更權利變換計畫案 with 核定日期 2020-03-19
- **THEN** the node binds to case 10405235

#### Scenario: A node binds when the city's name omits the 段

- **WHEN** the node's 案名 is 擬訂臺北市信義區吳興一小段330地號等43筆土地都市更新事業計畫及權利變換計畫案 and the city's case 10611051 is named 擬訂臺北市信義區吳興段一小段330地號等43筆土地都市更新事業計畫及權利變換計畫案 with 核定日期 2021-09-15
- **THEN** the node binds to case 10611051

#### Scenario: A pair the former comparison accepted is still accepted

- **WHEN** a node's 案名 and a city's case name name the same section, the same
  first parcel and the same land count
- **THEN** the pair still binds

#### Scenario: A revoked case never binds by name

- **WHEN** a node's 案名 exactly matches a case whose header reads 業經本府撤銷核准
- **THEN** the case does not bind to the node
- **AND** a same-name approved sibling binds instead (the 吉林705 shape, with
  撤銷 in place of 撤回)

### Requirement: Emit links into the graph document

The system SHALL include a `links` object in the emitted project graph JSON
carrying the national-portal URL and the city-platform case URLs, without
breaking consumers of the existing schema. The `links` object SHALL also
carry `view_verified_case_ids` — the case ids the project's own national view
page names in 相關連結 **and whose city case name confirms the unit** — when
the discovery result holds them; a result without the field (legacy
cache) emits without the key. The `links` object SHALL also carry
`view_rejected` (rejected id → reason) and `adopted_from_view` (adopted id →
source project) so a rejection is auditable offline, round-tripped through a
`--from-js` reload like `superseded_by`; a result without either field emits
without the key.

The emission SHALL also resolve the 國 badge per node and carry the result on
the node itself (national-badge-by-registration, user decision 2026-11-12): a
recno node carries `national_badges: true` when the national view page names
it — by case registration (`view_verified_case_ids`), by exact name (the
node's 案名 equals `links.twur_name`), or through the 擬訂 section+parcel
fallback — and never by a national label's date matching the node's date. A
project whose `links.twur` is empty emits no `national_badges` on any node.

#### Scenario: Link field present on projects with a resolution
- **WHEN** projects.json is generated after discovery
- **THEN** each resolved project carries a `links` object with its twur URL and any city case URLs
- **AND** projects with no resolution carry an empty `links` object

#### Scenario: View-verified ids reach the payload (view/621 shape)
- **WHEN** 北投區-關渡段二小段-303's discovery result carries
  `view_verified_case_ids: ["10803151", "10105152"]` (its view page view/621
  names both cases in 相關連結， both confirmed by their city case names)
- **THEN** the emitted project's `links.view_verified_case_ids` lists both ids
- **AND** the graph viewer can distinguish portal-asserted cases from
  parcel-search-only cases

#### Scenario: A rejected id reaches the payload with its reason
- **WHEN** a project's cache records 09511211 in `view_rejected` with reason
  "label is right, id is wrong (shape B)"
- **THEN** the emitted project's `links.view_rejected` carries that entry
- **AND** the id is absent from `links.view_verified_case_ids`

#### Scenario: An adopted id reaches the payload with its provenance
- **WHEN** a project's cache records `adopted_from_view: {"10202065": "中山區-中山段一小段-254地號等13筆"}`
- **THEN** the emitted project's `links.adopted_from_view` carries that entry

#### Scenario: The rejection record survives a reload
- **WHEN** a payload carrying `links.view_rejected` is reloaded with `--from-js` and
  emitted again
- **THEN** the second payload carries the same `links.view_rejected`

#### Scenario: A legacy cache without the fields
- **WHEN** a cache predates the fields
- **THEN** the payload emits without the keys and nothing fails

#### Scenario: The resolved 國 binding rides the node
- **WHEN** the graph document is built for a project with a national page
- **THEN** each node the view page names (registration, exact name, or the
  擬訂 fallback) carries `national_badges: true`
- **AND** no other node carries the field

### Requirement: Fetch failures never abort the crawl

The system SHALL retry each HTTP fetch on connection errors up to 3 times with exponential backoff (2s, 4s, 8s), and SHALL mark the affected project unresolved and continue with the next project when all retries fail, so a single connection reset never aborts the whole discovery run.

#### Scenario: Connection reset is retried then succeeds
- **WHEN** a view-page fetch fails with a connection error twice and succeeds on the third attempt
- **THEN** the project resolves normally and the crawl continues

#### Scenario: Exhausted retries mark one project unresolved
- **WHEN** all retries for a project's view page fail
- **THEN** that project is marked unresolved with the error recorded in the crawl log
- **AND** discovery proceeds to the next project

### Requirement: Resume discovery from cache

The system SHALL cache fetched pages and per-project discovery outcomes, and SHALL skip projects whose results are already cached, so an interrupted run resumes from the first uncached project instead of restarting from the beginning.

#### Scenario: Interrupted run resumes
- **WHEN** a previous run completed links for the first N projects and was interrupted
- **THEN** the next run makes no HTTP requests for those N projects
- **AND** it begins fetching from project N+1

#### Scenario: Completed projects keep their links on resume
- **WHEN** discovery resumes and a project already has a cached result
- **THEN** the cached result is used as-is and re-emitted into the graph document

### Requirement: Search city cases by land parcel via the Taipei JSON API

The system SHALL discover city-platform case_ids by POSTing to the Taipei
platform's `ashx/Get_updcase_list.ashx` endpoint with the project's 地段小段
(section) and first parcel (split into 母號/子號), and SHALL extract numeric
detail ids from each result's `details` URL query string rather than the
entry's `case_id` field, which holds internal codes.

The first parcel is asked in every run. The unit's other parcels are asked within a limit per
run, and a case found only under one of them is admitted, as the parcel-search requirement of
`taipei-case-discovery` states.

Where the searched parcel carries a 子號 and the search returns nothing, the system
SHALL retry the 母號 alone. The gazette prints the post-subdivision parcel while the
platform's index is keyed on the pre-subdivision stem, so a single-form search silently
finds nothing and the omission is indistinguishable from a project that has no cases.
The retry SHALL fire only after an empty result and results SHALL be merged by numeric
detail id.

#### Scenario: Parcel search returns r_progress cases
- **WHEN** the system searches 玉泉段二小段 with 母號 40
- **THEN** entries whose `details` URL matches `r_progress_detail.aspx?case_id=<digits>`
  yield numeric case_ids (e.g. 09708181, 10104121, 10110181, 11502013)

#### Scenario: Internal codes are not used as detail ids
- **WHEN** a search entry's `case_id` field is an internal code (e.g. `R091306-02`)
  while its `details` URL carries a numeric id
- **THEN** the numeric id from the URL is used and the internal code is ignored

#### Scenario: Non-progress cases are filtered out
- **WHEN** a search entry's `details` URL does not point at `r_progress_detail.aspx`
  (e.g. 劃定 or 更新地區 entries)
- **THEN** that entry is excluded from the discovered case_ids

#### Scenario: An empty result retries the pre-subdivision stem
- **WHEN** the gazette parcel is 711-3 and a search on 711-3 returns no entries
- **THEN** the system searches 母號 711 and uses those results
- **AND** cases declared under 711 are not lost merely because the gazette prints the
  post-subdivision form

#### Scenario: No retry when the searched parcel matched
- **WHEN** a search on a hyphenated parcel returns at least one entry
- **THEN** no stem retry is issued, keeping the ordinary case to a single request

#### Scenario: First discovery asks beyond the first parcel
- **WHEN** a project without a cache has parcels 16, 17-1, 17-5, 44, 45 and 45-2 and is discovered for the first time
- **THEN** the search asks for 16, and then for at most 2 of the other parcels
- **AND** a failed search of one of the other parcels does not mark the discovery as failed

### Requirement: Taipei case search rejects cases outside the searched parcel

`search_taipei_cases_api` SHALL keep a searched case when the case's own `case_name` declares the searched parcel — the anchor record's named first parcel (mono part; sub-parcel suffix tolerated in 之 ↔ - and full-width ↔ ASCII forms) — extending the §6.7 guard to all cross-family pollution. Cases whose name declares a *different* parcel (sibling R13 概要 cases, foreign same-section cases) SHALL NOT enter `city_case_ids`, and therefore SHALL NOT contribute milestones to the project's merged timeline.

A unit named for a place rather than a parcel declares no 地號 at all, which is not evidence of a foreign family. Where a case's name declares no parcel, it SHALL be kept when it corroborates the searched record by carrying a named-area token that the anchor record's name also carries (e.g. 崇仁新村). Corroboration SHALL NOT rescue a case that declares a parcel of its own: a name carrying a conflicting 地號 is rejected regardless of any shared area token.

Every case the guard rejects SHALL remain reported in `search_rejected`, so a case left out for want of corroboration is auditable and can be recorded by hand rather than vanishing.

#### Scenario: A parcel-less case naming the same area is kept
- **WHEN** the search for 青年段一小段 parcel 711 returns 09112120 / 09112121, whose names
  declare the area 崇仁新村 and no 地號, and the searched record's name carries 崇仁新村
- **THEN** both remain in `city_case_ids`

#### Scenario: A parcel-less case naming a different area is rejected
- **WHEN** a case's name declares no 地號 and shares no place run with the searched record
- **THEN** it is dropped and named in `search_rejected`

#### Scenario: A declared conflicting parcel is never corroborated
- **WHEN** a case's name carries a 地號 other than the searched one, even while sharing a
  place run with the searched record
- **THEN** it is dropped, because a conflicting 地號 is positive evidence of a different unit

#### Scenario: Own-family cases survive the guard
- **WHEN** the search for 寶清段一小段 parcel 57-13 returns 10212211 (擬訂…57-13地號等1筆…) and 10212212/10212214/11412018 (…57-13地號等1筆…)
- **THEN** all four remain in `city_case_ids`

#### Scenario: Foreign same-section case rejected
- **WHEN** the search for 正義段四小段 parcel 115 returns case 11102211 (擬訂…正義段四小段**133地號**1筆…)
- **THEN** 11102211 is dropped — its name lacks parcel 115

#### Scenario: Sibling R13 概要 case rejected
- **WHEN** the search for 南港段一小段 parcel 520-2 returns 概要 cases on 522等45筆 / 467等41筆 / 403-2等28筆 / 561等5筆 (§6.7)
- **THEN** the four siblings are dropped; 09407070/71/73 (520-2等18筆) remain

#### Scenario: Notation drift tolerated
- **WHEN** the searched parcel is 263-19 and a case name writes 263之19
- **THEN** the case is kept (drift-tolerant comparison, same rule as the national strict matcher)

### Requirement: Fetch milestone timelines per case via the Taipei JSON API

The system SHALL fetch each case's 階段辦理過程 milestone timeline by POSTing its
case_id to `ashx/Get_project168_second.ashx`, mapping the response fields to
labelled milestones (計畫公聽會日期, 核定日期, 建照核發日期, …) via the fixed
field map, skipping empty values, and normalising ISO datetime values to dates.

#### Scenario: Milestones resolve for a known case
- **WHEN** the timeline for case_id 10110181 is fetched
- **THEN** labelled milestones including 計畫公聽會日期 2012/10/18,
  審議會審議通過日期 2020/06/08, 核定日期 2020/11/17 and 建照核發日期 2021/09/15
  are returned

#### Scenario: Empty fields produce no milestones
- **WHEN** a response row has empty values for some date fields
- **THEN** those labels are omitted from the milestone dict

#### Scenario: Error or malformed response yields empty dict
- **WHEN** the API returns non-JSON (`err`) or the request fails after retries
- **THEN** the milestone dict is empty and the failure is recorded without aborting discovery

### Requirement: Handle compressed responses

The system SHALL detect gzip-compressed HTTP bodies (magic bytes) and
decompress them before decoding, because request headers advertise
`Accept-Encoding: gzip` and servers honour it.

#### Scenario: Gzipped body is decompressed
- **WHEN** a fetch receives a body starting with gzip magic bytes
- **THEN** it is decompressed before UTF-8 decoding and parsed as HTML/JSON normally

### Requirement: Capture per-case schedule from the search response

Every discovered case's lifecycle status SHALL be observable per case_id: the viewer SHALL be able to display each case's schedule (已核准 / 已核定 / 已駁回 /
自行撤回 / 已失效 / 審查中 / 施工中). To provide this, the pipeline SHALL
retain the search response's per-case `schedule` (`case_schedules`) alongside
`candidate_names`, and for cases discovered outside the parcel search SHALL
derive it from `get_project168_top.ashx` `phase`/`NAME` outcome. The former
family-level "never-approved" classification (a project whose every case is
已駁回 / 自行撤回 / 業已失效力 read as never-approved) is retired from the
viewer (viewer-related-links delta, user decision 2026-11-05, board D4c); the
per-case data this requirement captures is unchanged.

The `NAME` derivation SHALL read a case that is *waiting for* approval as in
review, not as approved: a `NAME` ending in a pending phrase (`…申請報府核定中`,
`…核定中`) SHALL derive 審查中, because the word 核定 occurs inside it (measured
2026-11-02: 中正段一小段-68's 10406283 reads 權利變換計畫階段─申請報府核定中 on
the platform and 審查中 in the city's own search list). A `NAME` that states no
outcome (`無`, empty) SHALL derive no schedule rather than a guessed one.

The implementation (third.ashx) construction dates — 開工日期 and 使照核發日期 —
SHALL follow the first 擬訂 plan case of the project (a case named
`擬訂…都市更新事業計畫案` or `擬訂…都市更新事業計畫及權利變換計畫案`), with that case as the
`milestones_source` of each date it supplies (the user rule 2026-11-04; the
city keeps 建照/開工/使照 on the plan case — measured on all 726 caches: 535 on
the first plan case, 14 on a later plan case of an area split, 16 echoed). In
an area split each area's 擬訂 plan case SHALL supply its own building's dates
(榮星53: 北區 09001120, 南區 09001123). The one-payload statistics rule (D5)
SHALL keep governing the statistics fields — the emitted `implementation`
object is one payload, never a merge, with its own `case_id`: the best-populated
payload, or the record of the whole unit where a split unit has one
(`taipei-implementation-data`). The choice of that record SHALL NOT change a date
of `milestones_taipei` or its source. A date field
no plan case carries SHALL fall back to the best-populated payload's value
with a review flag naming the carrier (3 cases corpus-wide); a field carried
by 2+ plan cases with differing values SHALL surface a conflict flag.

#### Scenario: Rejected and withdrawn 概要 attempts keep their status
- **WHEN** a project's parcel search returns 11207021 (已駁回) and 11302031
  (自行撤回) for the same 概要 unit (民生段140-9 shape)
- **THEN** both case_ids are retained with their schedules and the viewer can
  render 擬訂臺北市松山區民生段140-9地號等3筆土地事業概要案 — 已駁回 / — 自行撤回

#### Scenario: Schedule explains a missing national-portal page
- **WHEN** every case of a project is 已駁回 / 自行撤回 / 業已失效 (never
  approved), and the project therefore has no twur link
- **THEN** the per-case schedules are retained and shown per case (the
  family-level never-approved classification is retired from the viewer;
  board D4c)

#### Scenario: A case waiting for approval derives 審查中
- **WHEN** a case's `get_project168_top.ashx` `NAME` is 權利變換計畫階段─申請報府核定中
- **THEN** the case's derived schedule is 審查中

#### Scenario: An approved case still derives the approved state
- **WHEN** a case's `NAME` ends 業經本府核定
- **THEN** the case's derived schedule is the approved state

#### Scenario: A NAME with no outcome derives nothing
- **WHEN** a case's `NAME` reads 無 or is empty
- **THEN** no schedule is derived for the case

#### Scenario: The plan case's 開工/使照 are emitted with the plan case as source
- **WHEN** a project's data3 payloads hold 開工日期 2012/07/13 and 使照核發日期
  2015/07/13 on the first 擬訂 plan case 09710240, and a later 變更 case
  09710242 carries more statistics
- **THEN** `milestones_taipei` carries 開工日期 2012/07/13 and 使照核發日期
  2015/07/13 with `milestones_source` naming 09710240 (德惠573 shape —
  previously dropped, the project read as national-only)

#### Scenario: An area split takes each area's plan case dates
- **WHEN** two 擬訂 plan cases -A區 and -B區 exist and -A區 carries 開工日期
- **THEN** the date comes from -A區's payload; -B區's differing own dates join
  theirs (榮星53 shape)

#### Scenario: A date no plan case carries falls back with a flag
- **WHEN** no 擬訂 plan case payload carries 使照核發日期 and a 權利變換 case does
- **THEN** the date is taken from that case with a review flag naming it
  (pre-2000 仁愛114 shape)

### Requirement: Report link data that a run failed to attach

The system SHALL report link-derived data that is absent from an emitted dataset, naming the fields and the affected counts, and SHALL name the run step that attaches them. Absence is a fault of the run when **no** project in the dataset carries it, because that is indistinguishable from a run that collected nothing.

Partial coverage is **not** a fault: the portals do not cover every project, so a dataset in which some projects carry link data and others do not is the expected state. Partial coverage SHALL be reported as a count so a regression against a previous emission is visible, and SHALL NOT be raised as a fault.

#### Scenario: No project has link data

- **WHEN** an emitted dataset carries no link field on any project and none on any approval
- **THEN** the run reports a fault naming the fields and the number of projects
- **AND** reports that the viewer cannot render the views that depend on them

#### Scenario: The report names the step that did not attach the data

- **WHEN** link data is reported missing
- **THEN** the report names the run step that attaches it, so the cause is identifiable from the output alone

#### Scenario: Some projects have link data and some do not

- **WHEN** an emitted dataset carries link data on some projects and not others
- **THEN** both counts are reported
- **AND** no fault is raised, because the portals do not cover every project
- **AND** the dataset is not described as fully covered

#### Scenario: Every project has link data

- **WHEN** every emitted project carries the link fields the capability requires
- **THEN** no fault and no partial-coverage note is reported on their account

### Requirement: A human-verified portal link may be recorded as configuration

The system SHALL accept a portal view id recorded against a project by a person who
verified it, and SHALL apply it when discovery found no link for that project. The record
SHALL be stored outside the working tree's derived data, be version-controlled, and carry
the evidence it was verified against: where the page was seen, what its title said, when it
was verified, and why automated matching could not claim it.

A recorded link SHALL fill a gap and SHALL NOT displace a link discovery found on its own.
Where both exist, discovery's answer is kept, so a recorded link can never silently replace
what the portal actually returned for a project.

An applied recorded link SHALL be completed from the portal page itself rather than from
hand-entered values, so milestones and case identifiers come from the same source as any
discovered link.

A recorded link SHALL be reachable whenever discovery runs, and SHALL NOT depend on a
per-project cache entry existing. The per-project cache is derived data and is not
version-controlled, so a record consulted only from inside a cache read can never satisfy
a rebuild from an empty cache.

Applying a recorded link SHALL NOT suppress the rest of discovery. City-platform search,
milestones, implementation and rewards SHALL still run for the project, and the result
SHALL be written to the per-project cache in the ordinary shape, so an applied record
yields a complete result rather than a link with every other field empty.

#### Scenario: A verified link is recorded

- **WHEN** a person confirms a portal page for a project that discovery could not match
- **THEN** the record is stored with the page location, its title, the date, and the reason automated matching failed
- **AND** the record is version-controlled, so the decision survives a fresh clone

#### Scenario: The record fills a gap

- **WHEN** a project has no portal link and a recorded link exists for it
- **THEN** the recorded link is applied
- **AND** the project's milestones and case identifiers are read from that portal page

#### Scenario: The record does not displace a discovered link

- **WHEN** a project already has a portal link found by discovery and a recorded link also exists
- **THEN** the discovered link is kept
- **AND** the recorded link is not applied to it

#### Scenario: A recorded link survives a fresh clone

- **WHEN** the emitted dataset is rebuilt on a machine that has no per-project cache
- **THEN** the recorded link is still available, because it is configuration rather than a cache artefact
- **AND** the record is applied even though no cache entry for the project exists

#### Scenario: The record applies with no portal index available

- **WHEN** the national-portal index is empty or could not be built
- **THEN** a recorded link is still applied
- **AND** the national-portal step is not skipped wholesale, since skipping it would strand the record exactly when it is needed

#### Scenario: Applying the record does not suppress discovery

- **WHEN** a recorded link is applied to a project
- **THEN** city-platform search still runs for that project
- **AND** the result carries the city case identifiers and their milestones
- **AND** a cache entry is written in the ordinary shape, so a later run resumes from it

#### Scenario: An unexplained record is refused

- **WHEN** a record names a view id but carries no evidence of where it was verified
- **THEN** it is not applied
- **AND** the record is reported as incomplete, because an unattributed link cannot be audited

#### Scenario: A record naming a project that does not exist

- **WHEN** a recorded link names a project absent from the emitted dataset
- **THEN** it is reported rather than silently retained, since the identity may have moved

### Requirement: A repeated discovery run does not re-raise a flag it already raised

Where discovery compares a record's published stage against the platform case it anchored to
and finds them inconsistent, the disagreement SHALL be flagged. Raising that flag SHALL be
idempotent: re-running discovery over unchanged input SHALL NOT add a second copy of a flag
the record already carries.

A flag that has already been raised is evidence about the record, not an event that occurred
again. Counting occurrences instead of recording the finding makes an emitted dataset a
counter of how many times the pipeline has run, which is not a property of the gazettes.

#### Scenario: The disagreement is flagged on first observation

- **WHEN** discovery compares a record's published stage with the stage of the platform case it anchored to and they differ
- **THEN** the record carries a flag describing the disagreement

#### Scenario: A second run does not flag it again

- **WHEN** discovery runs again over the same records and the same anchored case
- **THEN** the record still carries exactly one copy of that flag
- **AND** no additional copy is added

#### Scenario: The flag text is unchanged by repetition

- **WHEN** a flag has already been raised for a disagreement
- **THEN** repeating the comparison produces the same flag text and adds nothing
- **AND** the flags a record carries are unchanged in content and count

#### Scenario: Distinct disagreements are still all reported

- **WHEN** a record carries flags for two different conditions
- **THEN** both appear, once each
- **AND** deduplication does not collapse flags that differ in text

### Requirement: Emitted review flags carry no duplicates

The emitted dataset SHALL NOT contain the same review flag string more than once on a single
record. Where duplicates exist from earlier runs, the next emission SHALL collapse them,
preserving the order in which the flags were first raised, and no distinct finding SHALL be
lost.

#### Scenario: A record emitted with duplicates

- **WHEN** a record's flags were accumulated by earlier runs and contain the same string more than once
- **THEN** the emitted record carries that string once
- **AND** the flags appear in the order they were first raised

#### Scenario: Nothing is lost by collapsing

- **WHEN** duplicates are collapsed during emission
- **THEN** the set of distinct flags a record carries is unchanged
- **AND** the count of records carrying at least one flag is unchanged

### Requirement: Every emission path runs the emission-fault check

The pipeline's emission path SHALL call the emission-fault check
(`urtpe.emission.emission_faults`) on the projects of the document it is about to
write, after link data would have been attached and before any artifact is
written. Wholesale absence of link data (no project carrying any link field)
SHALL be reported as a fault naming the fields, the counts, and the run step that
attaches them; partial coverage SHALL NOT be raised as a fault. The check SHALL
report through the run report and the console. The check is a warning: it SHALL
NOT refuse the run, because `--links` is advisory by design (D5).

The same check SHALL compare each record's city-platform badge against its
`節點未能對應平台案件` flag, and report a disagreement under the same warning
contract. The comparison SHALL cover the records of the projects link discovery
reached; a project whose own link set is empty carries no badge because
discovery found no portal record for it, which the coverage report already
names.

#### Scenario: A run without --links still reports the missing link data

- **WHEN** a run completes without link discovery and every project carries no
  link field
- **THEN** the run reports the wholesale-absence fault, naming the fields and the
  step that attaches them
- **AND** the report appears in `review_report.txt` and on the console
- **AND** the run exits 0 — the report is a warning, not a refusal

#### Scenario: A run with link data reports no emission fault

- **WHEN** a run completes with link discovery and at least one project carries a
  link field
- **THEN** no wholesale-absence fault is reported
- **AND** partial coverage (some projects without portal records) is reported,
  if at all, as a count rather than a fault

#### Scenario: A badge and a flag that disagree are reported

- **WHEN** a record of a project link discovery reached binds a city-platform
  case id but still carries the `節點未能對應平台案件` flag
- **THEN** the run reports the disagreement, naming the record
- **AND** the run exits 0 — the report is a warning, not a refusal

### Requirement: The building-authority permit record witnesses the 使照 date

The system SHALL treat the building authority's 使用執照摘要 open data
(data.taipei, XML, no key — the 歷年 dataset `0f3f9675-8356-4f1a-9908-1ce8892012fa`
and the current-year dataset `74a8b311-906e-44c4-91fb-7f413842d4e1`) as the
third source for the 使照 date, beside the city platform and the national
page. The system SHALL download both datasets into the archive root keyed by
SHA-256, parse each record's 執照號碼, 發照日期 (ROC `YYYMMDD`), 原核發執照,
開工日期 and 地段號 (`臺北市{區}{段}{號}`), index by (district, section,
full parcel number: 母號, and `-子號` when the 子號 is not zero), and attach per project the 建字-origin permit(s) whose parcel set
overlaps the project's parcel list most. Parcels SHALL be compared by their full
numbers: a parcel of the same 母號 and another 子號 is another parcel, and SHALL
NOT count as an overlap. A download failure SHALL be reported
and SHALL NOT abort discovery: the pipeline emits without the permit witness.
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
- **WHEN** the data.taipei download fails or times out
- **THEN** the run reports the failure
- **AND** discovery proceeds; no project carries a permit witness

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

### Requirement: The city-platform badge and the unplaced-node flag agree

The system SHALL keep the two statements of the same fact in agreement. A
record's city-platform badge is drawn from the case ids bound to that record;
the review flag `節點未能對應平台案件` states in words that the record binds
none. A record that binds no case id and carries no such flag SHALL be
reported, because it renders no badge and names no finding, so the loss is
invisible. A record that binds a case id and still carries the flag SHALL be
reported, because the flag is then stale and reads as a live finding.

The agreement SHALL be checked only for a project link discovery reached. A
project whose own link set is empty was not reached by discovery, so its
records' badges are absent for a reason the coverage report already names.
A run that performed no discovery at all SHALL NOT raise this fault, because
it binds nothing everywhere and the wholesale-absence report already covers
it.

#### Scenario: A record binds nothing and says nothing

- **WHEN** a record of a project link discovery reached binds no city-platform
  case id and carries no `節點未能對應平台案件` flag
- **THEN** the emission check names that record and its project
- **AND** reports that it renders no badge and carries no review finding

#### Scenario: A record binds a case and still carries the flag

- **WHEN** a record of a project link discovery reached binds a city-platform
  case id and still carries the `節點未能對應平台案件` flag
- **THEN** the emission check names that record and reports the flag as stale

#### Scenario: A record that binds nothing and says so is not a fault

- **WHEN** a record of a project link discovery reached binds no city-platform
  case id and carries the `節點未能對應平台案件` flag
- **THEN** no fault is raised on that record's account
- **AND** the flag and the badge agree

#### Scenario: A project discovery never reached is not a fault

- **WHEN** a project's own link set is empty, so discovery found no portal
  record for it
- **THEN** no badge/flag fault is raised on that project's records
- **AND** the project's absence is reported as coverage, which is what it is

#### Scenario: A run without discovery raises no badge/flag fault

- **WHEN** a run completes without link discovery, so no record binds a case id
- **THEN** no badge/flag fault is raised
- **AND** the wholesale-absence report still names the missing link data

### Requirement: A unit's sibling cases are found by walking the id stems of its held cases

City case ids are a filing day's 7-digit stem plus one digit, so the cases of one
unit sit in one or two adjacent stems. For every project, the system SHALL walk the
7-digit stem of each case it holds and probe, by the case header, each id between
the lowest and the highest held digit of that stem that (a) the project's cache does
not hold, (b) no other project holds, and (c) an earlier walk did not already probe.
It SHALL NOT probe an id outside the held minimum and maximum of a stem, and it
SHALL NOT probe another stem. The walk SHALL run only from a command, never from the
emission path, and the emission path SHALL issue no request because of it.

A probed case SHALL join the project only on positive evidence: the city's own case
name carries a land core that matches the unit's land core at the link threshold, or
the name declares the unit's own district and 段/小段 text, one of the unit's own
parcels, and a declared count that passes the count rule (the name's `等N筆`, or one of its `原N筆`, equals the unit's count at any approval). A case with no name, or a
name with no parcel, SHALL NOT join. A case that
joins SHALL be added in place, append-only, with its name, header and milestones.
The §8 view-page gate SHALL decide a city name by the same rule.

#### Scenario: A sibling of the unit joins
- **WHEN** a unit holds cases `…201` and `…208` of one stem, `…203` is a case whose
  name carries the unit's own parcel in the unit's own section with the unit's declared
  count, and no project holds `…203`
- **THEN** the walk adds `…203` to the unit's cases with its name, header and
  milestones

#### Scenario: A case of another unit is refused
- **WHEN** the probed case's name carries a land core of another section or another
  unit
- **THEN** the case is not added, and the walk records that it probed the id

#### Scenario: A name with an unequal declared count is held back
- **WHEN** the probed case's name declares one of the unit's own parcels in the unit's
  own section, but its declared count (and any `原N筆`) is none of the unit's counts at any
  approval, and its land core does not match at the link threshold
- **THEN** the case is not added by the walk

#### Scenario: A count of an earlier approval joins
- **WHEN** the probed case's name declares the unit's own parcel in its own section and a count that the unit declared at an earlier approval
- **THEN** the walk adds the case

#### Scenario: A case with no parcel in its name is refused
- **WHEN** the probed case has a name that declares no parcel, or no name at all
- **THEN** the case is not added, even though the §8 gate would not reject such a
  name on a view page

#### Scenario: Ids outside the held range are not probed
- **WHEN** a stem's held digits are 3 and 6
- **THEN** the walk probes digits 4 and 5 only, and issues no request for 0–2 or 7–9

#### Scenario: An id another project holds is skipped
- **WHEN** an id in the unit's stem range is held by another project
- **THEN** the walk issues no request for it and does not add it to this unit

#### Scenario: The anchor-drift unit finds its siblings
- **WHEN** the unit is 大安區-懷生段二小段-16 and the city holds `09503201`,
  `09503202` and `09503207` with names that carry the unit's own parcel
- **THEN** all three join the unit

### Requirement: A probed id that did not join is remembered

The system SHALL record every id the walk probed and did not add, as having no case
or as belonging to another unit, in the project's cache. A later walk SHALL issue no
request for a recorded id. A probe that failed with an error (a failed request) SHALL
NOT be recorded, so the next walk tries it again. A cache written before the record
existed SHALL load with an empty record and SHALL behave as a cache that probed
nothing.

#### Scenario: A second walk issues no request
- **WHEN** a walk has finished for a unit and the same walk runs again with no new
  held case
- **THEN** the second walk issues zero header requests

#### Scenario: A failed request is tried again
- **WHEN** the header request for an id raises an error
- **THEN** the id is not recorded, and the next walk probes it again

#### Scenario: An old cache loads
- **WHEN** a cache written before the record existed is loaded
- **THEN** its record of probed ids is empty and loading raises no error

### Requirement: A case the search refused is admitted only by the count rule

The system SHALL offer a command that admits a case recorded in a project's `search_rejected` when its city name passes the same acceptance rule as the §8 gate, no project holds the id, and the project has not recorded it in `view_rejected`. The command SHALL run as a dry run unless told to apply, SHALL list the ids it would admit without a request, SHALL take the single-writer lock to apply, and SHALL copy each changed cache to a backup first. An admitted case SHALL join the cache in place with its header and milestones. A case the rule refuses SHALL stay in `search_rejected` unchanged. A second run SHALL change nothing.

#### Scenario: A held-back predecessor is admitted

- **WHEN** 文山區-華興段一小段-8地號等4筆 records `09708111` (`…華興段一小段18-1地號等13筆…`) in `search_rejected`, 13 is a count the unit declared at its 2013 approval, and no project holds the id
- **THEN** the command admits `09708111` into the project's cases

#### Scenario: A held or refused case is left alone

- **WHEN** an id in `search_rejected` is held by another project, or its name fails the rule
- **THEN** the command leaves it in `search_rejected` and adds nothing

#### Scenario: The dry run changes nothing

- **WHEN** the command runs without being told to apply
- **THEN** it lists the ids it would admit, issues no request and writes no file

#### Scenario: A second run changes nothing

- **WHEN** the command has applied and runs again
- **THEN** it admits nothing and issues no request

### Requirement: A case that no parcel search returned takes its name from the case header

The emission SHALL know a case by the name that the parcel search returned (`candidate_names`, `search_rejected`). When neither holds a non-blank name for a case of the project's list, the emission SHALL use the city's own case name from the case header that the refresh recorded (`case_case_names`). Every use of a case name at emission SHALL see the same name: placing the case on a gazette node, deciding an orphan, finding the 擬訂 plan case, and the `links.candidate_names` entry that the viewer reads for its labels. The emission SHALL NOT write the name into a cache file.

#### Scenario: A zone case joins its sibling on the node of its approval

- **WHEN** 玉成段二小段166's case 11412011 was returned by no parcel search, its case header reads "變更(第二次)臺北市南港區玉成段二小段166地號等12筆土地都市更新事業計畫及變更權利變換計畫案-B區", and node 90 (2026-02-03) holds the A區 case 11412012
- **THEN** node 90 carries both cases in its `links.taipei`
- **AND** no orphan node is emitted for 11412011

#### Scenario: A plan case named only by its header supplies the construction date

- **WHEN** 萬隆段二小段463's case 09210151 has no name from a parcel search, its case header names "擬訂…463地號等5筆…都市更新事業計畫案-A區", and its implementation record holds 開工日期 2007/01/31
- **THEN** the project's `milestones_taipei` carries 開工日期 2007/01/31 with 09210151 as its `milestones_source`
- **AND** 09210151 is on node 1435 with its sibling zones

#### Scenario: The parcel search's name comes first

- **WHEN** a case has a name from the parcel search and a different one in its case header
- **THEN** the parcel search's name is used

#### Scenario: A blank name is no name

- **WHEN** a store holds an empty or blank text for a case
- **THEN** the next store is read, and a case that no store names has no entry in `links.candidate_names`

#### Scenario: The cache keeps the two kinds of name apart

- **WHEN** a payload is emitted from a cache that names a case only in its header
- **THEN** the cache file keeps its bytes and its file time

### Requirement: The part label of a case name separates the cases of one approval

The system SHALL read the part label of a case from the text after the last 案 of its name, whatever words the city
uses, when that text starts with a dash or a bracket. A note is not a part label: a bracket about a 圖冊, a bracket with
原 (a former count or parcel), and 核定公告. When the tail holds no label, the system SHALL look for the area suffix
inside the name (`-A區`, `(A區段)`), as before.

When two or more live cases match a gazette row in the same name tier and each has a distinct, non-empty label, the row
is one approval in parts and the cases SHALL bind to it together. When at least one of these cases was approved on the
row's date, only the cases that were approved on that date SHALL bind. When two of the cases have the same label, or one
has none, none SHALL bind, and the row keeps its flag.

#### Scenario: Cases labelled by building bind to one row
- **WHEN** 編號 2 (成功段三小段3, 2026-12-15) matches 11505036 `(成功段區域住宅棟)`, 11505037 `(臨沂段區域)` and
  11505038 `(成功段區域辦公棟)`, all approved on 2026-12-15
- **THEN** the three case ids bind to the row, and the flag 節點未能對應平台案件 goes
- **AND** none of them is an orphan node

#### Scenario: Cases of one 區段 on different 基地 bind to one row
- **WHEN** 編號 10 (木柵段三小段623, 2026-11-12) matches cases whose names end in `(甲區段)(A1基地)`, `(甲區段)A2基地`
  and `(甲區段)B基地`
- **THEN** the three labels are distinct and the three case ids bind to the row

#### Scenario: A note is not a part
- **WHEN** a case name ends in `(含釐正圖冊)`, `(釐正權利變換結果圖冊)`, `(原468地號等58筆)` or `核定公告_`
- **THEN** the case has no part label from that text

#### Scenario: A part that was approved on another day stays out
- **WHEN** three cases of a row were approved on its date and a fourth case of the same stage, with another label, is under review
- **THEN** the three bind and the fourth does not

### Requirement: A count is not a parcel in a case name

When the system tests whether a case name names a parcel, a number that follows 等 or that stands before 筆 (also through
a bracket, as in `等12(原13)筆`) SHALL NOT count as that parcel.

#### Scenario: A neighbour with the unit's count is refused
- **WHEN** 雅祥段一小段6 owns a parcel 21 and declares 21 parcels, and a case is named `…雅祥段一小段228-5地號等21筆土地…`
- **THEN** the case does not belong to the unit

### Requirement: A permit witness is of a building licensed after the project's approval

The system SHALL accept a use permit as a candidate witness of a project only when both hold:

1. its 發照日期 is not earlier than the project's first approval, the earliest gazette date of its records;
2. the year of its building licence (原核發執照) is not earlier than the year of the first approval, nor than the year of the
   earlier of the city's 建照核發日期 and 開工日期, where the city states one.

A permit record that states no licence year SHALL be judged by the first condition alone. The system SHALL apply the test before
it compares the parcel overlap, so a permit of an earlier building SHALL NOT displace the project's own. The test SHALL NOT read
the 使照 date of either portal. When no candidate is left, the project SHALL carry no permit.

The 使照 disagreement flag SHALL be derived again at each emission. A flag of an earlier emission that does not hold any more
SHALL NOT stay on a record.

#### Scenario: The permit of the building that was demolished

- **WHEN** the only permit on a project's parcels is of 2005-07-15 and its first approval is of 2018-11-06 (康寧430-48)
- **THEN** the project carries no `links.permit`

#### Scenario: An old building covers more of the parcels

- **WHEN** a permit of 2006 lies on two parcels of a project approved in 2013, and a permit of 2017 with a licence of 2014 lies on one (辛亥518)
- **THEN** `links.permit` names the permit of 2017

#### Scenario: A neighbour's building finished after the approval

- **WHEN** a permit is dated after a project's first approval and its building licence is of an earlier year than that approval
- **THEN** the permit is not a candidate

#### Scenario: A licence older than the project's own

- **WHEN** a project approved in 2015 got its building licence in 2022, and a permit of 2025 has a licence of an earlier year than 2022 (辛亥524)
- **THEN** the permit is not a candidate

#### Scenario: A building licence that the city changed later

- **WHEN** the city's 建照核發日期 is of 2024 and its 開工日期 is of 2022, and the permit's licence is of 2022 (木柵623)
- **THEN** the permit is a candidate

#### Scenario: An old construction date in the permit record

- **WHEN** a permit states a 開工日期 of 2012 and a licence of 2016 for a project approved in 2015 (華興286)
- **THEN** the permit is a candidate

#### Scenario: A flag that named the permit of an earlier building

- **WHEN** a payload carries a disagreement flag that names a permit, and the permit is not a candidate any more
- **THEN** a rebuild emits the flag that holds now, and not the old one

#### Scenario: The 使照 date does not take part

- **WHEN** a permit passes both conditions and differs from both portals' 使照 dates
- **THEN** it stays a candidate and the disagreement flag names it

### Requirement: A later building's permit belongs to the project that holds more of its parcels

The system SHALL NOT accept a use permit as a candidate witness of a project when both hold:

1. another project holds strictly more of the permit's parcels than this project does;
2. the year of the permit's building licence (原核發執照) is later than the year of the later of the city's 建照核發日期 and 開工日期 of this project.

When the city states neither date, or the permit states no licence year, the second condition does not hold and the permit SHALL stay a candidate.

What another project holds SHALL be counted from its gazette parcels, for a 建字 permit that fits the first approval of that project. The count SHALL NOT read the city's dates of the other project, and it SHALL include a project that link discovery did not reach.

The system SHALL apply the test before it compares the parcel overlap. The result SHALL NOT depend on the order of the projects. The test SHALL NOT read the 使照 date of either portal. When no candidate is left, the project SHALL carry no permit.

#### Scenario: The permit of the neighbour that got the land

- **WHEN** a permit with a licence of 2017 lies on 26 parcels, one project holds all 26 (福和10-1), and another project holds 8 of them and got its licence and its construction start in 2012 (福和165)
- **THEN** the project with 8 parcels carries no `links.permit`
- **AND** the project with 26 parcels carries the permit

#### Scenario: A gazette splits one unit into two projects

- **WHEN** two projects hold 22 and 20 parcels of one permit with a licence of 2018, and the city states a licence of 2018 for both (萬隆519 and 萬隆623)
- **THEN** both projects carry the permit

#### Scenario: A building licence that the city changed later

- **WHEN** the city states a 開工日期 of 2022 and a 建照核發日期 of 2024, the permit's licence is of 2023, and another project holds more of its parcels
- **THEN** the permit stays a candidate

#### Scenario: A fact is missing

- **WHEN** another project holds more of the parcels, and the city states no construction date for this project, or the permit states no licence year
- **THEN** the permit stays a candidate

#### Scenario: Two projects hold the same number of parcels

- **WHEN** two projects hold 5 parcels each of a permit with a licence of a later year
- **THEN** the permit stays a candidate for both

#### Scenario: Link discovery did not reach the neighbour

- **WHEN** the project that holds all parcels of the permit has no discovery result
- **THEN** its parcels still count, and the permit is not a candidate for the project with fewer parcels and an older licence

#### Scenario: The neighbour's permit covers more of the land than the project's own

- **WHEN** a neighbour's permit lies on two parcels of a project and is refused, and the project's own permit lies on one
- **THEN** `links.permit` names the project's own permit

#### Scenario: A disagreement flag that named the neighbour's permit

- **WHEN** a payload carries a disagreement flag that names a permit, and the permit is not a candidate any more
- **THEN** a rebuild emits the flag that holds now, and not the old one

### Requirement: A permit is found under the other way of writing its section

The gazette and the permit files of the building authority can write the name of one section in two ways. The system SHALL read the letter `犂`
as `犁` in the name of a section, in the files and in the gazette.

When the files hold no permit at all in the section that the gazette prints, in that district, the system SHALL also compare the section without its leading
place name. The place name SHALL come from the 案名 of the same row, by the rule that the search of the city's platform uses. When the files know the
printed section, the system SHALL compare that name alone.

The district, the 小段 and the full parcel number SHALL agree as before. What a project holds of a permit SHALL be counted with the same names, also where
two projects are compared.

#### Scenario: The files write the other letter
- **WHEN** 犁和段三小段302 is a project, and permit 112使字第0183號 of 2023-12-20 stands on 信義區犂和段三小段0302-0000
- **THEN** the project carries `links.permit` with the number 112使字第0183號 and that day

#### Scenario: The gazette prints a place name before the section
- **WHEN** the gazette prints 崇仁新村青年段一小段 with the parcel 711-3, the 案名 names 崇仁新村, and permit 097使字第0005號 stands on 萬華區青年段一小段0711-0003
- **THEN** the project carries `links.permit` with the number 097使字第0005號

#### Scenario: The files know the printed section
- **WHEN** the files hold a permit in 崇仁新村青年段一小段 on another parcel, and a permit in 青年段一小段 on 711-3
- **THEN** 崇仁新村711-3 gets neither of the two

#### Scenario: The case name names no such place
- **WHEN** a row has the section 崇仁新村青年段一小段 and its 案名 does not name 崇仁新村
- **THEN** no shorter name is compared, and the project has no permit

#### Scenario: Another 小段 or another district
- **WHEN** a permit stands on the same parcel number in 青年段二小段, or in 犂和段三小段 of another district
- **THEN** it does not witness the project

#### Scenario: The neighbour is compared with the holder of the longer name
- **WHEN** a permit lies on four parcels, the project 崇仁新村 holds three of them under the longer name, its neighbour in 青年段一小段 holds one, and the licence of the
  permit is of a later year than the construction of the neighbour
- **THEN** the permit belongs to 崇仁新村 and not to the neighbour

