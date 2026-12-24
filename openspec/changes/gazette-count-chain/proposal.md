## Why

The release-diff report and the viewer give two counts for one gazette, and a reader cannot see the steps between them. The report has a note that appears only when the counts differ, and it compares net counts: two opposite faults cancel, and
the note then says nothing. Measured on 2026-12-24: the report's read of the gazette of 2026-12-17 gives 680 projects and the viewer has 681, because a correction was appended to the ledger after the ingest. The note says "+1 that recovery does
not explain" and stops there. The user gave the word on 2026-12-24, and on 2026-12-25 chose a section of the report instead of a page of its own (optimization board, O10, step 19).

## What Changes

- `docs/release-diff.html` gets a first section, "從公報到 viewer": the rows that the PDF prints, the excluded rows, the report's read, the recovered rows, and the counts of the viewer.
- The chain is drawn only when it holds row by row and project by project, not only in its totals.
- When it does not hold, the section gives both counts and the reason in place of the chain. It names a correction that was appended after the ingest only when a second merge without that correction gives exactly the projects of the viewer. Otherwise it says that the cause is not known.
- The present note moves into this section, so the page explains the difference in one place.
- The text under the table of releases says that the project counts agree with those of each ingest. That is not true after a correction is appended, so the text changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `viewer-related-links`: one requirement added. The requirement "The release-diff report explains its difference from the viewer's counts" stays as it is. No open change touches this capability, so there is no archive order.

## Impact

- Changed: `scripts/release_diff.py`, `scripts/release_diff_report.py`. New: `tests/test_count_chain.py`.
- No new page, no new owned path, no new generator source, no stored number. The generator builds the section, and the existing step of the cycle commits and pushes it (`scripts/publish_release_diff.py`).
- The served page gets the section when the report is next generated and published, normally at the next new gazette.

## Not in this change

- **The pending chain** (applications that have no approval yet). It waits for the viewer group.
- **`viewer/` and `viewer/deploy.json`.** The viewer group owns them, and the report is already in the list of the deploy check.
- **A change of either count.** The report keeps the current ledger, and the viewer keeps the ledger of its ingest.
