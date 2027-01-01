## 1. Tests first

- [x] 1.1 `tests/test_building_dates.py`: the record shape — a paired building carries `cases` (several rounds
      included), an unpaired one carries none, and the zone's one-area gate is unchanged (ambiguous figure: no
      `zone`, both `cases`)
- [x] 1.2 `tests/test_building_graph.py`: the moved rule date names the supplying building's cases in the
      tooltip (「日期取自案09907222、案11509004·編號848」 for 木柵623's fixture shape) and draws the edge from
      the first case's node; a supplying building without `cases` names no case and draws no edge; the
      city-backed rule date still reads `milestones_source`, not `cases` (D3). Red before the code: 6 failed

## 2. Implementation

- [x] 2.1 `urtpe/links.py` `_attach_buildings`: the record gains `cases` from the paired figures (D1); absent
      when the pairing is empty
- [x] 2.2 `viewer/app.js`: `withLicence` passes the lead building's `cases` as the row's provenance on a moved
      rule date; `buildConstructionChain` takes `case`/`anchored`/`ownerRecno` from it (D2); the dateless 使照
      row keeps its position (D5). 25 + 241 neighbour tests green, smoke green (2027-01-02, commit `eb0551e`)

## 3. Checks and publication (all acts on the user's word of 2027-01-02, after the O9 signal)

- [x] 3.1 Rehearsal on copies with the sockets refused (2027-01-02, offline rebuild, 0 network tries): 681
      projects, ids and order equal; 478 projects changed, 494 building records gained `cases`, **0 other
      diffs** — exactly the measured pairing (the first attempt ran the wrong tree's code through the wrapper's
      cwd and was redone; the wrapper prints which cli.py it loads)
- [x] 3.2 `node scripts/viewer_smoke.js` on the rebuilt rehearsal page: all checks passed
- [x] 3.3 Full suite: part 2's own turn 4,992 passed (1 deliberate skip, 2 xfailed); the joined tree
      (step 35 + parts 1 and 2) 5,008 passed, 1 skip, 2 xfailed (2027-01-02)
- [x] 3.4 Merge, live rebuild and publication in one sitting (2027-01-02, the user's standing word after the
      O9 signal): part 1 `ebc3d50`, part 2 `76b5570` (+`b3f744a`, one dashboard page resolved), emission
      `eb379bb` — the live rebuild equals the rehearsal byte for byte; post_ingest_check green; board rows
      pushed (`d675db5`); the way back is `git revert eb379bb`
