## Why

A reader who sees one project count in the release-diff report and another in the viewer needs to know why. The report's
gap note answers that, and its answer is wrong when an ingest completed rows that the publisher cut (`--recover-truncated`).

Measured on 2026-12-23 with the 2026-11-12 gazette and the payload of `a17a880`: the PDF read gives 674 projects and 1,444
records, the payload 676 and 1,448. The note says that recovery made 652 families. It made 2 (永昌段四小段 46-4 and 南港段一小段
720). The note compares two different keys: the land core of the 案名 on the PDF side, the text of the 地號 cell on the payload side.

The page shows no note today, because the payload of 2026-12-17 has no recovered row. The next one brings the wrong text back
to the published page, without a person in between (board item O10, step 3).

## What Changes

- Both sides are compared by the report's own record identity: the approval date and the land core of the 案名.
- "Made by recovery" means: the project holds a recovered row, and the PDF read holds none of its rows.
- Only recovered rows that the PDF read lacks count. A later gazette can print a row in full, and then the report reads it too.
- Rows are counted as rows. The note counted projects and printed 筆.
- A difference that recovery does not explain is printed as such. The note no longer names recovery as the cause of all of it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `viewer-related-links`: 1 requirement added: the release-diff report explains its difference from the viewer's counts.

## Impact

- `scripts/release_diff.py` (a pure comparison), `scripts/release_diff_report.py` (`_render_payload_note`), tests.
- No request, no payload change. `docs/release-diff.html` keeps its present content, because it has no gap to explain.

## Not in this change

- The reconciliation page of O10 (steps 1, 2 and 4). It waits for O6 and O8.
