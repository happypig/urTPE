## 1. Tests first (offline; red before any implementation)

- [x] 1.1 `tests/test_pending_dataset.py`: the row of 2026-12-29 is set aside and stands apart in the reading; a reading without such a row is unchanged; 3 rows pass and 4 refuse; no land, another district, five columns still refuse; a kept reading with a damaged `set_aside` is refused
- [x] 1.2 `tests/test_pending_daily.py`: a day with the row is good, keeps the other changes, and names the row; the next quiet day names it again and keeps no reading; a refused day names it too; a damaged number of a known case is gone; no application has the number
- [x] 1.3 `tests/test_cycle_status.py`: a good run with the row keeps its style, and the explanation names it; the text is escaped; a damaged value of the record does not break the page
- [x] 1.4 Confirm that they are red for the right reason *(2026-12-29: 22 red: the page was refused, `set_aside` did not exist)*

## 2. Implementation

- [x] 2.1 `urtpe/pending_dataset.py`: split the rows of a page, the limit, the optional key, the check of a kept reading
- [x] 2.2 `scripts/pending_applications.py`: the run record and the printed line
- [x] 2.3 `scripts/cycle_status.py`: the explanation of a run

## 3. Proof and documents

- [x] 3.1 The 12 pages of 2026-12-29 (saved, no request): the reading is used, 5 new, 15 changed, 0 gone, one row set aside; the kept reading of 2026-12-24 gives the same rows as before *(2026-12-29: exactly these numbers; the old reading, built again from its own pages, is equal)*
- [x] 3.2 `AGENTS.md`, `docs/pipeline/etl_process.md` §11.6 and `docs/etl_process.html`
- [x] 3.3 Full suite on the merged tree; `openspec validate --all --strict` *(2026-12-30: 3781 passed, 1 skipped, 2 xfailed; 42 items valid)*
- [x] 3.4 After the merge: one daily run by hand, and the status page names the row (each on the user's word) *(2026-12-30 05:58, on the user's word: one row set aside and named, 5 new, 15 changed, 0 gone, published as `e6dd100`)*
