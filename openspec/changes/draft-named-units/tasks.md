## 1. Measurement (read-only)

- [x] 1.1 List the approvals and the applications of the nine units with the result of the rule (`design.md`)

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 The filter: only the named units, a doubt with an unnamed project, an unknown project
- [x] 2.2 The applications: the entry of their own, the five for a person with their evidence, a known uid, a second run, a unit without a uid
- [x] 2.3 One application by hand: an empty reason, the unit without a uid, an application that does not fit
- [x] 2.4 Acceptance on the nine units with a temporary ledger: draft, append, status, dataset
- [x] 2.5 Confirm that 2.1 to 2.4 are red for the right reason

## 3. Domain

- [x] 3.1 `urtpe/identity.py`: the filter
- [x] 3.2 `urtpe/pending.py`: the applications of a draft

## 4. Adapter

- [x] 4.1 `scripts/identity_ledger.py`

## 5. Proof and close

- [x] 5.1 Draft the nine units, append to a temporary ledger, `status`, build the pending dataset with it
- [x] 5.2 The two drafts and the evidence in `docs/inspections/identity-draft-2026-12-24/`
- [x] 5.3 Full suite; post-ingest and both `sync_*.py --check`; nothing under `data/` or `viewer/` changed
- [x] 5.4 `AGENTS.md`, the board
- [ ] 5.5 `openspec validate --strict`; rehearse the archive on a copy
