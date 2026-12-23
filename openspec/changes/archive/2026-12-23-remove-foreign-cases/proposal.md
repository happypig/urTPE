## Why

A reader of two project cards sees the dates and figures of a neighbour. The city's parcel search answers
for a piece of land, and the emission's caches took a case for the project that asked:

| Project | Its own cases | Foreign cases it holds | What the reader sees |
|---|---|---|---|
| 大龍段一小段 265-7 (2筆) | 5 (`0960321x`) | 6 of 265地號等30筆 | 25 of 31 dates, both cards; 核定日期 2026/11/10 instead of 2012/04/26 |
| 玉成段二小段 253-1 (16筆) | none held | 2 of 166地號等12筆, 1 of 253地號等9筆 | all 21 dates and both cards are a neighbour's |

Every one of the nine is also held by the project it belongs to. The board has known the shape as F8 option C
since 2026-11-15; the user ended the wait on 2026-12-23.

A removal by hand does not last. The first-parcel search keeps the six cases by its **stem form** (265 is the
number that 265-7 was split from), so the next refresh would add them again.

玉成253-1 has two cases of its own that no parcel search returns under any of its 16 parcels (asked on
2026-12-23): `10405042` (擬訂, 核定 2022-01-04, the date of its gazette row, 施工中) and `10405044` (變更, 審查中).
The city's case table names both.

## What Changes

- A case leaves a project when **all four** hold: another project holds it; its name does not fit this project;
  its name fits that other project; and this project's national page does not name it. "Fits" is the rule the
  view-page gate uses (land core, or own parcel with a declared count). On all 681 projects the rule selects
  exactly the nine cases and keeps the three of 萬隆623 that its national page names.
- The removal is recorded with the case's name and its owner. A search, the fast-track list, a national page or
  an old cache directory does not add a recorded case again. When the city renames the case so that it fits, the
  record is lifted.
- The pass runs at the end of the daily refresh, so a later case of the same kind leaves on the same night, and
  as a command with a dry run. More than ten removals in one refresh are reported and not made.
- A person can name a case for a project. It joins when its own header names a unit that fits, with every layer
  a refresh reads. The two cases of 玉成253-1 join this way.
- The review flag of an orphan case goes away with the case.

Not in scope: the search guard's stem form itself (it finds the five own cases of 265-7 too), S3, S5, and the
new-application searches (board step 5m), which reuse the admission.

**Provisional.** The counts are of 2026-12-23. The re-emit task compares the real difference with the two
projects named here. No similarity threshold changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taipei-case-discovery`: two new requirements (removal, admission of a named case); the search requirement
  no longer calls the stem form's cross-listings an open decision.

## Impact

- `urtpe/links.py`: the rule, the record (`foreign_cases` in `result.json` and in the payload's `links`), the
  join sites; `scripts/refresh_awaiting_caches.py`; new `scripts/remove_foreign_cases.py`;
  `scripts/admit_unit_cases.py` takes a named case.
- Two caches and one re-emission, in one sitting with the code.
- `links.foreign_cases` is a new optional key of the payload. The viewer does not read it.
