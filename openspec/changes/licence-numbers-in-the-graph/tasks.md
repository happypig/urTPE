# Tasks

The user's word of 2026-12-31: open and build it on a local branch. No merge and no push without another word.

## 1. Tests first (red)

- [x] 1.1 `tests/test_licence_in_graph.py`: one licence of the same day, of another day, two, four, none; the tooltip; no date of the city; 開工日期 keeps its line; the page without application data; the canvas holds a long line

## 2. The page

- [x] 2.1 `viewer/app.js`: the text and the tooltip of 建照核發日期; `python -m urtpe.viewer`
- [x] 2.3 The use permit in the same place and style, and no case or 編號 below a date (the user, 2026-12-31)
- [x] 2.2 `node scripts/viewer_smoke.js`; one browser pass on the live files

## 3. Documents

- [x] 3.1 `docs/viewer/applications-page-design.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html` in both languages, `AGENTS.md`, the board

## 4. After the user's word

- [ ] 4.1 One full suite, with the turn of O9; merge and push; `python scripts/check_deploy.py`
- [ ] 4.2 Archive, after `one-form-for-every-row`
