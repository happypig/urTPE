## Context

Part 1 (`use-permit-through-the-licence`, on `main` since 2027-01-01, `6a3ccfd`) gives a permit only to a
project whose licences name **exactly one**. This change is the second part of board step 8z. The numbers
below are measured (2027-01-01) with a read-only probe over the live payload (`afe46fa`) and the four held
files under `urtpe-gazettes`; the probe reuses `permit_sources` and `building_licences` and asks nobody.

## Decisions

**D1. The own permits are the union of the licence-named and the parcel-matched set.** The parcel match with
its guards (雜字, `licensed_after_approval`, `most_held` + `of_a_later_building`) is the trusted set of part
1's rule; the licence-named permits add the buildings whose parcels changed number after 權利變換. Measured,
the parcel-matched candidates are a subset of the licence-named set for every project that holds several
(萬隆463: the parcel match dropped 099使字第0378號, the licences name it). The union keeps today's guarantee:
no project loses the witness it shows.

**D2. The guard of step 8m holds by construction.** The neighbour's permit (福和165 and 福和10-1) is named
through the licence `106建字第0107號`, which `project_licences` gives only to 福和10-1 (福和165's list holds
`101建字第0025號` alone). The `most_held` guard removed it from the parcel match before the union, so it
enters neither the list nor the lead. A test pins this with the two projects side by side.

**D3. `links.permit.permits` becomes a list of records `{no, date, by}`, ordered by day.
`by` is `licence` when the permit's building licence is the project's by the licence's own parcels (新建, not before
the first approval, at least half of them), and `parcels` when only the parcel match of use permits supports it. A
licence that stands in the list only because the permit names it is no support: that is circular (356 of 356 records).
Without the licence files a parcel candidate is `parcels`.** The key exists today as
a list of plain numbers (the parcel candidates); the two internal readers change with it
(`_attach_licences` reads the numbers, the ambiguous tooltip joins them). A project whose licences the files
do not name keeps its parcel-matched witness as the one record; a project with neither holds no
`links.permit`. The list is derived and assigned on every run that reads the permit files
(rebuild-renews-cached-values): the loader restores optional fields, so an old list must never survive a
rebuild. The viewer and the dashboard read a list of plain numbers as records without a day, so a payload
of an earlier run does not break the page between the merge and the publication.

**D4. The lead, in this order: the city's 使照 day, the city's 開工 day, the parcel witness; else none.**
Measured on the 16 several-permit projects:
- the 使照-day rule keeps today's witness where the parcels chose it and its day is the city's (9 projects),
  fixes 懷生931 (104使字第8588號 → 105使字第0086號, the motivating case), and decides 奇岩13 (103使字第0151號)
  and 南港566 (113使字第0093號), which the board names ("the licences and the city's day decide the first two");
- the 開工-day rule changes two leads beyond 懷生931: 大龍265 (115使字第0063號 → 115使字第0213號, the only own
  permit that starts on the city's 開工 day; the city states no 使照 day) and 雙園505 (106使字第0079號 →
  106使字第0080號, same reason). Both follow the citable D10 rule of `select_permit_witness`, extended from the
  parcel candidates to the own permits;
- the parcel witness keeps 木柵623 (two permits share both the 開工 day and the date; the parcel match chose
  115使字第7798號);
- 萬隆463 (two permits share the city's day) and 圓環103-2 (no city 使照 day, no parcel candidate) keep no lead.
Both city dates are read from the milestone source map, as the 開工 rule is.

**D5. The lead never witnesses the flag; the flag reads every own permit.** The 使照-day rule contradicts the
plain reading of "the 使照 date never chooses the permit", so the split is explicit: the lead is what the
page, the graph card and the dashboard read; the disagreement flag is derived from the whole record list, so
a lead that copies the city's value can never hide a disagreement (懷生931: the flag names 105使字第0086號 as
confirming the city value and 105使字第0011號 as confirming the national value — today it reads 皆不符).
When each portal value is confirmed by a different own permit, the flag names each; measured, this changes
奇岩13 (one flag → two) and 懷生931 (皆不符 → two flags).

**D6. `ambiguous` is removed.** Every own permit shows with its day, so the state the word described is
replaced by the list. The viewer's 無法確定 tooltip goes with it; the numbers render as the licences render.

