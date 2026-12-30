## Why

The gazette of 2026-11-25 waited three days for its readers. The cycle archived it on 2026-12-04, but the 168 list of the city came back empty in the same run, and `run_cycle.py` stops at a failed poll of either source. The cycles of 2026-12-05 and 12-06 stopped at `poll_p168` too, and the gazette was ingested on 2026-12-07 (board U15, item A18, step 8f).

The 168 list decides nothing about a gazette. The cycle reads it for the 168 figures of the coverage report only, and `post_ingest_check.py` takes those from the last good snapshot. The maintainer also had to open `p168_log.jsonl` to learn the cause, because `cycle_log.jsonl` keeps only the word `failed`.

## What Changes

- A 168 poll that fails, times out, cannot start or gives an unreadable answer does not stop the cycle and never marks a hash as stopped. The cycle goes on with detection. The dry run does the same, and its exit code no longer reports that failure.
- A failed poll of the gazette page still stops the cycle, as today.
- `cycle_log.jsonl` keeps the outcome word of the poll and gets a new field, `poll_causes`, with the cause. The field is in every record of a run, also when the run ends for another reason.
- `poll_p168.py` writes its state and its snapshot in one step (a temporary file, then a replace). Today a poll that is killed, or that finds a full disk, can cut the state file. The next `post_ingest_check` would then refuse, and the hash would be marked as stopped because of the 168 list after all.
- **Amendment of 2026-12-24 (the user's word):** before an ingest, the cycle asks the city host `gis.uro.taipei` about a case that it certainly holds. When the host gives no answer, the cycle starts no ingest, writes nothing under `data/`, marks no hash, and ends with the new outcome `city_unavailable` (exit 7). The next run asks again. Without it, a night on which the whole host is down ingests the gazette, fails at the refresh, and leaves a stopped hash that a person must resume.
- The status page marks the row of a run whose 168 poll failed, with the cause, also when the outcome is `nothing_new`. It shows the time of the last good poll, and a warning that says since when there is none.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pdf-cycle-coordinator`: the poll of the 168 list is the one step whose failure does not stop the cycle; its outcome and its cause are recorded; an ingest starts only when the city host answers.
- `cycle-status-page`: the page shows a failed poll of the 168 list and the time of the last good one; a gazette that waits for the city host is shown as waiting, with the question that had no answer.

## Impact

- Code: `urtpe/cycle.py` (the rule and the record), `scripts/run_cycle.py`, `scripts/poll_p168.py` (the two writes), `scripts/cycle_status.py`. `scripts/post_ingest_check.py` does not change.
- Data: new records of `cycle_log.jsonl` hold `poll_causes`, and the outcome word `city_unavailable` is new. Old records stay readable.
- Schedule: no change. The task `urtpe-cycle` needs no new argument. A run can now end with exit code 7.
- Requests: three small ones to the city when it answers well (more when an answer is empty), only in a run that would start an ingest.
- Documents: `docs/pipeline/etl_process.md` and `docs/etl_process.html` in both languages, in the same commit as the code (the ETL document rule of the board), `AGENTS.md`, the board.
- Order of the archive: free. No open change modifies "The first refusal stops the cycle", and the other deltas only add. The delta avoids "The cycle runs the existing steps in a fixed order", which `find-new-cases` modifies.
- Out of scope: the end of the daily poll (step 8g), `urtpe/links.py`, the cache-age section of the page, and the live requests that the ingest and the refresh step make to the same host (step 8b for one part; see the first two risks in `design.md`: a host that fails after the check can still end with a stopped hash).
