# data-cleansing Specification

## Purpose

Cleans the raw TSV into a normalized dataset: fixes known data errors, derives structured fields (parcels, counts, aliases, sections, stages), auto-applies obvious fixes, and flags ambiguous cases for review.
## Requirements
### Requirement: Normalize known data errors

The system SHALL correct the known error classes: district "松化區" to "松山區", "計劃" to "計畫", "ㄧ" to "一", treat "權利變換案" as equivalent to "權利變換計畫案", and normalize the 案名 abbreviation "土地都市更新計畫案" to "土地都市更新事業計畫案" (when the 案名 does not already contain 事業計畫) — the PDF-era gazette abbreviation verified against the platform's own `CASE_NAME` (live cross-reference 18/18, data: `data/_gengxin_plan_crossref.json`). Each application of this rule SHALL be noted in the record's `auto_fixes`.

The system SHALL additionally fold CJK compatibility ideographs to their unified forms at the cleansing boundary (NFKC normalisation, `unicodedata.normalize("NFKC", name)`), applied to the 案名 before any keyword comparison: U+F9DD → 利, U+F963 → 北, U+FA26 → 都, U+F901 → 更 (nfkc-fold-compat-ideographs, 2026-11-12). The fold happens before `parse_name_id` and before `_tracks`, so a compatibility character inside a keyword (the live case `11507018`: 利 as U+F9DD at index 32 of 38, inside 權利變換) reads as the unified form. The `name_raw` column SHALL stay verbatim — the fold applies to the cleansed `name` only. The fold SHALL NOT change any track the corpus derives (0 of 1,444 rows change track — measured, batch D D16a), and SHALL NOT move the project count (one count: `urtpe/models.py` defines `Project` as the merged family; the emitted `len(graphs)` is both).

#### Scenario: District typo corrected
- **WHEN** a record has 行政區 = "松化區"
- **THEN** clean.tsv records 行政區 = "松山區"
- **AND** the correction is noted in the review report

#### Scenario: Character and variant normalization
- **WHEN** a name contains "計劃" or the bopomofo character "ㄧ"
- **THEN** it is emitted as "計畫" and "一" respectively

#### Scenario: Abbreviated 案名 gains 事業
- **WHEN** a record's 案名 is "擬訂臺北市中山區長春段二小段775地號等3筆土地都市更新計畫案" (no 事業計畫)
- **THEN** it is emitted as "擬訂臺北市中山區長春段二小段775地號等3筆土地都市更新事業計畫案"
- **AND** the correction is noted in `auto_fixes` as 案名補事業(都市更新計畫案簡寫)
- **AND** the record's track derives as 事業計畫 (not the synthetic 都市更新計畫)

#### Scenario: Already-full names are untouched
- **WHEN** a record's 案名 already contains "事業計畫" (e.g. "變更…土地都市更新事業計畫及擬訂權利變換計畫案")
- **THEN** the name is emitted unchanged and no auto-fix is recorded

#### Scenario: Downstream track vocabulary collapses the synonym
- **WHEN** cleansing completes over the corpus (10 affected nodes / 6 families at the 2026-08-30 census)
- **THEN** no node emits the synthetic track `都市更新計畫` — affected nodes derive track `事業計畫`
- **AND** the viewer's four-column placement of those nodes is unchanged (both tracks map to column 1)

#### Scenario: A compatibility character inside a keyword folds before the track reader
- **WHEN** a city case name carries 利 as U+F9DD inside 權利變換 (the live case `11507018`, 大安區-復興段三小段-3地號等2筆)
- **THEN** the cleansed/compared name reads the unified 利, and the track reader derives BOTH 事業計畫 and 權利變換

#### Scenario: The corpus's compatibility characters are inert for tracks, and stay so
- **WHEN** the corpus's 6 records carrying U+F901/F963/FA26 (recnos 8, 121, 179, 611, 613, 615) are cleansed
- **THEN** each still derives its single track, and no corpus row changes track under folding

