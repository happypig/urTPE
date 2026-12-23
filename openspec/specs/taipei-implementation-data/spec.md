# taipei-implementation-data Specification

## Purpose

Integrates the Taipei platform's implementation (執行階段, `Get_project168_third.ashx`)
and reward (獎勵資料, `Get_project168_fourth.ashx`) data into the discovery pipeline,
project cache, emitted graph, and viewer — so a project's 開工/使用執照 progress and
容積獎勵 composition are visible without leaving the viewer.
## Requirements
### Requirement: Attach per-record implementation snapshots

Each approval record SHALL carry an optional `implementation` snapshot of its
anchored case's third.ashx payload (including `case_id` provenance) when that
case has a non-empty payload. Records whose anchored cases have empty or no
payloads SHALL carry none. The field is additive and optional: existing
emitted objects and consumers are unaffected, and `schema_version` is
unchanged.

#### Scenario: Anchored case with payload rides on its record
- **WHEN** a record anchors to a case whose implementation payload is non-empty
- **THEN** that record carries an `implementation` snapshot of that payload
  naming the case_id

#### Scenario: Sibling case without payload
- **WHEN** a record anchors to a case whose implementation payload is empty
- **THEN** that record carries no implementation snapshot

### Requirement: Fetch implementation data per discovered case

The system SHALL POST each discovered Taipei case_id to
`ashx/Get_project168_third.ashx` (after the existing second.ashx milestone fetch)
and retain the response payload per case. Failures SHALL be recorded without
aborting discovery, consistent with the existing per-case fetch behavior.

#### Scenario: Completed case returns implementation fields
- **WHEN** the implementation fetch for a completed case (e.g. 09811141) returns
  `Eng_Start_Date`, `Ulic_Date`, or `Exe_Way` values
- **THEN** those values are stored under that case's implementation payload

#### Scenario: Non-final cases return empty payloads
- **WHEN** the implementation fetch for a revision case returns all-empty fields
- **THEN** an empty payload is stored for that case and no error is raised

#### Scenario: Fetch failure does not abort discovery
- **WHEN** the third.ashx POST fails after retries for one case
- **THEN** the failure is recorded for that case and discovery continues with the
  remaining cases

### Requirement: Fetch reward data per discovered case

The system SHALL POST each discovered Taipei case_id to
`ashx/Get_project168_fourth.ashx` and retain the response payload per case, with the
same failure tolerance as the implementation fetch.

#### Scenario: Reward fields returned for a case
- **WHEN** the reward fetch returns non-empty 容積獎勵 fields (e.g. `F0`, `F`, `F3`)
- **THEN** those values are stored under that case's reward payload

#### Scenario: Reward fetch yields no data
- **WHEN** the reward fetch returns all-empty fields or a malformed body
- **THEN** an empty payload is stored without error

### Requirement: Cache implementation and reward payloads additively

The per-project cache SHALL persist per-case implementation and reward payloads as
new fields alongside existing fields. Projects whose caches predate this capability
SHALL remain loadable, behaving as if the payloads were empty.

#### Scenario: New cache carries payloads
- **WHEN** discovery completes for a project and writes its cache
- **THEN** the cache file contains per-case implementation and reward payloads
  without removing any existing field

#### Scenario: Pre-existing cache stays loadable
- **WHEN** a cache written before this capability is loaded
- **THEN** implementation and rewards are treated as absent (empty), and no
  migration error occurs

### Requirement: Emit implementation milestones and objects at project level

Emission SHALL attach implementation outcomes at PROJECT level (the built outcome
belongs to the project, with the carrying case recorded as provenance), bumping
`schema_version` to 2:

- `milestones_taipei` SHALL additionally carry 開工日期 (`Eng_Start_Date`) and
  使照核發日期 (`Ulic_Date`) — and 成果報備日期 (`Report_Date`) when non-empty —
  sourced from the case whose payload contains them.
- An optional `implementation` object SHALL carry the non-date third.ashx fields
  (實施方式, 基地面積, 土地使用分區, 產權/安置/停車/費用 statistics) plus the
  provenance case_id.
