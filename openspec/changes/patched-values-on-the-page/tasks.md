Part 1 goes to `main` alone. Part 2 starts after board step 29. The test-first gate holds for each part: every test task of a part is checked before the first implementation task of that part.
"The operator" marks a task that needs the operator's word on that day. No test counts live data (U-D12), and no test reads the published file of the live tree (`design.md`, D4).

## 1. Measurement (read-only)

- [x] 1.1 The live sidecar against the published payload: the generation time, the entries that find one approval, the names that are not unique (`design.md`, "Measured on 2026-12-29")
- [x] 1.2 Which specs, lists and documents name the emission paths, and which open changes modify the same requirement

## 2. Part 1, tests first (offline; red before 3)

- [x] 2.1 Domain: the entry of the page for each source, no note of the ledger, no `stage_index`, two patches on one field, an original that is not recorded, no patch at all
- [x] 2.2 Acceptance through the CLI: an ingest writes the file with `--viewer` and into the sibling viewer; it has the generation time of the payload; `--from-js` keeps it and makes none; exit 2 keeps it; the payload of the viewer is still the one of `projects.json`
- [x] 2.3 Adapter: the command gives the same bytes as the ingest; it refuses a missing sidecar, a damaged one, another generation time and a held lock, and writes nothing then
- [x] 2.4 Adapter: the emission publisher commits the file with the payload; the cycle watches it; the sweep mode refuses a changed one; `viewer/deploy.json` names it
- [x] 2.5 Confirm that 2.1 to 2.4 are red for the right reason

## 3. Part 1, implementation

- [x] 3.1 Domain: `urtpe/patched_values.py`, the document for the page
- [x] 3.2 Adapters: `urtpe/viewer.py` writes it, `urtpe/cli.py` calls it in both places, `scripts/write_patched_values_js.py`
- [x] 3.3 The lists: `scripts/publish_emission.py`, `urtpe/cycle.py`, `viewer/deploy.json`
- [x] 3.4 The first file, from a copy of the live sidecar; each entry finds one approval of the committed payload, and its last new value stands there (2026-12-29: 17 entries of the 19 of the record, all 17 fit, on 17 approvals of 12 projects; the other 2 are `stage_index`)
- [x] 3.5 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html` (both languages), in the same commit
- [x] 3.6 Full suite, the smoke check, both `sync_*.py --check`, `openspec validate --strict`; the board through the session that holds it. 2026-12-29: 3,781 passed, 1 failed, because the copy of the link cache was older than the payload (萬隆623; the live cache agrees). Tick this after a clean run. *(2026-12-30, on the merged tree `b8e0799` with a new copy of the cache: 3,916 passed, 1 skipped, 2 xfailed; the smoke check and the other checks passed)*
- [x] 3.7 The operator: merge part 1. Before it: a new copy of the link cache, and a clean full suite of the merged tree. If the payload has another `generated_at` than the file (a new gazette, or an ingest by hand), make the file again and commit it. *(2026-12-30, the operator's word of that day. The file was made again after the gazette of 2026-12-23 (`cd3c6f5`): 17 entries, all 17 fit, the entries of the file before)*
- [ ] 3.8 Observe the first cycle with a new gazette: the file is in the commit of the emission, with the generation time of the payload; `scripts/check_deploy.py` reports it fresh

## 4. Part 2, tests first (offline; only after step 29; red before 5)

- [x] 4.1 The three conditions of D5, each one broken alone; a missing file and a damaged file leave the page as it is
- [x] 4.2 The words for each source and for an original that is not recorded; the two sources without a live entry from test data; mouse, keyboard and tap
- [x] 4.3 The version of the file in `index.html` follows its content, not the line endings; a reference without a version is reported; a new gazette leaves the version of the scripts alone
- [x] 4.4 Confirm that 4.1 to 4.3 are red for the right reason *(2026-12-31: 21 of 38 red; the others hold what must not change)*

## 5. Part 2, implementation

- [x] 5.1 The page and its styles; `urtpe/viewer.py` stamps the version; `python -m urtpe.viewer`
- [x] 5.2 Documents and board; full suite; look at the page in a browser, wide and narrow *(2026-12-31: seen in Chrome at 1,488 and 390 pixels; 17 marks for the 17 entries, with and without the applications. Open: the full suite, the board)* *(2026-12-31, on the joined tree of 20b, 8w and 8t with `main` 718235f (`ae93d25`): 4,834 passed, 1 skipped, 2 xfailed of 4,837)*
- [x] 5.3 The operator: merge part 2, then `scripts/check_deploy.py`

## 6. Close

- [ ] 6.1 Rehearse the archive on a copy. Archive `patched-value-sidecar` and `find-new-cases` first (`proposal.md`, Modified Capabilities) *(both are archived since 2026-12-30)*
