## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` and the viewer
payload. The change is in cleanse, in the pure function `_parse_land`, on top of `parcels-joined-with-ji`. The actors are the city, which
prints the 地號 cell, and the readers of the parcel list: the merge, the parcel search, the unit rule, the permit match, the pending
lane and the viewer.

**The measurement (2026-12-29, offline, on copies, against the code of `parcels-joined-with-ji`).**

| Question | Blank | Closing phrase | Both |
|---|---|---|---|
| Approvals with another list | 21 in 10 projects | 9 in 7 projects | 29 in 16 projects |
| Parcels new to their project | 5 | 4 | 9 |
| False parcels that go | 11 | 0 | 11 |
| Printed parcels that go | 0 | 0 | 0 |
| Flag 地號無法解析(缺少地號清單) | no change | goes from 1 approval | the same |
| Families, project ids, anchors, ledger, in 15 gazettes | no change | no change | no change |
| Links, dates, permits | no change | no change | no change |
| The place of the 3,667 applications | no change | no change | no change |
| The project that a held case name fits (3,568 names) | no change | no change | no change |
| Rebuild from the present payload | 1 list (公訓360) | no change | 1 list |

Links, dates, permits and applications were compared for the newest gazette only, because the link cache and the reading of the
district pages describe the present state. The same comparison on a trial merge with `permit-files-renewed` and `join-other-count`
(board steps 8n and 25) gave the same result, also with the 60 drafted entries of step 25 on a copy of the identity ledger.

## Decisions

**D1. The order of the two numbers decides, and not the blank.** A plain split at the blank was measured first, and it is wrong:

| Print | A plain split gives | The city means | Evidence |
|---|---|---|---|
| `163 164` | 163, 164 | 163, 164 | the list then has the declared 22 parcels |
| `298 298-1` (興隆377) | 298, 298-1 | 298-1 | the national portal has 298-1 and no 298; the declared count is 35, and a split gives 36 |
| `127 127-24` (長春125-1) | 127, 127-24 | 127-24 | the later approval and the national portal have no 127; declared 53, a split gives 54 |
| `680 11` (橋北636) | 680, 11 | 680-11 | the gazettes from September 2026 on print `680-11` |

18 of the 21 approvals print a start twice, and only the three of 長安140 have a lost separator. Where the first number is a parcel too
(`708 708-1`), the cell prints it a second time by itself, so nothing is lost. *Alternative:* the declared count as the judge.
Rejected: in two of the projects the list differs from that count for another reason.

**D2. A lost hyphen is not repaired.** `680 11` is 680-11 in the next gazettes, but the cell does not say so, and absent data is never
repaired by inference. Neither number becomes a parcel. It is a false parcel (68011) today, and it stands only in the three gazettes of
August 2026.

**D3. The closing phrase is taken off the last token, and the cut of the list stays where it is.** The list still ends at the first
`地號等N筆`. *Alternative:* a wider pattern for that cut. Rejected: it also ends the list of 編號 1165 at `178等7筆土地 (原161-5…`, which
takes three printed parcels away, and that is the question of former parcels, which this change leaves open.

**D4. The counter of the PDF reader stays as it is.** `extract.parcel_token_count()` reads `163 164` as two parcels already. It counts
`298 298-1` as two as well, but it is asked only for a cell that lost its closing phrase, and none of these cells did.

**D5. The merge and the ingest belong together.** The loader cuts a two-section cell again at each rebuild (`parcels-of-own-section`),
and 公訓360 prints `361 361-1` in such a cell. So a rebuild between the merge and the ingest changes one list. The publisher of the
weekly sweep refuses a difference that no sweep makes, and it would refuse each later night until a person commits it.
*Alternative:* let the loader keep that list until an ingest. Rejected: a rule with a memory of one release, to save a wait that the
plan does not need.

## Risks / Trade-offs

- [A lost hyphen of a small number (`5 12` for 5-12) reads as two parcels] → no cell of the 15 gazettes has such a print. The numbers
  of a parcel are far larger than those of its parts in all four places where a hyphen was lost.
- [The parcels weigh 0.3 in the merge score] → every gazette of the archive was merged with the old and the new rule.
- [A list with other parcels can give a project a permit or a case of its neighbour] → compared over all projects. Repeat it on `main`
  before the merge, when steps 8n and 25 are there.

## Migration Plan

1. Tests, code, full suite on the present payload and on the payload of an offline ingest.
2. After board steps 8n and 25 are on `main`: repeat the comparisons for this change and `parcels-joined-with-ji` together.
3. In one sitting by day, on the user's word of that day, with a backup and under the lock: the merge of both changes, one ingest of the
   newest gazette, and its publication. No scheduled run may start between the merge and the end of the ingest.

Rollback: `git revert`, and an ingest of the same gazette in the same sitting.