#### Scenario: The fold makes the identity reader succeed
- **WHEN** `parse_name_id` reads one of the 6 records
- **THEN** it returns the folded identity — `('北投區','桃源段四小段','424-8',15)`, `('信義區','三興段一小段','972',9)`, or `('南港區','南港段三小段','274',16)` — not `('', '', '', None)`

#### Scenario: The fold does not move the project count
- **WHEN** the merge runs over the cleansed corpus with and without the fold
- **THEN** the family count is the same both ways

#### Scenario: The raw form stays verbatim
- **WHEN** a record's 案名 carries a compatibility ideograph
- **THEN** `name_raw` holds the compatibility form and the cleansed `name` holds the unified form

### Requirement: Convert dates to ISO

The system SHALL convert 核定日期 from ROC calendar (YY/M/D) to ISO-8601 (ROC year + 1911) in clean.tsv.

#### Scenario: ROC date conversion
- **WHEN** a record's date is "115/8/11"
- **THEN** clean.tsv emits the ISO date 2026-08-11

### Requirement: Derive structured fields

The system SHALL derive and expose structured fields per record: 段X小段, first parcel, full parcel set with 原地號 aliases, parcel count, original count (原N筆), named anchor (原XX基地/國宅/整宅), 區段 (甲/A/B), stage (擬訂/變更/變更(第N次)), and plan track (事業計畫/權利變換).

#### Scenario: Parcel and count parsing
- **WHEN** a 地號 cell is "臺北市北投區奇岩段三小段 1-1、85、86、…地號等11筆土地"
- **THEN** clean.tsv exposes section="奇岩段三小段", first_parcel="1-1", parcel set {1-1,85,86,…}, and land_count=11

#### Scenario: Coverage change annotation captured
- **WHEN** a 案名 contains "(原10筆)"
- **THEN** the original count (10) is captured in orig_count separately from the current count

#### Scenario: Parcel renumbering alias captured
- **WHEN** a 地號 cell is "689地號(原726地號)等40筆土地"
- **THEN** the parcel set includes alias 726 for parcel 689

#### Scenario: Named anchor captured
- **WHEN** a 案名 references "原東星大樓基地"
- **THEN** the named_anchor field is populated with that anchor

#### Scenario: Stage and track derived
- **WHEN** a 案名 is "變更(第二次)…都市更新權利變換計畫案"
- **THEN** stage="變更(第二次)" and track="權利變換" are derived

#### Scenario: Parcels derived from the 案名 when the 地號 cell is malformed
- **WHEN** a 地號 cell cannot supply a parcel list (e.g. "…1251筆土地" missing 地號) but the 案名 identifies the parcel (e.g. "…125地號1筆土地…")
- **THEN** the parcel set is populated from the 案名
- **AND** the malformed source cell is still flagged in review_flags

### Requirement: Auto-fix obvious, flag ambiguous

The system SHALL apply obvious fixes automatically and route ambiguous cases to a review/flag column with a reason, without guessing.

#### Scenario: Ambiguous record flagged with reason
- **WHEN** a record's 案名 district disagrees with its 地號 district (e.g. 中正區 in name, 大同區 in parcels)
- **THEN** the record is emitted with a populated review flag describing the contradiction
- **AND** no district value is silently overwritten for that record

### Requirement: Emit a review report

The system SHALL produce a review report listing every auto-fix and every flagged record with its 編號, field, and reason.

#### Scenario: Report covers all interventions
- **WHEN** the cleansing step finishes
- **THEN** the report contains one entry per auto-fix and one entry per flagged record, each traceable to a 編號

### Requirement: Per-track stage derivation for combined-track nodes

A node whose 事業種類 is 事業計畫、權利變換 (combined track) and whose 案名 carries two stage ordinals — `[stage1]…事業計畫及[stage2]權利變換計畫案` — SHALL derive **per-track stages**: `stage_事業計畫 = stage1`, `stage_權利變換 = stage2` (e.g. 中正區-臨沂段一小段-507 recno 1: 案名 `變更臺北市…事業計畫及變更(第二次)權利變換計畫案` → 事業計畫 at 變更, 權利變換 at 變更(第二次)). Uniform-ordinal 案名 (`…事業計畫及權利變換計畫案` with one shared ordinal, or identical ordinals) keep the single derived stage for both tracks. The single `stage` field remains unchanged for compatibility; the per-track stages are additive fields.

