The measurement that a POC would give is done (2026-12-25, offline, 681 projects, 4,581 names). The table is in `proposal.md`.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 Fixture: the approvals of 犁和102, 福和165 and 木柵389, and the cache of 犁和102, frozen from the copy of 2026-12-24
- [x] 1.2 The list: 165 is added last; 10-1 is not; the misprint 385 is not; another section, a node that is no approval and a second mention add nothing; the order of the records does not matter
- [x] 1.3 Every builder gives the same list: the record builder, the search key, the backfill
- [x] 1.4 The rules: `09608220` passes in the gate and the search guard, a foreign count does not, and the four cases of 福和10-1 stay refused for 福和165
- [x] 1.5 The refresh of 犁和102, offline: the record is lifted, the case and its dates stay
- [x] 1.6 Confirm that 1.2 to 1.5 are red for the right reason

## 2. Domain (`urtpe/links.py`, no I/O)

- [x] 2.1 `own_parcel_list` takes the approvals of the unit

## 3. Adapters and documents

- [x] 3.1 `own_parcels_of` (discovery and emission), `anchor_search_key`, `backfill_own_parcels.py`
- [x] 3.2 The board. No other document defines the list (`etl_process.md`, `etl_process.html` and `AGENTS.md` checked)

## 4. Checks

- [x] 4.1 Rehearsal on a scratch clone, offline: the rebuild changes one cache list (犁和102), and no payload value *(one clone, offline, against the committed payload and the copy of the caches: one list changes, 102, 159, 161 and now 165; no payload value and no tracked file)*
- [x] 4.2 Full suite, `openspec validate --strict`, the archive on a copy, the board *(on `5a8f071`: 3,150 passed, 1 skipped, 2 xfailed; 2 requirements modified, 4 scenarios new, none lost; both archive orders with `guard-compares-section` give the same specs)*

## 5. Data and close (each on the user's word; the live data after step 8c)

- [x] 5.1 Merge, then one rebuild of the live data *(2026-12-25: one cache list changed, the payload is equal byte for byte, the time of the file is kept)*
- [x] 5.2 A refresh of 犁和102 lifts the record of `09608220` *(2026-12-25 13:46, by hand from both portals: lifted, the national page confirms the case, no case added under parcel 165; the rebuild changes 犁和102 only)*