- An optional `rewards` object SHALL carry the fourth.ashx 容積獎勵 fields.
- Consumers of the version-1 schema SHALL keep working: all new fields are optional
  and no existing field changes meaning.

#### Scenario: Project with a completed case emits milestones
- **WHEN** a project's discovered cases include one whose implementation payload has
  `Eng_Start_Date` 2013/09/10 and `Ulic_Date` 2016/08/29
- **THEN** the emitted project carries `milestones_taipei` entries
  開工日期 = 2013/09/10 and 使照核發日期 = 2016/08/29, and `schema_version` = 2

#### Scenario: Provenance recorded
- **WHEN** implementation values are emitted for a project
- **THEN** the emitted `implementation` object identifies which case_id supplied them

#### Scenario: Project with no implementation data
- **WHEN** every discovered case returns empty third/fourth payloads (e.g. projects
  still under review)
- **THEN** the emitted project has no `implementation`/`rewards` objects (or empty
  ones), no new milestone labels, and remains valid under the version-1 consumer
  contract

### Requirement: Viewer renders implementation and reward cards

The viewer SHALL render an 執行階段 card (implementation statistics) and a 獎勵資料
card (reward composition) for projects carrying the corresponding objects, using the
portal's own field labels, and SHALL render neither card when the objects are absent.
The new milestone labels 開工日期 / 使照核發日期 SHALL appear in the existing
milestone card without special handling.

Label coverage SHALL be complete for every key observed in the emitted objects:
each key present in the platform's official label inventory (captured from
r_progress_detail.aspx DOM, recorded in `docs/facts_2_portals.md` §12.1) SHALL
render with that Chinese label instead of its raw English key. This covers the
third.ashx date fields (`Eng_Start_Date` → 開工日期, `Ulic_Date` →
使照核發日期, `Report_Date` → 成果報備日期), the implementation statistic keys
(`Bui_Owners_Legal`, `Land_Owners_Pub`, `pc_afterUpdTotalValue`,
`Welfare_Area`, `Road_Cost`, and the upstream all-caps variant
`STATELAND2_OWNER`) and all fourth.ashx volume and
incentive keys (`F1..F6`, `F4_1..F4_3`, `F5_1..F5_6`, `Park_Area`, `Park_Cars`,
`TIME_REWARD`, `SCALE_REWARD`, `GREENBUILD_DESIGN`, `SEISMIC_DESIGN`,
`WISDOMBUILD_DESIGN`, `ACCESSIBLE_DESIGN`, `NEWTECH`, `IMENVIRON`,
`BUILDPLANDES1..4`, `BUILDSAFE_CONDITION`, `CHARITY_BUILD`,
`CULTURAL_MAINTAIN`, `DEVELOP_PUBFACILITY`, `AGREEMENT_CONSTRUCTION`,
`PROREGENERAT1/2`, `VOLUME_HIGHER_REWARD`, `ILLEGAL_FLOORAREA_REWARD`,
`name_reward_no`). Keys outside the inventory MAY fall back to their raw key.
Five semantic labels already in use are retained in place of the inventory's
△F/accounting notation: `F`=允建容積, `F0`=基準容積, `F3`=都市更新獎勵,
`F5`=其他容積獎勵, `F5_3`=人行步道面積.

#### Scenario: Implementation card rendered
- **WHEN** the viewer opens a project whose emitted data includes an `implementation`
  object
- **THEN** an 執行階段 card lists the populated statistics with their Chinese labels
  (e.g. 開闢道路工程費用, 實施都市更新費用)

#### Scenario: Implementation date fields render with Chinese labels
- **WHEN** the rendered `implementation` object contains `Eng_Start_Date`,
  `Ulic_Date`, or `Report_Date` values
- **THEN** those rows show 開工日期 / 使照核發日期 / 成果報備日期 rather than
  the raw English field names

#### Scenario: Incentive reward keys render with official labels
- **WHEN** the rendered `rewards` object contains any of the incentive keys
  (e.g. `TIME_REWARD`, `GREENBUILD_DESIGN`, `SCALE_REWARD`,
  `ILLEGAL_FLOORAREA_REWARD`) or F-family sub-fields (`F4_2`, `F5_6`)
