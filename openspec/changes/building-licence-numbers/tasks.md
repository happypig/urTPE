## 0. Before the code starts

- [x] 0.1 The user decided the three questions of the design (2026-12-30): the lost letter is read, all licences are given, a replaced one stands in `replaces` only
- [x] 0.2 `permit-files-renewed` (8n) and `permit-section-names` (8u) are on `main`; take `main` *(2026-12-31, `1aa985f`; the numbers of the design measured again: no difference in 681 projects)*
- [x] 0.3 The user's word to build *(2026-12-31: on this local branch only; no download, no live run, no merge, no push)*

## 1. Tests first (red before any implementation)

Domain, no I/O (`tests/test_building_licences.py`), with the real texts of the files:

- [x] 1.1 Reading as a stream: a good file; a document that breaks off; an error page; a file without a licence; the fields that are kept
- [x] 1.2 Through the use permit: one, several, one that the licence files do not hold
- [x] 1.3 Through the parcels: half and less than half; before the first approval; 增建; a full parcel number; the section names of 8u
- [x] 1.4 Several buildings: 吉林508, 榮星53, 圓環103-2 (four); the order of the days; no portal date takes part (another date of the city gives the same list)
- [x] 1.5 Replaced: 正義187 (two pairs), 奇岩13; two of one day; the older one with a use permit; parcels that differ by one
- [x] 1.6 The lost letter: 犁和89 and 犁和102; another district; another name with `？`
- [x] 1.7 A unit that a gazette splits keeps the licence in both halves

The emission (`tests/test_building_licences.py`):

- [x] 1.8 The field is assigned, replaced and removed on `--from-js`; an absent or damaged file, also one of the use permits, keeps it, warns once and sends no request
- [x] 1.9 The guard of the sweep refuses a changed licence. *(`urtpe/nightly.py` is not on `main`, so the test of its rule is part of 3.3)*

The files, the cycle and the page:

- [x] 1.10 The renewal of the pair: each word; the change of the year; one pair does not touch the other; `--files` with both names; a call without it does what it does today; the day of the newest entry in a good result
- [x] 1.11 The step in the cycle: its place, its limit, its field in the record; each result publishes the gazette; not on a quiet night, in a dry run, or on a resume at the rebuild or later
- [x] 1.12 The row and the warning on the status page, for both pairs: a dataset that is not updated any more, the `refused` weeks after New Year, an old record
- [x] 1.13 Confirm that 1.1 to 1.12 are red for the right reason *(`77c57f6`; with the code, 28 guards were broken on purpose: 24 turned a test red, three tests were made sharper, and one useless guard was removed)*

## 2. Domain

- [x] 2.1 `urtpe/building_licences.py` (new): the licence record and the reader as a stream; the choice, the replaced licence, the lost letter
- [x] 2.2 `urtpe/permit_sources.py`: the renewal for a named pair
- [x] 2.3 `urtpe/cycle.py`: the step and the field of the record

## 3. Adapters

- [x] 3.1 `urtpe/links.py`: the field, assigned after the permits of all projects are chosen
- [x] 3.2 `scripts/renew_permit_files.py`, `scripts/run_cycle.py`, `scripts/cycle_status.py`
- [x] 3.3 The list of the nightly refresh: `licences` in `CITY_LINKS` of `urtpe/nightly.py`, with a test that its rule accepts it for an asked project and refuses it for another one. That file is not on `main` yet; the change that arrives second does it (its own test is red until then) *(2026-12-31: step 8 came to `main` with `licences` in `CITY_LINKS`, and its two tests pass)*

## 4. Proof on copies, network off

- [x] 4.1 The rebuild with the two files: `links.licences` is the only difference; count the projects again on the payload of that day (2026-12-30: 545, of them 537 with a date at the city) and look at each one without a number *(545 and 537 again on `276bbf5`; no project with a date is without a number)*
- [x] 4.2 The rebuild without the files gives the published payload byte for byte
- [x] 4.3 The licences of the 335 projects whose use permit names one: the parcels alone find the same number, or say why not *(329 of 335; the design names the reason of the other six)*
- [x] 4.4 Time and highest memory of a rebuild, before and after
- [x] 4.5 The pages and the dashboard show no difference
- [x] 4.6 The standing checks and the tests that read the payload, on a clone that holds the new payload: in a gazette night they run after the rebuild

## 5. Documents and checks

- [x] 5.1 `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW), `AGENTS.md`, `docs/portals/facts_2_portals.md` (the two datasets)
- [x] 5.2 The related tests; both `sync_*.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy; then the full suite, one turn for all sessions *(2026-12-31, `75cdbc4`: 4,368 passed, 1 skipped, 2 xfailed of 4,371. A rebuild with one new national link on a copy: the guard of the sweep accepts it; the same rebuild against a payload without the field gives 1,090 violations, so the sitting must publish)*

## 6. Release (the user's word)

- [x] 6.1 In one sitting: merge, the first files, rebuild, the check of 4.1 on the live payload, publication *(2026-12-31, `3c63cce`: the two files of 2026-12-30 by copy, no request; 545 projects with 569 licences, and beside `rewards_by_case` of step 29 no other difference. A trial ingest of the PDF on a copy gives the same projects)*
- [ ] 6.2 The next gazette night is observed: the word in the record and the row on the page
- [ ] 6.3 Archive, after `permit-files-renewed` and `permit-section-names`
