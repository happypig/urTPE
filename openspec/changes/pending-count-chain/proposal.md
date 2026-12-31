## Why

The page names 3,672 applications and 625 under review, and no reader can see where these numbers come from. The way from the rows of the PDF to the approvals of the viewer stands in `docs/release-diff.html` since `gazette-count-chain`; the way from the 12 district pages of
the city to the units of the page stands nowhere (optimization board, step 19b, item O10). A lost row would show no sign: the file holds the applications, and not the number of rows that the city printed.

The operator decided on 2026-12-29: a closed block on the viewer page, computed by the page.

## What Changes

- The pending dataset also counts the rows that the city printed, the rows that were set aside for a wrong case number, and the rows that repeat an application. The daily file carries these counts, as it carries the others.
- The page has a closed block 「這些數字怎麼來的」. It shows the steps from the printed rows to the applications, and from there to the projects, the units and the cases under review.
- The page computes every number below 「申請」 from the rows that it draws. It draws no chain that does not add up, and says why.
- Without the application file there is no block.

Not in this change: the gazette chain (it needs the PDF and stays in the release-diff report), a history of the numbers, a change of a placement.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pending-dataset`: the dataset counts what the city printed and what became no application (one requirement added)
- `viewer-applications`: the page explains its counts (one requirement added)

Both only add a requirement, so the order with the archives of other changes is free.

## Impact

`urtpe/pending_dataset.py`, `viewer/applications.js`, `viewer/app.css`, `viewer/app.js` (one call), tests, `AGENTS.md`, `docs/pipeline/etl_process.md` and `docs/etl_process.html` (the daily lane, both languages). No new file, no new publisher path, no new question to the city.
The code comes after `patched-values-on-the-page` part 2, and beside steps 31 and 32, which change `viewer/applications.js` too.
