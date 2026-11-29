## 1. Tests first: the publisher's sweep-triggered mode (`tests/test_publish_emission.py`)

Same sandbox as A5: a real temporary repository with a bare remote, `ROOT` pointed at it. Nothing touches the real repository or the network.

- [x] 1.1 A payload with a LOWER record count is committed and pushed in the sweep-triggered mode (exit 0); the same payload without the mode exits 2 and commits nothing
- [x] 1.2 Uncommitted tracked code under `scripts/` or `urtpe/` exits 2 in the sweep-triggered mode, with nothing committed or pushed
- [x] 1.3 An unreadable record count exits 2 in the sweep-triggered mode
- [x] 1.4 Another session's staged file is neither committed nor discarded in the sweep-triggered mode
- [x] 1.5 A payload equal to the committed one makes no commit, does not push, and exits 0 in the sweep-triggered mode
- [x] 1.6 A failed push exits 1 and a later sweep-triggered run pushes the commit already ahead without a second commit
- [x] 1.7 The commit message names the nightly sweep and the number of projects that gained a `twur` link (a fixture with 23 added links reads 23), and does not contain "gazette"
- [x] 1.8 A payload whose links cannot be compared (committed or working payload unparsable) exits 2 in the sweep-triggered mode, commits nothing, pushes nothing, and `--dry-run` reports the refusal
- [x] 1.8a The check order is pinned: with `HEAD`'s payload unparsable and the working payload equal to it, the sweep-triggered mode exits 0 with no commit; with an unparsable `HEAD` payload and a commit already ahead of the remote, it pushes that commit and exits 0. Only a payload that needs a new commit is refused for an uncountable link change
- [x] 1.9 A commit with no added link reports 0
- [x] 1.10 The sweep commit leaves `published_date` and the project ids unchanged (the fixture pins both)
- [x] 1.11 The default mode is byte-for-byte unchanged: the existing A5 tests all still pass untouched

## 2. Tests first: the sweep's call (`tests/test_sweep_publication.py`, new)

Same harness as `tests/test_sweep_lock.py`: the crawl, the rebuild and the publisher are faked; no network, no git.

- [x] 2.1 Without `--publish`, a productive run does not call the publisher and the run record has `publish: skipped`
- [x] 2.2 With `--publish`, a run that updated 13 projects and rebuilt successfully calls the publisher once, in the sweep-triggered mode, after the rebuild
- [x] 2.3 With `--publish`, a run that updated nothing does not call the publisher and records `publish: skipped`
- [x] 2.4 With `--publish`, a failed rebuild does not call the publisher, keeps `status: rebuild_failed` and its non-zero exit
- [x] 2.5 With `--publish`, a held lock exits 5 and does not call the publisher
- [x] 2.6 A publisher exit of 2 records `publish: failed` with `publish_exit: 2` and the sweep exits 1
- [x] 2.7 A publisher exit of 1 records `publish: failed` with `publish_exit: 1`
- [x] 2.8 A failed publication leaves the faked cache updates and the rebuilt payload as they were (the fake records that nothing reverted them)
- [x] 2.9 A success records `publish: published` and the sweep exits 0
- [x] 2.10 Every run record carries a `publish` field, including the `lock_held` and `no_candidates` records
- [x] 2.11 The existing sweep tests (`test_sweep_lock.py`, `test_sweep_failure_truth.py`, `test_sweep_coverage.py`) pass untouched
- [x] 2.12 Run the new tests and confirm they fail for the stated reasons before any implementation starts (2026-11-29: 16 of 17 new publisher tests and 26 of 26 sweep tests fail with the missing `--sweep-triggered` / `--publish` flag, the missing `publish` record field or the missing `publish_payload`; the 17th pins the unchanged default message and passes; the 95 existing sweep tests and the 20 A5 tests pass)
- [x] 2.13 The sweep's call is tested on its own: the command is `[sys.executable, scripts/publish_emission.py, --sweep-triggered]` with `cwd` the repository and a time limit; the publisher's exit code is returned as is; a timeout or an `OSError` is a failure (non-zero), not a crash

## 3. The publisher (implementation)

