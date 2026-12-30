## 1. Tests first (red before any implementation)

Rules and files (`tests/test_permit_files_renewed.py`):

- [x] 1.1 What an answer holds: a good document; an error page; a document that breaks off; a document with no permit
- [x] 1.2 The rule: new numbers; another order of the parcels; equal bytes; a missing number; a field that reads empty; a changed value; an unreadable held file
- [x] 1.3 The change of the year: refused while the past years end in 2025, accepted when they hold 2026; the past years are asked only when needed
- [x] 1.4 The files: both stay on a refusal and on a failure of either request; past years first; a stop between the two moves; a file that is open in another program; no rest beside the held files
- [x] 1.5 An accepted loss: one of two named, both named; at most 100 numbers in the report
- [x] 1.6 `load_permit_index`: held files send no request; an absent file is asked for and checked; a damaged answer leaves no file and the next run asks again
- [x] 1.7 The command: a look writes nothing; `--apply`; the words and exit codes; ASCII output; a held lock of `data/`; the lock is free afterwards; `--archive-root`

The cycle (`tests/test_cycle.py`, `tests/test_run_cycle.py`):

- [x] 1.8 The place of the step, its command line, the archive root, no accepted loss; how the answer of the child is read
- [x] 1.9 A gazette night with each result: renewed, unchanged, refused, failed, timeout, unreadable, cannot start. The gazette is published each time, and the record holds the result
- [x] 1.10 The command does not start after a refused ingest, on a quiet night, in a dry run, and on a resume at the rebuild or later. A later stop keeps the result in its record

The page (`tests/test_cycle_status.py`):

- [x] 1.11 The row for new permits, for none, for equal files, for a refusal and a failure; the style of the row; markup in a cause; an old record

- [x] 1.12 Confirm that 1.1 to 1.11 are red for the right reason

## 2. Domain (no I/O)

- [x] 2.1 `urtpe/permit_sources.py`: the check of a body, the held facts, the comparison of two pairs
- [x] 2.2 `urtpe/cycle.py`: the step in the list, the reader of the child's answer, the field of the record

## 3. Adapters

- [x] 3.1 `urtpe/permit_sources.py`: the renewal of the two files; `load_permit_index` checks what it downloads
- [x] 3.2 `scripts/renew_permit_files.py`
- [x] 3.3 `scripts/run_cycle.py`: the step that never stops the run
- [x] 3.4 `scripts/cycle_status.py`: the result on the row

## 4. Proof on copies, network off

- [x] 4.1 The new code with the held files gives the published payload byte for byte, so the merge changes no payload
- [x] 4.2 The real command, fed with the files of 2026-12-26: `renewed`, 36 new, one request; the rebuild after it changes `links.permit` of 玉泉40 and nothing else
- [x] 4.3 A current file that starts again: `refused`, both files and the payload stay as they were
- [x] 4.4 The project page of 玉泉40 and the dashboard, before and after *(the dashboard: 350 to 351 finished projects; none of 680 project pages changes, because a page names a permit only beside a use-permit day of a portal)*

- [x] 4.5 Repeated on 2026-12-30 with `main` of `9a21a28` and its payload (gazette 2026-12-23, 681 projects, 1,459 records), because 4.1 to 4.4 are of another payload *(same results: with the held files the published bytes; with the files of 2026-12-26 `renewed`, 36 new, one request, and only `links.permit` of 玉泉40 changes; a current file that starts again is `refused` and the payload stays; none of 681 project pages changes; the dashboard: 350 to 351 finished projects. No connection was tried. A payload commit on `main` after `3d00f60` makes this proof old again)*

## 5. Documents and checks

- [x] 5.1 `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW), `AGENTS.md`, the board row and `scripts/check_board.py --check`
- [x] 5.2 Full suite; both `sync_*.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-28: 3,859 passed, 1 skipped, 2 xfailed in two processes; the first run found one test that lists the steps, corrected in `7577814`, and that part ran again as a whole. That run is older than task 5.3, so the full suite runs again before the merge)*
- [x] 5.3 After a review: a held file that another program has open is not an absent one (red test first, then the rule); the archive order
- [x] 5.4 Full suite again, on a trial tree of `main` (`0ef20ac`) with step 22 (`5dedbc4`) and this branch (`d5d8b53`): branch `trial-22-8n`, commit `93c2c8a` *(2026-12-30: 4,133 passed, 1 skipped, 2 xfailed of 4,136. The rebuild proof of 4.5 was repeated with the code of step 8s: the same result. By the user's word, step 22 and this change need no further suite when `main` has the code of that tree)*

## 6. Release (the user's word, not before 2026-12-31)

- [x] 6.1 Merge to `main` *(2026-12-31, the user's word of 2026-12-30; the code is the tree `93c2c8a`, and no payload commit came after the proof)*
- [x] 6.2 Only on a separate word: renew the live files by hand in one sitting (design, Migration Plan) *(2026-12-31, on the operator's word, in the sitting of 8q, 8r and 8u: backup, 36 new permits, only `links.permit` of 玉泉40 changed)*
- [ ] 6.3 The next gazette night is observed: the word in the record and the row on the page
- [ ] 6.4 Archive *(the order of the design is met: `find-new-cases` and `poll-168-not-fatal` are archived since 2026-12-30; rehearsed on a copy that day: 3 added, 1 modified, none removed)*
