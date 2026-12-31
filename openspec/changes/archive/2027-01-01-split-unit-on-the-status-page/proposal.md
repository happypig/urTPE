## Why

The gazette of 2026-12-09 printed a 地號 cell in another way, and the scheduled cycle of 2026-12-16 made two projects of one renewal unit, 萬隆519 and 萬隆623. The operator repaired it on 2026-12-27. Since that week each approval
has a `project_uid` in the identity ledger, so a machine can see such a split at once. Today the operator reads it only in the note of a good publication of the applications lane. The ingest itself says nothing about it, and
the note is missing when that lane fails. The user gave the word for this change on 2026-12-31 (optimization board, step 8t, part 1).

## What Changes

- Each time the status page is written, it compares the payload with the identity ledger (`identity.compare`).
- It warns when one uid stands on two or more projects, and when one project holds two or more uids. It names the uids and the projects.
- It says so when nothing is wrong, when the check could not be made, and when the identity ledger cannot be read.
- The page only reads. No payload field, no gate, no exit code and no record of a run changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cycle-status-page`: one requirement added.

## Impact

- Changed: `scripts/cycle_status.py`, `docs/pipeline/etl_process.md`, `docs/etl_process.html`, `AGENTS.md`. New: `tests/test_split_unit_on_the_status_page.py`.
- The page is written after each cycle, each run of the applications lane and each sweep. Each time costs about two seconds more, without a request.

## Not in this change

- **The join itself** (part 2 of step 8t). The identity ledger stays a label, and the ingest does not read it. The user decided on 2026-12-31 that part 2 waits for a second case.
- **A new approval that stands alone by mistake.** It has no uid yet, so this check cannot see it.
- **A stop of the publication.** The split is on the public page until a person repairs it.
