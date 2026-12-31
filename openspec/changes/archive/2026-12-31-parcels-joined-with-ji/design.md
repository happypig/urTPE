## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` and the
viewer payload. The change is in cleanse, in the pure function `_parse_land`. The actors are the city, which prints the 地號
cell, and the readers of the parcel list: the merge, the parcel search, the unit rule, the permit match, the pending lane and
the viewer.

**The measurement (2026-12-29, offline, on copies).** The PDF ingest with the code of `main` first gave the live payload, so the
copy is a valid base.

| Question | Result |
|---|---|
| Approvals with a longer list | 85 in 35 projects |
| Parcels in no approval of their project | 47 in 26 projects |
| Approvals that lose a parcel | 0, in 15 gazettes |
| Families, project ids, anchors | no change, in 15 gazettes |
| Flag 地號無法解析(缺少地號清單) | goes from 7 approvals |
| Links, dates, permits, notes on permits | no change in 680 projects |
| Permits with the code of `permit-files-renewed` (board step 8n) | the same as without this change |
| The project that a held case name fits (3,568 names) | no change |
| The place of the 3,667 applications | no change |
| Rebuild from the present payload | byte for byte the present payload |
| PDF ingest | exit 0; tripwire, reconcile and coverage guard pass |

**The five approvals whose list still differs from the declared count.** In 80 of the 85 the list now has the declared count. None
of the other five holds a parcel too many:

| 編號 | List | Declared | Reason |
|---|---|---|---|
| 343, 508, 961 (漢中24) | 38 | 39 | the city prints 73 twice (`…72-1、73、75 及 73`) |
| 922 (南海529-1) | 20 | 21 | the city prints 20 parcels; its 案名 says 22 |
| 839 (長安356) | 25 | 26 | the closing phrase `383-3 號等26筆` lacks 地, so the last parcel is lost (board step 8r) |

## Decisions

**D1. 及 is a separator in the list of the cell, and nothing else changes.** The own part of a cell is cut first
(`_own_part`, by position), so a 及 that starts another section is already gone. The count is read from the whole cell as before.
*Alternative:* a repair of the token after the split (`546及546-1` → two parcels). Rejected: `531-4地號及537地號` and `618、及620`
would each need a case of their own, and the split handles them with the present clean-up of a token.

**D2. 及 inside parentheses is a word of a remark.** `(現況整併為68及92地號等2筆)` states what became of the land. A parenthesis can
also be open at its end: the text is cut at the first `地號等N筆`, and that can stand inside a remark. A rule that looks only for
a closing parenthesis then reads 92 as a parcel of the unit. So the rule skips from an opening parenthesis to its closing one,
or to the end of the text. The present cells hold one such remark (編號 821), after the closing phrase; it changes nothing there.
Over 23,048 records of the archive the two forms of the rule give the same list, so this protects a cell to come.

**D3. No list is corrected at a rebuild.** The loader keeps the list of a one-section cell as it was emitted
(`parcels-of-own-section`), and this change keeps that. A correction there would change 85 records in a night that no
gazette explains, and the publisher of the weekly sweep would refuse the difference. *Alternative:* merge, rebuild and
publish in one sitting, without a gazette. Rejected: `clean.tsv` and `merged.tsv` would keep the old lists.

**D4. The list of former numbers (`(原…)`) is not touched.** It is split at `、` only. No cell of the 15 gazettes joins two former
numbers with 及, and an alias has a weight in the merge that nobody measured for this case.

## Risks / Trade-offs

- [The parcels weigh 0.3 in the merge score] → every gazette of the archive was merged with the old and the new rule: the
  same families, ids and anchors.
- [A longer list can give a project a permit or a case of its neighbour] → compared over all projects, also with the code of
  `permit-files-renewed`. Repeat it when that change is on `main`, before the ingest.
- [The place of the applications was compared with the count rule of today, and board step 25 (`join-other-count`) changes that
  rule] → repeat it on the merged tree, before the merge.
- [Two tests describe the old reading] → `test_name_fallback_partial_parcel_preserves_key` used a 及 cell as its unreadable cell.
  It gets a cell that is still unreadable, so the fallback for a count above one keeps its test.

## Migration Plan

1. Tests, code, full suite on the present payload and on the payload of an offline ingest.
2. After `permit-files-renewed` and `join-other-count` are on `main`: the repeated comparisons, together with
   `parcel-cell-print-faults` (board step 8r), which stands on this change.
3. One merge of both changes, one ingest of the newest gazette and its publication, in one sitting by day, on the user's word of that
   day (decided 2026-12-29). This change alone changes no emitted file at its merge, but `parcel-cell-print-faults` does, so no
   scheduled run may start between the merge and the end of the ingest.

Rollback: `git revert`, and an ingest of the same gazette.
