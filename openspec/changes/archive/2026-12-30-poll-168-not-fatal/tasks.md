## 1. Tests first (red before any implementation)

- [x] 1.1 The rule (`tests/test_cycle.py`): the three good words with exit 0; `failed` with a cause, with an error only and with neither; a time limit; no JSON, no status word, an unknown word; a good word with exit 1; the cause is one line of at most 300 characters; the record holds `poll_causes`
- [x] 1.2 The cycle (`tests/test_run_cycle.py`): a gazette that this run archives is ingested although the 168 poll failed, timed out, was unreadable or could not start; the hash is finished; a quiet day exits 0; the cause survives every other outcome; no hash is marked as stopped; a cause that the console cannot print does not stop the run
- [x] 1.3 The gazette poll still stops the cycle in all of these cases, and the 168 list is then not asked
- [x] 1.4 The dry run: a failed 168 poll exits 0, names the cause and still says what a real run would do; a failed gazette poll exits 1
- [x] 1.5 The poller (`tests/test_poll_adapter.py`): a write that breaks off in the state or in the snapshot leaves the last good poll readable for `latest_p168_snapshot`, and the next good poll is complete
- [x] 1.6 The page (`tests/test_cycle_status.py`): the mark with and without a cause, on a quiet, a finished and a stopped row; the style of the row does not change; the last good time in local time; the warning, its end after a good poll by hand, and the runs that did not ask; a missing and a damaged state; markup in a cause is escaped; nothing but the page is written
- [x] 1.7 Acceptance: one cycle in a temporary archive with the real poller and a list that is down. The new gazette is ingested, and the page shows the failure and since when
- [x] 1.8 Confirm that the tests of the new behaviour are red for the right reason *(2026-12-24: 71 red. Four new cases were green from the start, because they hold what must not change: three for a failed gazette poll in 1.3 and one for its dry run in 1.4)*

## 2. Domain: the rules without I/O

- [x] 2.1 `urtpe/cycle.py`: the good words, the reading of the 168 poll, `poll_causes` in the record

## 3. Adapters

- [x] 3.1 `scripts/run_cycle.py`: the cycle and the dry run go on; the cause reaches every record; the docstring
- [x] 3.2 `scripts/poll_p168.py`: the state and the snapshot are replaced in one step
- [x] 3.3 `scripts/cycle_status.py`: the mark, the last good poll and the warning

## 4. Proof and documents

- [x] 4.1 `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW), in the same commit as the code; `AGENTS.md`; the board
- [x] 4.2 Full suite; both `sync_*.py --check`; `openspec validate --all --strict`; a rehearsal of the archive on a copy *(2026-12-24: 2841 passed, 1 skipped, 2 xfailed, in four parts at the same time; 40 items valid; the rehearsal added 2 requirements, modified 1 and removed 0, and lost no line of the live text)*
- [x] 4.3 The page over the live records, written to a temporary folder *(2026-12-24: the rows of 2026-12-04, 12-05 and 12-06 have the mark, without a cause; no warning, the last good poll is 2026-12-24 04:00:08)*

## 5. Observed

- [x] 5.1 The first scheduled cycle with the new code writes `poll_causes`. A real failed 168 poll cannot be planned; when one comes, compare its row with this change *(observed 2026-12-30: the first gazette night with the new code wrote `poll_causes` (empty, both polls good). No failed 168 poll came yet)*

## 6. Amendment, tests first: the city host is asked before the ingest

- [x] 6.1 The cycle (`tests/test_run_cycle.py`): no answer, and a question that raises, start no ingest, write nothing, mark no hash and keep the cause of the 168 poll; the next run ingests; a resume at the ingest waits too; one question in a run, before the ingest
- [x] 6.2 Not asked: a quiet day, a finished hash, a hash that awaits diagnosis, an unverified file, a dirty tree, a held lock, a failed gazette poll, a resume after the ingest
- [x] 6.3 A reason that the console cannot print does not mark the hash as stopped; the dry run says that the gazette would wait and exits 0
- [x] 6.4 The question: the recorded answers of the city pass; a failed request and an error page end it at once; an empty answer about every known case is no answer; one moved case is no obstacle; the 168 list is never asked
- [x] 6.5 The exit code, the style of the row and its reason; the command line uses the real question
- [x] 6.6 Confirm that they are red for the right reason *(2026-12-24: first with only the new field of `Deps` in place, so that the missing behaviour fails and not the missing name: 14 failed and 19 had no `KNOWN_CASES` to read. The ten cases that say when it is not asked were green, because a cycle that never asks also does not ask at the wrong time)*

## 7. Amendment, implementation

- [x] 7.1 `urtpe/cycle.py`: the outcome and its exit code; the docstring
- [x] 7.2 `scripts/run_cycle.py`: the known cases, the question, its place, the dry run, the safe print; the docstring
- [x] 7.3 `scripts/cycle_status.py`: the label; the warning about the 168 list no longer says that the cycle goes on, because on such a night it can wait for the host

## 8. Amendment, proof and documents

- [x] 8.1 The ETL document in both languages, `AGENTS.md`, the board
- [x] 8.2 Full suite; both `sync_*.py --check`; `openspec validate --all --strict`; a rehearsal of the archive on a copy *(2026-12-24: 2887 passed, 1 skipped, 2 xfailed, in two parts at the same time; 40 items valid; the rehearsal added 4 requirements, modified 1 and removed 0; the one live line that changed is the sentence about a transient stop)*
- [x] 8.3 The question against the live host, once *(2026-12-24: a good answer in 1.5 s; the same code against an address that refuses the connection says so after 15 s)*
