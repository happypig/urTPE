## Why

Eight asserts in four test files pin exact counts of the live payload. A sweep night that links projects moves them: on 2026-11-29 the 23 links of `6a67faf` moved the badge pins (1,197 to 1,229 and 809 to 832). The cycle's `tests` step runs the whole suite, so one red test stops the next gazette at exit 1 until a person re-pins. The user decided on 2026-11-29 (board U-D12) that a sweep-made or gazette-made move must not stop the ingest and that no person re-pins. The validation stays; it changes form. See `docs/inspections/optimization-part1.md`, U12 and A11.

## What Changes

- **Live-payload tests stop pinning exact counts.** The badge pins become a differential check: the payload's own `national_badges` flag equals the test's independent recomputation of the rule, node by node (measured 2026-11-29: 809 and 832 nodes, 0 differences). The joined-node pins become floors at their first documented values (30, 28, 30). The sibling-group pin becomes a non-vacuity check. The unanchored-entry count pin is removed. The view-rejected count pin is removed; the test keeps its invariant that four named ids stay absent. Rule-level tests with exact expectations on small synthetic data stay.
- **`scripts/publish_emission.py --sweep-triggered` gains an explained-diff guard.** It refuses (exit 2, nothing committed) unless the change is one a sweep makes: no owned path outside the two payload files changed; project ids, their order and the top-level fields (except `generated_at` and `counts`) unchanged; each changed project gained or changed `links.twur`, differs only in `links.twur`, `links.milestones_national`, `links.twur_name` and node `national_badges`, with the same nodes in the same order. Measured on the 23-link event: exactly those four fields changed, identically in both payload files. The default mode is unchanged.
- **The runbook sentence about the pinned-population stop** (`docs/pipeline/etl_process.md`, section 11) is rewritten: the stop remains for a broken invariant or an unexplained diff, not for routine drift.
- Not changed: `urtpe/cycle.py`, `scripts/run_cycle.py`, the sweep, the Windows tasks, the status page, the rules themselves (`urtpe/graph.py`).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sweep-payload-publication`: one ADDED requirement, "A sweep-triggered publication refuses a change it cannot explain". No MODIFIED requirement: the existing requirement lists refusals without saying "only", and `counts` is left out of the guard on purpose so its scenario "A sweep-triggered publication ignores the count guard" stays true word for word.

## Impact

- `tests/test_national_badge.py`, `tests/test_joined_node_callouts.py`, `tests/test_viewer_labels.py`, `tests/test_section8_anchor_parcel_drift.py`: eight pins replaced as above. `tests/test_publish_emission.py`: guard scenarios (test-first).
- `scripts/publish_emission.py`: the guard, one shared payload loader, the owned-path check.
- `docs/pipeline/etl_process.md`, `AGENTS.md`, the board.
- **Timing:** the guard edits tracked code under `scripts/`, which the publisher refuses to publish over. The guard is built and validated in a scratch clone and kept as a patch (`guard-implementation.patch` in this change). It enters the real tree in one sitting together with its commit, on the user's word. The test layers touch only `tests/` and docs and are applied to the real tree now.
