# Tasks

The implementation is gated: **no implementation task runs before step 40
(`building-dates-on-the-graph`) is on `main`** (the user's word, 2027-01-01).
The tests of section 1 are written first and stay red until then.

## 1. Tests (red first, on the branch `one-stage-for-each-unit`)

- [x] 1.1 `tests/test_unit_stage.py`: the rule of a single-area unit — the four
  stages, the agreed-portals guard, the licence-without-city-date step, the old
  `施工中` word that does not block a permit (長春764 shape)
- [x] 1.2 the rule of a split unit — a site word (大龍265 shape), every area
  finished, the areas at their own word (懷生16 shape)
- [x] 1.3 the kept inversions — a start before the building permit is kept and
  named in `links.stage_note` (敦化1 shape), never corrected
- [x] 1.4 both pages read `links.stage`: structural tests over `dashboard.js`
  and `app.js`, and a node-harness comparison of badge, filter and dashboard row
  against the field (the register's check: a test compares them)
- [x] 1.5 the port property: on a payload fixture, `links.unit_stage` equals what
  the dashboard's own rule gives for every single-area project
- [x] 1.6 `python scripts/check_board.py --check` after the board rows of step 35

## 2. Rule (after step 40 is on `main`)

- [x] 2.1 `urtpe/links.py`: `unit_stage(project)` (D2, D3) and `stage_note`
  (D6), pure, reading the project object; called where the links are attached;
  assigned on every run
- [x] 2.2 the emission publishes `links.stage` and `links.stage_note` for every
  project; `--from-js` restores them and the next run renews them
- [x] 2.3 the tests of section 1 pass; the touched test files pass

## 3. Pages (after step 40 is on `main`)

- [x] 3.1 `dashboard.js` reads `links.stage`; its own stage block goes; the idle
  flags keep the dates; `python -m urtpe.viewer` after the change
- [x] 3.2 `app.js`: the list badge shows the stage word (D4, or the user's answer
  to question 1); the filter reads the field (or the answer to question 2)
- [x] 3.3 the red tests of 1.4 pass green; `node scripts/viewer_smoke.js` passes

## 4. Rehearsal (copies, no live data)

- [x] 4.1 on a copy of the caches and the payload: a rebuild with the new code
  gives the field for all projects, and exactly the 13 dashboard changes and the
  21 graph changes of design D5 — a fourteenth or a twenty-second is a stop
  *(done 2027-01-02: all 681 carry the field, no other field changed, the stages equal the
  independent measurement on all 681, the four stages 346 / 169 / 139 / 27, and only 仁愛687
  and 敦化1 carry a stage note)*
- [x] 4.2 the merged code of step 40 and this change rehearsed together, on a new
  copy, with the one-area pairing of the merged dates
  *(the rehearsal of 4.1 ran on the branch that holds step 40; the stage reads no merged unit
  date, and the three pairs that mix two areas fire no note)*

## 5. Merge and archive (each on the user's word)

- [ ] 5.1 take `main` in, one full suite in the turn that O9 gives,
  `python -m urtpe.viewer`, ask the user for the merge
- [ ] 5.2 the merge and the rebuild in one sitting (the payload of every project
  gains the field), the pages committed, the publication checked
- [ ] 5.3 the archive rehearsal on a copy of `openspec/`; the archive on the
  user's word
