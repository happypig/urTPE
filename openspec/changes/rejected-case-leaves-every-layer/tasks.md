"The operator" marks a task that needs the operator's word on that day. No test reaches the network and none counts live data (U-D12).

## 1. Proof and tests first (red before 2)

- [x] 1.1 The proof of the writer: logs, backups, code (design, "The proof")
- [x] 1.2 `tests/test_rejected_case_data.py`: the run that rejects leaves no layer, the record and the name stay, the offer still gets the name
- [x] 1.3 The same file: a rejected case with old dates is not asked; the 168 list, the title search, the parcel search and a former folder do not bring it back; the re-decision can still lift a record from the held name
- [x] 1.4 The same file: the leftovers (found, look, removal, second run, limit, file time, backup, no record, a case without a record), and the output of the three commands
- [x] 1.5 The same file: what the nightly rule accepts and refuses (D7)
- [x] 1.6 `tests/test_post_ingest_check.py`: a finding for each field, a clean payload, and an exit code that does not change
- [x] 1.7 The status page: a warning, a clean payload, no payload, markup; and `find_new_cases.py` removes leftovers when the city stalls and for a new project

*Red on 2026-12-31 against `f1c7bc7`: 21 of 26 in the new file, 4 in the two others; `test_post_ingest_check.py` could not be collected without `foreign_values()`. The five that pass there guard what already worked.*

## 2. Rule

- [x] 2.1 `urtpe/links.py`: `_drop_case(keep_name)`, the set of D1, the check, the loops of the refresh, the entry points
- [x] 2.2 `urtpe/links.py`: `leftover_data()` and `remove_foreign_cases()`; `urtpe/emission.py`: `foreign_values()`

## 3. Adapters and documents

- [x] 3.1 `scripts/remove_foreign_cases.py`, `scripts/refresh_awaiting_caches.py`, `scripts/find_new_cases.py`, `scripts/post_ingest_check.py`, `scripts/cycle_status.py`
- [x] 3.2 `docs/pipeline/etl_process.md`, `docs/etl_process.html` (English and zh_TW), `AGENTS.md`, the board row 8y

## 4. Check

- [x] 4.1 Rehearsal on a copy: a rebuild with the new code gives the live payload; after the repair only the six projects differ, and each difference is named *(2026-12-31, on copies of the caches and of the payload of 07:10: old code and new code each give the live payload; after the repair exactly the six differ)*
  - 大安557: 基地面積 1,689.69 -> 1,794 ㎡, households 19 -> 48, start 2024-04-16 -> none, stage on the dashboard 施工中 -> 已核定未領建照
  - 犁和89: 基地面積 535 -> 1,035 ㎡, households 0 -> 13, start on the card 2022-08-16 -> 2020-09-07, the stage stays
  - 龍泉169: stage on the dashboard 已領建照未開工 -> 已核定未領建照, the card stays; 中山254: only the date of the last activity on the dashboard
  - 河堤263-19 and 雙連208: only the status of the foreign case and texts in `review_flags`
  - The four stages of the dashboard: 142 / 20 / 168 / 351 -> 144 / 19 / 167 / 351. The new check: 12 findings -> none
- [ ] 4.2 Full suite in its turn, `openspec validate`, a rehearsal of the archive on a copy

## 5. Release

- [x] 5.1 The operator: merge *(2026-12-31, `2b9de4f`)*
- [x] 5.2 *(2026-12-31, `af8aefb`; the full suite of 4.2 was good, its archive rehearsal is open)* The operator: the data step, rebuild and publication in one sitting, in `D:\project\urTPE`, one session, finished before 23:30 and not between 00:15 and 06:00
  1. `git status --short` shows no owned path, `main` is pushed, and no job runs. Measure the difference of 4.1 again, because the night can change the payload and the caches: a new folder, new copies of the caches, the payload, `permits/` and `licences/`, and the **merged** code. The merged code alone must again give 0 differences. The scripts `run.sh` and `compare.py` stand in the git-ignored `docs/temp.8y-rehearsal/` of the worktree `D:\project\urTPE-8f`
  2. `python scripts/remove_foreign_cases.py` must name the six cases and no other one, and 0 foreign cases. Otherwise stop
  3. `python scripts/remove_foreign_cases.py --apply`. It takes the lock and prints its backup folder `data/.link_cache_backup_<time>_foreigncases`. Note the folder
  4. `python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer --links`
  5. Compare the payload with `git show HEAD:viewer/projects.data.js`: only the six projects differ, as in step 1. `compare.py` of step 1 names them. Otherwise take the way back
  6. `python scripts/post_ingest_check.py` ends with 0 and prints no `[WARN]`. `git status --short` shows only owned paths and the four generated pages
  7. `python scripts/publish_emission.py --dry-run`, then without the option, then `python scripts/publish_release_diff.py`. The report publisher leaves the pages alone when the report and the counts are the same, but `post_ingest_check.py` can have changed them, and a changed page stops the next cycle (exit 6). So read `git diff` of each page that is still changed, commit it with a path-limited commit as `docs/pipeline/etl_process.md` section 11.4 says, and push. `git status --short` must then show no owned path
  8. `python scripts/cycle_status.py`: the page says that every value belongs to its project. After the build of Pages: `python scripts/check_deploy.py`
  - *The way back before step 7:* copy the six `result.json` of the backup folder to their folders in `data/.link_cache` with `cp -p`, because the file time says when the cases were last read. Then run step 4 again. The payload is then equal to the committed one *(rehearsed 2026-12-31; a second rebuild after the repair changes nothing either)*
  - *The way back after step 7:* the same copy, then `git revert` of the emission commit and a push. Never rewrite the history
- [ ] 5.3 The operator: archive
