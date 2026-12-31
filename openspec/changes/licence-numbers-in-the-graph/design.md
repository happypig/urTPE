# Design

## Context

Actors: a reader of the public page. The flow is payload -> `buildConstructionChain(p)` -> the execution column of the graph. Measured on the payload of 2026-12-31, 681 projects:

| 建照核發日期 of the city | Licences | Projects |
|---|---|---:|
| yes | one, of the same day | 503 |
| yes | one, of another day | 14 |
| yes | two, one of the same day | 13 |
| yes | two, both of the same day | 4 |
| yes | three or four | 3 |
| no | one | 8 |
| no | none | 136 |

Every project with a 建照核發日期 has a number.

The use permits: 325 dates of the city or of 都市更新入口網 have one number of the same day or, for 14 of them, of another day; 懷生16 has one confirmed number and one candidate. 3 dates have only candidates, and 16 have none.

## Decisions

### D1. The text

1. One licence: its number. 「（2020/05/22）」 follows when its day is not the date of the city.
2. Two licences: both, in the order of their days, each with its day by the same rule.
3. More: the first one of the city's day, or the newest when no day agrees, and 「等 4 張」. A line with four numbers is wider than the graph of most projects.

### D2. The case goes into the tooltip

「案…·編號…」 says which case gave the date. The edge of the graph shows the same fact, and the tooltip keeps the words. The link of a date without a row of the gazette stays.
The tooltip also names each licence with its day, and says that the numbers come from 建造執照摘要.

### D3. Only with application data

`viewer-applications` says that the page without application data shows what it showed before. So `hasApplications()` decides, as for every new part.

### D4. The eight projects without a date of the city

The graph would show 建照 while the badge and the filter still say 事業計畫. Step 35 (O-D28) calculates one stage for each unit, and it reads the licences. The eight come with it.

### D5. The use permit

The number leaves the text of the date, so the two permits stand in one place. Only `permit_no` is a number of the project. The other entries of `permits` are candidates of the same parcels, often of an older building; the
line does not show them, and the tooltip names them only when nobody could choose.

### D6. 「執照尚未上傳」 only for a new date

The user asked for this text where the city has a date and the building authority gives no number (2026-12-31). On that day 16 projects had a 使照核發日期 and no permit, with dates from 2015 to 2025. **All 16 permits stand in the held
files**, each with the day of the city and with the building licence of the project as `原核發執照` (吉林705: 105使字第0056號 for 101建字第0053號). The parcel match of `permit_sources.py` missed them, so the text would be false
for each. The page cannot see this, but it knows the age of the date: the files are at most about nine weeks behind, and the status page warns after 100 days (`building-licence-numbers`). So the text needs a date of the last
100 days. Today no project has one. The match through the licence is a change of its own, with a rebuild.

## Risks

- **A number of the wrong building.** 232 of the 569 numbers come from the parcels alone, and for 202 of the 537 projects every number does. The rules and their proof are in `building-licence-numbers`; this change shows its result and adds no rule.
- **Conflicts with steps 31 and 32 part A.** They do not change `app.js`. Expect the `?v=` lines, the test counts and the documents.
