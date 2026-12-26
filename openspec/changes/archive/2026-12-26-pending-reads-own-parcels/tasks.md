## 1. Tests first (red before any implementation)

- [x] 1.1 The fixture `application_units.json`: `section` and `first_parcel` of each approval, `anchor_recno` and `member_recnos` of each project, from the payload; nothing else in it changes; `identity_payloads.json` gets `anchor_recno` and `member_recnos` from the two commits that it was made of
- [x] 1.2 `tests/test_pending_own_parcels.py`: a unit has the list of `own_parcels_of_node`; 福和165 does not own 10-1, and 福和10-1 does; the four cases are placed in 福和10-1; a former first parcel of an earlier approval still counts, and another parcel of it does not; the counts of all approvals stay; a project without its anchor is refused
- [x] 1.3 The rows of the old tests that name 福和165 as an owner: the policy table, "two units go to a person", the draft of one named unit, the draft of all. 萬隆519 with 萬隆623 stays for a person
- [x] 1.4 Confirm that they are red for the right reason *(2026-12-25: 16 red. The four cases went to a person, and 福和165 owned 10-1)*

## 2. Domain

- [x] 2.1 `urtpe/identity.py`: `unit_of`

## 3. Proof and documents

- [x] 3.1 The real `build` on copies of the payload, the reading and the identity ledger: the code of `main` gives the live dataset; the new code moves the four cases and nothing else; `identity.draft` before and after *(2026-12-25: 18 to 14 for a person, 2,101 to 2,105 in a project; the draft 28 to 25)*
- [x] 3.2 `AGENTS.md`, the board
- [x] 3.3 Full suite; `check_board.py --check`; `openspec validate --all --strict`; a rehearsal of the archive on a copy, after `application-key` *(2026-12-25: 3,362 passed, 1 skipped, 2 xfailed, in two processes; after `application-key` the rehearsal modified 2 requirements, lost no scenario, and changed only the intended lines)*

## 4. Observed

- [x] 4.1 *(2026-12-26: built on 2026-12-25 at 22:05 with 14 for a person and 2,105 in a project; the four stand in 福和10-1, and the daily run of 03:00 was good)* After the merge, a person runs `python scripts/pending_applications.py build` in the main folder: 14 for a person on the reading of 2026-12-24 and the payload of 2026-12-17. After the ingest that joins 萬隆519 and 萬隆623 it is 12. A newer reading can differ; the four must stand in 福和10-1. Then archive, after `application-key`
