## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` and the
viewer payload. The change is in cleanse. The actors are the city, which prints the 地號 cell, and the steps that read the
parcel list: the merge, the parcel search, the unit rule, the permit match and the viewer's 地號清單. All of them read each
parcel together with the record's one section name.

**The measurement (2026-12-23, `docs/portals/urotpe_api.md` §10.15).** Eight projects have a cell with two sections. Each parcel of
the second section was asked under its right section: 126 searches, 126 answers.

## Decisions

**D1. The list holds one section, and no field holds the other.** Every reader of the list pairs it with one section name, so a
list of one section makes them all right at once. *Alternative:* a second field with the other parcels and their section.
Rejected: no step has a use for it (D2, D4), and the 地號 cell beside the list states them.

**D2. The second section is not searched.** The 126 searches returned every case with the project's own land core that the
search of the first section returns, or fewer, and no
new case. One case that no project holds, `11310203` of 成功3, is on the review list of `find_new_cases.py` already. A two-section unit files its cases under its first core.

**D3. The unit rule stays as it is, and the three cases join nothing.** This is a decision from the evidence, taken under the user's
word to finish the step.

| Case | What it is | Why it does not join |
|---|---|---|
| `11412065` | 南港段四小段474-1地號等12筆, application of 2025-12-29, under review | 玉成545 gave this site up in its change of 2020-09-14. It is a unit of its own with no gazette row yet, so the pending lane (O5, O6) owns it |
| `10002011` | 中正段三小段21地號等5筆, 概要 of 2011, lapsed | another division of the land, ten years before the first application of 中正446-1 |
| `09703171` | 中正段三小段21地號等25筆, 概要 of 2008, rejected | the same |

**D4. The permit match does not get the second section.** With those parcels under their right section, 成功3 (approved in
December 2026) would get permits of 2024 and 2025, 崇仁新村 one of 2019 (it was complete in 2008), and 玉成545 one of 2007. All
are other buildings. No project would gain a right one.

**D5. The cut is by position.** The own part ends where the cell names another section directly before a number. 玉成545 has the
parcels 545 and 546-1 in both sections, so a list of values cannot tell them apart. `(B區段)` names no section and does not cut.

**D6. The loader cuts such a cell again.** `--from-js` takes the parcels from the payload, so a new parser alone changes nothing until
the next gazette. The loader already derives the cell's section from the cell; it derives this list in the same way, and for
two-section cells only.

**D7. The single-parcel repair reads the cell, not only the length of the list.** 中正446-1 holds one parcel now. If the 案名 and
such a cell ever disagree, the cell is not the typing error that the repair is for.

## Risks / Trade-offs

- [The parcels weigh 0.3 in the merge score] → the whole corpus is merged with the old and the new list and compared.
- [`clean.tsv` and `merged.tsv` keep the old lists in six rows until the next ingest, because `--from-js` writes no TSV] →
  accepted. A second PDF ingest would write to the archive index for a column that no step reads back.
- [A later unit is listed under its second section only] → its first section would then hold no parcel, and the 案名 supplies
  the first one, as today.

## Migration Plan

Tests, code, one rebuild from the payload, a comparison with the predicted rows, one commit, push. Rollback: `git revert` and a rebuild.
