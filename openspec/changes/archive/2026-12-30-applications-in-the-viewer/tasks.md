## 1. Tests first (`tests/test_viewer_applications.py`; frozen fixtures; red before any implementation)

- [x] 1.1 The fixtures: seven projects and twelve units of the reading of 2026-12-24, companies only; the probe loads an application file, a stamp and a link
- [x] 1.2 Without application data: no trace of an application on any fixture; the styles of existing parts are behind one class
- [x] 1.3 An application never reads as an approval: circles, labels, table cells, marks
- [x] 1.4 The key: number and district, one number in two districts, two names under one key, an application from the application file
- [x] 1.5 The list: kinds, order, dates, texts; the filters, a hidden match, the search
- [x] 1.6 The graph and the table: place without a date, one row for each circle, no chain between two parts; the newest case under review and its texts
- [x] 1.7 The doubtful cases, the links, the ages and the warnings; markup in a name
- [x] 1.8 `viewer_smoke.js` passes with application data
- [x] 1.9 Confirm that 1.2 to 1.8 are red for the right reason *(2026-12-25: 43 of 49 red. Six were green, because they hold what must not change: the page without the data on four fixtures, no tag for a missing file, the smoke check)*

## 2. Implementation

- [x] 2.1 `viewer/applications.js`, its tag, `deploy.json` and the list of versioned files
- [x] 2.2 `viewer/app.js` and `viewer/ui.js`: the hooks; `viewer/app.css`: the styles
- [x] 2.3 `scripts/viewer_smoke.js`: the header and the drawn cases with application data
- [x] 2.4 `python -m urtpe.viewer`

## 3. Proof and documents

- [x] 3.1 Without application data: equal to the commit before in header, filters, 36 states of the list and the detail and layout of every project, and pixel by pixel in Chrome *(2026-12-25: all equal to `8e388f1`; 34 states of the page equal pixel by pixel, at 1500 and 390 pixels. Chrome itself varies at 390 pixels: one row of the list differs by 2 of 255 in some runs, also when the old page is compared with itself)*
- [x] 3.2 With the data blocks of the mock: each application once, each circle with one table row, no overlap, the counts of the design *(2026-12-25: 1,762 rows; 3,667 applications once each; 3,620 circles and as many table rows; 1,457 solid circles for 1,457 records; no overlap, no cut-off label or mark; 591 rows with 621 applications under review; 50 new circles in 45 projects; 222 marks 公報沒有找到)*
- [x] 3.3 The board, `docs/pipeline/etl_process.md`, `docs/etl_process.html` (both languages), the design document
- [x] 3.4 Full suite; `openspec validate --all --strict`; rehearse the archive on a copy, after `connect-change-boxes` *(2026-12-25, `ee13529`: 3,217 passed, 1 skipped, 2 xfailed; 47 items valid; the rehearsal applied + 10)*

## 4. Observation

- [x] 4.1 After the push of this change: the public page is as before *(2026-12-25: `check_deploy.py` read all 14 artifacts fresh; Chrome shows the header of before, no application and no error)*
- [x] 4.2 After step 14b: the public page shows the applications. Then archive *(observed: the public page shows the applications since 2026-12-27; `check_deploy.py` found all 16 files fresh on 2026-12-30)*
