## Context

See `proposal.md` for the motivation. The building authority's open data lists each use permit with its parcels, without the
sub-number: `康寧段三小段 430`. The flow: index by parcel, take the permits that share the most parcels with the project, and choose
between them by the city's 開工日期. The actors are the authority (old and new buildings alike), the emission step, and the
dashboard, which reads `links.permit.date` as one of four completion dates.

## Decisions

**D1. The test compares events in their legal order.** A renewal building gets its plan approval, then its building licence, then
its use permit. A permit whose licence comes first is of another building. The rule is a fact of the procedure and not a tuned number.

**D2. The licence year decides, not the construction date of the permit record.** Measured against the permits that a portal date
confirms (304 or 305 with each rule below):

| Rule | Confirmed permits lost | Unconfirmed permits left |
|---|---|---|
| permit date not before the approval | 0 | 32 |
| and 開工日期 of the permit not before the approval or the city's dates | 2 (華興286, 景美158: the record's 開工日期 is wrong or early) | 23 |
| and licence year not before the approval or the city's dates | 0 | 22 |

The licence number states the year only (`105建字第0056號`), so the comparison is by year.

**D3. The city's earlier date is the limit.** The city overwrites 建照核發日期 when a licence is changed: 木柵623 shows 2024 for a building
that started in 2022. The earlier of 建照核發日期 and 開工日期 is therefore the safe limit.

**D4. The test comes before the overlap count.** 7 projects have their own permit hidden under an old building with more parcels.
*Alternative:* test the winner only. Rejected: it removes the wrong permit and does not find the right one.

**D5. The portals' 使照 dates take no part.** The permit is the witness of that date (D10 of `building-permit-adapter`). They are used
in this measurement only.

**D6. The dashboard is not changed.** It reads the witness as a completion date by its own requirement, and that is right for a right
witness. 13 of the remaining permits without a portal date are of 2026, where the city has no 使照 date yet.

## Risks / Trade-offs

- [A unit whose first approval is missing from the gazette looks younger than it is] → its permit would be dropped. No confirmed
  permit is lost today, and a missing permit is better than a wrong one: the city's own date stays.
- [Three permits stay without evidence: 南港379-1 (2022), 雙連208 (2021), 金華455-3 (2019). Each lies on one parcel, and the city gives
  no construction date] → they stay. Nothing refutes them, and a limit on the overlap would be a guess.
- [The completed count falls by 47 on the published dashboard] → intended, and stated in the board.

## Migration Plan

Tests, code, one rebuild from the payload, a comparison with the predicted projects, one commit, push. Rollback: `git revert`.