#### Scenario: Split-stage combined node derives both stages
- **WHEN** a combined-track node's 案名 is `變更臺北市中正區臨沂段一小段507地號等3筆土地都市更新事業計畫及變更(第二次)權利變換計畫案`
- **THEN** the record derives `stage_事業計畫 = 變更` and `stage_權利變換 = 變更(第二次)`

#### Scenario: Uniform-ordinal combined node keeps the shared stage
- **WHEN** a combined-track node's 案名 is `變更(第四次)…事業計畫及權利變換計畫案` (one ordinal covering both)
- **THEN** both per-track stages equal the single ordinal

#### Scenario: The single stage field is unchanged
- **WHEN** the per-track derivation runs
- **THEN** `stage` remains the 案名-prefix stage (existing clustering, table, and graph placement are unaffected)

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

### Requirement: Repair a single-parcel 地號 cell that contradicts its own 案名

When the 案名 declares exactly 1 筆 and names its exact parcel, and the 地號
cell yields exactly one parcel token that differs from the named parcel, the
system SHALL set the record's parcel set to the named parcel. The system
SHALL record the repair in `auto_fixes` (`地號欄單筆地號與案名矛盾→依案名`)
and SHALL flag the record quoting the printed cell. Cells yielding more than
one token (merge histories), cells that name parcels in more than one section,
cells agreeing with the 案名, and multi-count 案名 SHALL NOT be repaired. The rule runs offline at
parse time; no network request participates in the decision.

#### Scenario: The 615 row's parcels follow the 案名

- **WHEN** a record's 案名 is `擬訂臺北市內湖區文德段二小段615地號1筆土地都市更新事業計畫案` and its 地號 cell is `臺北市內湖區文德段二小段 1 地號1筆土地`
- **THEN** the record exposes parcels `{615}` and `first_parcel = 615`
- **AND** `auto_fixes` carries `地號欄單筆地號與案名矛盾→依案名`
- **AND** a review flag quotes the printed cell

#### Scenario: A cross-section list is untouched

- **WHEN** a record's 案名 declares 1 筆 on 446-1 but its cell lists 40 parcels across two sections (recno 269 shape)
- **THEN** the record exposes the parcels of its own section, `{446-1}`
- **AND** no repair flag or auto_fix is added

#### Scenario: A merge-history cell is untouched

- **WHEN** a record's 案名 declares `518地號1筆(原15筆)` and its cell lists the 14 absorbed parcels (recno 957 shape)
- **THEN** the cell's parcel list is emitted as published

#### Scenario: An agreeing cell gains nothing

- **WHEN** a single-count 案名 names parcel X and the cell's single token is X
- **THEN** no auto_fix and no flag are added

#### Scenario: A multi-count 案名 is untouched

- **WHEN** the 案名 declares 等N筆 with N > 1 and the cell's first token differs from the named parcel
- **THEN** the parcels are emitted as parsed from the cell

### Requirement: Read the 地號 cell's district from the collected district enum

The system SHALL read a record's `district_land` from the 地號 cell by matching
the cell's text against the **collected district enum** — the set of 行政區
values the corpus itself publishes (中山區 中正區 信義區 內湖區 北投區 南港區
士林區 大同區 大安區 文山區 松山區 萬華區) — rather than by requiring the cell
to print the prefix `臺北市`. The city prints three typos in this column
(`臺北大安區`, `臺北士林區` — the 市 is missing; `臺北市投區` — the 北 is
missing) and the reader must not absorb them.

The enum SHALL be collected from the corpus's own 行政區 column, so the set of
known districts is never a hard-coded list in the reader. A cell naming a
district the enum does not hold SHALL read `''`; the system SHALL NOT infer the
missing character.

