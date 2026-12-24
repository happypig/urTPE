## Why

The viewer shows what the gazette approved. The city also prints 3,667 applications on its district pages (reading of 2026-12-24), and 621 of them are under review. A reader who asks "what happens on this land now" finds nothing about a unit
without an approval, and only case numbers about a newer application of an approved project. The user decided on 2026-12-24 and 2026-12-25 that applications come into the existing viewer and not into a page of their own (O-D9, O-D12 to O-D14;
board item O8, step 16; design in `docs/viewer/applications-page-design.md`).

## What Changes

- The list holds the projects and the units without a project. Three buttons select the kinds, the filters stand in groups, and the first order is the newest date.
- The graph draws every application of a project or unit as a dashed circle with the words of the city's page. A solid circle is a gazette approval, always.
- The table has one row for each circle, with the case number, the application date and the 目前辦理情形 of each of the two sources. A row without an approval has a dashed bar.
- The newest case under review is open below the table.
- Marks and notes name what is not certain: two sources that differ, a number that is printed for two cases, a case that a person must place, an approval that the gazette does not show.
- **Without application data the page is exactly as before.** The data comes with step 14b, so this change can go to `main` first.

## Capabilities

### New Capabilities

- `viewer-applications`: how the viewer shows applications beside approvals, and that it does not change without them.

### Modified Capabilities

None. The new capability names the four points at which it replaces a rule of `history-graph`, `virtual-milestone-nodes`, `viewer-graph-layout` or `viewer-filtering`, and only for a page that holds application data.

## Impact

- New: `viewer/applications.js`, `tests/test_viewer_applications.py`, two frozen fixtures under `tests/fixtures/viewer/` (seven projects and twelve units, companies only).
- Changed: `viewer/app.js`, `viewer/ui.js`, `viewer/app.css`, `viewer/index.html`, `viewer/deploy.json`, `urtpe/viewer.py`, `scripts/viewer_smoke.js`, `tests/fixtures/viewer/_render_probe.js`.
- No pipeline file, no payload, no publisher and no scheduled task changes. The viewer reads names that 14b must write; the design (§7) holds the shape.
- Archive order: after `connect-change-boxes` (step 21). No requirement is modified by both.

## Not in this change

- **The data** (step 14b): the payload fields, `applications.data.js`, its stamp and their script tags. A tag for a file that is not there would be a 404 on the public page.
- **UIDs.** The viewer shows none and has no `#uid=` link. They come with the entries (steps 22 and after 23).
- **A decision about a doubtful case.** The page names the doubt and joins nothing.
