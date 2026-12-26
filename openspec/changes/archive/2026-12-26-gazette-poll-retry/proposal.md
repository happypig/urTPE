## Why

The cycle asks once a day whether the city published a new gazette, and `urtpe/poller.py` sends each request once. Two of 34 polls since 2026-11-23 failed, and each one ended the cycle of its day at `poll_gazette`: on 2026-12-17 the name of the host was not found, on 2026-12-25 the host closed the connection. A run at 01:20 on 2026-12-25, 50 minutes later, was good. No gazette was lost, because the next run polls again, but a new gazette would have waited one more day (board A20, step 8l).

The record of such a day also says only `poll_gazette: failed`. The cause stands in another file, `poll_log.jsonl`.

## What Changes

- A check of the gazette page asks again when the city gives no answer, or an answer that is no gazette page or no PDF: at most three tries, with a pause of 15 and then of 45 seconds. Each try starts at the page again.
- All tries and pauses together end within 240 seconds, also when an answer comes slowly. The cycle gives the poll 300 seconds, and that limit does not change.
- One check stays one row in `poll_log.jsonl`. The row says how many tries the check made (`tries`) and why each failed one failed (`failed_tries`), also when a later try was good.
- A check that fails every try still stops the cycle. The reason in `cycle_log.jsonl`, which the status page shows, names the number of tries and the last cause.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `gazette-cadence`: a check asks the publisher again before it fails, within one time limit, and records its tries.
- `pdf-cycle-coordinator`: the record of a cycle that stopped at the poll of the gazette page names the tries and the cause.

## Impact

- Code: `urtpe/poller.py`, `scripts/poll_gazette.py` (two fields in `--json`, one line in the text when there was more than one try), `urtpe/cycle.py` (the text of the reason), `scripts/run_cycle.py` (one line).
- Data: new rows of `poll_log.jsonl` hold `tries` and `failed_tries`. Old rows stay readable, and no reader needs the new fields.
- Schedule: no change of a task. A cycle whose poll fails can end up to four minutes later. Its limit is two hours.
- Requests: up to two more for the page and for the PDF, only after a failure.
- Order of the archive: free. Both deltas only add, and no open change modifies `gazette-cadence`.
- Out of scope: the poll of the 168 list (its failure does not stop the cycle), a retry inside the coordinator, and every other request to a portal.