Reading the district this way SHALL NOT change the record's section or its
parcel set. The section is split on the `臺北市` anchor and the parcel list is
read from the cell's own text, so both are independent of the district token.

The `行政區與地號行政區不一致` flag SHALL keep firing on a cell whose printed
district token differs from the record's 行政區, and SHALL quote the **printed**
token. The flag reports the publisher's contradiction; `district_land` reports
the normalized district. A cell reading `臺北市投區` therefore yields
`district_land = ''` **and** keeps the flag `行政區與地號行政區不一致(地號為投區)`.

The rule takes effect on a PDF ingest. A rebuild from emitted state carries the
stored `district_land` forward unchanged.

#### Scenario: A cell that omits 市 reads its district

- **WHEN** a record's 行政區 is `大安區` and its 地號 cell is `臺北大安區辛亥段四小段 496-13、196-15、507、508、509-2、510、510-1、…`
- **THEN** the record's `district_land` is `大安區`
- **AND** its section is `辛亥段四小段`
- **AND** its parcel set is unchanged

#### Scenario: A cell that omits 北 reads nothing

- **WHEN** a record's 行政區 is `北投區` and its 地號 cell is `臺北市投區崇仰段三小段 156、157、160、161、165、166、168、169、170、…`
- **THEN** the record's `district_land` is `''`
- **AND** the record carries the review flag `行政區與地號行政區不一致(地號為投區)`
- **AND** the system does NOT infer `北投區` from the cell

#### Scenario: The mismatch flag still fires on the corrected rows

- **WHEN** a record's 行政區 is `大安區` and its 地號 cell is `臺北大安區辛亥段四小段…`
- **THEN** the record carries no `行政區與地號行政區不一致` flag, because the enum read and the 行政區 agree

#### Scenario: A cell that prints the district normally is unchanged

- **WHEN** a record's 行政區 is `中山區` and its 地號 cell is `臺北市中山區長春段二小段 775…`
- **THEN** the record's `district_land` is `中山區`
- **AND** the record's section, parcels and flags are unchanged

#### Scenario: The project identity does not move

- **WHEN** the district of the 地號 cell is re-read from the enum
- **THEN** the record's `project_id` is unchanged, because the project identity is built from the 行政區 column

### Requirement: Emitted review flags carry a stable order

The system SHALL emit a record's `review_flags` in a **stable order** that does
not depend on the order the pipeline happened to raise them. The order SHALL be
the case id the flag names (ascending, compared as text), then the flag text.

A flag that names no case id SHALL sort before the flags that do, by its text.

The set of flags on a record SHALL NOT change: the same distinct flags are
emitted, each once. Only their positions change. The requirement exists because
the order was otherwise a function of the pipeline's traversal order — a
ledger merge that reorders one family's members reordered the flags on the
nodes it touched, with nothing in the data to say so.

#### Scenario: Two orphan flags on one node keep a fixed order

- **WHEN** a node carries `孤兒案件未達相似度門檻(案10908274:0.54<0.70:…)` and `孤兒案件未達相似度門檻(案11411017:0.54<0.70:…)`
- **THEN** the emitted flags list the `10908274` flag before the `11411017` flag
- **AND** the two flags are the only flags on the node

#### Scenario: The order does not depend on the merge that produced it

- **WHEN** the same node's flags are raised in the reverse order
- **THEN** the emitted flag list is identical, byte for byte

#### Scenario: A flag that names no case id sorts first

- **WHEN** a node carries `階段與平台案件狀態不一致(公報變更(第二次)/平台變更)` and `孤兒案件未達相似度門檻(案10908274:0.54<0.70:…)`
- **THEN** the emitted flags list the 階段 flag before the 孤兒 flag

#### Scenario: No flag is added or lost

- **WHEN** a record's flags are sorted
- **THEN** the set of distinct flags is unchanged
- **AND** each distinct flag appears once

#### Scenario: A duplicate flag still collapses to one

- **WHEN** a record's flags carry the same string three times
- **THEN** the emitted record carries that string once

### Requirement: A record's parcel list holds the parcels of one section

