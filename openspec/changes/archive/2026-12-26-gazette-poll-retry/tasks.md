## 1. Tests first (red before any implementation)

- [x] 1.1 The check (`tests/test_gazette_poll_retry.py`, a stub publisher and a clock that does not wait): good at the second try, for the page and for the PDF; the link moved between two tries; a page without a link; a web page in place of the PDF; every try fails; one row for one check, with `tries` and `failed_tries`; a failed check changes no state and archives nothing
- [x] 1.2 Not asked again: a good first try, a PDF without a date, an error that no answer caused, an archive that cannot be written
- [x] 1.3 The time: the pauses; no new try without time; three silent waits end at the limit; a real slow server on 127.0.0.1 ends at a small limit; the limit is shorter than the one of the step in `build_steps`, with room for the rest of the check
- [x] 1.4 The command line (`poll_gazette.py`): the two fields in `--json`, also after an error of its own; one more line of text only after a failed try; a dry run asks again and writes nothing
- [x] 1.5 The cycle: the reason holds the tries and the cause; no number after a timeout, an unreadable answer or an old answer; the poll is started once
- [x] 1.6 The stubs of `tests/test_poll_adapter.py` and `tests/test_poller_cadence.py` give the same failure to every try and do not wait. No assertion changes
- [x] 1.7 Confirm that the tests of the new behaviour are red for the right reason *(2026-12-25: first with only the new names in place, so that the missing behaviour fails and not the missing name. 22 red, and the slow server still ran after 12 s. 7 were green from the start, because they hold what must not change: no second try after an error of another kind, the date of the page, the state, one start of the poll)*

## 2. Domain: the rules without I/O

- [x] 2.1 `urtpe/cycle.py`: the reason of a stop at the gazette poll

## 3. Adapters

- [x] 3.1 `urtpe/poller.py`: the tries, the pauses, the time limit, the two fields; the docstring
- [x] 3.2 `scripts/poll_gazette.py`: the two fields, the line of text; the docstring
- [x] 3.3 `scripts/run_cycle.py`: the reason

## 4. Proof and documents

- [x] 4.1 `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW), in the same commit as the code; `AGENTS.md`; the board
- [x] 4.2 Full suite; both `sync_*.py --check`; `check_board.py --check`; `openspec validate --all --strict`; a rehearsal of the archive on a copy *(2026-12-25: 3,367 passed, 1 skipped, 2 xfailed, in two processes; the rehearsal added 2 requirements and changed no line of the live text)*

## 5. Observed

- [x] 5.1 The first scheduled cycle with the new code writes `tries` in `poll_log.jsonl` *(2026-12-26, 00:30: `tries` 1, `failed_tries` empty; the cycle reached the 168 poll and ended with `nothing_new`)*. A failed first try cannot be planned; when one comes, read its row
