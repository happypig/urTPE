## Context

See `proposal.md` for the motivation. The building authority lists each use permit with its parcels and with the number of the
building licence that it closes. The licence number states a year. The emission step gives each project the 建字 permit that shares
the most parcels with it, after the test of `permit-after-approval`. It looks at one project at a time, so it cannot see that a
neighbour holds the whole permit. Actors: the authority, the city (construction dates), the gazette (parcels, approvals), the
emission step, and the reader of the project page.

A renewal unit keeps the parcels of all its approvals. When a plan gives land away, the parcels stay in the unit's list. That is how
福和165 still holds 8 parcels of 福和10-1.

## Decisions

**D1. Two facts together refuse a permit.** Another project holds more of its parcels, **and** its licence is of a later year than
the project's own construction. The rules were measured on all projects. "Correct permits" are those whose day a portal states.

| Rule | Projects that change | Correct permits lost, units joined (2026-12-27) | Correct permits lost, units split (2026-12-23) |
|---|---|---|---|
| A. another project holds more of the parcels | 1 / 2 | 0 | 1 (萬隆623) |
| B. compare with the parcels of the latest approval only | 5 / 5 | 4 (河堤399, 南港531-4, 辛亥518, 萬隆623) | 4 |
| D. A, and a licence of a later year | 1 / 1 | 0 | 0 |

A gazette can split a unit: from 2026-12-16 to 2026-12-27 萬隆519 and 萬隆623 were two projects, because the city printed a cell in
another way. Rule A then takes a correct permit from the half with fewer parcels. Rule D does not, because the building is the same
and so is the year of its licence. This is the user's decision of 2026-12-28.

**D2. The limit is the later of the city's two dates.** `permit-after-approval` D3 takes the earlier of 建照核發日期 and 開工日期, because
it refuses a licence that is too old. Here a licence is refused that is too young, so the safe limit is the later date. The city
overwrites 建照核發日期 when a licence is changed (木柵623 shows 2024 for a building that started in 2022). The two dates are of
different years in 231 of 680 projects. Both limits give the same result today.

**D3. A missing fact refuses nothing.** The city states no construction date, or the permit states no licence year: the permit stays.

**D4. What another project holds comes from the gazette alone.** For the other project count its parcels, and the permit must fit its
first approval. Its city dates are not read. Otherwise a new date of one project could change the permit of a neighbour that nobody
asked about, and the nightly refresh would stop as `foreign_change`. It also holds for a project whose discovery failed: its links
are empty, and its parcels still count. *Alternative:* use the same limits for both sides. Rejected for this reason; the result is
the same today.

**D5. "More" is strictly more.** Two projects with the same number of parcels both keep the permit.

**D6. The test comes before the overlap count,** as D4 of `permit-after-approval`. *Alternative:* test the winner only. Rejected: a
neighbour's permit on more parcels would hide the project's own.

**D7. The permits get a loop of their own, after the links of all projects.** The counts of all projects come first and the choice
second, so the order of the projects has no effect. The index is still built once, at the first use.

**D8. The portals' 使照 dates take no part.** The permit is the witness of that date (D10 of `building-permit-adapter`).

## Risks / Trade-offs

- [A neighbour's permit with a licence of the same year or an earlier one stays] → No case is known today: one permit in the payload
  is held on more parcels by another project, and the rule refuses it. `permit-after-approval` refuses most of the earlier ones.
- [A project with a second, later building on its land, of which another unit holds more] → the permit goes. It is not of the
  building that the city's dates describe, and the city's own 使照 stays.
- [福和165 shows no permit] → intended. Its own one, 105使字第0024號, names four parcels that the gazette never lists for it, and a
  match without a shared parcel would be a guess. The page keeps the 使照 date that both portals state.

## Migration Plan

Tests, code, proof on a scratch clone. On the user's word: merge, rebuild from the payload, publication, in one sitting, because the
nightly refresh compares the committed payload with the one that the present code gives. Not on a Tuesday evening. Rollback: `git
revert` of the payload commit and of the merge, together.

## Open Questions

None.