A 地號 cell can name parcels in more than one section. The system SHALL put into the record's parcel list only the parcels
that the cell states under its first section. The parcels of a further section SHALL stay readable in the emitted 地號 cell, and
SHALL NOT be searched, matched or compared as parcels of the first section.

The list SHALL end where the cell names another section directly before a number. The parcel in front of that place SHALL be
kept, with any separator that the city prints there. A bracket that names a 區段 is not a section. The parcel count of the record
SHALL NOT change through this rule.

A rebuild from an emitted payload SHALL apply the same rule to a cell that names more than one section, and SHALL keep every
other parcel list as it was emitted.

#### Scenario: Two sections in one cell

- **WHEN** a cell reads `臺北市中正區中正段一小段446-1地號、臺北市中正區中正段三小段21、21-1、…地號等40筆土地`
- **THEN** the parcel list is 446-1

#### Scenario: The parcel at the joint

- **WHEN** a cell reads `…549-5、550-2及康寧段四小段11、15…`, `…261、262地號及碧湖段一小段297-6…` or `…563、564，南港區南港段四小段474-1…`
- **THEN** the list ends with 550-2, 262 or 564

#### Scenario: The same number in both sections

- **WHEN** a cell holds 545 in 玉成段三小段 and 545 in 南港段四小段
- **THEN** the list holds 545 once, as a parcel of 玉成段三小段

#### Scenario: A 區段 label in the list

- **WHEN** a cell reads `懷生段二小段16、17-1、17-5(B區段)、44、45、45-2(A區段)地號等6筆土地`
- **THEN** the list holds all six parcels

#### Scenario: A permit of the same number in the first section

- **WHEN** a building permit sits on 中正段一小段 21 and the unit holds 21 in 中正段三小段
- **THEN** the permit is not attached to the unit

#### Scenario: A rebuild from an older payload

- **WHEN** the payload holds the parcels of both sections in one list and is rebuilt without a new gazette
- **THEN** the emitted list holds the parcels of the first section only
- **AND** the list of a cell with one section is emitted as it was

### Requirement: Parcels that a 地號 cell joins with 及 are in the parcel list

The city writes 及 between the last two parcels of many 地號 cells. The system SHALL read 及 between two parcels as a separator,
in the same way as `、`, so that each of the two parcels is in the record's parcel list. This SHALL also hold when the cell
prints a `、` beside the 及, or 地號 after each parcel.

A 及 inside parentheses SHALL separate nothing, also when the closing parenthesis is absent: no number of a remark may become a
parcel of the unit. A 及 in front of another section SHALL end the list, as the requirement on the parcels of one section says.

The parcel count and the section of the record SHALL NOT change through this rule, and a first parcel that the 案名 names SHALL
stay the first parcel. A record whose cell gives a parcel list SHALL NOT carry the review flag for a missing list.

A rebuild from an emitted payload SHALL keep the list of a cell with one section as it was emitted.

#### Scenario: The last two parcels are joined

- **WHEN** a cell reads `臺北市大安區學府段一小段 516、543、546 及 546-1地號等4筆土地`
- **THEN** the parcel list is 516, 543, 546, 546-1

#### Scenario: A comma stands in front of 及

- **WHEN** a cell reads `臺北市中山區中山段一小段 614、615、616、617、618、及 620 地號等6筆土地`
- **THEN** the parcel list ends with 618 and 620

#### Scenario: Each parcel has its own 地號

- **WHEN** a cell reads `臺北市南港區南港段一小段531-4地號及537地號等2筆土地`
- **THEN** the parcel list is 531-4, 537

#### Scenario: The cell holds nothing but the pair

- **WHEN** a cell reads `臺北市信義區犁和段三小段 302 及 303 地號等2筆土地`
- **THEN** the parcel list is 302, 303
- **AND** the record carries no review flag for a missing list

#### Scenario: A remark in parentheses

- **WHEN** a cell reads `…95、96地號等23筆土地(現況整併為68及92地號等2筆)`, or a remark with 及 stands between two parcels
- **THEN** the remark adds no parcel to the list

