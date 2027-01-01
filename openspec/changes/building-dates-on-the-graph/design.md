## Context

Step 8z part 2 (`several-use-permits`, on `main`) gives each project its use permits as records and gives the
dashboard the completion rule. Step 40 (O30) gives the graph the dates of each building. All numbers below are
measured (2027-01-01) read-only over the live payload and the held 建管處 files; the probes are in the session
scratchpad (`m40.py`, `m40b.py`, `kg.py`).

## Decisions

**D1. A building is one licence.** The record of a building holds the licence (number, day), the start of
construction, and the use permit that closed the licence. Several use permits of one licence are one building
(南港566: 113使字第0093號 and 114使字第0136號 both name 105建字第0103號); the building takes the latest permit and the
earliest start. Measured: 20 projects hold two or more licences (12 with every licence permitted, 8 with an
open building); 372 permits stand on the licences.

**D2. The zone of a licence comes from the site area.** The licence files state 其他基地面積 + 騎樓基地面積, and
each city case states `Base_Area`. Measured on the zone projects with several licences: the areas pair every
licence with a case in 13 of 15 (吉林508, 榮星53, 逸仙151, 南港528, 大龍265, 懷生931, 懷生16, 木柵623, 萬慶6, 寶清353-2,
敦化363-1, 民生134-6, 雙園505). Two do not pair: 玉成166 (110建字第0360號, site 13,079 m², no case states it) and 萬隆463
(095建字第0022號, 2,276.5 against 2,286 — 9.5 m² apart). 玉成560 holds no case figures at all. A licence that pairs
with nothing shows under no zone, as its own 棟 line. The pairing is evidence, not inference: no rounding, no
nearest match.

**D3. The unit dates are a thing of the graph; the merged milestones stay.** `links.buildings` holds the
records; the graph computes the three unit dates from them (earliest licence, earliest start, latest permit
when each building has one). `milestones_taipei` keeps what the city states — the dashboard, the disagreement
flags and the record table read it — so two words do not fight over one field. Measured: 98 projects change a
graph date (81 with one building, 17 with several; 開工 63, 建照 26, 使照 20), and 8 gain a 使照 line that no city
date gave. The 開工 row keeps the city date when the permits state no start: the rule takes the earliest **of
both**, and a unit without a licence keeps all three city dates.

**D4. The start of a building comes from its use permit, else from its city case.** The 建管處 files state
開工日期 only in the use permits (8,561 of 8,982 records; the licence files hold no start and no note gives
one). A building without a use permit takes the 開工日期 of the case that its zone pairs with (D2); the unit
開工 rule reads both sources. Measured against the city: same day for 282 of 336 one-permit projects, within 30
days for 20 more.

**D5. The layouts follow the two samples of the user.** One zone with several buildings: one line per building
(棟1 to 棟N, ordered by licence day) below each date row; the line of the licence that the case itself pairs
with (the 建照 of the case) can show without the label, as in the sample. Several zones: one column per zone,
each with its three dates. A building without a use permit shows 「使照尚未取得」 below 使照核發日期. The rows keep
their sources and tooltips (step 38); the 執照尚未上傳 rule keeps its 100-day limit.

**D7. O29: the box marks a whole-unit 基地面積 (board step 39, folded in).** Measured: 4 projects, 2 cases
each, state the whole unit's 基地面積 under the name of one area (玉成166 21,982, 萬隆463 21,301, 敦化363-1 4,392,
華中247 7,025; 中正446-1 does not, because its whole-unit record carries no area in its name). The payload already
knows the shape (`implementation_by_area` refuses such a record; `base_area` names the areas or 整個單元), so no
pipeline work is needed: the box of a section whose case is the record of the whole unit marks the 基地面積 row —
proposed wording 「21,982（全區合計）」 or 「21,982（整個單元）」, following the `of` vocabulary of `base_area`; the
alternative is to show the area's own current figure with the whole-unit figure beside it. The user decides.

**D6. Open questions, decided by the user before the code.**
- The 98 date changes reach 81 one-building projects. Apply the rule to all units, or only to units with two
  or more buildings (then 17 change)? The rule as accepted has no such limit; a limit would make the graph
  read differently for one building than for two.
- The label of a building that no zone pairs with (D2): its licence number alone, or 棟N without a zone?
- 玉成166's licence 110建字第0360號 states 13,079 m² and no case states it; it covers both zones of the project.
  Show it as a building of the whole unit (no zone column)?
- The unit 使照 date when a building is open: the sample shows the row with the buildings below and no unit
  date. Confirm: the row shows with 「等 N 棟」 lines and no date above them, or hides until each building has a
  permit? The dashboard already says 施工中 for such a unit.

## The projects that change

- 17 units with several buildings change a date (the 20 licence projects minus 3 whose city dates already
  agree); 8 of the 20 hold an open building and show 「使照尚未取得」.
- 81 units with one building change a date (開工 55, 建照 14, 使照 20).
- 8 units gain a 使照 line: 圓環103-2, 大龍265, 木柵623, and 5 with one building whose permit day no portal states.
- 20 units hold zones; 13 pair every licence with a case, 2 hold an unpaired licence, 1 holds no case figures.
- 4 units state the whole unit's 基地面積 under the name of one area (O29): 玉成166, 萬隆463, 敦化363-1, 華中247.

## Risks

- `licence-numbers-in-the-graph` and `one-form-for-every-row` are open changes on the same graph; this change
  must carry their scenario names, and the archive order needs the user's word.
- The 開工 of the files and the city can disagree by months (34 of 336 one-permit projects by more than 30
  days). The graph shows the rule date; the flag 使照兩源不一致 keeps watching the 使照 date, not 開工.
- The zone pairing depends on `Base_Area` of the city cases; a case without figures (玉成560) leaves its
  licences unpaired, and the graph must not guess.