- [x] 3.1 `scripts/publish_emission.py`: add `--sweep-triggered`; skip `check_count_not_dropped` in that mode only; keep `check_code_clean` and the unreadable-count check
- [x] 3.2 Add the link counter: projects whose `links.twur` goes from absent in `HEAD`'s payload to present in the working payload; any parse failure is a refusal (exit 2, nothing committed, the reason named), never an unhandled exception and never a commit with a guessed count. Check order in the sweep-triggered mode: (1) code-clean guard, (2) no-op check and ahead-commit retry, (3) readable record count, (4) link count, (5) `git add` and commit. Steps 2 and 3 make no new commit, so an unparsable payload must not stop them
- [x] 3.3 Add the sweep commit message builder; keep `commit_message()` unchanged for the default mode
- [x] 3.4 Update the module docstring: the mode, the one skipped guard, why a sweep cannot change the count
- [x] 3.5 Group 1 tests pass

## 4. The sweep (implementation)

- [x] 4.1 `scripts/fetch_remaining_national_portal.py`: add `--publish` (default off) to `_parser()`
- [x] 4.2 After `regenerate_viewer()` returns true with `result["updated"] > 0`, run `publish_emission.py --sweep-triggered` as one child with `sys.executable`, capturing its exit code and output into the sweep's log style
- [x] 4.3 Add the `publish` field (and `publish_exit` when failed) to the run record on every path, including `lock_held`
- [x] 4.4 A non-zero publisher exit makes the process exit 1 without changing `status` and without touching caches or payload
- [x] 4.5 Update the module docstring: the option, the single call, the fact the sweep commits nothing itself
- [x] 4.6 Group 2 tests pass

## 5. Documentation

- [x] 5.1 `AGENTS.md` and `docs/pipeline/etl_process.md` §11: replace the statement that the sweep never publishes with the optional, default-off `--publish` path; regenerate `docs/etl_process.html` with `python scripts/sync_etl_process.py`
- [x] 5.2 `docs/inspections/optimization-part1.md`: mark U10, A9 and U-D10 implemented, with the validation result from group 6, and say `--publish` is not yet in the Windows task
- [x] 5.3 `python scripts/sync_etl_process.py --check`, `python scripts/sync_domain_model.py --check` and `python -m pytest tests/test_documentation_sync.py` pass

## 6. Validation (throwaway clone, local bare remote, nothing pushed to GitHub)

- [x] 6.1 Clone the repository to a scratch directory; point its `origin` at a local bare repository; copy in the real `data/.link_cache/` and the working tree's code. Copy with `cp -r` or `robocopy`; never use a junction or symlink, because the rebuild writes into the cache. Before each side-effecting command in the clone, confirm `pwd` and `git remote -v` show the clone and the local bare remote
- [x] 6.2 In the clone, rebuild with `python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer --links` and measure the payload diff: first measure the gap at validation time (projects whose cache holds a `twur` link and whose committed payload does not; 23 on 2026-11-29 with 650 in cache and 627 in payload, but the 00:30 sweep may change it). The rebuild must add exactly that number of `twur` links and change no other project. Record the measured number, not the 2026-11-29 one
- [x] 6.3 `publish_emission.py --sweep-triggered --dry-run` in the clone exits 0 and names what it would commit; the default mode's guards are unchanged
- [x] 6.4 `publish_emission.py --sweep-triggered` in the clone makes one commit holding only owned paths, the message names the sweep and the number measured in 6.2, and the local bare remote holds it
- [x] 6.5 Run the sweep's own call with a fake crawl in the clone (`--publish --max-projects 1`, the crawl and rebuild faked) and confirm the hand-off, the `publish: published` record, and a clean tree afterward
- [x] 6.6 Repeat 6.4 with a staged foreign file and with an uncommitted file under `scripts/` and confirm exit 0 and exit 2 respectively
- [x] 6.7 Record the measured results in the change, not in memory (`validation.md`)

## 7. Close

- [x] 7.1 (2026-11-29: 1909 passed, 1 skipped, 4 xfailed, 1914 collected; AGENTS.md counts updated) The full suite passes (`python -m pytest`); the count and the named skip/xfails are as in `AGENTS.md`
- [x] 7.2 `openspec validate a9-sweep-payload-publication` passes
- [x] 7.3 Do not edit the Windows task `urtpe-nightly-sweep`. Say in the final report that the user adds `--publish` to its arguments after reviewing group 6
- [x] 7.4 Do not archive, commit or push. These wait for the user's word
- [x] 7.5 The scheduled tasks run the working-tree files: `urtpe-nightly-sweep` (00:30) runs `scripts/fetch_remaining_national_portal.py` and `urtpe-cycle` (04:00) can run `scripts/publish_emission.py`. Never leave either file half-edited overnight. Before stopping, run `python -m py_compile` on both and `python -m pytest tests/test_sweep_lock.py`
