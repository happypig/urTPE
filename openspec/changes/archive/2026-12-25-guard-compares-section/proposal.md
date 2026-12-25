## Why

A reader of the project page of 北投區文林段四小段176 (13筆, finished on 2024-08-01) sees dates of another place. The
project holds `11106281` and `11501007`. Their names say 振興段四小段176地號等22筆: another section, another applicant
(璞元建設; the unit's is 士林開發) and another street block. Eight of the 13 merged city dates are theirs, up to a review
meeting on 2027/01/07.

The city answers a parcel search with the cases of a wide area. The search guard of 2026-08-27 removed 12 foreign cases
from this project and kept these two, because each of its three parcel forms compares the **number** of the parcel and
none compares the **section**. Both places have a parcel 176.

The standing removal cannot take them out. It needs a second project that holds the case, and 振興段176 has no
approval yet, so no project of the payload is its owner.

Measured offline on 2026-12-25 (copy of the caches of 2026-12-24, 681 projects):

| Question | Result |
|---|---|
| Named cases that a search returned, held or refused | 3,140 |
| … held, and in another section | 2, the two cases of 文林176 |
| Names that fit a unit by the unit rule and are read as "another section" (3,606 names) | 0 |
| Printed cases (12 district pages) that the guard would take for a unit of the same district, although the section differs | 258 pairs: 164 by the searched parcel, 63 by the stem, 31 by an own parcel |

The user gave the word for this step on 2026-12-25 (optimization board, step 7g).

## What Changes

- The search guard refuses a case whose name stands in another section, whichever parcel form the name has. The unit's
  sections are all the forms that the search asks for, so a unit whose 案名 and 地號 cell name different sections (12
  projects) keeps its own cases. A name without a land section is decided as before.
- A held case can leave a project without a second holder, when its name stands in another section, fails the unit rule,
  and the national page does not name it. The record then has no owner.
- The same limit as before holds: more than ten removals in one refresh are reported and not made.
- The two cases leave 文林176 (one cache and one re-emission, after step 8c).

Not in scope: the stem form for a neighbour in the same section (F8), the unit rule itself, M6 fix 2 (step 7h), and the
place of 振興段176 in the pending lane, which reads the payload and needs no change.

**Provisional.** The counts are of 2026-12-25 on caches that step 8c is reading again. The data task measures again on
the caches after it. No similarity threshold changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taipei-case-discovery`: the search requirement (the guard compares the section) and the removal requirement (a
  second proof).

## Impact

- `urtpe/links.py`: the policy `search_guard`, the list of section forms, the removal rule.
- `scripts/refresh_awaiting_caches.py`, `scripts/find_new_cases.py`, `scripts/remove_foreign_cases.py`: they give the
  section forms to the removal, and print a removal without an owner. The first two run in the cycle, so
  `docs/pipeline/etl_process.md` and `docs/etl_process.html` change too.
- The golden table of the membership rules: two verdicts of the search guard move from accept to refuse.
- `links.foreign_cases` can hold a record with an empty owner. The viewer does not read it.
- **Order with step 8c:** the code can be merged while 8c runs. Its pass has both files in memory, does not run the removal,
  and a rebuild with the new code equals the committed payload. Only the data step waits until 8c has published.
