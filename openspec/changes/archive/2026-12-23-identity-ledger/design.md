## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` and the
viewer. This change reads the end of that flow and changes no step of it. The actors are the city, which prints the gazette; the
merge, which forms the families; and a person, who is the only writer of the ledger. The events are a new gazette (a family gains
an approval, or its slug moves), a family that splits or joins, and a decision by a person.

**The measurement (2026-12-23, offline, the payloads of five commits from the 2026-10-15 to the 2026-12-17 gazette).**

| Key of an approval | No value | On two projects | Keys lost, 2026-11-25 → now | Families with no key left |
|---|---:|---:|---:|---:|
| 地號 cell + date (the correction ledger's key) | 0 | 0 | 10 | 3 |
| land core of the 案名 + date | 10 | 0 | 0 | 0 |
| key of the release-diff report (`_name_core`) + date | 55 | 2 | 0 | 0 |

Between the 2026-10-15 gazette and now the land-core key lost one record, 德惠813-1, whose date the correction ledger moved from
2017 to 2018. Its family keeps its other records. The cell key lost the family of 萬隆519 in the same way as "Ledger entry 3" of
the board: the city printed a cut cell in full.

The evidence rule of O-D2 over the 1,457 records of the payload: 1,422 fit their own project by land core and no other project;
35 do not (10 fit a second project too, 10 have no land core, 11 fit by an own parcel only, 4 are refused).

## Goals / Non-Goals

**Goals:** an identity that survives a moved slug; a wrong entry that can be undone; no silent guess.

**Non-Goals:** no change to the merge. The ledger records identity; `confirm_merge` of the correction ledger still decides what the
merge joins.

## Decisions

**D1. The key is the land core of the 案名 plus the approval date.** When the 案名 has no land core, the normalized 地號 cell takes its
place, marked as a cell. *Alternative:* the correction ledger's key. Rejected by the measurement. O-D1 says "land core and date",
and this is the literal form of it. The date is the emitted one, after the correction ledger, because that is what the payload holds.
A later date correction makes one key match nothing; the report names it and a person supersedes the entry.

**D2. The uid is random (`u-` and ten hex digits), not a counter and not a slug.** Two drafts made at the same time by a counter
would name two units with one uid, and the second append would join them silently. A slug in the uid would read as a claim about the land.

**D3. A new unit must say so.** An assign entry with an unknown uid is refused unless it carries `new_unit`. A typing error in a
hand-written uid is then an error and not a new unit.

**D4. The state is a replay.** The entries are replayed in file order into two maps: approval → uid, and retired uid → surviving uid.
An entry that supersedes another takes its place in the order, so a corrected first assignment does not break the entries that
follow it. *Alternative:* the correction ledger supersedes by the text of an entry; here each entry has an id, because two entries can
read the same.

**D5. An append replays the whole ledger with the new entries first, and refuses all of them on any problem.** A ledger that is on
disk is therefore always readable. A line that cannot be read stops the reader and is named. The correction ledger skips such a
line; here a skipped line would make an assigned unit look new, and a second uid would be made for it.

**D6. The report never resolves a disagreement.** Two uids in one project, or one uid on two projects, is a finding. The merge or the
ledger is wrong, and only a person knows which. 萬隆519 and 萬隆623 show that the merge can part one unit between two gazettes.

**D7. The draft withholds a new uid near a lost key.** When an entry matches no record, and a project with no uid has a record of the
same section with the same date, or of the same land core, the project is probably that unit under a changed key. It goes to the
person with the uid named.

**D8. Rule-made and hand-made entries differ in the file.** `evidence` is `land_core` or `manual`. A draft of a review record has an empty
`why`, and the append refuses an empty `why` or `by`.

**D9. Pure logic in `urtpe/identity.py`, the file in `urtpe/identity_store.py`, the command in `scripts/identity_ledger.py`.** The file lives beside the
correction ledger (`identities.jsonl`), with `URTPE_IDENTITY_LEDGER` as the override. Reading creates neither the file nor its folder:
from a worktree the default path is the live folder too.

## Risks / Trade-offs

- [Two records of one project share a key (two pairs today)] → they get the same uid, which is right. A key on two projects is
  reported and never drafted.
- [Two persons append at the same time] → each append reads the file again just before it writes; a remaining clash is a
  replay problem that the next read names.
- [A change of the land-core parser moves keys] → the entries match nothing and the report says so. A test freezes keys of an older payload.

## Migration Plan

Nothing to migrate. Rollback: `git revert`; a ledger file made in between stays valid data and nothing reads it.