- **THEN** each row shows the official portal label from the §12.1 inventory
  (e.g. 時程獎勵, 綠建築標章之建築設計, 規模獎勵,
  處理違建戶之樓地板面積獎勵) instead of the raw key

#### Scenario: Existing semantic labels preserved
- **WHEN** the rendered `rewards` object contains `F`, `F0`, `F3`, `F5`, or `F5_3`
- **THEN** the rows show 允建容積 / 基準容積 / 都市更新獎勵 / 其他容積獎勵 /
  人行步道面積 (unchanged), not F(㎡)/F0(㎡)/△F3(㎡)/△F5(㎡)/△F5-3(㎡)

#### Scenario: Unlisted key falls back gracefully
- **WHEN** a payload carries a key absent from the official inventory
- **THEN** the row renders using the raw key as label and no rendering error occurs

#### Scenario: Cards absent when no data
- **WHEN** the viewer opens a project without `implementation`/`rewards` objects
- **THEN** no implementation or reward card is rendered and the rest of the detail
  view is unchanged

### Requirement: Emit milestones source map

The project-level `milestones_taipei` SHALL hold, for each stage-milestone label,
the **latest** date that any of the project's own cases holds for it. The order in
which the cases were found or are listed SHALL NOT decide a date, so a case added
later never moves a date back. Dates SHALL be compared as dates; a value that is not
a date SHALL NOT replace one that is. Only the current dates of the cases in the
project's case list count: neither a date that a case no longer holds nor a case the
project has rejected.

While merging, the system SHALL additionally
record which case won each label into an additive optional
`milestones_source` map (label → case_id) attached to the project links. When several
cases hold the winning date, the first case read SHALL have the credit.

The emitted dates and their map SHALL be computed at emission from the per-case dates
that are emitted beside them, so a project cache written under an earlier rule needs no
refresh and SHALL NOT be rewritten for this. When the emission step gets a project's links
in the form an emitted payload holds them, a recorded credit SHALL stay as long as that case holds the
winning date, because the payload does not keep the order of reading. A label that no
case holds SHALL keep its emitted value.
Labels merged from implementation payloads SHALL resolve to the payload's
provenance case_id. The map SHALL be absent when no case provided any
milestone. `schema_version` is unchanged and existing consumers are
unaffected.

#### Scenario: Single carrying case provable for 建照
- **WHEN** only one anchored case's stage milestones contain 建照核發日期
  (e.g. case 10011041 in 金華段四小段513-3, whose four sibling cases carry none)
- **THEN** `milestones_source["建照核發日期"]` equals that case_id even after
  the merge

#### Scenario: Later case overwrites and wins the map entry
- **WHEN** two cases carry different 建照核發日期 values, and either one was read last
- **THEN** `milestones_taipei["建照核發日期"]` is the later of the two dates
- **AND** `milestones_source["建照核發日期"]` names the case that holds it, so the
  viewer can attribute the slot truthfully

#### Scenario: The newest approval is on the card
- **WHEN** a project's cases are listed as `11403002` (核定日期 2026/03/10) and then
  `10906092` (核定日期 2023/10/18), the shape of 吉林段二小段898
- **THEN** the project's 核定日期 is 2026/03/10 and its source is `11403002`

#### Scenario: A found older case moves no date back
- **WHEN** 雙園段二小段505 shows 申請權變日期 2017/06/01, and case `09610232`, which holds
  2014/04/22, is added at the end of its case list
- **THEN** the project still shows 2017/06/01
- **AND** a label that only the added case holds (權變申請聽證日期 2014/08/26) appears

#### Scenario: A project with two zones
- **WHEN** the 權利變換 cases of two zones hold different dates for one label
- **THEN** the project shows the later one, and the source map names its case

#### Scenario: A cache from the earlier rule
- **WHEN** a payload is emitted from a cache whose stored merged date is older than a
  date one of its cases holds
- **THEN** the emitted project, a node without dates of its own and the credited labels
  of an orphan node all use the latest date
- **AND** the cache file is not written

