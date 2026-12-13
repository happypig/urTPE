## 1. Tests first: the live-payload tests stop pinning counts (`tests/`, real tree)

These change what existing tests assert. Each new assertion is measured on the payload before (`6a67faf~1`) and after (`6a67faf`) the 23-link event: it must hold on both without any number changing. Tests that pass at once do so by design; the two mutation tests are the ones that must be seen to fail first.

- [x] 1.1 `tests/test_national_badge.py`: move the rule into a helper that returns the set of badged nodes; assert the payload's `national_badges` set equals the recomputed narrowed-rule set, and remove the `today` and `new` count pins
- [x] 1.2 A mutation test: remove one `national_badges` from a copy of the payload, and add one, and assert the differential check fails each time (the check can fail)
- [x] 1.3 Every node that carries `national_badges` belongs to a project with `links.twur`
- [x] 1.4 `tests/test_joined_node_callouts.py`: the three exact pins become floors at the first documented values (joined 30, area pairs 28, by-case nodes 30), with the history of the exact values kept in the comment
- [x] 1.5 `tests/test_viewer_labels.py`: the sibling-group pin becomes `groups >= 1` (its stated purpose); the unanchored-entry exact pin and its test are removed (no independent oracle; the viewer behaviour keeps its own tests in the file)
- [x] 1.6 `tests/test_section8_anchor_parcel_drift.py`: the `(7, 7)` count pin is removed; the four named returned ids stay absent from every rejected set (kept). A tried invariant, "a rejected id is never held by its project", failed on the live payload (09608220 is rejected and held on purpose) and is not adopted
- [x] 1.7 Run groups 1.1 to 1.6 against the payload at `6a67faf~1` and at `6a67faf`: every assertion passes on both, with no number edited (2026-11-29: 114 passed on `6a67faf~1`, on `6a67faf`, and on the payloads before and after the 2026-11-19 gazette emission, `f65e8eb~1` and `f65e8eb`)
- [x] 1.8 Run the two mutation tests before the helper exists and confirm they fail for the stated reason (2026-11-29: all three new badge tests fail with `NameError: name '_live' is not defined` against the previous test file)

## 2. Tests first: the explained-diff guard (`tests/test_publish_emission.py`, scratch clone)

Same sandbox as A5 and A9: a real temporary repository with a bare remote, `ROOT` pointed at it. The fixture payload gains projects with `nodes`, `links.twur`, `links.milestones_national`, `links.twur_name` and `national_badges`.

- [x] 2.1 A night that only links projects passes: 23 projects gain the three link fields and a node badge, in both payload files, and it publishes (exit 0)
- [x] 2.2 A changed project order, a changed `published_date`, a changed top-level `source` or `schema_version` each exit 2 with nothing committed
- [x] 2.3 A changed project that gained no link (only badges differ) exits 2 and names the project
- [x] 2.4 A lost link exits 2 and names the project
- [x] 2.5 A field outside the four (`implementation`, `rewards`, `member_recnos`) in a gained project exits 2 and names the project and the field
- [x] 2.6 A changed node order, a different node count, or a changed node `links` field exits 2 and names the project
- [x] 2.7 Another owned path that changed (`viewer/index.html`) exits 2 and names the path; the code-clean and staged-foreign-file behaviours of A9 are unchanged
- [x] 2.8 The same rules apply to `data/projects.json`: a violation only in that file exits 2 and names it
- [x] 2.9 A different `counts` with an explained change still publishes (the A9 scenario stays true), and `generated_at` may differ
- [x] 2.10 `--dry-run` exits 2 and names the first violation on a change it cannot explain, and exits 0 and names the commit on an explained one
- [x] 2.11 The refusal commits nothing, pushes nothing and leaves a staged foreign file staged
- [x] 2.12 The check order is pinned: with an unparsable committed payload, a payload equal to `HEAD` still exits 0, and a commit already ahead of the remote is still pushed
- [x] 2.13 The default mode is unchanged: a payload with a changed project order publishes in the default mode; the existing A5 and A9 publisher tests pass untouched
- [x] 2.14 Run the new guard tests and confirm they fail for the stated reasons before any implementation starts (2026-11-29: 17 of the 21 new tests failed with `assert 0 == 2`, a change a sweep does not make was published; 4 passed because they pin behaviour that must not change; the 37 existing publisher tests passed)

## 3. The guard (implementation, scratch clone, kept as a patch)

