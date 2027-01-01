## 1. Tests

- [x] 1.1 `tests/test_several_use_permits.py`, red — the own-permit list as records, the lead rules of
      design D4 (使照 day, 開工 day, parcel witness, none), the removal of `ambiguous`, the flag from the
      whole list with one flag per confirming permit, the 福和165 guard of D2, and the assign-on-every-run
      rule of D3 (a reloaded payload's old list does not survive a rebuild)
- [x] 1.2 The viewer tests of the 使照 line: two own permits both show, more than two lead with 「等 N 張」,
      a list of plain numbers reads as records without a day, no text says 無法確定
      (`tests/test_licence_in_graph.py`)
- [x] 1.3 The dashboard test of design D7: the latest own-permit day is the completion date (南港566),
      and the 8m shape stays (福和165's agreed portals outweigh the neighbour's parcel-matched day)

## 2. Code

- [x] 2.1 `urtpe/links.py`: `_attach_own_permits` — the own-permit union (licence-named beside the
      parcel candidates), the record list `{no, date, by}`, the lead rules, `_flag_permit` with the
      whole list; the flag call moved out of `_attach_permit_witnesses`; `_city_permit_date` reads the
      使照 day from the source map as the 開工 rule does
- [x] 2.2 `urtpe/permit_sources.py`: `permit_review_flags` names each confirming permit;
      `select_permit_lead`
- [x] 2.3 `viewer/app.js`: the 使照 line renders the record list as the 建照 line renders `links.licences`;
      the 無法確定 tooltip goes; a plain-number list reads as a record list, and the number that names
      the witness carries the witness's day
- [x] 2.4 `viewer/dashboard.js`: the completion candidate is each record's day (`by: licence` also when
      the portals agree, `by: parcels` under the agreed guard), with the witness-day fallback for a
      payload of an earlier run

## 3. Checks and documents

- [x] 3.1 Rehearsal on two copies with the network blocked: base equals the live payload; the changes are
      the 16 projects of design.md, the two flag changes, and the shape change of the other 336
- [x] 3.2 `node scripts/viewer_smoke.js` on the rebuilt page
- [x] 3.3 AGENTS.md, the two ETL documents, the board rows (step 8z part 2)
- [x] 3.4 Full suite: 4,966 passed, 4 skipped, 2 xfailed (2027-01-01 17:44, after the completion rule)
- [x] 3.5 Merge, rebuild and publication in one sitting, on the user's word (2027-01-01 18:10: merge `67b9a89`,
      emission `061e192`; the live rebuild equals the rehearsal, no request tried)
- [ ] 3.6 Archive, after `use-permit-through-the-licence`, `permit-files-renewed` and
      `licence-numbers-in-the-graph`
