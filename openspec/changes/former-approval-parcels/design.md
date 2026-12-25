## Context

`own_parcels` is the list that the search guard, the refresh gate, the offer step, the orphan place, the removal and the
additional searches read. It holds the parcels of the latest approval's 地號 cell and the 原 parcels of the latest 案名
(`former-parcels-are-own`). The city names a case by the first parcel of the unit at that time, and never renames it.

**Actors and events.** *The gazette* prints a new approval of a merged unit under a new first parcel. *The emission* writes
the list from the payload. *The refresh* and *the commands* get it from `anchor_search_key`. *The gate* decides with it.

**Boundary.** One pure function builds the list. The two adapters give it the approvals: the records of a `Project`, and the
nodes of an emitted project.

## Decisions

**D1. The first parcel only.** A case is named by the unit's first parcel, so this is the only parcel of an old approval that a
name can carry as evidence of identity. *Rejected:* all parcels of all approvals. A renewal unit changes its border, and a parcel
that left it can be the first parcel of a neighbour today: 福和165 had 10-1 in 2007, and both units have had 26 parcels.
*Rejected:* all parcels for the gate only (the board's fallback). The gate accepts the same four cases.

**D2. The approval's own 地號 cell must hold it.** The 案名 and the cell are two statements of one row. When they disagree, one is
wrong, and a wrong parcel is one more way to let in a neighbour (385 of 木柵389). The row then adds nothing.

**D3. The unit's own section only**, as for the 原 parcels. A parcel number names a place only together with its section.

**D4. The 原 parcels of earlier names stay out.** Three units had one (中南105: 90, 南港566: 391, 懷生931: 861). No name of the 4,581
starts to pass with them, and each is one more search. A later change can add them when a case needs it.

**D5. Last in the list, sorted.** After the cell and the 原 parcels. The order of the records differs between a PDF run and a
`--from-js` run, so the parcels are sorted, and the two runs write the same list.

**D6. Approvals only.** The adapter reads the nodes that `member_recnos` names. A node made from a city case is no approval; a
wrongly held case would then add its own parcel and prove itself.

## Risks / Trade-offs

- [An earlier approval is in the wrong family] → its first parcel becomes the unit's own. The merge already treats it as the
  same unit, and the count rule still guards the name.
- [A neighbour starts at a parcel that was this unit's first one] → not seen in 681 projects. The count must fit too.

## Migration Plan

1. Code, then one rebuild: the emission writes the list of 犁和102 and keeps the time of the file. No payload value changes.
2. The next refresh of 犁和102 lifts the record of `09608220`. Do not clear it by hand. The nightly refresh takes only projects with
   a case that awaits an approval, and 犁和102 has none, so this needs a full refresh or `refresh_project` by hand under the lock.
   Replayed offline with the stored national page: the record goes, the page confirms the case, a second run changes nothing, and
   after a rebuild the payload differs in this project only.

Rollback: `git revert`. The next emission writes the shorter list again.
