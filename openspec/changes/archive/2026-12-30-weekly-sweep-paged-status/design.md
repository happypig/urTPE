## Context

Measured on 2026-12-24 from the logs (33 sweep runs, 34 cycle runs, 43 polls):

| Job | Quiet run | Longest run | Limit now |
| --- | --- | --- | --- |
| sweep | 1 to 2 s | 31.9 min (34 projects, 2026-11-29) | 2 h (05:30) |
| cycle | 6 to 23 s | 28.9 min (2026-12-16); three gazette nights ran through without a stop, 23.8 to 28.9 min | 2 h |
| pending | 36 s | 40 s (with a build) | 10 min |

No cycle in the log has run `find_new_cases` yet (added 2026-12-23). It ends itself after 45 minutes, so a gazette night can take about 75 minutes.

## Decisions

**D1. The order is cycle, pending, sweep.** The cycle writes the payload; the pending lane places applications on it, and the sweep looks for the projects in it that have no national link. Neither gives anything to the cycle.

**D2. A job starts 30 minutes after the limit of the job before it, not after its start.** Thirty minutes after the start of a cycle, a gazette night is still running. The pending lane would then read an old payload, and a sweep and a cycle would meet at the lock of `data/`: one of them exits 5. A late
start (`StartWhenAvailable`, after the computer was off) can still bring them together, as on 2026-12-17 at 09:38. The locks hold in that case, as before.

**D3. The sweep runs on Wednesday, after the cycle of that night.** Six of the eight upload times in the poll log are Tuesdays, between 13:44 and 14:14, so the cycle of Wednesday 00:30 usually ingests the new gazette, and the sweep at 03:30 looks for its new projects in the same night. The first plan was
Tuesday, far from that night; the user changed it on 2026-12-24, because a new project would then wait six days. The price: the sweep now runs on the night when the cycle is longest. The two-hour limit of the cycle keeps them apart, and after a cycle that stopped in the middle the lock and the checks of the publisher
hold, as before.

**D4. `--reprobe-days 13` in the task.** A project without a match is asked again after 14 days. A probe is written some seconds after the start of the sweep, so on the second Wednesday it is a little less than 14 days old and would wait for a third week. The default of the script stays 14.

**D5. The sweep warns after 8 days (192 hours).** The newest start is at most 7 days old when the next sweep starts. One missed Wednesday shows on Thursday. The other two warnings stay at 36 hours.

**D6. The task of the sweep also writes the page**, as the task of the pending lane does. Otherwise a failed publication of Wednesday would show only after the cycle of Thursday. Windows shows the exit code of the second action; the result of the sweep is in `sweep_runs.jsonl` and on the page.

**D7. The pages are made when the page is opened.** The file holds all rows, and a small inline script shows ten. Without a script all rows are visible, so nothing is hidden by a fault. The cache table has two rows and no pages.

**D8. The read of the 12 pages stops after 7 minutes.** At worst its retries take about 25 minutes. Windows would end the task after ten minutes with no record and no new status page. The limit is checked before each page; one page takes about two minutes at worst, so a stalled run ends in about nine.

## Risks / Trade-offs

- [The cycle can pass two hours] The sum of its step limits is more than that, and Windows then ends it without a record. The limit is the one it had since 2026-11-23. The next run resumes at the recorded stage.
- [The name `urtpe-nightly-sweep` and the commit subject say "nightly"] They stay: logs, tests and the publisher name them.

## Open Questions

- The interval and the day of the sweep: reviewed after four weekly runs. The review has its own register row on the board, so it does not hold the archive.
