# One full refresh of all projects (A15, step 8c), 2026-12-25

`scripts/refresh_whole_corpus.py --reset --national` asked both portals again for all 681 projects. The rebuilt payload is compared with the
payload of `290d2aa`, not the caches. A rebuild with the code of `76015b0` and the untouched cache gave the committed payload, so no code change is in the numbers.

`changed-projects.tsv` names each of the 115 changed projects, the cause, and the fields with their case number.

## Cost

| Run | Requests | End |
|---|---:|---|
| 03:39 to 04:35 | 2,446 | coverage guard: 吳興段二小段163-2 lost a 使用核發日期 that was wrong |
| 08:29 to 09:48 | 3,447 | stopped from outside, low memory |
| 09:50 to 10:33 | 1,846 | stopped from outside, low memory |
| 10:35 to 11:37 | 2,724 | exit 0, 681 projects finished |
| **All** | **10,463** | 4.0 hours of running time, 1.37 s for one request, 3 connection errors, no failed project |

204 projects were asked twice, because a stopped slice has no checkpoint. 11.8 requests for one project give about 8,050 requests and 3.1 hours for
one pass without a stop. A slice of 10 projects (`--slices-size 10`) loses less than one of 100 and sends no more requests.

## What changed in the payload

| Cause | Projects |
|---|---:|
| the city or the national portal changed a value | **67** of 681 (city 65, national 16, both 14) |
| only a gap of ours was filled: the portal gave old data that we did not hold | 16 |
| only our derivation: the case list of the national page, or a status word from a header that we held | 31 |
| a correction: 吳興段二小段163-2 held national dates of two neighbours (790-6 and 871-13) | 1 |

No project and no case is gone. One date is gone because the city withdrew it (`11510009`, 申請權變日期 2026/05/14).

| Portal | Data | Projects |
|---|---|---:|
| city | case dates (12 projects, seven of them a new or moved 建照核發日期) or the status text of a case (18) | 25 |
| city | permit data; 29 of the 50 have a new or moved 開工 or 使照 date | 50 |
| national | new approval dates, or a new case in the list of the page | 16 of 656 linked |

## Change rate (for U-D14)

- **Dates and status text: 19 of 527 projects (3.6%) in 49 days, so about 2.1% in 28 days.** These are the projects outside the daily list that were last asked on 2026-11-06.
- **Permit data has no rate.** No refresh read held permit data again before 2026-12-24, so the 50 projects are a backlog of unknown age. 13 of the 335 cases
  that were 施工中 without a 使照 got one (4%).
- 130 of these 335 cases have the header 更新案完成成果備查, so the city calls them complete. Without them: 12 of 205 (6%).
- 29 projects in one night are about 343 requests and 8 minutes.

## Found on the way, not repaired

1. **A finished case reads 施工中.** `schedule_from_top` turns 備查 into 施工中. All 265 cases with the header 更新案完成成果備查 read 施工中 now; 258 did before the pass.
   `09009032` read 完成成果備查 before. 129 of the 265 have no 使照, so each refresh asks for their permit data again.
2. **The view gate dropped `09611281` from 萬隆段二小段623** (56筆 is not a count of that unit). It was put back from the backup, on the user's word: the case
   stays in both projects until the next ingest joins 萬隆519 and 萬隆623. The next full refresh drops it again if it runs before that ingest.
3. **The statistics of seven projects come from another case now**, because `select_best_payload` takes the case with the most values. The base area of 雙園段二小段505 went
   from 3,758.12 to 1,446.12, and the dashboard shows no 開工 date for it any more. The viewer still shows its dates.
4. **`10611122` (學府段四小段125, gazette 2021-05-06) has the dates 2025/05/06 at the city.** Before, the node showed mixed dates of the whole project.
5. A coverage loss stays in the cache after `[STOPPED]`, so the guard does not see it in the next run. Compare with the backup at the end of a pass.
