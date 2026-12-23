## 1. Measurement (offline, read-only)

- [x] 1.1 Compare three keys of an approval over the payloads of five gazettes: missing, on two projects, lost (2026-12-23, `design.md`)
- [x] 1.2 Count the records that the evidence rule of O-D2 decides (1,422 of 1,457)

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 `tests/conftest.py` points the identity ledger at the session folder and the isolation check covers it
- [x] 2.2 Entries and replay: assign, join, merge, split, withdraw, supersede in place; each refusal of the spec
- [x] 2.3 The file: append as a whole or not at all, a line that cannot be read, no file, no folder made by a read
- [x] 2.4 The key: a cut cell printed in full, a shifted 編號, a 案名 without a land core
- [x] 2.5 The report: one uid, further approvals, none, two uids, a uid on two projects, a lost approval
- [x] 2.6 The draft: fits one project, fits two, own parcel only, a lost key near a project without a uid
- [x] 2.7 Acceptance: assign over a frozen older payload, resolve over a newer one, and the uid survives a moved `project_id`
- [x] 2.8 The command: the draft writes nothing to the ledger; the append needs an author and a reason
- [x] 2.9 Confirm that 2.1 to 2.8 are red for the right reason

## 3. Domain (`urtpe/identity.py`)

- [x] 3.1 The key, the entry and the replay
- [x] 3.2 The report and the draft

## 4. Adapter

- [x] 4.1 The ledger file (read, append)
- [x] 4.2 `scripts/identity_ledger.py`: `status`, `draft`, `append`

## 5. Checks and close

- [x] 5.1 Run `status` and `draft` read-only on the current payload with a temporary ledger; compare with 1.2
- [x] 5.2 Full suite against the baseline; both `sync_*.py --check`; nothing under `data/` or `viewer/` changed
- [x] 5.3 `AGENTS.md`, the board (register and Order table)
- [x] 5.4 `openspec validate --strict`; rehearse the archive on a copy
