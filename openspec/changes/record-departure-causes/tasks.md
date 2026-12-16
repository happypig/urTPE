## 1. Tests first (pure logic and report)

- [x] 1.1 Write tests for the entry key: land core + latest approval date + release id, never 編號 or `project_id`; the key equals what the report derives for the same family
- [x] 1.2 Write tests for status classification: 事業概要業已失效, 業經本府撤銷核准, 業經本府駁回, 實施者/申請人自行撤回 each map to their class; 幹事會審查, 業經本府核定, 執行階段_更新案已完工 map to no cause and go to candidates
- [x] 1.3 Write tests for announcement matching: a 公告廢止 / 撤銷 title yields the class, action date and effective date; a 公告核定 title yields the approval notice for the same 案名 land core and date; a title with a different count or stage does not match; ROC dates convert to ISO
- [x] 1.4 Write tests for cause precedence: an announced abolition wins over a status; a terminal status wins over none; a family with only a case under review is none_found with that case in candidates
- [x] 1.5 Write tests for the skip rule: a family whose section and first parcel are still printed in the later PDF text gets no entry and is listed as skipped
- [x] 1.6 Write tests for the merge: add-only, a no-op rerun is byte-identical, a differing status is reported and the entry unchanged, output is sorted and stable
- [x] 1.7 Write tests for the report: cause and action date beside a recorded family, 未記錄 for an unrecorded one, none_found distinct from 未記錄, a missing or unreadable file leaves every count unchanged
- [x] 1.7a Write tests for case selection: verb and stage must match (a withdrawn 變更 case never explains a departed 擬訂 row), the gazette's implementer picks between two same-name cases, conflicting terminal classes give none_found with every candidate listed
- [x] 1.7b Write tests for the approval-notice coverage field: complete for approvals dated 2012 or later, partial before
- [x] 1.7c Write tests for the printed cross-check: a live status that differs from the cache is listed, a case the cache lacks is listed, equal statuses print nothing, and a cache `case_headers` value may be a string or a dict with NAME
- [x] 1.8 Write tests for the wiring: `.gitignore` un-ignores `data/departure_causes.json`, and `GENERATOR_PATHS` holds it
- [x] 1.9 Run the new tests and confirm each fails for the missing feature

## 2. Domain logic

- [x] 2.1 Add `scripts/departure_causes.py` with the key, classification, notice matching, precedence, skip rule and add-only merge (pure, no file or network I/O)
- [x] 2.2 Confirm the tests of groups 1.1 to 1.6 pass

## 3. Adapter and report

- [x] 3.1 Add `scripts/build_departure_causes.py`: read the releases as the report does, find departed families per transition, fetch the 12 district tables and the 8 announcement pages (2 s apart, zero rows is an error), search the later PDF text, write the snapshot, print skipped and changed, and print the cache cross-check (read-only, nothing stored)
- [x] 3.2 Make `scripts/release_diff_report.py` read the snapshot and render the cause beside each 消失 family; absent or unreadable file reads 未記錄
- [x] 3.3 Add `data/departure_causes.json` to `GENERATOR_PATHS` in `scripts/publish_release_diff.py` and the negation to `.gitignore`
- [x] 3.4 Confirm the tests of groups 1.7 and 1.8 pass

## 4. Backfill and review

- [x] 4.1 Run the build for every transition with a departed family
- [x] 4.2 Review the 2026-08-27 → 2026-09-24 entries against the 2026-12-16 trace: 25 families, 2 skipped (#8, #9), 15 summary-expired, 4 abolished by notice (#2, #5, #10, and #17 whose 概要 was abolished, so the notice outranks its status), #21 revoked by status with no notice, #13, #16 and #19 none_found with their evidence (measured 2026-12-16: 23 entries)
- [x] 4.3 Render the report to a scratch path and check the cause appears beside each family

## 5. Record and publish

- [x] 5.1 Append the dated entry to `docs/portals/portal_operations_log.md` (the trace, the base rates, the three open cases, the lag between action and departure)
- [x] 5.2 Add one bullet to `AGENTS.md` for the snapshot and its script
- [ ] 5.3 Run the full test suite and `openspec validate record-departure-causes --strict`
- [ ] 5.4 Commit with path-limited paths (the snapshot, the script, the tests, the generator, the docs, the change); stop at git unless the maintainer says to push
