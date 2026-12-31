"The operator" marks a task that needs the operator's word on that day. No test reaches the network and none counts live data (U-D12).

## 1. Proof and tests first (red before 2)

- [x] 1.1 The proof of the writer: logs, backups, code (design, "The proof")
- [ ] 1.2 `tests/test_rejected_case_data.py`: the run that rejects leaves no layer, the record and the name stay, the offer still gets the name
- [ ] 1.3 The same file: a rejected case with old dates is not asked; the 168 list, the title search, the parcel search and a former folder do not bring it back; the re-decision can still lift a record from the held name
- [ ] 1.4 The same file: the leftovers (found, look, removal, second run, limit, file time, backup, no record, a case without a record), and the output of the three commands
- [ ] 1.5 The same file: what the nightly rule accepts and refuses (D7)
- [ ] 1.6 `tests/test_post_ingest_check.py`: a finding for each field, a clean payload, and an exit code that does not change
- [ ] 1.7 The status page: a warning, a clean payload, no payload, markup; and `find_new_cases.py` removes leftovers when the city stalls and for a new project

## 2. Rule

- [ ] 2.1 `urtpe/links.py`: `_drop_case(keep_name)`, the set of D1, the check, the loops of the refresh, the entry points
- [ ] 2.2 `urtpe/links.py`: `leftover_data()` and `remove_foreign_cases()`; `urtpe/emission.py`: `foreign_values()`

## 3. Adapters and documents

- [ ] 3.1 `scripts/remove_foreign_cases.py`, `scripts/refresh_awaiting_caches.py`, `scripts/find_new_cases.py`, `scripts/post_ingest_check.py`, `scripts/cycle_status.py`
- [ ] 3.2 `docs/pipeline/etl_process.md`, `docs/etl_process.html` (English and zh_TW), `AGENTS.md`, the board row 8y

## 4. Check

- [ ] 4.1 Rehearsal on a copy: a rebuild with the new code gives the live payload; after the repair only the six projects differ, and each difference is named
- [ ] 4.2 Full suite in its turn, `openspec validate`, a rehearsal of the archive on a copy

## 5. Release

- [ ] 5.1 The operator: merge
- [ ] 5.2 The operator: the data step, rebuild and publication in one sitting
- [ ] 5.3 The operator: archive
