The measurement that a POC would give is done (2026-12-23, offline, in-memory emission; `proposal.md` and
`design.md`): 7 cases have a name in the case header only, and 5 projects change.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 Fixture: 玉成166, 萬隆463, 玉成253-1 and 懷生928 with their case lists, name stores, dates, credits and implementation records, frozen from the caches of 2026-12-23 (no test pins a live count, U-D12)
- [x] 1.2 The lookup: a refused name, then an accepted name, then the header name; a blank value is not a name; a case that no store names gets no entry
- [x] 1.3 The node step: `11412011` joins 編號 90 beside `11412012`, `09210151` joins 編號 1435 beside its siblings, and neither has an orphan node
- [x] 1.4 The plan case: 萬隆463 gets 開工日期 2007/01/31 credited to `09210151`; 懷生928 keeps its dates and loses the "no plan case" notes
- [x] 1.5 The orphan branch: `10203261` and `10203262` get no ghost node on 253-1, the anchor record carries one flag for each with id and name, the cases stay in `links.taipei`, and the merged dates and their credits are equal to those before
- [x] 1.6 The fallbacks: an orphan that no store names still becomes a ghost through credited dates and through three shared dates (the existing tests stay green, or name why they change)
- [x] 1.7 The boundary: the cache file keeps its bytes and its file time, and the discovery result that the caller holds keeps its `candidate_names`
- [x] 1.8 The round trip: a second emission from the first one's output is equal and adds no second flag
- [x] 1.9 Acceptance: from the emitted project, the viewer's own code labels `11412011` in 相關連結 and shows it on 編號 90
- [x] 1.10 Confirm that 1.2 to 1.5 and 1.9 are red for the right reason

## 2. Domain: the lookup (`urtpe/links.py`, no I/O)

- [x] 2.1 One pure function returns the case names of a discovery result with the gaps filled from the header store; its docstring names M3 and this change

## 3. Adapter: the emission

- [x] 3.1 `attach_links_to_projects` calls it once per project, on a copy, before the first reader; the node step, the plan-case pick, the stage check, the orphan branch and the emitted `links.candidate_names` use the result

## 4. Re-emit (in the same sitting as the code, before 00:30, on the user's word)

- [x] 4.1 Take the lock's state and `git status` first; count the cases with a header name only again; rebuild with `python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer --links`
- [x] 4.2 Compare with the committed payload, field by field, against the prediction in `proposal.md`. Project ids, order and counts stay equal; no project date is lost or moves back *(2026-12-23: 5 projects, 24 fields, no other change; ids, order and counts equal)*
- [x] 4.3 Report the date that leaves 編號 90's own timeline, and each project whose list chip changes (possible: 萬隆463) *(核定日期 2026/02/03 leaves the timeline of 編號 90 only; 萬隆463 gains 開工日期)*
- [x] 4.4 Render the five projects with the viewer's own code

## 5. Checks

- [x] 5.1 Full suite in parallel parts, `node scripts/viewer_smoke.js`, `post_ingest_check.py --check-only`, `baseline_silent_failures.py`
- [x] 5.2 Run the sweep publisher's explained-diff guard on a rebuild after the commit (`--dry-run`): it must find nothing to refuse

## 6. Close

- [x] 6.1 Docs: `docs/pipeline/domain_model.md` if it names the sources of a case name, the test counts in `AGENTS.md`; run both `sync_*.py --check`
- [x] 6.2 Optimization board: step 5h in the status register and in the Order table, and a dated correction of M3 (two cases join a node, not two new nodes), in the same commit
- [x] 6.3 `openspec validate name-nameless-orphans --strict`; rehearse the archive on a copy of `openspec/` and compare the synced specs with `scripts/probe_spec_unprotected.py`
- [x] 6.4 Commit the code and the payload together, path by path; archive on the user's word *(the user's word of 2026-12-23 for the whole run)*
