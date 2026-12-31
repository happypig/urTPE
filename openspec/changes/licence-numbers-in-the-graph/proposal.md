# The graph shows the numbers of the building licence and of the use permit

## Why

Below 建照核發日期 the graph shows 「案10011041·編號1040」: the case that gave the date, and a row of the gazette. The 編號 changes with each gazette, and a reader
who looks for the building needs the licence. The payload holds its number since step 8v (`links.licences`), and no page reads it.

O-D23 (2026-12-30) decided the form: the number stands in place of 「案…·編號…」, with the day in brackets only when it differs from the date of the city. On
2026-12-31 the user agreed to do the part of 建照 now, as a change of its own.

## What Changes

- With application data, the line below 建照核發日期 is the number of the licence, for example 「112建字第0240號」. The case, its 編號 and all licences of the project stand
  in the tooltip.
- The number of the 使照 moves from the side of its date to the same place and the same style, and its day shows only when it differs (the user, 2026-12-31, on the finished page).
- No line names a case or a 編號 any more: nothing stands below 開工日期. The tooltip keeps them.

Not in this change, and still in step 29 part 2 or step 35: the eight projects whose licence the
city does not state yet, and the source 建造執照摘要 as a card.

## Capabilities

### Modified Capabilities

- `viewer-applications`: one new requirement, and one more point in "The page without application data" (the text of `one-form-for-every-row`, so that change is archived first).

## Impact

- `viewer/app.js` (`buildConstructionChain`, the drawing of an event), new `?v=`; `tests/test_licence_in_graph.py` (new); `docs/viewer/applications-page-design.md`, `docs/pipeline/etl_process.md`,
  `docs/etl_process.html`, `AGENTS.md`, the board.
- No data step, no rebuild, no request, no new field. The page without application data does not change.
