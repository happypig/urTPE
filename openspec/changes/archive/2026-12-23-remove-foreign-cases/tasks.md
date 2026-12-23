The measurement that a POC would give is done (2026-12-23, offline, over all 681 projects): the rule selects 9
of 12 double holdings, in two projects, and keeps the other 3.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 Fixture: the two holders, their three owners and the 萬隆 623/519 pair, frozen from the caches of 2026-12-23, with the city's answers for `10405042` and `10405044`
- [x] 1.2 The rule: exactly the nine; the three of 萬隆623 stay; no name, no parcel list or no fitting owner decides nothing
- [x] 1.3 The removal: every layer of the case goes, the record names case and owner, the merged dates are derived again, the owner's cache and the file times do not change
- [x] 1.4 The record holds at each join site: first-parcel search, first discovery with `--fresh`, fast-track list, national page, sibling walk, offer step, aliased cache directory
- [x] 1.5 The record is lifted when the name fits
- [x] 1.6 The refresh command: a new foreign case leaves in the same run; more than ten are reported and stay
- [x] 1.7 The admission of a named case: joins with every layer; refused when held elsewhere, when the header names no case or another unit, or when it is recorded as foreign
- [x] 1.8 The emission: no foreign date, card or flag is left on either project; the record is in the payload and survives a second emission
- [x] 1.9 Confirm that 1.2 to 1.8 are red for the right reason

## 2. Domain (`urtpe/links.py`, no I/O)

- [x] 2.1 The rule over caches already read, and the drop of one case from every layer
- [x] 2.2 The record, its filter and its lift

## 3. Adapters

- [x] 3.1 The join sites; the pass that reads and writes the caches; the refresh command
- [x] 3.2 `scripts/remove_foreign_cases.py`; the named case in `scripts/admit_unit_cases.py`
- [x] 3.3 The emission: `links.foreign_cases`, and an orphan flag that no longer holds

## 4. Data (one sitting with the code)

- [x] 4.1 Remove the nine, admit the two, rebuild; compare field by field: two projects change and no other
- [x] 4.2 Live, on a copy of the caches: the first-parcel search for 大龍265-7 adds none of the six and keeps the five

## 5. Checks and close

- [x] 5.1 Full suite, smoke, `post_ingest_check.py --check-only`, `baseline_silent_failures.py`, the sweep guard's dry run
- [x] 5.2 Docs: the script table in `docs/pipeline/etl_process.md`, `AGENTS.md`, `docs/portals/urotpe_api.md`; the board (step 5j, F8-C)
- [x] 5.3 `openspec validate --strict`; rehearse the archive on a copy; commit path by path; archive
