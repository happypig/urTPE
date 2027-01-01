# Design: one stage for each unit

## D1 — the field

`links.stage`, one of the four words: 已完工 / 施工中 / 已領建照未開工 /
已核定未領建照. `links.stage_note`, a list of strings, empty unless a start date
stands before the building permit (D7). The pipeline computes both in
`urtpe/links.py` where the links are attached, and **assigns them on every run**
(`rebuild-renews-cached-values`: the loader restores optional fields, so a
conditional write would keep an old stage for days). The rule is pure: it reads
the project object that the emission holds, nothing else.

## D2 — the rule, single-area units

The dashboard's rule, verbatim, because a Python port of it equals the real
`dashboard.js` on all 681 projects of the payload of 2027-01-01 (measured;
`stage35.py` in the scratchpad). In order:

1. 已完工 — a completion date exists, under the witnesses and the agreed-portals
   guard exactly as `policy-dashboard` describes today, and the licence rule of
   step 8z part 2 (a unit with own use permits is complete only when each of its
   licences has one).
2. 施工中 — a start date exists (a 開工日期 among the case milestones, the unit's
   own city milestones, or `Eng_Start_Date`).
3. 已領建照未開工 — a 建照核發日期 exists **or a building licence of the unit
   exists** (`links.licences`, matched by parcels or named by a permit). This is
   the addition that the review asked for: eight projects hold a licence of
   2026 with no city date (敦化693 `115建字第0078號`) and read 已核定未領建照
   today.
4. 已核定未領建照.

An old `施工中` word of a case does not block a single-area unit: its use permit
is the harder fact (長春764, measured in the O24 review — the review accepts the
permit for five such projects, and the payload of today holds thirteen).

## D3 — the rule, split units

A unit with two or more areas (`implementation_by_area` holds a record for each,
`split-unit-figures`) shows the state of its **current areas**, not the state of
the old buildings that a parcel-matched permit may name:

1. any case of the unit reads 施工中 → **施工中**. The city's word is live for a
   site on the unit's land (大龍265: the old case `10908271` says 施工中 while the
   current areas A/B were approved 2026-11-10).
2. otherwise, 已完工 only when **every area's own case reads a finished word**
   (已完工 or 完成成果備查, `finished-case-status`).
3. otherwise **已核定未領建照** — the current areas stand at their own word
   (懷生16, 萬慶6, 敦化363-1: the areas read 已核定/已核准, the use permits belong
   to the old buildings of the 2017 licences).

The permits and licences of a split unit do not decide its stage at all: no field
links a licence to an area (step 40 measured the same lack), so a permit can name
yesterday's building on tomorrow's land.

## D4 — what each page does

- `dashboard.js`: its stage block goes; each row reads `links.stage`. It keeps
  computing the idle flags from the dates (D6 of `policy-dashboard`), which do
  not move.
- `app.js`: the list badge shows the stage word of `links.stage` in place of the
  date word, coloured by the same mapping (已完工 green, 施工中 red,
  已領建照未開工 orange; 已核定未領建照 renders no badge, it is the default
  state). The 計畫與執行 filter takes its three decided construction options from
  the stage words; the dead-end and track options stay, and 已核定未領建照 stays
  the residual state behind them — every project carries it, so an option of its
  own would displace the planning words that exist today. Filter and badge read
  one field, so they cannot disagree (D4d). *(amended while building, 2027-01-02)*
- Step 33 (O-D35, no code yet) renames the filter to 執行進度 with three groups
  afterwards; this change does not preempt its layout.

## D5 — the measured change (payload of 2027-01-01, before step 40)

The four stages: 351 / 167 / 144 / 19 → **346 / 169 / 139 / 27**
(已完工 / 施工中 / 已核定未領建照 / 已領建照未開工). The board's estimate was
"about 136 / 27 / 169 / 349"; 施工中 matches it exactly.

**The dashboard changes (13 projects):**

| Project | Today | After | Why |
|---|---|---|---|
| 榮星347, 永昌446-1, 三玉482, 蘭雅571, 仁愛654, 通化202, 敦化693, 敦化709-1 | 已核定未領建照 | 已領建照未開工 | a licence of the unit, no city date (D2.3) |
| 大龍265 | 已完工 | 施工中 | a case of the unit reads 施工中 (D3.1) |
| 雙園505 | 已完工 | 施工中 | two cases read 施工中 (D3.1) |
| 懷生16, 萬慶6, 敦化363-1 | 已完工 | 已核定未領建照 | the current areas read 已核定/已核准 (D3.3) |

**The graph changes (21 projects):** the 13 above, plus

- 吉林508, 仁愛687, 木柵623 — the badge says 建照 today, the stage says 施工中
  (the dashboard was right, the review says so).
- 長春764, 臨沂507, 大業314, 南港19-1, 玉泉40, 學府281 — the badge says 開工
  today, the stage says 已完工 (the use permit that the city's date list lacks).

龍泉169 (step 8y) and 敦化693's licence are on the list the review named; the
review's 木柵623 was repaired by step 8z part 2 already.

## D6 — the merged dates and the five inversions

The stage never reads the merged unit dates 建照 / 開工 / 使照 — it reads the
case-level facts and the areas' words — so an inverted pair cannot reach it.
The merged dates themselves belong to step 40 (`building-dates-on-the-graph`),
whose rule (the earliest licence, the earliest start) takes both dates from one
area and so repairs the three mixed pairs of the O25 table (木柵623, 吉林508,
萬慶6). **The two real inversions stay** (仁愛687 `10411031`, 敦化1 `09308061`):
the pipeline names each in `links.stage_note` — "the start 2006-09-22 stands
before the building permit 2006-12-18 of case 09308061" — and corrects nothing.
The visible mark on the pages comes with step 33's 檢查模式, which the user
decided to open only by address; a normal reader sees no extra mark.

## D7 — what the change does not do

- No new stage words. A re-developed split unit that is part old building, part
  new plan shows one word: the word of its current areas (D3). If a reader needs
  the split, the card shows the areas.
- No change to the idle flags, the review times, the timeline or the counts of the
  dashboard: they read the dates, which do not move.
- No filter for the areas, no fifth group. Step 33 owns the filter layout.

## D8 — the user's answers (2027-01-01, before any code)

1. The badge shows the four stage words in full, with today's colours (D4).
2. The filter options change with this change to the three decided construction
   words (已完工 / 施工中 / 已領建照未開工); 已核定未領建照 stays the residual
   state behind the dead-end and planning words, as today — an option for it
   would displace them. Step 33 regroups the filter later. *(amended while
   building, 2027-01-02)*
3. The split-unit fall stands: 懷生16, 萬慶6, 敦化363-1 read 已核定未領建照 (D3.3).
4. The one-area pairing of the merged dates belongs to step 40; this change
   records the two kept inversions in `links.stage_note` and corrects nothing
   (D6).

No question is left open. The tests of section 1 encode these answers.
