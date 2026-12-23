## Context

Actors: the building authority (the permit files), the gazette (the parcels), the city and national portals (the dates to check
against), and the reader of a project page. Event: the emission step matches permits to a project. The flow is
PDF -> clean.tsv -> merge -> projects.json (+ viewer); the match runs in the emission step, on local files.

The permit files write every parcel as `0384-0001`. The parser dropped the 子號. The gazette's lists carry it.

## Goals / Non-Goals

**Goals:** a permit witnesses a project only through a parcel that both name.

**Non-Goals:** follow a parcel that was merged or split after the approval (no source for old and new numbers is reachable); 福和165.

## Decisions

- **D1. Full numbers only.** Three rules were measured over 681 projects:

  | rule | permits | undecided | confirmed | contradicted |
  | --- | --- | --- | --- | --- |
  | 母號 (now) | 334 | 6 | 305 | 7 |
  | full number | 331 | 3 | 310 | 3 |
  | full number, or the same 開工日期 on the same 母號 | 331 | 3 | 310 | 3 |
  | the same 開工日期 first, then the full number | 331 | 3 | 311 | 2 |

  The third adds nothing. The fourth would accept a permit that shares no parcel, for one project (福和165).
- **D2. Renumbering aliases are not added.** With and without `aliases` the result is the same for every project.
- **D3. The normal form is `母號[-子號]`** with no leading zeros and no zero 子號, which is how the cleansed lists print it. The
  parser makes it, so the index and `match_project_permits` stay as they are.
- **D4. The construction-start tie-break stays.** It now decides fewer ties, because most ties were neighbours.

## Risks / Trade-offs

- [A permit names a parcel by its number after a merge, and the match is lost] -> measured: no permit that a portal date confirms is lost.
- [Four projects leave 已完工] -> the city states no 使照 or 開工 date for three, and calls 天山121 施工中.

## Migration Plan

Rebuild the payload with `--from-js` and commit it with the code. Roll back with `git revert`.
