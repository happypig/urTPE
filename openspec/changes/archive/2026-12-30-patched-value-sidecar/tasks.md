## 1. Measurement (read-only)

- [x] 1.1 The ledger entries by kind, the `auto_fixes` and `recovery` nodes, and the records with a shared key (`design.md`)
- [x] 1.2 The cells that the reader completes from another gazette, on copies of the archived PDFs (`design.md`, D8)
- [x] 1.3 Ingest the 2026-12-17 gazette with the unchanged code into a scratch tree, as the reference for 5.1

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 The cleanser: each of the five fixes, the fix that changes two fields, the note that changes nothing, a flag alone
- [x] 2.2 The ledger: a correction, the date and its key, a value that is already there, a confirmation, the 案名, a fix and a correction on one field
- [x] 2.3 The recovery: a completed list, a kept fragment, an empty date cell; the `recovery` field of the node stays as it was
- [x] 2.4 The file: the key of a node, a shared key, no 編號, an original that is not recorded, no patch at all
- [x] 2.5 Acceptance through the CLI: an ingest writes it and `--no-tsv` too; `--from-js` keeps it and makes none; exit 2 keeps it; git ignores it and no publisher owns it
- [x] 2.6 Confirm that 2.1 to 2.5 are red for the right reason

## 3. Domain

- [x] 3.1 `urtpe/models.py`: `Patch`, and the list on both records
- [x] 3.2 `urtpe/cleanse.py`, `urtpe/ledger.py`, `urtpe/recovery_pass.py`, `urtpe/extract.py`: record each change
- [x] 3.3 `urtpe/patched_values.py`: the document

## 4. Adapter

- [x] 4.1 `urtpe/cli.py`: write it in the PDF branch, with the emission

## 5. Proof and close

- [x] 5.1 Ingest the 2026-12-17 gazette again in a scratch tree: `projects.json`, the TSVs and the report as in 1.3; the entries counted and explained; each last `new` is the emitted value
- [x] 5.2 The same comparison on the 2026-11-25 gazette, which has cut rows
- [x] 5.3 Full suite; both `sync_*.py --check`
- [x] 5.4 `docs/pipeline/etl_process.md` and `docs/etl_process.html` (both languages), `AGENTS.md`, the board
- [x] 5.5 `openspec validate --strict`; rehearse the archive on a copy

## 6. The fourth source (the user's word of 2026-12-24)

- [x] 6.1 Tests first: a cell completed from another gazette, a completion followed by a recovery, an ingest through the CLI, the sources that the file names; confirm that they are red
- [x] 6.2 `urtpe/extract.py` records the cut text; `urtpe/recovery_pass.py` keeps it; `urtpe/patched_values.py` names the source
- [x] 6.3 Ingest both gazettes again: the outputs as in 1.3; the 18 cells of 2026-11-25 compared with the cells that the PDF prints
- [x] 6.4 The specs, the documents, the board; full suite; `openspec validate --strict`; rehearse the archive on a copy

## 7. Observation

- [x] 7.1 After the first cycle with a new gazette: `data/patched_values.json` is in the live tree, its `generated_at` is the one of the payload, and its entries are explained. Then archive *(observed 2026-12-30: `generated_at` is the one of the payload; 19 entries, 13 of `auto_fix` and 6 of the ledger, the same fields as the trial ingest of 2026-12-29 gave)*
