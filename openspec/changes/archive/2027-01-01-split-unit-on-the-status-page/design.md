## Context

The actors are the scheduled cycle that ingests a gazette at night, the operator who reads the status page, and the person who appends to the two ledgers. The event is an ingest that parts a known unit, or joins two.
The flow is PDF → rows → cleanse → correction ledger → merge → `projects.json` and `viewer/projects.data.js` → **status page**. The identity ledger stands beside the archive, and no step of an ingest reads it.

Measured 2026-12-31 on copies: 21 different groupings in the 90 payloads in Git since 2026-10-05 hold one split of a unit that was together before (萬隆519 / 萬隆623). Against the payload of the gazette of 2026-12-23 the check names nothing. No payload gives two
uids to one project.

## Goals / Non-Goals

**Goals:** the operator sees a split or joined unit on the page of the same night, with the names that a repair needs.

**Non-Goals:** no repair, no choice between two uids, no gate.

## Decisions

**D1. The page compares, and no job records.** The answer depends on two files that exist, so it is right after an ingest by hand, a rebuild, a repair and an append too. *Alternative:* a field in the record of the cycle. It would keep
the state of one night and stay wrong after the repair.

**D2. `identity.compare()` decides.** It is the rule of the lane, so the page and the public file cannot disagree. A retired uid counts as the one that survived. A uid that stands on no project (a unit under review, or a lost approval) is no split and is not named.

**D3. Two uids in one project are named too.** That is the opposite fault, and the same call finds it.

**D4. The module is imported inside the check.** `urtpe.identity` loads `urtpe.links`, and the page keeps the network adapters out of its import. So also a fault of that import costs one line of the page and not the page.

**D5. The check never raises, and it asks nobody.** Every fault gives a state: checked, ledger damaged, or not checked. The caller of the page guards the cycle already (`_finish`); the page must also render its other parts.

**D6. A damaged ledger is a warning; a missing one is a plain line.** A damaged line stops every reader of the ledger, so a person must repair it. A worktree has no ledger, and that is normal. The line never reads as "no split".

**D7. The good state has a line of its own**, with the number of the compared projects and the time of the payload. Without it, "no warning" and "no check" look alike.

**D8. Place:** in the part of the cycle, after the line of the correction ledger, because the repair of a split starts there.

## Risks / Trade-offs

- [A split that is right: the city parts one unit into two] → the page warns until the operator writes a `split` entry. That is the decision that the identity ledger is made for.
- [The page is written while an ingest writes the payload] → the writers replace files as a whole, and an unreadable payload is "not checked".

## Migration Plan

Nothing to migrate. Rollback: `git revert`.

## Open Questions

None.
