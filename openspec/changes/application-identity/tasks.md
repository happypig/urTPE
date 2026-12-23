## 1. Measurement (read-only)

- [x] 1.1 Read the 12 district pages once and compare three keys over every row (2026-12-23, `design.md`)
- [x] 1.2 Compare the conflicting names with the case names that the payload holds

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 A fixture of real rows: the eight rows of the four conflicts, one name under two ids
- [x] 2.2 The key: two cases of one id, one case of two ids, A基地 and B基地, white space, a changed status
- [x] 2.3 The flag on both sides; the exact held id; no id for a similar name; no flag after a correction
- [x] 2.4 The ledger member: several applications on one unit, the other side of a conflict, a form that is not normal, the file round trip
- [x] 2.5 A lost application with the new name beside it; the approval report ignores applications
- [x] 2.6 Confirm that 2.1 to 2.5 are red for the right reason

## 3. Domain

- [x] 3.1 `urtpe/identity.py`: the application as a member
- [x] 3.2 `urtpe/applications.py`: the row, the application, the flag, the lost ones

## 4. Checks and close

- [x] 4.1 Run the module on the 3,670 rows of 1.1: 3,670 applications, eight flagged, two with another held id (`11510011`, `11510015`)
- [x] 4.2 Full suite; both `sync_*.py --check`; nothing under `data/` or `viewer/` changed
- [x] 4.3 `docs/portals/urotpe_district_pages.md`, `AGENTS.md`, the board
- [x] 4.4 `openspec validate --strict`; rehearse the archive on a copy
