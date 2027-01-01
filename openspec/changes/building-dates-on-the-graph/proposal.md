## Why

The graph shows one 建照, one 開工 and one 使照 date for a unit, taken from the merged milestones of the city
cases. A unit can hold several buildings or zones, and each has its own dates (board step 40, O30). The city's
date follows no fixed rule: measured on the live payload, its 建照 date is the latest licence in 12 of 15
projects where the licences differ, and the earliest in 3. 圓環103-2, 大龍265 and 木柵623 hold use permits but
show no 使照 line, because no case and no national page states that date. The user accepted the rule on
2027-01-01: 建照 is the earliest licence, 開工 the earliest of the use permits and the city cases, 使照 the
latest use permit and only when each building has one, and each building and zone keeps its own dates.

## What Changes

- A new emitted field `links.buildings`: one record per building — the licence (number, day, zone when the
  site-area pairing with a city case holds), the start of construction (from its use permits, else from its
  city case), and its use permit (number and day; several permits of one licence take the latest).
- The 建照/開工/使照 rows of the graph read the rule dates from the records: the earliest licence, the earliest
  start, the latest permit when each building has one. The merged milestones of the city stay as they are: the
  dashboard, the flags and the record table keep reading them (design D3).
- Below each date, one line per building — `棟1` to `棟N` for one zone, one column per zone (A區, B區) for
  several — with the licence below 建照核發日期, the start below 開工日期, and the use permit below 使照核發日期.
  A building without a use permit shows 「使照尚未取得」.
- Measured on the live payload: 98 projects change a graph date (17 with several buildings, 81 with one), and
  8 gain a 使照 line that no city date gave.

- Board step 39 (O29) folds into this change: the callout box of a joined node names the area in its
  header (`[A區]`) and can state the 基地面積 of the whole unit under that header, because the city writes
  whole figures also under the name of one area. Measured against the payload's own whole-unit figure (`base_area`), with the area rule of the code:
  11 boxes in 6 projects state the whole figure under the name of an area whose own record differs —
  玉成166 21,982 (own 15,980 and 6,002), 懷生931 9,244.79 under 東區 (own 1,462.12), 木柵623 7,174.86 under
  B基地 (own 2,425), 萬隆463 21,301 (own 9,202 and 2,286), 敦化363-1 4,392 (own 3,884 and 508), 華中247 7,025
  (own 3,570 and 3,455). Ten more boxes state a figure that is also the area's own (大龍265 A區 5,710); they
  need no mark. The data rule already exists (`taipei-implementation-data`: such a record is the record of
  the whole unit) and the area's own record stands in `implementation_by_area`; no pipeline work. The 基地面積 row of such a box
  shows both figures — 基地面積 21,982（全區合計；A區 15,980） — and the tooltip names both cases with their
  approval dates (the whole-unit case and the area's own record). The gate is the project: both cases belong
  to one project and name the same area; no per-case parcel list is read.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `official-link-discovery`: the payload holds a record per building (licence, start, use permit, zone).
- `viewer-applications`: the construction dates of the graph follow the rule, and each building and zone
  shows its own dates below.
- `history-graph`: the callout box of a section shows a whole-unit 基地面積 marked, with the area's own
  figure beside it.

## Impact

- `urtpe/links.py` (a building list beside the permits and licences), `urtpe/permit_sources.py` (the start of
  a permit reaches the payload), `viewer/app.js` (`buildConstructionChain`, `withLicence`).
- A rebuild changes the payload; merge, rebuild and publication happen in one sitting, as step 8z part 2 did.
- The dashboard does not change: its completion rule (step 8z part 2) already reads the permit records.
