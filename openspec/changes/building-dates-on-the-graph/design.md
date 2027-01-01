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
each city case states `Base_Area`. The licence pairs with an AREA when every case that states its figure names
that one area — several rounds of one area state the same figure legitimately (木柵623: two cases state 2,425
for B基地; the first rehearsal paired by case and gave only 6 zones of 569 records, measured 2027-01-01). A
figure that cases of two different areas state pairs with neither. Two licences do not pair: 玉成166
(110建字第0360號, site 13,079 m², no case states it) and 萬隆463 (095建字第0022號, 2,276.5 against 2,286 — 9.5 m²
apart). 玉成560 holds no case figures at all. A licence that pairs with nothing shows under no zone, as its own
棟 line. The pairing is evidence, not inference: no rounding, no nearest match.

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

**D7. O29: the box marks a whole-unit 基地面積 (board step 39, folded in).** Measured against `base_area`, with
`links.area_of_case`: **11 boxes in 6 projects** state the whole figure under the name of an area whose own record
differs — 玉成166 (2 boxes), 懷生931 (2), 木柵623 (1), 萬隆463 (2), 敦化363-1 (2), 華中247 (2). Ten more boxes state a
figure that is also the area's own (大龍265 A區 5,710; 蘭雅52 北區/南區 4,008); they need no mark. Detection reads the
payload only: the case's 基地面積 equals `base_area.value` and the area's own record (`implementation_by_area`)
states a different figure. The area's own record exists for all 11, but its age differs from the box's case by up to
five years (玉成166: 2021 against 2026; 木柵623: newer, 2026 against 2021), and the 執行階段 card already shows each
area's own figures side by side. The row shows both figures with the whole-unit mark (D9).

**D8. Decided by the user, 2027-01-01.**
- Q2: the date rule applies to **all** units, also with one building (98 change), because a unit with one
  zone and several buildings (圓環103-2) must be covered.
- Q3: a licence that pairs with no zone shows as **its own line** under no zone column; nothing is guessed.
- Q4: the unit 使照 row **shows with no date** when a building is open, with each building below
  (「使照尚未取得」 for the open one), as the sample draws it.

**D9. Decided by the user, 2027-01-01: Option B — the row shows both figures.** The 基地面積 row of such a box
reads 基地面積 21,982（全區合計；A區 15,980）, and the tooltip names both cases with their approval dates
(the whole-unit case and the area's own record). The gate is the **project**, not the parcel list of a case:
both cases belong to one project and name the same area (`links.area_of_case`); the area's own record states a
different figure than the whole unit. Measured, the 11 boxes all pass this gate; every pair names the same
declared land (one pair, 大龍265, names an older round's count — 等筆 note of an earlier approval — and still
belongs to the same project and area). No per-case parcel list is read and no live step is needed. The
implementation of D7 stays the detector: the case's 基地面積 equals `base_area.value`, the area's own record
(`implementation_by_area`) states a different figure, and both cases name the same area of the project.

## The projects that change

- 17 units with several buildings change a date (the 20 licence projects minus 3 whose city dates already
  agree); 8 of the 20 hold an open building and show 「使照尚未取得」.
- 81 units with one building change a date (開工 55, 建照 14, 使照 20).
- 8 units gain a 使照 line: 圓環103-2, 大龍265, 木柵623, and 5 with one building whose permit day no portal states.
- 20 units hold zones; 13 pair every licence with a case, 2 hold an unpaired licence, 1 holds no case figures.
- 4 units state the whole unit's 基地面積 under the name of one area (O29): 玉成166, 萬隆463, 敦化363-1, 華中247.

**D10. The user's sketch of 2027-01-02 (O32, board step 42): the connection returns, backed.** Step 40
cut the case provenance of the three rows on every project with buildings (537 of 545): the edge from the
擬訂 node, the 案 line, the 日期取自 tooltip part and the case-page link all went, because a rule date names
no case. The user's decision: the connection is not a rule question — it returns wherever a source backs
the shown date. The city's own `milestones_source` (or the implementation record) backs it whenever the
rule date equals the city value, compared normalised (the files give ISO, the page gives slash-western;
a string drift must not drop the provenance). A rule date that moved away — 90 projects changed a date —
names no case, and part 2 of step 42 (a separate change, `links.buildings` carries the paired cases; 494
of 569 buildings pair with a case by area figure, 75 with none) will name the building's own round from
its node. Measured on the live payload 2027-01-02; the mock is in the artifact 「The 擬訂 edge」.

## Risks

- `licence-numbers-in-the-graph` and `one-form-for-every-row` are open changes on the same graph; this change
  must carry their scenario names, and the archive order needs the user's word.
- The 開工 of the files and the city can disagree by months (34 of 336 one-permit projects by more than 30
  days). The graph shows the rule date; the flag 使照兩源不一致 keeps watching the 使照 date, not 開工.
- The zone pairing depends on `Base_Area` of the city cases; a case without figures (玉成560) leaves its
  licences unpaired, and the graph must not guess.
