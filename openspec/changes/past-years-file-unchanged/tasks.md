"The operator" marks a task that needs the operator's word on that day. No test reaches the network and none counts live data (U-D12).

## 1. Tests first (red before 2)

- [x] 1.1 `tests/test_past_years_file.py`: the header of 2026-12-31, both forms of the name, another year, another length, no length, no name, a name without a year, a held file without a day
- [x] 1.2 The request: the body is not read, the answer is closed, one request; and a normal load
- [x] 1.3 The rule with both pairs: refused with the cause, both files stay; a new year is loaded; the current file never looks

## 2. Code and documents

- [x] 2.1 `urtpe/permit_sources.py`: `same_past_file()`, `fetch_permit_file(rid, unless)`, `renew_permit_files()`
- [x] 2.2 `AGENTS.md`, `docs/pipeline/etl_process.md`, `docs/etl_process.html` (English and zh_TW), `docs/portals/facts_2_portals.md`

## 3. Check

- [x] 3.1 The rule on the held files, read-only, with the header of 2026-12-31
- [ ] 3.2 Full suite in its turn, `openspec validate`, a rehearsal of the archive on a copy

## 4. Release

- [ ] 4.1 The operator: merge
- [ ] 4.2 The first gazette night of 2027 is observed: `refused`, the cause names the unchanged file, and the step is short
- [ ] 4.3 The operator: archive, after `permit-files-renewed` and `building-licence-numbers`
