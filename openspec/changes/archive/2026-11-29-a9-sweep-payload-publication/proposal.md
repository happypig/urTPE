## Why

The nightly sweep (`urtpe-nightly-sweep`, 00:30, `scripts/fetch_remaining_national_portal.py`) rebuilds `viewer/projects.data.js` and `data/projects.json` after a night that links projects, and publishes nothing. Measured 2026-11-29 from `sweep_runs.jsonl`: the 2026-11-28 run updated 13 projects and the 2026-11-29 run updated 10, each with `rebuild: ok`. Both payload files are in `urtpe.cycle.OWNED_PATHS`, so after a productive night the coordinator's dirty-tree gate sees two uncommitted owned files. The gate refuses only when a gazette is ready (`dirty_decision`, `urtpe/cycle.py:302`), so the quiet 04:00 runs of 2026-11-26 to 2026-11-29 all recorded `nothing_new`, exit 0, with the tree dirty. The first night a gazette arrives, the cycle stops with `dirty_tree`, exit 6, and no ingest runs until a person commits two files by hand.

The user (project owner) is the actor who must clear that stop today. A8 (`2e37855`) fixed the sweep's locking; A5 (`a5-cycle-emission-publication`) ties the emission publisher to a finished gazette ingest. Neither covers a rebuild with no new gazette. The board records this as U10 and A9 (`docs/inspections/optimization-part1.md`, decision U-D10, accepted by the user's instruction to proceed on 2026-11-29).

## What Changes

- `scripts/publish_emission.py` gains `--sweep-triggered`. In that mode it skips the record-count-drop guard, because a sweep never changes the record count. It keeps every other refusal (uncommitted tracked code under `urtpe/` or `scripts/`, an unreadable count) and adds one: it refuses (exit 2, nothing committed) when it cannot count the projects that gained a link. It keeps the path-limited commit, the no-prompt 120 s git limits and the remote verification. Its existing no-op rule still applies: a payload already committed produces no commit and exit 0.
- `--sweep-triggered` commits with a message that names the sweep and the count of projects whose `twur` link was added, so history never says "gazette" for a sweep rebuild (the 2026-11-29 hand commit `41c9a07` did, and was reverted as `81d66a6`).
- `scripts/fetch_remaining_national_portal.py` gains `--publish`, **default off**. With it, after `regenerate_viewer()` returns true and the run updated at least one project, the sweep runs `publish_emission.py --sweep-triggered` as one child command.
- A failed publication is recorded in `sweep_runs.jsonl` as `publish: failed` and the process exits 1, but it never undoes the cache updates or the rebuild. A run without `--publish`, or one that updated nothing, records `publish: skipped` and behaves exactly as today.
- Not changed: the Windows task `urtpe-nightly-sweep` (the user adds `--publish` to its arguments when satisfied), `scripts/run_cycle.py`, `urtpe/cycle.py`, ownership of `release-diff.html` and the four generated pages, and the nine emission paths.

## Capabilities

### New Capabilities

- `sweep-payload-publication`: what the publisher does when a sweep triggers it, when the sweep calls it, and what a failed publication records.

### Modified Capabilities

None. The behaviour added to `scripts/publish_emission.py` belongs to the unarchived change `a5-cycle-emission-publication`, so `openspec/specs/` holds no requirement for it yet. This change adds a new capability and carries no MODIFIED requirement, so it cannot drop an existing scenario. It does not touch `fetch-remaining-portal`'s requirement "Auto-regenerate viewer on completion".

## Impact

- `scripts/publish_emission.py`: the `--sweep-triggered` flag, one new commit-message builder, the count guard made conditional.
- `scripts/fetch_remaining_national_portal.py`: the `--publish` flag, one child-process call after the rebuild, a `publish` field in the run record.
- `tests/test_publish_emission.py`: new scenarios for the mode (test-first). `tests/test_sweep_lock.py` or a new `tests/test_sweep_publication.py`: the sweep's call, the failure record and the default-off rule.
- `AGENTS.md` and `docs/pipeline/etl_process.md` §11: the sentence that the sweep "never publishes".
- No payload change, no cache change, no data migration. Rollback of a served sweep commit is `git revert`, as for the emission.
- Validation uses a throwaway clone with a local bare remote. Nothing is pushed to GitHub during implementation.
