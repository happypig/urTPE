## Context

Actors: the nightly sweep (`scripts/fetch_remaining_national_portal.py`, task `urtpe-nightly-sweep`, 00:30, stops at 03:30), the emission publisher (`scripts/publish_emission.py`, A5), the coordinator (`urtpe-cycle`, 04:00), and the person who owns the task definitions. Events: a sweep night updates project caches and rebuilds the payload; a gazette arrives later. Boundary: the sweep holds the single-writer lock for its crawl and releases it before the rebuild (A8). The publisher takes no lock and runs `git`; it writes no file. See proposal.md, "Why", for the measured nights and the stop this prevents.

Flow today: `fetch_remaining_national_portal.py` crawl → caches under `data/.link_cache/` → `urtpe.cli --from-js` rebuild → `data/projects.json` and `viewer/projects.data.js` modified, uncommitted → `sweep_runs.jsonl` line. Nothing downstream commits the two files until the next ingest cycle, and that cycle refuses to start on them.

The publisher already owns nine emission paths, commits them path-limited, pushes `main`, and verifies against the remote (`scripts/publish_emission.py`). Its guards: tracked code under `urtpe/` or `scripts/` clean; record count not lower than `HEAD`'s. The coordinator watches the same nine paths (`urtpe.cycle.OWNED_PATHS`, asserted equal by a test).

## Goals / Non-Goals

**Goals:**
- A productive sweep night leaves a clean tree and a served payload, with one committer.
- A failure is visible in `sweep_runs.jsonl` and never costs the night's cache updates.
- Nothing changes until the user adds one argument to the Windows task.

**Non-Goals:**
- No second publisher, no new commit path, no change to `run_cycle.py` or `urtpe/cycle.py`.
- No change to the 04:00 task, the 00:30 task definition, or `release-diff.html` ownership.
- No change to what the sweep matches or caches (N1/N2, `twur-sweep-coverage`).
- No retry loop inside the sweep. The publisher already retries by design: the next run pushes a commit that is ahead.

## Decisions

**D1. A mode on the existing publisher, not a function the sweep imports.** The sweep calls `publish_emission.py --sweep-triggered` as a child process, as the coordinator does. The sweep then writes no payload path and holds no git logic, and a test of the publisher covers both callers. Alternative rejected: the sweep runs `git add`/`git commit` itself. That recreates the 2026-08-24 shape (two unattended writers of the tracked payload) and duplicates the path-limited commit and remote verification.

**D2. The mode skips exactly one guard.** `check_count_not_dropped` is skipped; `check_code_clean` and the unreadable-count check are kept. The count guard exists to catch a truncated or mis-reconciled gazette. A sweep reads no gazette and never changes the record count, so the guard has nothing to catch in this mode and would only block a publication for a reason unrelated to the sweep (for example, a lower count already committed by an earlier ingest). The unreadable-count check stays because the commit message and the publisher's own state read the same count. The default mode is unchanged, and tests pin both directions: the sweep mode accepts a lower count, the default mode refuses it.

**D3. The commit message counts links from the payload diff.** The message builder parses the committed payload (`git show HEAD:viewer/projects.data.js`) and the working payload, and counts projects whose `links.twur` goes from absent to present. A parse failure blocks the commit: the publisher exits 2 and commits nothing, the same refusal as an unreadable record count (decided by the user, 2026-11-29). A label that cannot be computed means the payload is not in a state the publisher can describe, and an unattended commit must say what it holds. The count is needed only for a new commit, so it is checked after the code-clean guard, the no-op check and the ahead-commit retry, and before `git add`: an unparsable payload never turns a no-op or a retry push into a refusal. The cost is a night's payload left uncommitted, recorded as `publish: failed, publish_exit: 2` and retried the next night. Counting from the payload, not from `sweep_runs.jsonl`, keeps the message true when a person ran the rebuild by hand. Cost: parsing an 11 MB file twice, a few seconds, once per productive night.

**D4. The sweep's flag is `--publish`, default off, and the sweep decides nothing else.** The call sits after `regenerate_viewer()` returns true and `result["updated"] > 0`, in the block that already holds those two facts. The run record gains one field, `publish`, with the values `published`, `skipped`, `failed` (plus `publish_exit` when failed). Every existing path writes `skipped`, so the record shape is uniform and old consumers that ignore unknown keys are unaffected.

**D5. A failed publication exits the sweep with code 1 but changes no status word.** `status` keeps the crawl's meaning (`ok`, `rebuild_failed`, `no_candidates`). `publish: failed` is a separate field, so a status page or a grep for `rebuild_failed` keeps its meaning. The process exits 1, the code `rebuild_failed` already uses, so Task Scheduler's "last result" shows a failed run (confirmed by the user, 2026-11-29). `publish_exit` in the record tells the two causes apart.

**D6. Default off, flipped by the user.** The code ships with `--publish` absent from the task. The implementer does not edit the Windows task; the board's rule is that scheduler changes are the user's. Until then, behaviour is byte-identical to today, so landing the code is safe at any hour.

## Risks / Trade-offs

- **Code dirty at 00:30.** Another session editing `scripts/` or `urtpe/` at night makes the publisher exit 2, and the night's payload stays uncommitted. The failure is recorded as `publish: failed, publish_exit: 2` and the next night retries. This is the intended fail-closed behaviour, and it is the same state as today, now with a record.
- **Overlap with the cycle.** The sweep stops crawling at 03:30 but the rebuild can run up to its 1,800 s timeout, so the rebuild and the publisher can reach 04:00. The cycle's lock check (exit 5) covers the rebuild. Two publishers on one repository would collide on `.git/index.lock`; one fails visibly and the commit that did land is not lost. Not changed here; the window is narrow and was already present for the rebuild.
- **A sweep commit changes the cycle's "newer than the dataset" test?** No. `published_date` is the gazette date in the payload head and a sweep rebuild leaves it unchanged, which the 2026-11-29 measurement confirmed (`2026-11-19` before and after). A test pins that the sweep commit does not move `published_date`.
- **History noise.** One commit per productive night. At the measured rate (2 of the last 3 nights) this is a few commits a week, each a few hundred changed lines. Accepted; rollback is `git revert`, as for the emission.
- **A pushed sweep commit is served immediately.** A wrong link reaches Pages the same night. The strict matcher already gates every link, and the commit message names the count so a bad night is easy to find and revert.

## Open Questions

None. The user reviewed both choices made without them on 2026-11-29: a failed publication shows as a failed run (D5, kept), and an uncountable payload is refused (D3, changed from "commit with an unavailable label").