**D7. The dashboard takes the latest own-permit day as its completion candidate.** The unit is complete when
its last building finished (南港566: 2025-08-29, not the portals' agreed 2024-05-31). The 8m rule stays: a
`parcels` record of another day that both portals outweigh is not a completion date; a `licence` record (D3) is one. Rehearsal of 2027-01-01 (both dashboards on both payloads): 9 rows change. One stage changes: 圓環103-2 goes from
施工中 to 已完工, and that is **wrong**: its licence 107建字第0091號 has no use permit and the city says 施工中. This
rule waits for the user's decision (see D10).

**D10. Open: a unit with a licence that no use permit names.** 圓環103-2 (4 licences, 3 permits) and 木柵623 (3 and 2;
already 已完工 before this change through one permit).

**D8. Decided by the user, 2027-01-01, on the three open points of the first draft.**
- D4's 開工-day rule over the own permits stays: 大龍265 and 雙園505 change their lead with 懷生931.
- D5's per-permit flag stays: one flag per confirming permit (奇岩13 and 懷生931 carry two each).
- D7 stays: the dashboard's completion date is the latest own-permit day, and the `policy-dashboard`
  delta is part of this change.

**D9. The record list is the surface that step 35 reads.** The pending lane's plan (board step 35) reads the
same use permits; the record shape `{no, date, by}` of `links.permit.permits` is what it must consume, so no
second list field is added later.

## The projects that change

16 projects hold two or three own permits (content changes):

| project | own permits (day) | lead today → lead with this change |
| --- | --- | --- |
| 榮星53 | 096使字第0497號 (2007-11-29), 099使字第0320號 (2010-09-24) | 0497 → 0497 |
| 正義187 | 113使字第0170號 (2024-09-25), 113使字第0182號 (2024-10-18) | 0170 → 0170 |
| 永昌44 | 114使字第0069號 (2025-05-16), 114使字第0085號 (2025-06-05) | 0069 → 0069 |
| 逸仙151 | 107使字第0159號 (2018-08-07), 107使字第0195號 (2018-09-20) | 0159 → 0159 |
| 奇岩13 | 101使字第0158號 (2012-06-08), 103使字第0151號 (2014-06-19) | none (ambiguous) → 0151 |
| 南港566 | 113使字第0093號 (2024-05-31), 114使字第0136號 (2025-08-29) | none (ambiguous) → 0093 |
| 圓環103-2 | 111使字第0288號 (2022-07-18), 111使字第0102號 (2022-08-16), 114使字第0008號 (2025-01-21) | none → none (list only) |
| 大龍265 | 115使字第0213號 (2026-11-20), 115使字第0063號 (2026-04-24) | 0063 → 0213 |
| 懷生931 | 104使字第8588號 (2015-05-22), 105使字第0011號 (2016-01-11), 105使字第0086號 (2016-05-17) | 8588 → 0086 |
| 懷生16 | 111使字第0039號 (2022-03-24), 111使字第0040號 (2022-03-24) | 0039 → 0039 |
| 木柵623 | 115使字第7797號 (2026-09-02), 115使字第7798號 (2026-09-02) | 7798 → 7798 |
| 萬慶6 | 111使字第0152號 (2022-12-15), 111使字第0153號 (2022-12-15) | 0153 → 0153 |
| 萬隆463 | 099使字第0375號 (2010-11-04), 099使字第0376號 (2010-11-04), 099使字第0378號 (2010-11-05) | none (ambiguous) → none (list only) |
| 敦化363-1 | 114使字第0058號 (2025-04-29), 114使字第0062號 (2025-05-06) | 0058 → 0058 |
| 民生134-6 | 109使字第0150號 (2020-09-09), 109使字第0170號 (2020-10-21) | 0170 → 0170 |
| 雙園505 | 106使字第0079號 (2017-05-15), 106使字第0080號 (2017-05-15) | 0079 → 0080 |

Flag changes: 懷生931 (皆不符 → two flags, one per portal value), 奇岩13 (one flag → two). The other 336
permit-holding projects change shape only (`permits` holds records). 福和165 does not change (D2).

## Risks

- The weekly sweep's explained-diff guard refuses a change of `links.permit`, so the merge, the rebuild and
  the publication happen in one sitting, as part 1 did.
- The archive of this change runs after `use-permit-through-the-licence`, `permit-files-renewed` (both
  modify the same requirement) and `licence-numbers-in-the-graph` (the viewer requirement this change
  modifies); its delta carries their scenario names.
- `node scripts/viewer_smoke.js` runs on the rebuilt page, as the licence line does (it is no pytest case).