#### Scenario: Another section follows

- **WHEN** a cell reads `…430-48、549-5、550-2 及康寧段四小段 11、15、37 地號等66 筆土地`
- **THEN** the list ends with 550-2

#### Scenario: A rebuild without a new gazette

- **WHEN** the payload holds the list 302 for the cell `…302及303地號等2筆土地` and is rebuilt without a new gazette
- **THEN** the emitted list is 302, and an ingest of the gazette gives 302, 303

### Requirement: A blank between two numbers of a 地號 cell is read by their order

The city prints blanks inside its 地號 cells, and most of them mean nothing. The system SHALL NOT join two numbers into one parcel
because a blank stands between them. It SHALL read such a place by the order of the two parcel numbers, the part in front of the hyphen:

- the second number is larger: two parcels;
- the second number is the same and the first one has no hyphen: one parcel, the second print, because the city printed its start twice;
- the second number is smaller: the city lost a hyphen. Neither print SHALL become a parcel of the unit, and the number SHALL NOT be
  repaired by inference.

A blank beside a hyphen SHALL NOT separate: the parcel goes on behind it.

A rebuild from an emitted payload SHALL keep the list of a cell with one section as it was emitted.

#### Scenario: The start of a parcel is printed twice

- **WHEN** a cell reads `…296 -1、297 -1、298 298-1、377、…`
- **THEN** the parcel list holds 298-1, and neither 298298-1 nor 298

#### Scenario: A whole parcel is printed twice

- **WHEN** a cell reads `…、813 、814 814、 815 、816 、…`
- **THEN** the parcel list holds 814 once, and no 814814

#### Scenario: A separator is lost

- **WHEN** a cell reads `…161、162、163 164、165地號等22筆土地`
- **THEN** the parcel list holds 163 and 164, and no 163164

#### Scenario: A blank beside a hyphen

- **WHEN** a cell reads `…573-4、573-5、 573 -6、573 -7、574、…`
- **THEN** the parcel list holds 573-6 and 573-7, and neither 6 nor 7

#### Scenario: A hyphen is lost

- **WHEN** a cell reads `…680-5、680-10、680 11、680 12地號等79筆土地`
- **THEN** the parcel list ends with 680-10, and holds none of 68011, 68012, 11 and 12

#### Scenario: A rebuild of a cell with two sections

- **WHEN** the first section of a two-section cell reads `…360 、 361 、361 361-1、361 -3…`
- **THEN** a rebuild without a new gazette gives 360, 361, 361-1 and 361-3

### Requirement: The closing phrase of a 地號 cell takes no parcel away

The system SHALL take the closing phrase off the last parcel of a 地號 cell in every form that the city prints: with or without 地,
號, 等, 共 and 筆, with blanks inside, printed twice, or cut after its first character. The last parcel SHALL be in the record's
parcel list, and no count of a closing phrase SHALL become a parcel. A record whose cell gives a parcel list SHALL NOT carry the
review flag for a missing list. The parcel count of the record SHALL NOT change through this rule.

#### Scenario: 地 is absent

- **WHEN** a cell reads `…、381、382及383-3 號等26筆土地`
- **THEN** the parcel list ends with 382 and 383-3

#### Scenario: 筆 is absent

- **WHEN** a cell reads `…、914、915、916 地號等22土地`
- **THEN** the parcel list ends with 916, and holds no 22

#### Scenario: 共, or no 地號 at all

- **WHEN** a cell reads `…、767、768 地號等共 57筆土地` or `…、709 -1、713 -1等 40筆土地`
- **THEN** the parcel list ends with 768 or 713-1

#### Scenario: The phrase is printed twice

- **WHEN** a cell reads `…、 88、89 地號等 地號等 24 筆土地`
- **THEN** the parcel list ends with 89

#### Scenario: A cell with one parcel

- **WHEN** a cell reads `臺北市中山區中山段二小段 202 等 1 筆土地`
- **THEN** the parcel list is 202
- **AND** the record carries no review flag for a missing list

