## Context

Two flows exist. PDF → `raw.tsv` → cleanse → `clean.tsv` → merge → `projects.json` does not change. District pages → reading → placement → dataset (O6) gets a clock. The actors are the city, the Windows task,
the operator who reads the status page, and the person who accepts a drop or appends to the identity ledger. The events are a changed page, a new payload and a new ledger entry.

**Measured 2026-12-24, from the reading of 07:33.** 3,670 rows, 3,667 applications and 3 meeting labels. No application has two rows, and none is printed in two districts. Four numbers name two cases each.
Against the count of 2026-11-19 (`docs/portals/urotpe_district_pages.md`): 3,655 rows then, and **no district has fewer rows now**; the largest growth is 3. Row content of that day was not kept, so single losses behind the net count are not measured.
The 168 list changed in 7 of 28 good polls since 2026-11-23 (31 polls, 3 failed).

## Goals / Non-Goals

**Goals:** one command for one day; no lost change after a crash; every ending visible.

**Non-Goals:** publication, a viewer page, case headers, a step in the gazette cycle.

## Decisions

**D1. `daily` is a third command of `scripts/pending_applications.py`.** The decisions (comparison, limit, reasons to build, age) are pure and live in `urtpe/pending_daily.py`. `read` by hand uses the same acquisition, with the check, the
comparison and the change log. Otherwise a cut reading that a person kept would be the next "last reading".

**D2. "The rows differ" means "the change log has an entry".** One function answers both, so a kept reading without a change cannot exist. The rows are compared as a set for each application: a new order, or `9210152`
against `09210152`, is no difference. A name that differs only in spaces or width keeps its `application_id` and is a change of the name.

**D3. A renamed case.** `application_id` is computed from the number and the name, so a new name gives a new id. What is left after the match by id is paired inside one `case_id`: in the same district when exactly one is gone and one
is new there, or in any district when the number names one case in both readings. If a pair is not the only one, both sides stay gone and new with `name_change_unclear`. *Exception:* when the exact name of the gone one is new under
another number, the case moved and was not renamed. It stays gone and new, and `same_name_under` names the other number (O-D3; 316 names stand under two or more numbers, so the same name alone is no proof).

**D4. The limit is 5 applications gone on one page.** It counts applications after the pairing, not rows, because new rows hide a loss. Reason: in 35 days no page lost a row in net, and the largest known correction, the three conflicting numbers of 松山區, removes 3 at once.
A cut page loses the end of its table. The smallest page has 210 rows, so 5 is 2.4% there and 1% of the largest. A loss of 5 or fewer passes, and the log names each one. *Alternative:* a percentage. It gives the large pages
more room without a reason. *Not covered:* a page whose status column is wrong in every row; the log would show it as hundreds of changes.

**D5. A person accepts with `--accept-drop 大安區:8`.** It holds for one run and at most that number, and it waives this check only. The refusal prints the option. The scheduled task never carries it. The refused reading is not kept, because `build` takes the newest file of `readings/`.

**D6. The order of the writes is reading, change log, dataset, run record.** If the log failed after the reading, the next comparison would start from the new reading and the change would be lost. So each line names its two readings, and a run first looks for the line of the newest kept reading
and derives it again when it is missing (`recovered`). A line that was cut is skipped, and so it is derived again.

**D7. The reasons to build come from the dataset, not from this run.** `source` names the digests of the reading, the payload and the ledger. Until now it held only the number of ledger entries, so `identity_sha256` is new, and the first daily run after this change builds once. *Not covered:* a
change of the placement code. A person runs `build` after it.

**D8. Every ending is recorded.** `http.client.IncompleteRead` is no `OSError`, so a fixed list of exceptions would miss it. A refused run (a check said no) and a failed run (something broke) have different words and the same exit code 1. A held lock is exit 5; its record is
appended without the lock, as one short line, and a damaged line is skipped by each reader. A process that is killed writes no record; the 36 hours show it.

**D9. Two times for the data.** After ten quiet days the reading is ten days old and the data was confirmed today. `data_observed_at` is the first, `data_confirmed_at` the second, and the age counts from the second.

**D10. The task has two actions: `daily`, then `cycle_status.py`.** The cycle writes the page at 04:00 and the lane runs at 06:30. A page from 04:00 knows only yesterday's run, so its check at opening time would warn each evening after 18:30. The second action
writes the page again. So the daily command itself writes only under `pending/` (O-D5), and the cycle does not change. The warning embeds the newest *good* run. Windows shows the exit code of the last action only; the run log holds the exit code of the lane.

**D11. `git --no-optional-locks`.** `payload_commit` runs `git status`, which can take `index.lock`. After a late wake both tasks can start together, and the cycle's commit must not fail because of this lane (O-D4). The lane reads the payload that is there; a payload in the middle
of a cycle has another digest than the final one, so the next day builds again.

**Changed 2026-12-24 by `weekly-sweep-paged-status`:** the lane runs at 03:00, the cycle at 00:30, the limit is ten minutes, and the page lists 60 runs. D10 and D12 hold the first plan.

**D12. The task.** Daily 06:30 local time: the cycle starts at 04:00 with a limit of two hours. The settings are those of `urtpe-cycle`, with a limit of one hour (the retries of 12 pages take about 25 minutes at worst). The command is in `docs/pipeline/etl_process.md` §11.6. A person registers it after the merge.

## Risks / Trade-offs

- [The page warns until the first good run] → true, and it ends with the first run of the task.
- [`pending/` is not in git] → a lost tree loses the change log. It costs history, no decision.
- [A changed name of a conflicting number is ambiguous] → it is shown as unclear and never guessed.

## Migration Plan

Merge, then register the task. The kept reading of 2026-12-24 07:33 in the main checkout is the first "last reading". Rollback: `Unregister-ScheduledTask`, then `git revert`. An older dataset without `identity_sha256` is built again once.

## Open Questions

- The interval (O-D6) and the limit of D4: reviewed after four weeks of runs. The review has its own register row, so it does not hold the archive.