#### Scenario: A second emission changes nothing
- **WHEN** a project is emitted again, from the same cache or from the links that the first
  emission produced
- **THEN** every merged date and every source is the same as before
- **AND** a second rebuild from the same caches writes the same bytes

#### Scenario: No milestones at all
- **WHEN** every case returns empty stage milestones and no implementation
  dates exist
- **THEN** no `milestones_source` map is attached and nothing else changes

### Requirement: Construction slots are provenance-complete

Every emitted 建照核發日期/開工日期/使照核發日期 value SHALL resolve to its
source at the viewer: a carrying case via `milestones_source` or the
implementation payload's `case_id` exact match, or the national portal via
使用核發日期. The resolution chain SHALL require no heuristics. A slot that
resolves by none of these SHALL render as isolated (no source edge, no
provenance label) and SHALL be reported by the corpus provenance validation
with its family, slot, and value. When two cases carry the SAME value for a
slot, the FIRST case read SHALL win the `milestones_source` credit — in the
stage-milestone merge and in the 擬訂 plan-case date pick alike (board D4a,
user decision 2026-11-05: 15 corpus dates in 11 projects credited a later
case, e.g. 榮星53's 建照 2006/07/11 held by both 北區 09001120 and 南區
09001123 was credited to 09001123).

#### Scenario: Stage label resolves via source map
- **WHEN** 建照核發日期 exists in `milestones_taipei`
- **THEN** `milestones_source` names the case whose value won the merge

#### Scenario: An equal value credits the first case read
- **WHEN** two 擬訂 plan cases -A區 (09001120) and -B區 (09001123) both hold
  建照核發日期 2006/07/11, and -A區 is read first (榮星53 shape)
- **THEN** `milestones_source["建照核發日期"]` names 09001120

#### Scenario: Implementation date resolves via case_id
- **WHEN** 開工日期/使照核發日期 equals the best implementation payload's date
- **THEN** the slot resolves to that payload's `case_id`

#### Scenario: National-only 使照 resolves via the 國 mapping
- **WHEN** 使照核發日期 is absent from Taipei milestones but 使用核發日期 exists
- **THEN** the slot resolves to the national portal (green source group)

#### Scenario: Unresolvable slot is reported
- **WHEN** a slot value resolves by none of the resolution paths
- **THEN** the corpus provenance validation fails listing the family, slot,
  and value, and the event renders as isolated rather than misattributed

### Requirement: The viewer degrades rather than blanking

The viewer SHALL render every project that the dataset contains. An approval or project
lacking an optional field SHALL cost only the view that field feeds; it SHALL NOT leave
the detail pane showing its empty state, and it SHALL NOT prevent any other project
from being rendered.

#### Scenario: One approval lacks a link set

- **WHEN** an approval carries no link data and the viewer reads that field while rendering its project
- **THEN** the project renders, omitting only the element that field feeds
- **AND** every other project still renders

#### Scenario: No project has link data

- **WHEN** the whole dataset lacks link data
- **THEN** every project still renders its published fields
- **AND** the milestone cards, portal badges and execution-stage labels are omitted rather than shown empty

#### Scenario: A field the viewer reads is absent from every record

- **WHEN** a field the viewer reads is absent from every approval in the dataset
- **THEN** the viewer still lists and renders every project
- **AND** the absence is detectable by a check over the dataset rather than only by opening the page

### Requirement: Report implementation and reward data that a run failed to attach

The system SHALL report implementation and reward fields absent from an emitted dataset.
Their absence SHALL be reported as a fault of the run, since the viewer renders cards
from them and their absence is otherwise indistinguishable from having none.

#### Scenario: No approval carries an implementation snapshot

- **WHEN** an emitted dataset carries no implementation snapshot on any approval and no implementation object on any project
- **THEN** the run reports the absence with both counts
- **AND** states that the implementation and reward cards cannot render

#### Scenario: Snapshots are present for some approvals only

- **WHEN** some approvals carry a snapshot and others do not
- **THEN** the run reports both counts rather than treating the populated set as the whole

### Requirement: A 無 case's payload never wins the selection