- [x] 3.1 `scripts/publish_emission.py`: one loader for the committed and working payload of a file, used by the link counter and the guard
- [x] 3.2 Add the owned-path check (every owned path other than the two payload files unchanged) and the explained-diff check for both payload files, with the measured allowed sets as named constants and a message that names the first violation
- [x] 3.3 Call the guard in the sweep mode only, after the readable-count check and before `git add`; keep the A9 order
- [x] 3.4 Update the module docstring: the guard, the measured allowed set, why `counts` and `generated_at` are outside it, the fail-closed rule
- [x] 3.5 Group 2 passes; the A5 and A9 publisher tests pass untouched (58 passed in the scratch clone)
- [x] 3.6 Save the result as `guard-implementation.patch` in this change; `git apply --check` passes on the real tree (the patch is the clone's tracked files against `d35fba1` and `git apply --check` passes on the real tree; it excludes `docs/etl_process.html`, which is regenerated after applying)

## 4. Documentation

- [x] 4.1 Real tree: `docs/pipeline/etl_process.md` (section 11) rewrites the sentence that the cycle stops at `tests` when a pinned population drifts: it stops for a broken invariant or a failed differential check, not for routine drift
- [x] 4.2 Scratch clone (in the patch): `AGENTS.md` and `docs/pipeline/etl_process.md` (the sweep and publisher paragraphs) name the explained-diff guard; `python scripts/sync_etl_process.py --check`, `python scripts/sync_domain_model.py --check` and `python -m pytest tests/test_documentation_sync.py` pass
- [x] 4.3 `docs/inspections/optimization-part1.md`: mark U12, A11 and U-D12 as implemented in the real tree (tests) and the guard as validated and waiting to be applied

## 5. Validation

- [x] 5.1 Scratch clone: replay the real 23-link event: the committed payload files at `6a67faf~1`, the working files from `6a67faf`; `--sweep-triggered --dry-run` exits 0 and names 23; the real run makes one commit of two files
- [x] 5.2 Scratch clone: four mutations of the real working files each exit 2 with the right name: a removed project, a changed `links.taipei` of one project, a changed `published_date`, an edited `viewer/index.html`
- [x] 5.3 Real tree: the full suite passes with the group 1 changes; a re-run on the payload at `6a67faf~1` also passes (no re-pin is needed in either direction) (2026-11-29: real tree, full suite 1934 passed, 1 skipped, 4 xfailed; the four changed test files also pass on the payloads of `6a67faf~1`, `6a67faf`, `f65e8eb~1` and `f65e8eb`; the full suite is re-run after the patch is applied)
- [x] 5.4 Record the measured results in the change (`validation.md`), not in memory
- [x] 5.5 After the guard is applied and the first unattended night runs it: read `sweep_runs.jsonl` and `publish_log.txt` and record whether it published or named a violation (observed 2026-12-13, read from `sweep_runs.jsonl` and `publish_log.txt`: the guard ran on a live diff on two nights. 2026-12-04 00:30 and 2026-12-10 00:30 each ended `status: ok`, `processed: 1`, `updated: 1`, `rebuild: ok`, `publish: published`; `publish_log.txt` reads `committed the emission`, `published` for both; the commits are `f0c10b0` and `0642958` (author the task, 00:30:32), each touching only `data/projects.json` and `viewer/projects.data.js`, one project per night, with `links.twur`, `links.milestones_national` and `national_badges` as the changed fields. The guard named no violation. `origin/main` is level with `HEAD`; `python scripts\check_deploy.py` reports all 12 artifacts fresh. The 11-30 night was quiet and the nights between were `no_candidates`)

## 6. Close

- [x] 6.1 The full suite passes (`python -m pytest`); the count and the named skip/xfails are as in `AGENTS.md` (real tree with group 1: 1934 passed, 1 skipped, 4 xfailed, 1939 collected; after the guard patch was applied, on the combined state: 1955 passed, 1 skipped, 4 xfailed, 1960 collected; `AGENTS.md` counts updated)
- [x] 6.2 `openspec validate a11-live-payload-validation` passes
- [x] 6.3 Do not edit `urtpe/cycle.py`, `scripts/run_cycle.py`, the sweep, the status page or a Windows task
- [x] 6.4 Timing: leave `scripts/` clean in the real tree at 00:30. The guard enters the real tree only with `git apply guard-implementation.patch` and its commit in one sitting, on the user's word (applied and committed 2026-11-29 at about 17:40, on the user's word; the patch file was deleted)
- [x] 6.5 (the user gave the word to commit and push on 2026-11-30; the archive waits on 5.5) Do not archive, commit or push without the user's word
