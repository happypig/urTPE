## 1. Tests first (offline; red before any implementation)

- [x] 1.1 Fixture `tests/fixtures/case_date_merge.json`: the case lists and per-case dates of 吉林898, 雙園505, 吉林508, 榮星53, 光華282, 木柵623 and 萬隆623, frozen from the caches of 2026-12-23 (no test pins a live count, U-D12)
- [x] 1.2 The rule: an older case listed last moves no date (雙園505 with `09610232` last); the newest approval wins wherever it is listed (吉林898); a running amendment's date wins (吉林508); a label that only one case holds appears; the result is equal for every order of the cases
- [x] 1.3 The comparison: `2026/9/3` against `2026/10/02` as dates; a value that is not a date never replaces a date; empty values are ignored
- [x] 1.4 The credit: an equal date credits the first case read (榮星53's 建照); the existing tests of `merge_stage_milestones` in `tests/test_links.py` stay green or name why they change
- [x] 1.5 The refresh: an appended older case moves no date; a withdrawn label leaves; a case re-dated to an earlier day is followed (光華282 shape, both directions)
- [x] 1.6 The emission from a cache written under the old rule: the project card, a node without dates of its own and the orphan node's credited labels use the latest date; the cache file keeps its bytes and its file time; a rejected id left in the per-case dates does not count
- [x] 1.7 The round trip: emit, load, emit again, with and without the caches, gives equal dates and sources; 開工 and 使照 survive; a legacy project without per-case dates keeps its dates
- [x] 1.8 `search_unit_parcels.py` and first discovery: joining an older case moves no date *(2026-12-23: the first-discovery test was written after the code; it fails with the old rule put back)*
- [x] 1.9 Confirm that the new tests are red for the right reason

## 2. Domain: the rule (`urtpe/links.py`, no I/O)

- [x] 2.1 `merge_stage_milestones` keeps the later date and the first holder's credit; its docstring names D4a and this change
- [x] 2.2 One pure function returns (dates, credit) for a case list and its per-case dates, with the recorded credit as an optional input (design D4)

## 3. Adapters: the emission

- [x] 3.1 `attach_links_to_projects` computes the pair once per project and uses it for the project links, the node fallback, the orphan gate and the orphan labels; it replaces the equal-value credit block of D4a, and the implementation dates still go on top *(added 2026-12-23: the twin rule built its dates from a set, so each rebuild wrote 玉成166's `11412011` in another order; it now follows the case's own order, red test first)*
- [x] 3.2 A label that no case holds keeps its emitted value (design D5)
- [x] 3.3 Correct the comments that say last-write-wins (`DiscoveryResult.milestones_source`, the node block)

## 4. Re-emit (in the same sitting as the code, before 00:30, on the user's word)

- [x] 4.1 Take the lock's state and `git status` first; rebuild with `python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer --links`
- [x] 4.2 Compare with the committed payload, field by field. Permitted: the four fields of the proposal. Report the drift repair (76 dates in 9 projects) apart from the rule's effect (586 in 116), and any difference from the prediction (610 in 119) *(2026-12-23: 610 values in 119 projects, sources 684 in 128, 50 new; equal to the prediction)*
- [x] 4.3 Check: no date lost, none moved back, the orphan sets, the review flags and the record and project counts unchanged; the gazette test gives 649 / 5 / 13 *(0 lost, 0 back; 649 / 5 / 13, and 14 without an approval date)*
- [x] 4.4 List the projects whose list chip or dashboard review time changes (expected: 木柵623, 玉成253-1)
- [x] 4.5 Read ten changed cards in the viewer against the city's own case pages *(2026-12-23: ten changed dates of ten projects read on the city platform, all equal; all 119 changed cards rendered with the viewer's own function, all 610 dates shown)*

## 5. Checks

- [x] 5.1 Full suite in parallel parts, `node scripts/viewer_smoke.js`, `post_ingest_check.py --check-only`, `baseline_silent_failures.py` *(2026-12-23: 2,160 passed, 1 skipped, 4 xfailed; the others clean)*
- [x] 5.2 Run the sweep publisher's explained-diff guard on a rebuild after the commit (`--dry-run`): it must find nothing to refuse *(2026-12-23, after `7a48815`: the rebuild changed no file, and the guard passed)*

## 6. Close

- [x] 6.1 Docs: `docs/pipeline/domain_model.md` (the merge rule), `docs/viewer/sorting_connecting_rules.md`, item 2 of `docs/portals/facts_2_portals.md` §12, test counts in `AGENTS.md`; run both `sync_*.py --check`
- [x] 6.2 `refresh-searches-every-parcel`: correct the reason it gives for the default of 0 (its `cache-freshness` delta, design D3 and first risk). The number itself changes on the word for step 5f
- [x] 6.3 Optimization board: step 5e in the status register and in the Order table, in the same commit
- [x] 6.4 `openspec validate keep-latest-case-date --strict`; rehearse the archive on a copy of `openspec/`
- [x] 6.5 Commit the code and the payload together, path by path; archive on the user's word *(2026-12-23: code and payload in `7a48815`; the user gave the word for the archive the same day)*
