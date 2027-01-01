## 1. Tests

- [x] 1.1 `tests/test_building_dates.py`, red — the building records (licence, start, use permit, zone), the
      site-area pairing and its refusals (玉成166, 萬隆463, 玉成560), the open building, several permits of one
      licence, and the assign-on-every-run rule
- [x] 1.2 O29: the box of a section states the whole-unit 基地面積 marked, with the area's own figure and
      the tooltip naming both cases (玉成166); a box whose own figure equals the whole figure stays as it is
      (大龍265); the gate needs one project and one area name, and no per-case parcel list
- [x] 1.3 The graph tests: the unit dates of the rule, the 棟 lines of one zone, the zone columns, a building
      without a use permit, a unit that keeps its city dates, and the eight units that gain a 使照 line
- [x] 1.4 A test that the dashboard and the flags still read `milestones_taipei`, and no figure of theirs moves

## 2. Code

- [x] 2.1 `urtpe/links.py`: `links.buildings` beside the permits and licences, with the zone pairing of D2
- [x] 2.2 `viewer/app.js`: the construction chain reads the rule dates and draws each building and zone
- [x] 2.3 `python -m urtpe.viewer` for the new script versions

## 3. Checks and documents

- [x] 3.1 Rehearsal on two copies with the sockets refused: base equals the live payload; the changed projects
      are the measured 98 and the building records of every licence project
- [x] 3.2 (the smoke passed on the rebuilt page; the browser look waits for the Chrome extension, which is not connected)`node scripts/viewer_smoke.js` on the rebuilt page; the three projects in a browser (圓環103-2, 大龍265,
      木柵623)
- [x] 3.3 AGENTS.md, the two ETL documents, the board rows (steps 39 and 40)
- [x] 3.4 Full suite: 4,984 passed, 4 skipped (1 deliberate, 3 needing the 168 snapshot), 2 xfailed (2027-01-01 22:49)
- [x] 3.5 Merge, rebuild and publication in one sitting, on the user's word (2027-01-01 22:55: merge `1cade7a`,
      emission `1fea8cb`; the live rebuild equals the rehearsal, no request tried; the domain-model page synced after)
- [ ] 3.6 Archive, after the archive of `several-use-permits`
- [x] 3.7 Part 1 of O32 (the user's word, 2027-01-02): the case provenance returns wherever the city
      value backs the rule date (`viewer/app.js`, normalised comparison); 3 tests in
      `test_building_graph.py`; the delta and design carry it. Suite pending the O9 turn; merge and
      push on the user's word
- [ ] 3.8 Part 2 of O32 opens as its own change when the O9 session signals: `links.buildings` carries
      the paired cases; then all acts (branch, tests, code, suite, merge, rebuild, publish, board)
