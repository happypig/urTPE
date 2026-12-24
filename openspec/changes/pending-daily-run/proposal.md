## Why

The pending dataset (O6) is as old as the last command that a person typed. The city's 12 district pages change without a notice, and nobody sees that an application was filed, moved on or left the
page. The operator needs a run that nobody must start, a record of what changed, and a page that shows when the run stopped. The interval of that run is not decided: O-D6 waits for a measured
change rate, and one run a day measures it. The user split board item O9 on 2026-12-24 (O-D8): this change is part 1, the local run; the publication is part 2.

The present checks also leave a gap. A page must list nine of ten of the cases that the projects hold, so a page can lose every application that no project holds (1,546 on 2026-12-24)
and still pass. An unattended run would then report them all as gone.

## What Changes

- `scripts/pending_applications.py daily` does one day: it reads the 12 pages, compares them with the last kept reading, builds the dataset when an input changed, and records the run.
- A reading is kept only when an application differs from the last kept one. A day without a change is recorded and writes no reading and no dataset.
- The dataset is built again when the reading, the payload or the identity ledger changed. It states the digest of the ledger for that.
- `pending/changes.jsonl`, append-only: new applications, applications that are gone, and a changed status, applicant, place or name, each by `application_id`.
- A page with more than 5 applications gone is refused. A person accepts a real drop for one run, by district and number.
- `pending/runs.jsonl`, append-only: one record for each run, also a refused, failed or locked one, with its cause.
- The cycle status page shows the newest pending runs and the age of the data, and warns when no good run is newer than 36 hours.
- The definition of a Windows task `urtpe-pending`, daily 06:30 (03:00 since `weekly-sweep-paged-status`). A person registers it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pending-dataset`: 4 requirements added (the daily run, the kept reading, the change log, the run log), 3 modified (the check of a reading, the named inputs, who starts a run).
- `cycle-status-page`: 2 requirements added (the pending runs, the warning).

## Impact

- New: `urtpe/pending_daily.py`, tests. Changed: `scripts/pending_applications.py`, `scripts/cycle_status.py`.
- No file under `data/` or `viewer/`. `urtpe/cycle.py` and `scripts/run_cycle.py` do not change: the page reads one more file.
- The city gets 12 more requests a day, 3 seconds apart.

## Not in this change

- **Publication** (step 14b) and **a page of the viewer** (O8).
- **Case headers and application dates.** No request goes to them.
- **The interval.** Daily is the measurement. The review after four weeks of runs decides (O-D6).
- The limit of 5 is a starting point from one comparison over 35 days. The same review checks it.
