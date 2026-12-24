## Why

The history graph shows a yellow box beside a record when its plan data (實施方式, 基地面積, 原戶數, 使用分區) are new or changed. A line should say which record the box belongs to. `viewer/app.js` draws that line, and no style sheet gives it a
stroke, so nobody ever saw one. 425 of the 964 lines also end beside their record and not at it. In a node with several sections the sections stand below each other, so a reader cannot compare A區 with B區. And in projects with a permit
number the right end of a label is cut off. The user asked for the line and for the sections side by side on 2026-12-24, and gave the word for this change on 2026-12-25 (board item O12, step 21).

## What Changes

- Each box has a dashed line that a reader can see. It starts at the box and ends at the circle of its own node, also when the box had to move down.
- The sections of one node stand side by side: the row labels once at the left, one column for each section. A value that a section does not have shows as `—`.
- The canvas is wide enough for the longest label. The boxes first use the free space beside the graph, so the graph is larger in most projects.
- `scripts/viewer_smoke.js`, a step of the gazette cycle, checks that each box has a line and that the line has a stroke. It checks no size and no fit.
- Which record has a box, the values in it and the red marks do not change. No data file changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `history-graph`: `Render per-record implementation callouts` — the sections of one node stand side by side.
- `viewer-graph-layout`: `Callout placement keeps clearance from nodes and labels` — the line can be seen and ends at its node. One requirement added: no label leaves the canvas.

No other open change modifies one of these requirements. The next change of the viewer (step 16, applications) starts from this text and is archived after this one.

## Impact

- Changed: `viewer/app.js`, `viewer/app.css`, `scripts/viewer_smoke.js`; the version of the scripts in `viewer/index.html` and `viewer/dashboard.html`.
- New: `tests/test_change_boxes.py`, `tests/fixtures/viewer/_render_probe.js`, `tests/fixtures/viewer/boxes_fixture.data.js`.
- Pages serves `main`, so the new graph is public after the next push of `main`.

## Not in this change

- **Which records get a box.** Six of the 44 nodes with sections have none, because they repeat the values of the record before. That rule stays.
- **The guard rectangles of the smoke check.** It takes a node label as narrower than it is. A stricter rectangle would make the check of a gazette stop for a layout question.
- **Applications in the viewer** (step 16).
