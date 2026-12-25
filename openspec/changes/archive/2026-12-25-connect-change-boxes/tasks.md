## 1. Tests first (`tests/test_change_boxes.py`; frozen fixture; red before any implementation)

- [x] 1.1 The fixture (three projects of the payload of 2026-12-17: sections and a cut-off label, five sections, one box) and a probe that draws it in Node
- [x] 1.2 The line: it starts at its box and ends at the circle of its node, crosses no other box, label or event, and has a dashed stroke
- [x] 1.3 The sections: side by side, each label once, the header of the badge, `—` for a value that a section does not have, the box is wide and high enough; a box with one section as before
- [x] 1.4 The canvas: no label leaves it, and it keeps its minimum width when box and graph fit
- [x] 1.5 `viewer_smoke.js`: it fails without the stroke, and passes on a dataset without a box
- [x] 1.6 Confirm that 1.2 to 1.5 are red for the right reason *(2026-12-25: 10 red. Five were green, because they hold what must not change: no line over another box or label, the guard reads the drawn line, a box holds its content, a box with one section, a dataset without a box)*

## 2. Implementation

- [x] 2.1 `viewer/app.js`: the line, the grid, the width of the canvas; `viewer/app.css`: the stroke and the grid
- [x] 2.2 `scripts/viewer_smoke.js`: the check of the line
- [x] 2.3 `python -m urtpe.viewer`: the new version of the scripts

## 3. Proof and documents

- [x] 3.1 Measure all projects in Chrome, before and after: lines that can be seen and end at their node, boxes with sections side by side, cut-off labels, size of the text *(2026-12-25, 681 projects, with and without the web font: visible lines 0 → 964 of 964; at their node 540 → 964; boxes with sections side by side 0 → 38 of 38; projects with a cut-off label 92 → 0; text larger in 653, smaller in 4 by 10% at most)*
- [x] 3.2 Compare everything else that the viewer shows with `main`: header, filters, list, table and cards of every project are equal *(2026-12-25: 681 projects and 36 states of the list equal; inside the graph every label, value and red mark too)*
- [x] 3.3 The board
- [x] 3.4 Full suite; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-25, `c674dc2`: 3,104 passed, 1 skipped, 2 xfailed; 45 items valid; the rehearsal applied + 1, ~ 2, - 0)*

## 4. Observation

- [x] 4.1 After the push of `main`: the public page shows the lines. Then archive *(2026-12-25, `ee13529`: `check_deploy.py` read all 14 artifacts fresh; in Chrome all lines of the two projects that were opened on the public page are visible. The same files with the same payload, all 681 projects: 967 of 967 lines visible and at their node, no label cut off, 40 of 40 boxes with sections side by side)*