When a project's cases are ranked for the implementation and rewards payloads,
a case whose recorded state is 無 SHALL NOT be ranked, and its payload SHALL
NOT supply any date. The rule applies to **both** selection layers:

- the key-count pick — the payload with the most keys wins;
- the plan-case date collection — the dates are gathered over every 擬訂 plan
  case, and a field no plan case carries falls back to the key-count pick.

A 無 case's payload is a stale copy: the city moved the case to a new id and
emptied the old one, so the cached copy holds values the live case no longer
has (`萬華區-青年段一小段-130地號等3筆`'s `11501041` copy says
`Settle_Old_Doors = 0.0`, the live `11510008` says `140.0`). Measured offline
on 2026-11-06, a 無 case already wins the pick in 4 projects
(`信義區-雅祥段一小段-227-4地號等10筆`, `北投區-立農段五小段-163-2地號等4筆`,
`萬華區-萬華段二小段-894地號等22筆`, `中山區-吉林段四小段-705-3地號等14筆`).

The rule SHALL apply even when the live sibling's payload is **smaller** than
the 無 case's. A near-empty live payload is the live answer, and the
refresh's report names the case, the before size and the after size, so the
shrink is visible rather than silent. Keeping the stale copy when it is
larger would let the defect the rule exists to fix keep winning.

The conflict flags that name a 無 case SHALL stay: they report the
disagreement honestly.

#### Scenario: A 無 case's larger payload does not win

- **WHEN** a project holds case `11009142` with a 26-key implementation payload
  recorded as 無, and case `11009141` with a 1-key payload recorded as live
- **THEN** the project's implementation payload comes from `11009141`

#### Scenario: A 無 case supplies no date

- **WHEN** a project holds a 擬訂 plan case recorded as 無 and another 擬訂 plan
  case recorded as live
- **THEN** the dates are gathered over the live case only
- **AND** the 無 case supplies no date

#### Scenario: A project whose only case is 無 keeps the empty answer

- **WHEN** every case of a project is recorded as 無
- **THEN** the project carries no implementation payload
- **AND** no case is credited for a date

#### Scenario: The conflict flag that names the 無 case stays

- **WHEN** a 無 case's payload disagrees with a live case's payload on a field
- **THEN** the flag naming the disagreement is still emitted

### Requirement: An application that is not approved supplies a card last

A case whose status is 審查中, 自行撤回, 已駁回, 已失效 or 已撤銷 SHALL supply the project's `implementation` object, its construction dates or its `rewards` object only when no other case of the project has a non-empty payload of that kind. The rule SHALL be applied to each object on its own. Among the cases that may supply it, the payload with the most fields SHALL win, as before. A case without a status SHALL rank with the approved cases, and a 無 case SHALL supply nothing, as before.

The rule SHALL apply even when the remaining payload is smaller. The conflict flags SHALL still name the disagreeing values of a case that supplies nothing.

#### Scenario: An application under review does not replace the approved rewards
- **WHEN** 文德段二小段232 holds `11511010` (審查中) with 24 reward fields and F 1,104.19, and `10311011` (施工中) with 20 fields and F 4,965.93
- **THEN** the emitted rewards come from `10311011`, with F 4,965.93
- **AND** a flag names the other value of F

#### Scenario: A withdrawn application does not outrank a case without a status
- **WHEN** 文林段四小段176 holds `11106281` (自行撤回) with 26 reward fields and `10601041`, which has no status, with 20
- **THEN** the emitted rewards come from `10601041`

#### Scenario: Only the application has figures
- **WHEN** a project's approved case has an empty rewards payload and its application under review has a filled one
- **THEN** the rewards come from the application

#### Scenario: Each card on its own
- **WHEN** the approved case has rewards and no execution data, and the application under review has both
- **THEN** the rewards come from the approved case and the execution data from the application

#### Scenario: A short answer of the approved case stands
- **WHEN** the approved case has one execution field and the application under review has 28
- **THEN** the execution data come from the approved case

#### Scenario: A rejected plan case supplies no construction date
- **WHEN** a rejected 擬訂 case and an approved 擬訂 case both hold 開工日期, with different values
- **THEN** the project shows the date of the approved case, and that case is its source

