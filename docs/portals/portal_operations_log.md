# Portal Operations Log — dated sessions, incidents & campaigns

*Companion to `docs/portals/facts_2_portals.md` (reference) — this file is the append-only operational record. Anchors §6.x / §16-§19 are preserved here so citations like "see §6.7" or "§18 rule 1" keep resolving. New sessions append at the bottom.*

---

## 6. Resolved Findings & Implementation Notes

### 6.1 Provenance & Join *(replaces v1 §6 + §12 — single strategy)*

```
STEP 1: Fix provenance (per-case timelines)
  Taipei: retain [{case_id, name, schedule, milestones: [{label, date}]}]
  Portal: parse view page → {view_id, revisions: [{ordinal, biz_date, land_date}], occupancy_date, basic_data}

STEP 2: Anchor by date (match ±1 day, same-day fast-path)
  141 ↔ node 1219 (核定 2012-08-27 vs 101.08.28)
  142 ↔ node 1037 (核定 2016-08-23 vs 105.08.24)
  144 ↔ node 991  (核定 2017-04-13 vs 106.04.13)

STEP 3: Leftover cases → name-twin fallback
  143 name = 144 name = node 991 name → attach as ghost before 144
  position by its 申請權變 2016/09/22, badge 自行撤回

STEP 4: Merge post-approval
  Portal 使用核發 2016/08/29 → attach to 1st-revision chain (after 142's 核定)
  Case 141 implementation (third.ashx): Eng_Start_Date 2013/09/10 → node 1219 chain (post-核定)
    Ulic_Date 2016/08/29 → matches portal 使用核發, attach after 1st revision
    Base_Area/Landkind* → project-level metadata enrichment
  Cases 142/144: implementation fields empty (tracking on final case only)
  Portal 基本資料 → project-level enrichment | Portal `資料更新日期` → freshness signal
```

**Implementation status (2026-08-24)**: STEP 1 (Taipei half) + STEP 2 are now implemented —
`DiscoveryResult.case_milestones` retains per-case timelines, and
`attach_links_to_projects` anchors each node's case by 核定日期/權變核定日期
(exact, then ±1 day), falling back to the legacy positional heuristic for old
caches (see §6.6). Portal-side revision/basic_data parsing (STEP 1 Portal half)
and STEP 3 ghost nodes / STEP 4 merge remain open.

### 6.2 `jud_ok_date2` Label — `[RESOLVED]` (mapping applied 2026-08-24)

From live `#data2` tab (案件詳細 > 階段辦理過程) `[live-probed]`, case 141:

| API field | UI label | Value |
|---|---|---|
| `jud_ok_date` | **審議通過日期** | 2012/04/16 |
| `jud_ok_date2` | **權變審議通過日期** | 2012/04/16 |
| `comm_hold_date` | 召開審議會日期 | 2011/04/25 |
| `comm_hold_date2` | 權變召開審議會日期 | 2011/04/25 |

**Applied in `STAGE_FIELD_MAP`** (2026-08-24): `jud_ok_date` relabeled `概要審議會通過日期` → `審議通過日期`, and `jud_ok_date2 → 權變審議通過日期` added (regression test `test_stage_field_map_jud_ok_labels`). Note: labels are baked into caches at fetch time — existing caches keep the old label until the bulk discovery refresh. `概要核准日期` mapping candidate `outline_ok_date` is now **evidence-backed** (filled 2001/01/11 on lapsed 概要 case 08909160, live-probed 2026-08-25) — still intentionally not added pending a UI-label confirmation on a 概要-track case detail page.

### 6.3 Withdrawal Date — `[RESOLVED]`: Not Published

Checked all 4 ashx endpoints for case 09811143 `[live-probed]`: `second.ashx` (36 timeline fields → only `Plan_App_Date2`=2016/09/22), `top.ashx` (`phase='C'`, NAME 自行撤回, no date), `third.ashx` & `fourth.ashx` (all empty / no date). Platform records *that* it was withdrawn, never *when*. Best anchor: application date 2016/09/22 + 撤回 badge.

### 6.4 Occupancy Permit — Taipei side exists, in `third.ashx` `[live-probed]`

| Field | Label | Case 141 value | Matches |
|---|---|---|---|
| `Eng_Start_Date` | 開工日期 | **2013/09/10** | — |
| `Ulic_Date` | 使用執照日期 | **2016/08/29** | Portal `使用核發` 105.08.29 ✓ |
| `Report_Date` | 成果報備日期 — **confirmed** 2026-08-25 via site DOM (`id="detail_Report_Date"`); fills in 65/2,951 cached payloads, always after 使照核發 | empty | ✓ label official (§12 #7) |
| `Exe_Way` | 實施方式 | **權利變換** | ✓ |

Only the *completed* case (141) has these; revision cases (142, 144) empty because implementation tracking belongs to the final approved case.

### 6.5 Phase Taxonomy — `[RESOLVED]`: all five phases seen (2026-08-25)

`top.ashx` returns `phase` + `NAME`; NAME decomposes as `<階段名>─<outcome>`
`[live-probed]`.

| Phase | Stage (= NAME prefix) | Example NAME (case) | Confidence |
|---|---|---|---|
| A | 事業概要階段 | 事業概要業已失效 (08909160) | seen |
| B | 事業計畫階段 | 業經本府核定 (11408005); 本府駁回 (09712201) | **seen 2026-08-25** |
| C | 權利變換計畫階段 | 實施者自行撤回 (09811143) | seen |
| D | 事業計畫【及】權利變換計畫階段 (combined track) | 業經本府核定 (11010082, 11008281); 實施者自行撤回 (11010081) | **seen 2026-08-25** |
| E | 執行階段 | 更新案完成成果備查 | seen |

Outcome suffixes observed: 業經本府核定 · 本府駁回 · 實施者自行撤回 · 業已失效.
單元劃定 appears to have no phase code (or is pre-A).

Corrections to the earlier ladder inference (2026-08-25):

- **D ≠ "核定後、執行前"** — D is the *combined* 事業+權變 reporting track;
  both D confirmations carry `uro_chk_date` AND `uro_chk_date2`.
- **Approval does not advance the phase**: case 11408005 has
  `uro_chk_date=2025/08/14` yet stays `phase='B'`; only entering 執行 moves
  the case to E.
- The tracks are plan-stage labels, not a strict temporal ladder (B and C are
  single-track submissions; D is their combined submission).

Local phase predictor (no network, from cached milestones): 核定日期 +
權變核定日期 both present and no 開工 anywhere ⇒ D-shaped; 核定 only ⇒
B-shaped. Corpus scan (2026-08-25): 142 approved-without-開工 projects split
**56 D-shaped / 86 B-shaped**. Milestone shape is not authoritative (a
B-approved case matches the shape minus 權變核定); the real phase costs one
`top.ashx` call per case — relevant to whether `phase` enters the emitted
graph (defer to [5] sync-model design).

Bonus from the original A-probe: the lapsed 概要 was itself **approved**
(`outline_ok_date = 2001/01/11`) before being superseded by the approved
事業計畫 — and `outline_ok_date` is a real, filled timeline field, evidence
for the §6.2 withheld `概要核准日期` mapping.

### 6.6 Session 2026-08-24 — Wrong-Match Bugs + Per-Node Link Fix `[RESOLVED]`

Probing 6 projects for 建築執照/開工/使用執照 across both portals surfaced five bugs
(root causes traced and fixed same day; full inventory in v1 §16).

**Definitive national 推動歷程 vocabulary** (109 cached view pages + live view/136):
only 事業計畫/權利變換計畫 申請·核定日期, 第一次變更…核定日期, **使用核發日期**
(completed cases only), 備註. The national portal **never** publishes 建築執照 or
開工日期 — "all three dates on both portals" is unsatisfiable by design; the only
cross-portal overlap is 使用執照 ↔ 使用核發日期 (dates matched exactly on the two
projects where both sides have them: 河堤段263-19 2021/10/25, 金華段513-3 2019/09/10).

**Fixes applied** (all conformance repairs — no OpenSpec delta needed, same
precedent as §8):

- `data/taipei_case_ids.json`: 河堤段263-19 → view_id 262 + real case_ids.
- `scripts/repair_cache_2026_08_24.py`: 河堤段263-19 result.json corrected
  (view/262, true milestones incl. 使用核發 110.10.25, refreshed view.html —
  parser output on the live page matches exactly); both 河堤段 and 金華段 caches
  gained `case_milestones` (per-case 核定日期) for date anchoring.
- `urtpe/links.py`: `DiscoveryResult.case_milestones` retained in discovery;
  `attach_links_to_projects` date-aligned anchoring (positional fallback for
  old caches without `case_milestones`).
- `scripts/fetch_remaining_national_portal.py`: strict `view_page_matches()`
  (`<parcel>地號` context + `parse_name_id` title section/parcel/count);
  candidates now carry land count.
- Tests: 2 regression tests (date-aligned attach; positional fallback). Suite
  121 passed. Viewer regenerated: 697 resolved / 12 unresolved; verified in
  `data/projects.json` — 河堤段 twur → view/262, recno 1042→10204032 /
  772→10707031; 金華段 recno 1040→10011041 / 797→10011042.

### 6.7 Session 2026-08-25 — Taipei Search Over-Return (unit-level matching) — Evidence & Fix Shape

The Taipei twin of §6.6: the national portal's loose match was fixed, but the
**Taipei parcel search has the same class of problem one layer earlier** —
`search_taipei_cases_api` keeps every `r_progress_detail` case from the search
response without verifying the case's land matches the project's parcel.

**Case study** (user-spotted): 南港區-南港段一小段-520-2地號等18筆 —
**2 recnos but 7 Taipei links**.

| case_id | case (from `Get_updcase_list.ashx`) | land | schedule | verdict |
|---|---|---|---|---|
| 09407070 | 擬訂…**520-2等18筆**…事業**概要**案 (R13) | own | 已核准 | ✅ own 概要 — no gazette node (概要核准 isn't in this gazette family) |
| 09407071 | 擬訂…**520-2等18筆**…事業計畫及權利變換計畫案 (R13) | own | 完成成果備查 | ✅ → recno 1349 (2008 擬訂) |
| 09407073 | 變更…**520-2等18筆**…事業計畫及權利變換計畫案 (R13) | own | 完成成果備查 | ✅ → recno 1303 (2009 變更) |
| 09407110 | 擬訂…**522等45筆**…事業概要案 (R13) | **other** | 已核准 | ⚠️ sibling land group |
| 09407113 | 擬訂…**467等41筆**…事業概要案 (R13) | **other** | 已駁回 | ⚠️ sibling |
| 09509071 | 擬訂…**403-2等28筆**…事業概要案 | **other** | 已失效 | ⚠️ sibling |
| 09607130 | 擬訂…**561等5筆**…事業概要案 | **other** | 已核准 | ⚠️ sibling |

**地號清單 verification** (viewer `parcels`, parsed from the gazette PDF — the
platform's detail page publishes no parcel list; JS-shell confirmed): both
recnos carry the identical 18-parcel list `508-2…521-3` (508-2, 509, 509-1,
510, 511, 512, 513, 518, 518-1, 519, 519-1, 519-2, 520-1, 520-2, 520-3, 520-6,
521-2, 521-3). **Zero overlap** with 522 / 467 / 403-2 / 561.

**Root cause**: the platform's parcel search matches at the **renewal-unit /
district level** — the four siblings share the **R13 街廓** designation (南港
經貿園區特定專用區; detail page: 本府公告劃定 2002/07/12, 區位 R13-3 西側街廓),
a large designated district containing multiple distinct renewal cases. One
searched parcel drags in every sibling case in the district.

**What saved the nodes**: date-aligned anchoring (§6.6) placed only 09407071/73
on their recnos; the contamination is project-level `links.taipei` only — and
symmetric: the sibling projects' own searches cross-contaminate in reverse.

**Fix shape** (small, no spec delta — same category as §6.6): a `case_name`
parcel guard in `search_taipei_cases_api` — keep only entries whose
`case_name` contains `<parcel>地號` (here: keeps exactly 09407070/71/73, drops
the 4 siblings). Caveat: must tolerate notation drift (520-2 vs 520之2) or it
becomes its own false-reject source. Fold into the §12 consolidation library-first
consolidation, where the function moves into `urtpe/links.py`.

**General rule**: project-level `links.taipei` is the **raw search output** and
can legitimately exceed the recno count — the parcel search returns
*application attempts* (概要/lapsed/withdrawn) that never reached the gazette
(e.g. 龍泉段712: 2 recnos, 3 links — lapsed 概要 08909160; this project: own
概要 09407070 已核准). Node-level anchored links are the authoritative
project↔case binding; expect `len(links.taipei) ≥ len(recnos)` as normal.

**Bonus (§6.5 correction)**: probing this family confirmed **phase A = 事業概要
階段** (08909160 on 龍泉段712, live-probed) — see §6.5.

### 6.8 Session 2026-08-26 — Cross-Family Case Pollution & Fragment Families (isolated construction events)

User-reported: isolated 建照/開工/使照 event nodes (no pink source edge) on
金華段513-3, 南港段一小段19-1, 懷生段249, 正義段115. Investigation extended
§6.7 (unit-level search over-return) one layer deeper — the over-returned
cases don't just pollute `links.taipei`, their **construction milestones win
the last-write-wins merge** and render as events attributed to cases that
anchor to no record (or to another family).

**Verification first (10106116, user-suspected wrong anchoring)** — live
probe: 10106116's own case name is 擬訂…**光華段四小段508-6地號等29筆**…
事業計畫案 (已完工) → belongs to 光華段508-6 recno 1064 ✓; its 建照
2019/08/15 is that family's ✓. 寶清段57-13's 建照 2019/08/06 from 10212211 ✓
(per-case cache: only 10212211 carries it). **Data correct — discrepancy
resolved** (the two families' 建照 dates 2019/08/15 vs 2019/08/06 are
coincidentally close).

**Mechanism** (金華段513-3 case study, user-spotted): family 19-1地號等34筆
records 2019/2024/2026; discovery's parcel search returned 10809251 (擬訂…
**101地號等41筆**…， 核定 2022-10-04) because its 41-parcel land list includes
19-1地號. Its 建照 2023/09/20 + 開工 2024/05/21 won the merge (last-write-wins)
but 10809251 anchors to no record (its own PDF record recno 411 lives in the
**fragment family** 南港段一小段-101地號等41筆) → events render isolated.
The construction dates are arguably **correct** for the development (the 2022
approval covers parcel 19-1) — the family structure is what's fragmented:
the 2022 record's name-core (101地號等41筆) didn't similarity-match the
family (anchor parcel changed 19-1 → 101, count 34 → 41).

**Corpus quantification** (1,353 construction slot values):

| Category | Events | Families/Notes |
|---|---|---|
| Anchored (pink edge renders) | 1,191 (88%) | |
| Resolvable-but-unanchored (isolated render) | **162** | **82 families** |
| ├─ cross-family anchored (fragment confirmed) | 118 | 63 families |
| └─ fully unlinked (case anchored nowhere) | 44 | |
| Double-display (same case wins same slot in 2 graphs) | **112** | e.g. 202地號等1筆 ↔ 202地號等12筆 |

**Fragment shapes** (cross-family fragments classified by
district/section/anchor-stem + parcel overlap):

| Shape | Events | Families | Parcel overlap vs fragment | Reading |
|---|---|---|---|---|
| A: same stem, count drift | 31 | 12 | avg 3.5 (max 18) | same unit, count drift — merge candidates (202地號等1筆 ← 12筆) |
| B1a: same section, parcel changed, overlap > 0 | 11 | 5 pairs | 3–8 | same unit, anchor parcel changed — merge candidates (福和段10-1 ← 165; 犁和段102 ← 165; 玉成段545 ← 560) |
| B1b: same section, parcel changed, overlap = 0 | 55 | 36 pairs | 0 | **foreign-case pollution** — 正義段115/132/243 all take 11102211 (133地號等1筆's case); 長春段35 ← 12-1; 中正段68 ← 66 |
| B1c: same district, section changed | 19 | 13 | 0 | likely pollution (982-8吉林段 ← 133正義段) |
| B2: cross-district | 2 | 1 | **26/26** | 懷生段249: 大安區 vs 中正區 — identical parcels/stem/count, **definite merge miss** (district label conflict) |
| fully unlinked | 44 | — | | winner case anchored nowhere |

**Data-quality risk (B1b)**: foreign cases' construction dates overwrite the
family's own via last-write-wins — 正義段115's graph shows 建照 2024/10/07
from 11102211 (133地號等1筆's case). Open question: does 11102211's land list
include 115/132/243 (one big case → dates shared) or not (search false
positive → wrong dates)? Decides pollution severity.

**Fix direction** (needs OpenSpec change; touches `official-link-discovery`
+ `case-merging`):
1. Taipei case-search strictness — extend the §6.7 `case_name` parcel guard
   to reject cross-family cases (the 44 fully-unlinked + 55 B1b events are
   the pollution tail; §6.7's sibling-概要 case is the same disease).
2. Fragment-family merge candidates — a fragment whose discovered cases all
   anchor inside a main family (A / B1a / B2 shapes) becomes a merge
   candidate, review-flagged 臨界對-style (shape A/B2 are near-certain;
   B1a needs the parcel-overlap threshold).
3. Viewer already renders honestly (案… provenance, no false edges) — no
   viewer change needed for this layer.

**Fix applied** (2026-08-26, OpenSpec change `fix-cross-family-case-pollution`):
- `search_taipei_cases_api` parcel guard implemented (§6.7 extension):
  `urtpe/links.py:_case_name_carries_parcel` + `normalize_parcel_token`
  keep only cases whose `case_name` contains searched parcel (mono part,
  full-width↔ASCII, 之↔- tolerant). `DiscoveryResult.search_rejected`
  captures rejected entries for fragment-detection evidence.
- `detect_fragment_families()` + `_flag_fragment_families()` in
  `urtpe/links.py`: families whose all cases anchor in exactly one other
  family get `review_flags` on anchor records (臨界對-style, no family
  mutation).
- Regen completed (709 caches refreshed, 685 resolved, 24 unresolved).
- **Post-fix corpus metrics**: isolated events **162 → 73** (55%↓),
  families with isolated **82 → 32** (61%↓), double-display **94 → 40**.
- **11102211 verdict**: cache shows it is 133地號等1筆's case — does NOT
  contain 115/132/243 parcels. The B1b pollution was search false positive
  (overlap=0), not a shared big case.
- **Motivating families verified**:
  - 正義段115: 11102211 rejected (kept 10105242, 11008311)
  - 南港19-1: 10809251 rejected (kept own 3 cases)
  - 南港101: own 10809251 wins 建照; fragment-flagged → 19-1
  - 懷生段249: 中正區↔大安區 mutual fragment flags (pair-A, 4 shared)
  - 金華段513-3: 3 own cases (09201072, 10011041, 10011042), 建照 from
    10011041 (no foreign pollution)

### 6.9 Session 2026-08-26 — Per-Record Snapshot Emission Fix + `Exe_Way` Vocabulary `[RESOLVED]`

User question "why can't we have the needed callout?" exposed an emission bug:
`complete-viewer-field-labels` task 10.2 ("additive optional node field") was
checked off, but only the domain half landed — `attach_links_to_projects` sets
`member.implementation` (links.py:974) while `build_project_graph` serialized
only `node["links"]`. The viewer guards callouts on `n.implementation`
(app.js), so 0/1,419 nodes rendered one despite 689/709 projects carrying
project-level data.

**Fixes** (conformance repair — the archived change's spec already mandates
per-record snapshots; same precedent as §8):

- `urtpe/graph.py`: emit `node["implementation"]` when the record carries a
  snapshot (additive optional; schema unchanged).
- `urtpe/cli.py` `_load_projects_from_js`: restore record-level snapshots and
  project-level `implementation`/`rewards`, so a `--from-js` regen is lossless
  even without `--links` (attach overwrites when it runs).
- Tests: node-emission regression in `tests/test_links.py`; loader round-trip
  in new `tests/test_cli.py`. Suite 187 passed.
- Regen (`--from-js --links --viewer`, cache-first): **0→1,345/1,419** nodes
  with snapshots. Unblocks `refine-event-source-edges`, whose proposal wrongly
  assumed this emission had already landed.

**Correction to §11**: live probe of `get_project168_top.ashx` (2026-08-26,
case 10203161) shows its keys are `CASE_ID/CASE_NAME/PLACE/EXE_NAME/NAME/
phase/STYLE/<stage dates>/rm_lastestState` — **no `Exe_Way` field**. The
§11 row's `Exe_Way` was a misread of `EXE_NAME` (= 實施者名稱). 實施方式 lives
only in `third.ashx`.

**`Exe_Way` corpus vocabulary** (scan of all cached third.ashx payloads,
2026-08-26):

| Scope | Coverage | Distinct | Top values |
|---|---|---|---|
| All payloads | 2,682 | 23 | 權利變換 1,749 · 協議合建 423 · 事業計畫及權利變換計畫 176 |
| 現況 (anchor) node's own case | 656/709 projects (53 without payload) | 19 | 權利變換 381 · 協議合建 159 · 事業計畫及權利變換計畫 25 |

Full value set: 權利變換 · 協議合建 · 事業計畫及權利變換計畫 · 事業計畫 ·
權利變換計畫 · 自行興建 · 設定地上權 · 自地自建 · 委託興建 · 聯合開發 ·
臺北市政府自行興建 · 所有權人(臺北市)自行出資 · 依公共工程採購標準編列預算實施 ·
權利變換(變更為協議合建) · 協議合建或權利變換 · plus mixed combos
(部份/部分 權利變換+協議合建).

⚠️ **Not normalized**: the mixed-combo family appears as ~8 spelling variants
(部份 vs 部分 × `、` `,` `，` separators). Anything that groups/filters by
`Exe_Way` must fold these first — relevant to any future way-based viewer
grouping or statistics.

Also confirmed: the 現況 milestone itself carries **no** 實施方式 — `top.ashx`
`NAME` is a stage+status string only (`<階段>─<outcome>`, §6.5); the plan-type
proxy appears solely in case/portal titles (事業計畫 vs …及權利變換計畫;
portal index: 56 / 53 of 110).

### 6.10 Session 2026-08-28 — Coverage Audit + Second Cache-Wipe Regression (§18 recurrence)

A 4-category unresolved/unfetched audit (measured live from `data/.link_cache` +
`viewer/projects.data.js`, 2026-08-28 ~00:58, while the case-name harvest ran —
single-writer rule enforced) returned:

| # | Category | Total | Unresolved/unfetched | Reading |
|---|---|---|---|---|
| 1 | Projects | 709 | 24 (`status != resolved`) | 9 × Taipei read-timeout (transient) + 15 blank-error = the §16.1 count-drift/unparseable cohort; 0 missing cache dirs |
| 2 | Records | 1,419 | 50 | records under the 24 unresolved projects; clears automatically with #1 |
| 3 | 相關連結 case_ids | 1,967 | 288 unnamed | 287 sat in ~108 projects the running harvest hadn't reached (self-healed ~01:08); 1 true orphan `11503006` (中山段一小段639地號等12筆) — search endpoint never returned it (115-era index lag); retry `harvest_case_names.py --pid … --force` later |
| 4 | `twur` links | 709 | **592 missing (117 present)** | **not a backlog — a fresh §18-class wipe, see below** |

Audit mechanics worth keeping: cache lookups must use the sanitized id
(`re.sub(r"[^\w\-]", "_", pid)`, `links.py:_project_cache_dir`) — one project_id
contains a literal `?` (寶清段一小段51-13地號等?筆), so raw-id paths silently
miss.

#### Root cause — §18 recurred, bigger (wipe 2026-08-26, found 08-28)

`scripts/regen_links_2026_08_26.py` (§6.8 re-merge pass) unlinked **all 709
`result.json`**, then re-ran `LinksDiscovery`. Discovery resolves a view_id only
via `portal_index.json` (110 entries) + fallback JSON (3) — the exact §18
mechanism (`links.py:565-585`) — so every targeted-fetch mapping died with its
cache. The same-day viewer emit propagated the regressed state. §6.8's "709
caches refreshed, 685 resolved" was true for the *Taipei* side and masked the
national collapse — status masking again (§8 masking layer 1). The §12 #1
coverage guard still doesn't exist, so the drop ran unnoticed for ~2 days. And
§18 rule 1 / §19 #7 (back up, then diff coverage) were not followed this time:

| Measure | §16.1 peak (08-26 00:19) | Live (08-28) |
|---|---|---|
| `twur_url` / `national_milestones` | 581 (82%) | **117 (17%)** |
| `使用核發日期` | 248 (33%) | **6 (1%)** |

**The peak 581 state exists in no backup** (best: `.link_cache_backup_20260825_matcher` = 302).

#### Recovery assets

- Backups: `backup_20260824` (292-era) · `backup_20260825_matcher` (**302**, best) ·
  `backup_20260826_fix` (109, post-wipe, useless) · `.link_cache_wip_20260827` (9).
- **399 cached `view.html` survive** — the regen deletes only `result.json`. 282
  of the 592 twur-less projects have one → view_id + 推動歷程 re-derivable
  **offline** (§8 backfill precedent). Offline ceiling ≈ 399.
- The no-match ledger (127 negatives) is the genuine-absence set (§16.1);
  previously-*matched* projects are not in it, so a `fetch_remaining` re-run
  re-probes and should re-match the ~464 lost links (~15 h at 1-3 min
  intervals; idempotent, ledger-suppressed skips sleep 15-45 s).

#### Remediation order

1. Wait for any running crawl (single-writer, §17).
2. **Build the §12 #1 coverage guard first** — this is the second unguarded wipe.
3. Offline `view.html` backfill for the 282 (one-off script, no network).
4. Re-run `scripts/run_links_from_js.py` for the 24 unresolved (resumable,
   cache-first); stubborn ones via `--add-mapping-file` (count-tolerance per §16.1).
5. Overnight `fetch_remaining_national_portal.py` for the remainder.
6. Re-emit viewer; re-run this audit — expect 0/0/1-orphan/ledger-tail.

**Progress (2026-08-29, step 4 — unresolved retry)**: 24 unresolved caches backed up
(`data/.link_cache_backup_20260829_retry/`) + deleted + re-discovered via
`run_links_from_js.py` (cache-first, single writer). Result: **1 recovered**
(文山區興安段84 — was blank-error), 3 re-resolved their national side from the
portal index (view/1176, view/1172, view/1083), 11 caches merge-backed with
harvested `candidate_names`/`search_rejected` (monotonic: 685→686 resolved,
twur/milestones/使用核發 unchanged). Remaining 23: **13 search read-timeouts**
(§6.7 endpoint stalls on these sections at night; the same queries served the
08-27 name harvest at ~2.3 s each — retry in a calm window) + **10 blank**
(§16.1 count-drift/unparseable cohort; 3 of them already carry twur+milestones —
only their Taipei side is empty → §12 #4 count-tolerance or `--add-mapping-file`).

**Progress (2026-08-29, steps 3+4 — backfill + sweep)**: offline `view.html` backfill
(`scripts/backfill_twur_from_view_html_20260829.py`) restored **282** twur
(117→399, 0 identity mismatches — every cached page passed strict
re-validation; 使用核發 6→191). Viewer cache-synced pre-sweep. Overnight sweep
(`fetch_remaining_national_portal.py`, 02:45–07:00): **processed 133/180,
updated 119, 0 failures, 0 WAF resets** → **twur/milestones 561/709 (79%),
使用核發 242 (34%)** — near the §16.1 peak. Remainder: 47 unprocessed +
ledger tail re-enters after the 14-day TTL (709−561 = 148 twur-less).

**Post-deadline pass (2026-08-29 ~07:00–08:25, unlogged — pane only)**: a second
sweep window ran the remaining queue to exhaustion — **+43 matches**
(399+119+43 = 561), ledger 127→**147** negatives, viewer re-emitted 08:25:42.
Origin: my §12 playbook reply was pasted into the sweep pane; PowerShell
executed its command lines from the input buffer once the overnight sweep
exited at the 07:00 deadline (the playbook's `run_sweep_until.py 22 30`-style
invocation has no log redirect — hence no sweep-log entries). Later pasted
sweep invocations printed "No candidates to process" (queue exhausted by then).
**Campaign converged**: all 148 twur-less projects are ledger-recorded
negatives (genuine absences / gazette lag), coverage stands at
**561/709 (79%), 使用核發 242 (34%)** — within ~20 of the §16.1 peak.
Further sweeps are no-ops until the 14-day TTL lapses or §12 #4 count
normalization recovers the delta.

**Final audit (2026-08-29 09:00, rerun of the §6.10 snapshot)**: unresolved
projects **24→23** (records 50→49), 相關連結 unnamed **288→3** (orphan
`11503006` + 2 on a no-search ledger-negative), twur missing **592→148** (all
ledger negatives). Residuals are data-boundary, not process gaps.

**Quick wins (2026-08-29 ~15:00, pre-backed-up to
`.link_cache_backup_20260829_quickwins`)**: (a) daytime retry of the 15
timeout caches — **8 recovered** (686→**694 resolved, 97.9%**; the night-stall
theory confirmed — same queries pass in the afternoon), merge-back restored
the 8 sweep-gained twur (561 held); (b) the 3 unnamed case_ids backfilled from
`get_project168_top.ashx` `CASE_NAME` (§11; the search endpoint skips them but
the case-header API doesn't — note `r_progress_detail.aspx` <title> carries
only the site name, useless for extraction) → **category 3 = 0**. Viewer
re-emitted (694/561/242). Remaining: 15 unresolved (7 timeout — keep retrying
in calm windows; 8 §16.1 cohort), 148 twur-less ledger negatives. Also
repaired: a stray `++++…` line had been prepended to `urtpe/models.py`
(14:03, editor slip) breaking all `urtpe` imports — removed, suite 238 passed.

**Category-1 round 2 (2026-08-29 afternoon)**: the afternoon retry had already
cleared every timeout error (remaining 15 all blank-search). New lever —
`scripts/resolve_via_view_links_20260829.py`: for unresolved projects that
carry a twur view_id, pull 相關連結 case links off the portal view page
(cached `view.html` or one fetch), attach per-case `second.ashx` milestones +
`top.ashx` CASE_NAME, resolve. **+2 recovered (長安454 ← case 11407047,
玉成733 ← 11108191/21 milestones) → 696/709 resolved (98.2%)**; the other two
twur'd unresolved (臨沂412/view/1172, 玉成253-1/view/856) already carry their
page's case links but with empty milestone payloads. Viewer re-emitted.
⚠️ **Operational hazard found**: hand-written caches with a wrong key
(`milestones_taipei` vs the dataclass's `taipei_milestones`) are silently
`TypeError`-swallowed by `load_project_cache` (links.py:986) → cache miss →
live re-crawl **clobbers the hand edit** on the next regen. Validate
hand-writes against `DiscoveryResult(**data)` before trusting them.

### 6.11 Session 2026-08-29 — 崇仁新村 Exception Resolution (未解析-1354) `[RESOLVED]`

User-identified exception: 未解析-1354's 案名 (變更臺北市萬華區**崇仁新村**都市更新事業計畫及權利變換計畫案) carries **no 地號** — but the land is user-verified (臺北市萬華區崇仁新村青年段一小段711-3、青年段二小段18地號土地), and it is the same renewal unit as the sibling family 萬華區-崇仁新村青年段一小段-711-3地號等2筆 (recno 1399, 擬訂 2005).

**Two stacked platform mismatches, probed live**:
1. **Section drift** — the PDF-derived section `崇仁新村青年段一小段` returns **0 hits** (village prefix is not part of the platform's section vocabulary); the correct section is plain `青年段一小段`.
2. **Parcel-less case names** — the real cases were found instantly with 青年段一小段/711-3: **09112120** (擬訂崇仁新村…, phase=E 已完工, 22 milestones) + **09112121** (變更崇仁新村…, phase=E, 11 milestones) + 089106 (更新地區劃定) — but their names carry **no 地號**, so the §6.8 parcel guard would reject them on any automated run.

**Resolution** (`scripts/resolve_chongren_exception_20260829.py`): treated as a curated exception — both cases attached to both project caches (09112120→recno 1399, 09112121→recno 1354 via node anchoring; project-level `links.taipei` = raw output per §6.7 general rule), per-case milestones + CASE_NAME + third.ashx implementation attached, every write validated against `DiscoveryResult(**data)` (the §6.10 hazard guard). **未解析-1354 and the 崇仁新村711-3 sibling both resolved → 698/709 (98.4%)**, regen verified: `node links = [['09112121']]` / `[['09112120']]`.

**Generalizable lessons** (candidates for §12 #4 / consolidation):
- 未解析-1354's land cell was empty because the parser couldn't split a two-section land string — the land itself was in the project **name**. A name-derived land fallback for empty land cells would have prevented this class.
- Section-drift (崇仁新村 prefix) + parcel-less names is a shape, not a one-off: the remaining 11 unresolved are likely similar curated-exception candidates.



---

---

## 16. Targeted Fetch Campaign — `fetch_remaining_national_portal.py` (2026-08-24)

The OpenSpec change `fetch-remaining-national-portal` (archived
`2026-08-24-fetch-remaining-national-portal`, spec synced to
`openspec/specs/fetch-remaining-portal/spec.md`) produced a time-bounded,
sequential fetcher. It replaced the dead bulk-crawl path (§9) with per-project
targeted search: `?title=<section>&city_id=2` → candidate view_ids → fetch each
→ strict parcel+地號/title match (`view_page_matches`, §6.6) → parse 推動歷程 →
merge into `data/.link_cache/<project>/result.json` → auto-regenerate viewer.

### Run log

| Run | Window | Deadline | Processed | Updated | Failed | 使用核發 found |
|---|---|---|---|---|---|---|
| 06:30 run | ~4.5 h | 06:30 | 62 | 62 | 0 | 13 |
| 17:00 run | ~10.5 h | 17:00 | 109 | 109 | 0 | +45 (→58) |
| Final run (2026-08-25, post-§18-restore) | ~5-7 h | 07:00 | 373 (full queue) | 10 | 0 | +5 (→63) |
| Matcher-fix W1 (2026-08-25, post `fix-targeted-portal-matcher`) | ~13:00→22:30 | 22:30* | 353 | 252 | 0 | +160 (→223) |
| Matcher-fix W2 (2026-08-25 night, killed early, **no log redirect**) | ~17 min | — | n/a (ledger shows negatives only) | ~1 | 0 | (folded into W3 count) |
| Matcher-fix W3 (2026-08-25/26) | ~23:15→00:19 | queue exhausted | 38 (115 ledger-skipped) | 26 | 0 | (→248) |

\* daytime launch — deadline overridden via `scripts/run_sweep_until.py HH MM`; everything else identical to an overnight run.

Intervals: 06:30/17:00 runs at 3-5 min; final run **calibrated down to 1-3 min
(matches) / 15-45 s (skips)** after a 10-project probe — ~1,491 requests in the
final run with **zero WAF resets**, so the shorter intervals are now standing.
Skips also sleep now (earlier versions bypassed the interval on no-match, a
bulk-crawl-tempo gap). `processed` counts all candidates from the final run on
(earlier runs counted matches only).

### Cumulative coverage

| Metric | Pre-campaign | After 06:30 | After 17:00 | Final (2026-08-25) | Post matcher-fix (2026-08-26) | Coverage |
|---|---|---|---|---|---|---|
| Projects with `twur` | 118 | 183 | **292** | **302** | **581** | 82% of 709 |
| Projects with `milestones_national` | 109 | 183 | **292** | **302** | **581** | 82% |
| Projects with `使用核發日期` | 0 | 13 | **58** | **63** | **248** | 33% |

*(The §18 regression briefly dropped these to 109/109/1 between the 17:00 run
and the final run; the §18 restore brought them back to 292/292/58 before the
final run added +10/+10/+5.)*

*(**Superseded 2026-08-28**: the §6.8 re-merge regen of 2026-08-26 re-ran the
§18 wipe mechanism — live caches now hold **117 / 117 / 6**. Peak-state backups
do not exist; recovery plan in §6.10.)*

`twur` ≡ `milestones_national` since the 06:30 run: the earlier 9-project gap
(118 vs 109) was corrupted caches (gzip bodies saved as replacement-mangled
text by the pre-gzip-fix code path, §8); the backfill re-fetched and repaired
them.

### Remaining work

- **Campaign converged (2026-08-25)** — the full queue was consumed: 373
  candidates processed, 10 new matches, 0 failures. Re-runs are now cheap and
  idempotent (queue ≈ 0; the no-match ledger suppresses re-probing) — useful
  after any matcher improvement to sweep the reject population.

#### Why the ceiling is 302, not 709 — the portal's bimodal Taipei coverage

Year histogram of matched vs unmatched (by 現況 year, final state):

```
            matched  unmatched
2002-03        7      0     ◀ back-filled anchors (view/1-8…)
2004-21      ~10    ~290    ◀ REGISTRY HOLE — approvals never entered
                            into the national registry
2022-26      285     93     ◀ live-feed era (2026 tail = gazette lag)
──────────────────────────
TOTAL        302    407
```

- The 2004-2021 hole (~250-290 projects) is the **portal's genuine boundary**:
  twur.nlma.gov.tw is a separate registry Taipei reports into, not a mirror of
  the city's approved-cases list. Those projects keep complete **Taipei-side**
  data (697/709 have full 階段辦理過程), so the analytical loss is minimal.
- 2026 tail (~15) = gazette lag; a re-run months later picks them up
  (the no-match ledger's `--reprobe-days` makes this automatic).
- Recoverable remainder: §12 count normalization over the strict-reject
  population. Everything else is the portal's recorded boundary.
- **§12 count normalization** — the main remaining coverage lever: a
  recoverable fraction of the ~1,108 strict-rejects in the final run are
  count-drift false rejects (金華段 11 vs 13 筆 pattern).
- **`update_project_cache` now also persists the matched `view.html`** — caches
  are self-contained for future re-parses (parser fixes no longer require
  re-fetching). The CLI's `save_project_cache` already had this behavior.
- Expected no-match tail: projects predating the portal, renamed/re-parceled
  units, and genuinely absent cases — the strict matcher correctly rejects
  ambiguous hits (e.g. 桃源段四小段154, 長安段一小段721 in the 15-sample probe).
  Live-probed 2026-08-25 ~03:15 (通化段六小段218-1, 康寧段三小段821): rejections are
  genuine absences — searched pages contain no trace of the target parcel in
  any notation; no hyphen/之 normalization gap.
- **No-match ledger** (`add-no-match-ledger`, implemented + archived
  2026-08-25 as `2026-08-25-add-no-match-ledger`, spec synced to
  `openspec/specs/fetch-remaining-portal/spec.md`): every
  no-match is recorded to `data/.link_cache/no_match_ledger.json` (atomic
  write, corrupt-file quarantine) and candidates probed within `--reprobe-days`
  (default 14; `0` disables skipping) are excluded at candidate-load time;
  entries clear on match and a run-start sweep drops projects that gained twur
  elsewhere; summary reports processed / updated / skipped. Ledger writes obey
  the single-writer rule like everything else on `.link_cache`. This ends the
  churn where each batch re-probed the same dead heads before reaching untried
  candidates.
- Script deadline is a constant pair (`DEADLINE_HOUR`/`DEADLINE_MINUTE`,
  currently 07:00).
- Dry-run mode (`--dry-run`: first 3 candidates, no sleeps) and
  `--max-projects N` available for sampling before a long batch.

#### §16.1 CORRECTION (2026-08-25/26, post `fix-targeted-portal-matcher`) — the hole was mostly matcher rejects

The ceiling analysis above was **wrong**: it attributed unmatched projects to
portal absence without testing whether the strict matcher could have matched
them. It couldn't — two latent defects rejected nearly everything:

1. **Parcel extraction** read the *last* enumerated parcel from land strings
   ("599、599-1、…、623地號" → `623`), guaranteeing title mismatch; the anchor's
   named first parcel (`599`) is what pages are titled after.
2. **Count comparison** pitted text `'27'` against parsed int `27` — always
   unequal, rejecting every counted candidate even with the right parcel.

Only ~8 of 363 candidates could pass as written. Failures printed as ordinary
no-matches, so the rejection looked like absence. Motivating case:
松山區-寶清段四小段-599地號等27筆 — searchable at view/30, first result, yet
unlinked (§0 row).

Post-fix sweeps across three windows (see run log above; single writer
throughout, 0 failures, viewer regenerated per window — final emit
2026-08-26 00:19):

| Metric | Pre | Post | Δ |
|---|---|---|---|
| Projects with `twur` / milestones | 302 (43%) | **581 (82%)** | +279 |
| 使用核發日期 | 63 | **248** | +185 |

New links by anchor era: **2004–21: 230 · 2022+: 49 · 2002–03: 0** — the
"registry hole" cohort supplied 82% of recoveries. Revised boundary statement:

- 2002–03 back-fill anchors: fully matched since the original campaign.
- 2004–21: partially covered all along; the *genuine* remainder is only what
  post-fix probing still rejects — **127 ledger negatives** recorded tonight.
- 2022+ live feed: near-saturated; residual tail is gazette lag re-picked
  automatically via `--reprobe-days`.

State after W3: **128 projects without twur**, nearly all ledger-suppressed
recent negatives rather than unprobed work; they re-enter after the 14-day TTL
or a forced `--reprobe-days 0` pass. Truncation notes fired on 6 searches where
>8 results existed (W1, `--max-probe` default 8). 寶清段599 was linked via the
production path right after W1's deadline to close this section's motivating
case. Next levers: §12 #4 count normalization over remaining strict-rejects;
§12 #3 consolidation moves this matcher library-first.

#### Post-W3 residue census (2026-08-26 00:19 emit)

The 128 twur-less projects by anchor era (census over `viewer/projects.data.js`):
**2004–21: 95 · 2022+: 33** — even post-fix, the hole cohort dominates the
remainder; these are ledger negatives re-probed once per TTL window, and the
2022+ tail is largely gazette lag rather than absence.

Separately, the **18 Taipei-unresolved** projects (§12 #12; no `links.taipei`
at all) break down by cause: **parcel-count drift** between case name and
gazette (臨沂段三小段412等**12筆(原11筆)** · 復興段一小段3等**2筆(原5筆)** ·
玉成段三小段711-3等**27筆(原24筆)**), and **unparseable land-core keys**
(內湖區東湖段一小段「地號等?筆」; 萬華區崇仁新村 village-style naming → the
literal `未解析-1354` row). 9 of the 18 are *also* twur-less. The same
count-tolerance logic that recovered the portal side (§16.1) applies here —
this census is the evidence base for the §12 #4 / §5 open row.

### Observations from live runs

- 使用核發日期 yield concentrates in projects with 現況 ≤ ~2023 (construction
  completed); the newest-first ordering front-loads 申請/核定/變更 milestones
  and the occupancy dates arrive as the queue reaches older cohorts.
- Multi-revision rollups are common on older cases (up to 第四次變更 observed,
  e.g. view/327 with 12 milestones incl. 使用核發 112.05.31).
- No WAF resets encountered at 3-5 min intervals across ~171 sequential
  project fetches (each = 1 search + 1-5 view-page probes).

---

## 17. Cache Concurrency Incident (2026-08-24 ~21:23) — Root Cause, Repair, Rules

### What happened

Four processes wrote `data/.link_cache` concurrently: two `--dry-run` invocations
of the fetch script and the two `urtpe.cli --from-js --links` regeneration
subprocesses they spawned. Shell-timeout kills orphaned the CLI children (the
parent dying does not kill the child on Windows), producing:

1. **Orphaned children kept running** — `regenerate_viewer` spawns the CLI with
   `subprocess.run(capture_output=True)`; when the shell timeout killed the
   dry-run parents, the CLI children survived (Windows does not kill child
   trees) and kept working. *Correction (2026-08-25):* the earlier "pipe
   deadlock" read was wrong — the CLI's progress output is a few hundred bytes
   and can never fill the 64 KB pipe. The observed "CPU 0, no sockets" state
   was an orphan sitting in `time.sleep`/network waits during **live discovery
   over ~283 cache misses** (~5-6 s each ≈ 25-30 min of legitimate work). One
   orphan completed at 29 min and wrote the viewer correctly; the second was
   killed prematurely under the wrong diagnosis. The real orphan hazards are
   (a) it keeps writing caches with nobody supervising, and (b) under
   concurrent writers it participates in the race — hence the kill-the-tree
   and single-writer rules below.
2. **Torn reads → spurious cache misses** — while siblings mid-write `result.json`,
   `load_project_cache` hit partial JSON → `JSONDecodeError` → cache miss →
   `discover_project_links` re-ran **live**.
3. **Poisoned re-discovery** — the live path's `fetch_view_page` read the URL-cache
   files in the cache root: **75 of 126 were gzip bodies saved as
   replacement-mangled text** (pre-gzip-fix era, §8's sibling). The parser read
   garbage → `{}` milestones → `save_project_cache` overwrote good caches.

### Damage

| Measure | Count |
|---|---|
| `<project>/{result.json, view.html}` pairs rewritten | 62 |
| …wiped (`national_milestones` emptied) | **47** |
| …survived with milestones intact | 19 |
| Corrupt URL-cache files (removed) | 75 of 126 |

Viewer `projects.data.js` (written 21:45 by the completing CLI, which had
cache-hit the good state before the race) was **never damaged**: 292/292/58
intact. `data/projects.json` went stale until the next clean emission.

### Repair (verified)

- `scripts/repair_wiped_caches.py`: re-fetched view pages fresh for all 47
  twur'd-but-empty caches → **`repaired: 47 · still-empty: 0`**; post-check:
  0 caches with `twur_view_id` + empty milestones.
- Deleted all 126 URL-cache `*.html` files (poison source gone; fresh fetches
  on any future cache miss parse correctly).

### Silver lining — unplanned bulk refresh

The surviving orphaned CLI (PID 315812, started 23:14) kept running live
discovery over the ~283 unreadable caches with the **fixed parser and the new
`STAGE_FIELD_MAP`** — an unplanned bulk refresh. Progress observed: 471 → 657/709
cache hits (~190 caches/hr), 52 remaining at last check. Its eventual emission
carries corrected `審議通過日期`/`權變審議通過日期` labels and freshened Taipei
timelines for the re-discovered cohort. *(Caveat: this same run, relaunched after
all 709 `result.json` were backed up + deleted, also produced the §18 regression —
the Taipei-side gains are real, but national coverage collapsed. See §18.)*

### Rules going forward

1. **Single-writer rule**: never run the fetch script and any `urtpe.cli`
   discovery concurrently — one writer on `data/.link_cache` at a time. The
   fetch script's auto-regeneration at deadline is the sanctioned hand-off.
2. **Kill order**: if a fetch/CLI process must be stopped, kill the whole tree
   (parent + children); a killed parent with a live child is the worst state.
3. **Hardening (§12 hardening item) — `[RESOLVED]` (2026-08-25)**: `regenerate_viewer` now
   redirects child stdout/stderr to `data/.link_cache/regen_log.txt` (append)
   instead of `capture_output` pipes and raises the timeout 300 s → 1800 s.
   Not deadlock-class (see corrected #1) — the point is that an orphaned child
   can always finish writing, stays observable in the log, and legitimate slow
   regenerations don't time out into silent "viewer not refreshed" states.
4. **Corruption signature**: a cache/view file starting `\x1f\xef` (mangled gzip
   magic) is unrecoverable text-mangled binary — delete and re-fetch, never parse.

### Addendum — curated-mapping direct edits (`data/taipei_case_ids.json`)

Raised during the 2026-08-24 session: "is it OK to edit the fallback mapping
directly, without root-causing first, while `fetch_remaining_national_portal.py`
was running until 22:00?" Answer, now on record:

1. **Race safety**: the fetch script NEVER reads `taipei_case_ids.json` — its
   candidates come from `viewer/projects.data.js`. The only reader is discovery
   (`load_fallback_mapping`), which runs inside the script's final
   `regenerate_viewer`. So a mid-run edit cannot race the campaign's writes.
2. **But it is not consequence-free**: the final regenerate re-runs discovery,
   which reads the mapping — a mid-run edit deliberately changes what
   not-yet-cached projects resolve to. In this case that was the point: the
   corrected entry (view/262) stopped the regenerate from re-poisoning the cache
   with view/1042.
3. **Root cause WAS established before editing** — the edit followed the trace
   (wrong twur → `land_core` fallback lookup → stale hand-written entry), it was
   not a blind data patch. The fix order was: trace → fix mapping → repair cache
   (§6.6).
4. **Open provenance gap**: nobody knows where the bad entry came from
   (view/1042 + case_id "10421234" reads like a hand-typed view_id with a
   placeholder; POC-era manual curation, no audit trail — the file has no
   generator or validation).

**Rules for curated-mapping edits**:
- Verify the replacement view_id against the live view page (title + parcel +
  count) before writing — done for view/262 via `view_page_matches`-equivalent checks.
- Record before/after in this doc (§6.6/§16 do).
- The file is hand-curated with no validation: treat every entry as
  guilty-until-verified; the long-term fix is the §12 consolidation library-first
  consolidation (single lookup implementation) so curated entries carry
  provenance comments.

---

## 18. Bulk Discovery Refresh Regression (2026-08-25 ~01:05) — Root Cause, Damage, Rules

### What happened

The cache-healing refresh (§17.5 continuation) went further than repairing the
47 wiped caches: **all 709 `result.json` were backed up to
`data/.link_cache_backup_20260824`, then deleted**, and discovery re-ran
(`urtpe.cli --from-js viewer/projects.data.js -o data --viewer --links`) keeping
only the URL page caches — intent: re-derive everything with the fixed parser
and corrected `STAGE_FIELD_MAP` without re-hitting the network.

Timeline: first attempt started 2026-08-24 21:21, died silently ~23:11 (no
stderr; logs empty/truncated); relaunched 23:14 (PID 315812) over the full 709;
completed ~01:05; `viewer/projects.data.js` regenerated 01:05:55 on the
regressed state.

### Root cause — a "cache" that was actually the source

The Taipei path reconstructs fully from kept inputs (search API by
section + parcel). The national path cannot:

- `discover_project_links` (`urtpe/links.py:565-585`) resolves a view_id ONLY
  via `portal_index.json` (**110 entries** — WAF-capped newest-first crawl,
  §9) or the fallback JSON (**3 entries**).
- The targeted-fetch campaign's ~180 additional land-core → view_id mappings
  were written **directly into each project's `result.json`** and existed
  nowhere else.
- Page caches don't help: `fetch_view_page` needs the view_id to build the URL
  before it can hit its cache. No mapping → no URL → cache miss that can never
  resolve.

Deleting the `result.json` files therefore didn't discard cheap derived data —
it discarded the only copy of an expensive lookup table.

### Damage

| Measure | Pre (backup 20260824) | Post (regenerated) |
|---|---|---|
| Projects with `twur_url` / `national_milestones` | 292 | **109** |
| Projects with `使用核發日期` | 58 | **1** |

183 projects lost national links + milestones (57 of them carried 使用核發).
The refresh's Taipei-side gains (corrected labels, freshened timelines) are
real but ride on top of this loss.

### Recovery (done 2026-08-25 02:17)

`scripts/restore_national_links_2026_08_25.py`: for each backup cache with a
twur link whose live counterpart lost it, merged back exactly
`twur_view_id` / `twur_url` / `national_milestones` — preserving the refresh's
Taipei-side gains (`case_milestones`, `implementation`, `rewards`, corrected
labels). No network. Result: **restored 183 · already-ok 109 · missing 0**,
live totals **709 scanned · twur 292 · national_milestones 292 · 使用核發 58**.
Viewer re-emitted (`--from-js --viewer --links`, cache-only) and parsed back:
292 / 292 / 58 across 709 projects — pre-refresh state fully recovered.
Keep `.link_cache_backup_20260824` until the §12 consolidation consolidation makes the
index self-sufficient (never delete as scratch).

### Rules going forward

1. **Reconstructibility precondition**: before deleting/regenerating a cache,
   enumerate every field and prove it is reconstructible from the inputs being
   kept. If not, the "cache" is a source — back it up *and* diff coverage after.
2. **Fold campaign outputs into the index at write time**: targeted-fetch
   mappings must land in `portal_index.json` (or a dedicated mapping store), so
   the index reflects reality instead of lagging it — merges naturally into the
   §12 consolidation library-first consolidation (`--links-targeted`).
3. **Regression guard on destructive jobs**: snapshot coverage counters
   (twur / national_milestones / 使用核發 / Taipei resolved) before and after;
   any decrease aborts the job and alerts. A silent 292→109 drop ran unnoticed
   for hours here.
4. **Single-writer rule unchanged** (§17): one writer on `data/.link_cache` at
   a time — this incident was single-writer yet still destructive; concurrency
   is not the only hazard.

---

## 19. Bulk-Refresh Sequencing Decisions & Outcome (exploration 2026-08-24/25)

The pre-change exploration for `add-taipei-implementation-data` produced a sequencing
plan for the full discovery refresh. Decisions, rationale, and where each landed:

| # | Suggestion | Rationale | Outcome |
|---|---|---|---|
| 1 | Fix `STAGE_FIELD_MAP` before any bulk pass | labels are baked into caches at fetch time; fix-then-fetch = one pass instead of two | ✅ round 1 + round 2 landed in the change (tasks 1.2/2.1) — round 2 (comm_hold relabel, `outline_ok_date`/`jud_ok_date0`/`comm_hold_date0`) came from the DOM label map |
| 2 | Bundle third/fourth.ashx integration before the bulk pass | the detail-page DOM handed over the full 86-field label map for free; avoids a second ~1,400-case sweep | ✅ became `add-taipei-implementation-data` (21/21 tasks, schema v2) |
| 3 | Discovery refresh BEFORE the `fetch_remaining` campaign | the fetch script is cache-first — twur-first would freeze positional node links in place | ⬜ pending — now safe to start: refreshed caches carry `case_milestones`, which `update_project_cache` preserves |
| 4 | Count normalization before the campaign COMPLETES | strict matcher rejects count-drift pages (金華段 11 vs 13 筆); rejects are logged and retried, so the campaign may start early | ⬜ OpenSpec change pending |
| 5 | Never run discovery and `fetch_remaining` concurrently | both write the same `result.json` (last-write-wins = lost updates) | ⬜ standing rule (reinforced by §17 single-writer) |
| 6 | No 3–5 min interval for discovery; keep `delay=1.0s` | national exposure is 0–1 *cached* view fetch per project; WAF evidence is list-endpoint-only | ✅ recorded as design D8 of the change |
| 7 | Back up caches before the refresh | a failed view fetch mid-run could blank previously-good national data | ✅ done — `data/.link_cache_backup_20260824` (709 files); this backup is what makes §18's recovery possible |
| 8 | "National-side refresh risk is low — view pages are cached" | held for the **Taipei** path; wrong for the **national** path | ❌ superseded by §18 — see correction below |

**Correction to #8**: the exploration assumed national view pages were reconstructible
from the URL page cache. They are — but only *given the view_id*, and the targeted
campaign's land-core→view_id mappings lived solely in the deleted `result.json`
files: a **source mislabeled as a cache** (§18 root cause). Net effect of the refresh:
Taipei-side gains are real (corrected labels, `case_milestones` in 691 caches,
implementation/rewards payloads) but national coverage regressed 292→109 twur /
58→1 使用核發. The lesson is generalized in §18 rule 1 (reconstructibility
precondition) — read #8 together with §18, never alone.

**Unblocked by the refresh**: the chimera-merge fix (§5, still open) can now be
computed at emit time from `case_milestones` (691 caches carry it) — no network
needed.

### The sequence, current state

```
✅ map round 1+2 → ✅ third/fourth integration → ✅ bulk refresh (691 caches, schema v2)
                                                      │
                                                      ▼
✅ ~~§18 recovery FIRST~~ done (2026-08-25 02:17): 183 national links merged
   from .link_cache_backup_20260824; post-check 292/292/58 reached (§18)
                                                      │
                                                      ▼
✅ fetch_remaining campaign — [CONVERGED] 2026-08-25 (§0/§12-converged/§16): full queue
   consumed (373 processed), final state 302 twur / 302 milestones / 63 使用核發;
   no-match ledger suppresses re-probing (re-runs are cheap + idempotent)
                                                      │
                                                      ▼
⬜ count-normalization OpenSpec change — remaining coverage lever over the
   strict-reject population (§16 ceiling analysis); strict matcher rejects
   count-drift pages; rejects retry, so start ≠ finish
```

---

*Sources (session provenance for the entries above): §6.6 + §16 (06:30/17:00 runs) from the 2026-08-24 session; §17 concurrency incident from the 2026-08-24/25 evening session (curated-mapping addendum 2026-08-25); §18 regression from the 2026-08-25 overnight refresh monitoring; §19 sequencing from the dd-taipei-implementation-data pre-change exploration (2026-08-24/25); §6.7 over-return + phase-A + no-match-ledger rollout from the 2026-08-25 sessions; §6.8 pollution fix + §6.9 snapshot emission fix from the 2026-08-26 session; §6.10 coverage audit + second wipe + the 2026-08-28/29 recovery campaign (retry → view.html backfill → overnight sweep → post-deadline pass → quick wins → view-link resolve) from the 2026-08-28/29 sessions. All counts measured live from data/.link_cache + iewer/projects.data.js.*

### 6.12 Session 2026-08-29 (evening) — 崇仁新村 national side + viewer label plumbing

User screenshot review of 未解析-1354 surfaced four gaps; two fixed now, two deferred to the family-merge decision:

1. **National side missing** → **fixed (curated exception #2)**: twur title-search 崇仁新村 returns exactly one candidate, **view/18** — title 擬訂臺北市萬華區青年段一小段711地號、二小段18地號**(原崇仁新村)**… (the portal renamed the village to parcel notation); its 相關連結 → our case 09112120; 推動歷程 核定 94.02.24 = recno 1399's node date, 第一次變更核定 97.01.02 = recno 1354's — one unit, one view, both records. Attached view/18 + 7 national milestones (incl. 使用核發 97.01.03) to both caches (scripts/attach_national_chongren_20260829.py, DiscoveryResult-validated). Strict matcher would reject this page (title has 711地號, no 之/hyphen sub-parcel form, no 筆 count) — same exception class as the Taipei side.
2. **相關連結 label showed 里程碑 22 筆 instead of the case name** → **fixed (plumbing, corpus-wide)**: ttach_links_to_projects now emits links.candidate_names (harvested names never reached the viewer before), and uildRelatedLinkLabels consults candidate_names before the case_milestones fallback (structural test added). Suite 238 passed.
3. **Title/left-list shows the literal 未解析-1354** → deferred: proper fix is a family merge — recno 1354's PDF land cell is empty (land embedded in its name tail); a cleanse repair (land-from-name fallback) + PDF pipeline re-run would merge 1354 into the 崇仁新村711-3 family (one project, 2 recnos, both cases node-anchored). Changes project identity — needs a decision (§12 #5 cross-PDF keys).
4. **09112120 not a virtual node in 未解析-1354's graph** → deferred with #3: compute_landcore_similarity = 0.0 (parcel-less case name vs land core; 未解析-1354's own land_core was just 萬華區) → below the 0.7 ghost threshold. Post-merge it becomes a real anchored node — no virtual node needed, and forcing one now would double-display against the sibling family's real node (§6.8).

State after: **resolved 698/709 (98.4%) · twur 563/709 (79.4%) · 使用核發 244 · 相關連結 unnamed 0**. Remaining 11 unresolved: curated-exception candidates (§6.11 shape).

**§6.12 addendum — virtual nodes fixed**: 09112121 (and cross-family 09112120) also missing as virtual nodes — root cause: the ghost gate (attach_links_to_projects) requires landcore similarity ≥ 0.7 via xtract_landcore_from_case_name, which returns empty for parcel-less case names; the lif attributed_case_ids / twin-bridge fallbacks were unreachable when a case name existed (branch-structure hole). Fix: cases listed on the project's own national view page 相關連結 are portal-verified — new DiscoveryResult.view_verified_case_ids field exempts them from the similarity gate (scripts/resolve_via_view_links… writes it going forward; both 崇仁新村 caches marked). Regression test 	est_view_verified_orphan_bypasses_similarity_gate (suite 239). Post-fix: 未解析-1354 renders virtual node 09112120 (擬訂, node_date 2005-02-24); 崇仁新村711-3 renders 09112121 (變更, 2008-01-02) — dates match the portal 推動歷程 exactly. Remaining caveat: each unit renders its sibling's case as a virtual node (cross-family double-display, §6.8) until the family-merge decision (§6.12 item 3) is taken.


### 6.13 Session 2026-08-29 (evening) — 崇仁新村 Family Merge + PDF-Pipeline Date-Anchoring Fix `[RESOLVED]`

User approved the deferred family merge (§6.12 item 3). Root cause of the split: PDF extraction glued recno 1354's 地號 cell onto its 案名 (land cell empty) → land-core unparseable → `slug_for` fell to `未解析-1354` and the record never clustered with its 擬訂 family (recno 1399).

**Fixes**:
1. `urtpe/cleanse.py` — land-from-name recovery: when the 地號 cell is empty, split the trailing `臺北市…地號(土地)?` fragment off 案名 (rfind 臺北市), re-parse it (count inferred from land-token separators: 711-3、青年段二小段18 → 2), flag `地號自案名尾端復原(地號欄黏入案名)`. Unit test `test_land_recovered_from_name_tail_when_land_cell_empty`.
2. **PDF-pipeline date-anchoring bug (corpus-wide)**: `_match_case_by_date` received raw ROC dates (97/1/2) from the PDF pipeline → `_iso_date` can't convert → anchoring silently degraded to positional for EVERY PDF-pipeline run (§6.6's verified anchoring only ever ran via `--from-js`, whose loader restores ISO dates). `_match_case_by_date` now normalizes ROC/ISO/slash-Gregorian. (`--from-js` regens were unaffected — loader restores ISO.)

**Result**: recno 1354 clusters into the 擬訂 family → **one project 萬華區-崇仁新村青年段一小段-711-3地號等2筆, recnos [1399, 1354]**, both cases node-anchored by date (1399→09112120, 1354→09112121), no virtual nodes, no double display; 未解析-1354 label gone (stale cache dir removed; content preserved in `.link_cache_backup_20260829_quickwins`). Coverage guard: 698/563/244 over 709 ≡ 697/562/243 over 708 (de-duplication, rates unchanged 98.4%/79.6%). Suite 240 passed.


### 6.14 Session 2026-08-29 (night) — Category 1/2/4 push plan (pre-OpenSpec)

Remaining after §6.11-6.13: **11 unresolved (16 records) · 146 twur-less (ledger negatives) · 相關連結 unnamed 0**. The 崇仁新村 curated-exception approach (diagnose drift → corrected live probe → independent identity verification → validated attach) has been applied only to 崇仁新村; the other 10 unresolved projects are classified by hypothesis only. Push plan (no OpenSpec change required for curation):

1. **Category 1/2 — diagnose-and-attach over all 11**: derive alternate queries from 案名 parcels / sibling members (anchor-parcel drift: 華中段247 → 201-2、352; count-drift/unparseable → name parcel 東湖段20-9; section drift → 木新路三段); verify identity via case-name tokens, portal 相關連結 cross-refs, or the project's own view page; attach with `DiscoveryResult(**data)` validation. For twur'd cases with empty `second.ashx` payloads (臨沂412, 玉成253-1): diagnose whether the platform holds no timeline (linkage complete → resolve).
2. **Category 4 — 相關連結-identity sweep**: for twur-less projects carrying `city_case_ids`, title-search the national portal by section (the view/18 mechanism), fetch ≤3 candidates, attach when the page's 相關連結 intersects our known case_ids (portal-proven identity, no matcher loosening).
3. OpenSpec change (§12 #4 count normalization + consolidation) remains gated for the *systemic* matcher fixes and the ~1,108 strict-reject re-sweep.

**§6.14 results — BDD/TDD curated resolve (first pass)**: scripts/curated_resolve.py (helpers: classify_failure / derive_queries / ttach_cases, 11 BDD scenarios in 	ests/test_curated_resolve.py, suite 251→255). Live flow over the 11: **+3 resolved (東湖段20-9 +3 cases; 華中段247 +7 cases — anchor-parcel drift confirmed, alternate-query probing found the 201-2、352 family; 實踐段641 +09009032 via byte-identical 案名) → 700/708 resolved (98.9%)**. Remaining 8: 吳興163-2's 5 dropped cases are same-整宅-complex candidates (parcel drift 163-2 vs 247) — **need human verification before attach**; 河堤399 / 吳興330 blank-search; 懷生928 / 萬華519-2 partial title hits need verification.


### 6.15 Session 2026-08-29 (night) — §12 #1 Coverage Guard Landed `[RESOLVED]`

The standing "do first" item from §12 (unbuilt through two wipes) is now code:

- **`urtpe/coverage.py`**: `snapshot(root, project_ids)` reads per-project flags (resolved / twur / national / 使用核發) from sanitized-id caches; `diff` detects flag True→False regressions on the pid intersection (lost/gained pids — family merges — reported informationally, not raised); `coverage_guard(root, project_ids, strict=True)` context manager.
- **CLI wiring**: `urtpe.cli._run` wraps both discovery lanes (fallback + Playwright) in the guard — a cache-wiping job now aborts BEFORE `write_projects_js`, closing the §17/§18 "viewer emitted on regressed state" failure mode.
- **Alert trail**: `data/.link_cache/coverage_alerts.jsonl`, one JSON line per regression event (timestamp + pid → dropped flags).
- **BDD**: 8 scenarios in `tests/test_coverage_guard.py` — snapshot counting, monotonic pass, injected wipe raises with pid+flag, family-merge lost-pid reported-not-raised (崇仁新村 shape), strict=False collects, alert trail only on regression. Suite **259 passed**; verified live on the full 708-project cache-first regen (guard silent on the healthy state).

Remaining §12 order: twur sweep (相關連結-identity) → §12 #2 chimera emit-fix → §12 #3 consolidation (OpenSpec change).

**§6.14 step-2 results — 相關連結-identity sweep pass 1**: 140 attempted, **62 attached, 0 failures** (44% hit rate) → **twur 624/708 (88%)**, 使用核發 pending regen. Log: data/sweep_identity_20260829.log (built-in _Tee — no more unlogged runs). User-spotted miss (吉林段676 → view/75): the portal returned it at position 3-8 depending on load; MAX_PROBE=3 truncated it. Fix: MAX_PROBE → 8 (identity check is 1 GET + regex, cheap). Pass 2 = re-run; also verifies pass-1 attaches under the coverage guard.


**§6.14 step-2 final — identity sweep pass 2 (MAX_PROBE 3→8 fix)**: 78 attempted, **+13 attached** (the view/75-class deep-position matches the user spotted; 0 failures) → **twur 637/708 (89.9%), 使用核發 299 (42%)**, viewer re-emitted under the coverage guard (silent, 0 regressions). Remaining 65 no-match = pages where the portal's 相關連結 genuinely doesn't reference our cases — the §6.11-shape residual (title-search candidates exist but identity unproven); re-probe candidates after the 14-day TTL or via §12 #4.

**§6.14 implementation note**: E1/E2/E3 implemented (openspec §7, tasks 7.1.x-7.3.x, suite 288): 概要-track anchoring + single-段 extraction + ghost node_date fallback; case_schedules captured/emitted (search + schedule_from_top); viewer schedule badges + never-approved reason; ledger annotated with the live classification (15 never-approved excluded from re-probes, 50 recoverable re-enter) — ilter_candidates now skips never-approved beyond TTL.


### 6.15 (cont.) — schedule top-up complete + follow-ups verified (2026-08-30)

Top-up sweep done: **623 caches updated · 1,923 top.ashx calls · 0 errors** (32 min). Viewer re-emitted under the coverage guard. Follow-ups verified:

1. **Curated-resolved names preserved** — all curated projects keep their candidate_names; schedules gained (華中段247: 7/7 mixed 已失效+已核准; 東湖段: 施工中; 實踐641: 施工中). Note: 臨沂412/玉成253-1 have empty city_case_ids — their national pages (view/1172, view/856) carry **no 相關連結 links at all** (correcting the earlier §6.10 note that they "already carry their page's case links"); their Taipei case_ids remain in the manual-lookup bucket.
2. **71 twur-less fully explained**: 15 never-approved (ledger-annotated `twur_class: never-approved`, excluded from re-probes) · 50 recoverable (has-approved/mixed — re-enter after TTL or via 案名-fragment keys) · 6 no-cases. Schedules captured for the population; **21 projects will render the 未核定 chip** in the left list; 641/708 projects emit case_schedules. `schedule_from_top` + `classify_case_outcome` + `project_twur_class` implemented with tests (suite 288).

Final scoreboard: resolved 700/708 (98.9%) · twur 637/708 (89.9%) · 使用核發 299 (42.2%) · 相關連結 unnamed 0 · records 12/1,419 under the 8 unresolved.


**§6.15 addendum — add-coverage-regression-guard change removed (2026-08-30)**: the standalone OpenSpec change was redundant — its scope (snapshot counters, abort + alert on decrease) shipped as task group 6 above (urtpe/coverage.py + CLI wiring + 8 BDD scenarios). One idea from its delta not yet implemented, kept for the consolidation backlog: **labeled snapshot history** — persist every pre/post snapshot pair to data/.link_cache/coverage_snapshots.json with a job label (the current guard only writes the alert line on regression). Cheap to add during 12 #3 consolidation.


**§8 implemented (2026-08-30) — chimera emit fix (facts §12 #2) [RESOLVED]**: attach_links_to_projects now fills each node's links.milestones_taipei from its anchored case's own case_milestones timeline (fallback: project-level merged dict for legacy caches without per-case data). Verified on the §5 motivating family (254): node 1219 emits 核定 2012/08/27 (was 2016/08/23 chimera), node 1037 emits 2016/08/23, node 991 emits its 權變-only timeline (權變核定 2017/04/13 — the case genuinely has no 核定日期). Project-level merged dict + milestones_source provenance unchanged (construction chain unaffected). Corpus effect: the 319 multi-核定 families now render per-node truth. Spec delta: viewer-milestone-timeline Per-node milestone attribution (MODIFIED). Suite 290. Closed the standing §12 #2 item; remaining §12 order: #3 consolidation (OpenSpec change) → #4/#5.


**§6.16 Session 2026-08-31 — Virtual-node ordering + chain edges implemented (add-virtual-node-ordering-and-chain, all 7 tasks) [CLOSED]**

User-designed (D12 in the viewer change design.md): same-date virtuals sort row-by-row by **case_id ascending** (real compared via anchored case_id; empty-key real first) and consecutive virtuals chain with a **dashed virtual revision edge** (attempt succession). Implementation: pure helpers extracted in app.js between D12 markers (ffectiveCaseKey / compareClusterMembers / irtualChainPairs + 
unScenarios), node-tested via a pytest harness (tests/test_virtual_node_ordering.py — 6 JS-executed scenarios + structural assertions in test_viewer_labels.py). Track guard added during verification: 吉林段676's 概要/計畫 same-day pair stays unchained (parallel applications). Live verification on real clusters: 吉林段1021 chains 09902261→10201171 (attempt pair); cross-track pairs skipped per spec. Suite **299 passed**. Hard-refresh renders the ordering + dashed chain edges.


**§6.16 addendum — badge-strip append (2026-08-31 exploration + refinement)**: user-designed variation beyond row ordering — for same-date virtual nodes, only badges carrying 區段標籤 and 排程 append **next to the anchored milestone\'s 北 badge** on the real node strip (virtual circles keep dashed shape + tooltip; no duplicate 北). Distinction via 區段 + status on each appended badge; strip growth bounded by 區段-carrying virtuals. Refinement: **已核准 is the default focus state — its badge is skipped** (only 已駁回/施工中/自行撤回/已失效/審查中 render). Implemented via scheduleBadgeText filter in all three render surfaces (virtual label, real-node label, 相關連結); structural test added. Canonical capture: viewer change design.md D12 Amendment 2 + tasks 7.2.7; spec delta viewer-related-links badge list updated.


**§6.16 addendum 2 — spec-delta sync audit (2026-08-31)**: audit of the D12 exploration capture against the change\'s spec deltas found one unsynced behavior: the badge-strip append (區段 + 排程 same-date virtual badges next to the anchored 北 badge, 已核准 default-skip) existed only in design.md D12 Amendment 2 + tasks 7.2.8 + code. Added as an ADDED requirement to the change\'s virtual-milestone-nodes spec delta (3 scenarios: 區段-carrying append / no-區段 stays on row / 已核准 renders no badge). Ordering + chain-edge requirements are correctly homed in the separate change add-virtual-node-ordering-and-chain.


**§6.16 addendum 3 — duplicate change removed (2026-08-31)**: openspec change split-track-stage-derivation (per-track stage derivation for combined-track nodes) was a duplicate of task group 10 in viewer-enhancements-and-orphan-case-anchoring (same 507-anchor derivation, same spec deltas data-cleansing + viewer-milestone-timeline). Removed; the canonical home is viewer change tasks 10.1-10.4.


**§9 implemented (2026-08-31) — 603 follow-ups (D12 Amendment 3) [CLOSED]**: (9.2) attach emits links.taipei case_id-ascending — corpus 91/564 unsorted normalized at the source; (9.3) renderDetail timeline now family-wide case_id interleave (cluster bands/chips preserved via membership map); (9.4) gazette printing-anomaly review flag — printed 擬訂 vs platform 變更 case → flag 階段與平台案件狀態不一致(公報X/平台Y), stage stays faithful. Verified on 603: 相關連結 order == graph row order (09511210→09511211→09511212→09511213→09511214→11007261→11007262→11501016), node 920 carries the flag. Suite 303. (9.5 accepted.)

**§20 twur-override-clean-cache (2026-10-06) [CLOSED]**: two missed wirings behind one cause — the recorded override was verified by checking that the *portal link appeared* in the viewer, which a warm cache satisfies, so no test ever exercised the path a clean clone takes. (1) `load_project_cache` reaches `twur_overrides.json` only from inside its `result.json` branch; on an empty cache it returned None, so since `.link_cache/` is untracked the record was unreachable and the committed dataset could not be rebuilt. The override is now the last link in the view-id chain in `discover_project_links` (portal index → fallback mapping → record), read during discovery rather than as a synthetic cached result, and the `if portal_index:` gate around the fetch is gone so a record still applies when the index is missing. `unattached_overrides` gained its first caller (`LinksDiscovery.run`). (2) `extract_case_ids_from_view` and `view_verified_case_ids` both existed and `attach_links_to_projects` already trusts the latter, but nothing populated them — the extractor was called from tests and nowhere else, so a project reached via its view page kept `city_case_ids: []` while the page named its case. New `_absorb_view_case_ids` reads 縣市政府案件連結 off the fetched page, marks the ids view-verified (a parcel-less case name scores 0.0 and would be dropped as unrelated) and resolves their milestones; `status` now reads `result.city_case_ids` rather than the Step 1 local. Reproduction that proved it: copy `.link_cache`, delete only 崇仁新村's two entries, re-run — before: twur 18 with `city_case_ids: []` / `status unresolved`; after: twur 18 + 09112120 view-verified + 7 national + 22 Taipei milestones + `status resolved`, and resolved went 700→701, 9→8 unresolved. Real cache entry was the stale hand-written one, so it was regenerated; `milestones_taipei` 0→22. Coverage 635/709 unchanged; two consecutive `--from-js --links` runs differ in 0 of 709. Suite 606 + 1 skip. Completes assertions `twur-manual-override` already made (fresh-clone, milestones/case ids from the page) — specified, not implemented.

**§21 named-area-case-discovery (2026-10-06) [CLOSED]**: two spec violations, both visible on 崇仁新村. **(1) The second Taipei case was never found.** BOTH halves of the search key drift from what the city prints: the gazette says 崇仁新村青年段一小段 / 711-3, the city's index holds 青年段一小段 / 711. Verified live — of 8 combinations tried only 青年段一小段+711 answered; 711-3 alone returns a zero-length body, indistinguishable from a project with no cases. The §6.7 parcel guard then rejected both cases anyway, because neither name declares a 地號 — they name the *area* 崇仁新村 — so the guard's premise ("a name lacking the parcel marks a foreign case") is false for a place-named unit. Fixed by retrying an empty answer across the bounded cross-product of parcel-stem and section-without-place-prefix (≤3 extra requests, empty results only), plus corroborated acceptance of parcel-less names: admitted only when the two names share a place run after masking plan boilerplate. The masking is the load-bearing part — comparing raw names finds 更新事業計畫, or a boundary fragment like 新事業計, before anything about the place, and that corroborates every project in Taipei. Also required len>=3 and 段/市/區 masking, since 萬華 alone (2 chars) otherwise passes. A name declaring its own 地號 is never rescued, so a conflicting parcel stays rejected whatever area text it shares. **(2) The timeline ordered by 編號.** `cli.py:95` read a `ymd` key `build_project_graph` never emits, so every node loaded as (0,0,0) and `_sort`'s (ymd, recno) key silently degraded to 編號 — the AGENTS.md trap, self-perpetuating because --from-js reads its own output. Line 88 already computed `roc_to_iso(node_date)` and discarded the ymd half. `to_iso` only parses slashes, so the ISO node date is split directly. **1423 of 1423 dated nodes** were affected; **412 of 709 projects** had their node order corrected. 崇仁 now orders 1407 (2005-02-24 擬訂) above 1362 (2008-01-02 變更), and carries 09112120 on 1407 / 09112121 on 1362 — each node its own case — with 22→24 Taipei milestones. Nothing lost anywhere: 0 projects dropped a taipei link, 1 gained. Two consecutive runs differ in 0 of 709. Suite 622 + 1 skip.

**§22 deployment-verification (2026-10-06) [CLOSED]**: the deployed address was recorded nowhere. `https://happypig.github.io/urtPE/viewer/index.html` served a stale build for several commits and the only reason anyone found out was a person noticing a link missing. The URL then in use, `.../urtPE/...`, is the wrong capitalisation — the repository is `urTPE` and Pages paths are case-sensitive, so the wrong one answers with GitHub's "Page not found" document while the browser keeps rendering a cached copy over it. Verified: `urTPE` → 200, `urtPE` → 404. A Taipei case that had been in the committed payload the whole time therefore looked missing. Two things were unverified: the address, and whether the deployed build is the committed build. The second is decidable rather than a judgement call — Pages publishes from a branch here, so a correct deploy serves bytes byte-identical to the HEAD blob, confirmed today (`d47466de29a5` on both sides). `viewer/deploy.json` is now the single recorded target (owner, repo, base, branch/path, artifact list), read by both the docs and the checker so they cannot drift. `tests/test_deploy_target.py` checks the part that needs no network: the recorded path's final segment must equal `git remote get-url origin`'s repository name *case-sensitively*, artifacts must be tracked, and `openspec/config.yaml`'s stated count must equal the payload's `counts.records` — that one had drifted 1,422 vs 1,423 and is now checkable rather than merely noted. `scripts/check_deploy.py` does the network half, keeping fresh/stale/missing apart so a superseded build cannot pass as healthy, and names capitalisation as the cause on a 404 instead of printing a bare status. Network by design: the suite is offline and stays that way (631 + 1 skip, all green). Both negative paths exercised end to end: the wrong-case URL reports all four MISSING with the hint and exits 1; a committed-but-unserved change reports STALE for that artifact alone and exits 1.

**§23 archive rebuilt from 0811; 1151002/2026-09-24 deleted (2026-10-07) [CLOSED]**: ingesting 1151006 (統計至 2026-10-01) surfaced a reader fault first -- the city stopped drawing the column-label band after page 1, so grid row 0 became a real data row and `extract.py` skipped it *positionally*, deleting one approval from each of the 245 pages after the first (230 of 1,439). The contiguity tripwire caught it (244 missing 編號, exit 4, nothing written). Fixed by locating the band by content; three further unwired paths surfaced in the same run and were fixed with tests: `--previous-projects-from` raised `UnboundLocalError` from a redundant function-local `import json`; reconciliation read the predecessor *without* the completion corpus, publishing net +18 where the truth is +4 and 13 rows as "edited" the city never touched; and `archive.record_ordering` had no production caller, so every real ingestion wrote `-1`. Reader identity bumped to `table-lines-v3`. **1151002 is `核定案件-2026-09-24.pdf`** -- same 246 pages, same 1,681 raw 編號 rows, same 1,436 records, same single date-order departure; the two differ only in the city's filename. Its PDF was deleted on the operator's explicit instruction after the consequence was measured and stated twice, and the archive was rebuilt from the 0811 baseline (`source.pdf`, the one gazette recoverable from git) through 08-20, 08-27, 10-01 with `table-lines-v3`. What the rebuild bought: 8 index entries, **zero unverified**, change sets for all four publications, and 08-20 corrected from 1,422 records (v1) to **1,418** -- a real over-read, not just a relabel. **What the deletion cost, and it is not recoverable:** `predecessor_of` derives the chain from `index_ids_on_disk()`, a directory glob, so the index cannot retain 09-24's slot; `2026-10-01.json` now records **08-27 -> 10-01** and therefore carries **1151002's own** 19 re-dated / 16 edited / **41 vanished** rows and the `roc -> gregorian` calendar change, none of which belong to 10-01. `blocking: []`, so it persisted without objection. The correct comparison is preserved beside it as `2026-10-01.superseded-with-09-24.json` (09-24 -> 10-01, +4, 0/0/0, calendar unchanged), and the pre-reset index as `index.jsonl.pre-rebuild-20261007`. The emitted dataset is unaffected: 1,439 records / 693 projects, identical with or without 09-24 present, because all 14 of 10-01's completions are sourced from 2026-08-20. Left undone, and worth doing: `archive.verify()` -- docstring "report archive members that are missing, unindexed, or altered" -- still has no production caller, and a "recorded but not held" predecessor state does not exist, so nothing would have noticed the deletion on its own.

**§24 archive-recorded-vs-held (2026-10-07) [CLOSED]**: the three fixes §23 left undone. `predecessor_of()` resolved the publication chain from `index_ids_on_disk()` -- a directory glob -- so a publication the index still recorded simply stopped existing as far as the chain was concerned, and the previous publication was silently promoted into its slot. `archive.verify()`, whose docstring is "report archive members that are missing, unindexed, or altered", had no production caller at all; it now runs at the start of every ingestion. Three tests are worth naming because each encodes a distinct failure, not the fix: **1.2** builds an archive whose index records four publications while the disk holds three and asserts the predecessor is still the recorded one (the exact substitution that produced the 41 phantom vanished rows); **1.4** asserts `previous_total` stays 0 rather than reporting an unread publication's total, which is what the phantom movement was; **1.5** asserts the two "no comparison possible" states differ, because a lost member that reads identically to an empty archive cannot be acted on. `recorded_ids()` was added rather than reinterpreting `archived_ids()`, and 1.12 pins why: `publication_count()`'s contract is "publications **archived**", present tense, and re-pointing it at the index would change an answer nothing depends on and lose a contract. **These fixes are preventive, not corrective.** The 2026-10-07 misattribution stands: `2026-10-01.json` still records `08-27 -> 10-01` with 41 vanished rows and the `roc -> gregorian` change, because 09-24's document is gone and inventing its chain position would fabricate the provenance the archive exists to hold. The correct comparison survives only as `2026-10-01.superseded-with-09-24.json`. Suite 652 + 1 skip; emitted dataset untouched at 1,439 records / 693 projects. One measurement worth carrying: this change has **no end-to-end test that can fail on today's archive**, because 09-24 is absent from the index as well as the disk, so every scenario has to be constructed. That is why 1.2 and its siblings build the disagreement rather than assume it.

**§25 recover-truncated-rows-via-api implemented (2026-10-26) [flag shipped default-off]**: the 15 publisher-truncated rows of the 10-15 gazette are no longer a dead end. POC closed the exploration's gaps first (poc_findings.md in the change): the four-check identity matrix recovers **15/15** rows from their own 案名 (the exploration's 14/15 was a probe gap), every accepted `CASE_NAME` contains the address core **raw** (normalization is defensive only; band 0.7/0.5–0.7 unchanged, exercised 0 times); the overlap test is **positional, not a fraction threshold** — the printed list is complete-sorted up to the cut, so membership = fragment ∪ {candidates after the last visible parcel with ≥1 ring vertex inside}, accepted iff the count closes (虎林段 R089601: 148→exactly 138; 美仁段 R098505: 75≠74 → refuse → partial); a pure vertex-fraction threshold is measured impossible (in-gap parcels at 0.6 interleave tail members at 0.6). The APIs cover the corpus's whole date range: **6/6 pre-2006 probes exact** (back to 2002-03-21, R089708-01), ROC cells convert through the existing to_iso, and the real residual (南港段一小段561, 編號 100 of 08-11) exercises the residual path. T10 dissolved its own premise: `ID='R089305'` returns two polygons and **neither is the 203-1 unit's** (9/97 and 0/97 overlap) — the R-form id space is group-level, and the fragment ⊆ candidates precondition is what refuses wrong-unit polygons. Budget: probe ceiling 187 req/50s; the product pass needs ≤83. Implementation is a parse-time pass under `--recover-truncated` (extract keeps-and-marks; the pass resolves via ashx+GeoServer; recovered rows enter the merge with node-level provenance; the report splits RECOVERED/INCOMPLETE per row; TSVs gained no column, so the flag-less bytes are pinned by a golden captured from the pre-change code). Live flagged run on 核定案件-2026-10-23.pdf (統計至 2026-10-15, held-not-ingested): **rc=0, 1,442 records / 694 projects = +5 over flag-less, RECOVERED: 4 / INCOMPLETE: 0, diff = 4 added rows, 0 removed, 0 changed** — the other 11 truncated rows were completed offline by the pre-existing corpus mechanism (older gazettes hold their full lists), 15 restored in total. Rows 188 (R089213-02: boundary missing 46-5/47 — vintage mismatch) and 1131 (R091007-02: tail 108≠105) stayed fragment+partial via the calibrated fail-safes, measured live. Flag-less verified by A/B against a worktree at HEAD (the committed data/ is stale relative to check-declared-parcel-counts — emitted 10-07 vs that change's 10-26 — so the committed files are not a baseline; refreshing them is an operator step outside this change). Suite 702 + 1 skip; `baseline_silent_failures.py` end state unchanged. Cost worth naming: the boundary layer's group-level id space means a polygon can never be trusted without the fragment-containment + count-closes proof, and 美仁段's reconstruction stays refused until its surplus can be explained — both refusals are visible in the report, never silent.

**§26 the two held gazettes ingested; recovered rows are not publisher edits (2026-10-26) [CLOSED]**: the change's live proof had used a temp archive; this run put the two held publications into the real one, serially under the single-writer lock. **10-13 → gazette_id 2026-10-06**: 1,441 records / 694 projects, reconcile 10-01→10-06 = 1 new approval, net +5 (1,436→1,441), RECOVERED 4 / INCOMPLETE 0. **10-23 → 2026-10-15** (with `--links`): 1,442 / 694, reconcile 10-06→10-15 = 1 new approval, net +5 (1,437→1,442), RECOVERED 4 / INCOMPLETE 0, 0 vanished, 0 identity moves. Final emission: `published_date` 2026-10-15, node dates 2002-03-21→2026-10-15, 4 nodes carrying `recovery` provenance (all `partial`), asset version `20261015e54d`. **An archive member was overwritten and restored**: the held 10-06 name was occupied by the **10-01** document (§23's rebuild wrote the publication under the file it was fetched as), so ingesting 10-13 wrote its own document to that path and destroyed the only 10-01 copy in the archive. Restored byte-exact from the temp archive's copy — sha256 `a3ad23b0c6b08fe5…`, equal to the index record — but under the **indexed** filename `核定案件-2026-10-01.pdf` rather than the collision-prone one, then both ingestions re-run so the change set compares 10-01→10-06 and not against 08-27. The archive now holds six publications (08-11, 08-20, 08-27, 10-01, 10-06, 10-15), every member's hash matching its index entry, plus the two download-name duplicates (`核定案件-2026-10-13.pdf`, `-10-23.pdf`) that `verify()` names as "on disk but absent from the index" — byte-identical to their indexed members, retained on purpose. **The real finding is an attribution bug this change created.** `reconcile()` re-reads the predecessor *without* the recovery flag, so all 4 API-completed rows were absent from the previous side and were published as `edited: 4` — the reader's own completion filed in the publisher's column, the same class of error §23 fixed for the corpus (§23: "13 rows as 'edited' the city never touched"). Fixed rather than papered over: `ReconcileResult.recovered` is its own bucket, keyed on the land the run actually completed (so an ordinary historical edit in the same run stays an edit), reported as `recovered by this reader: N (truncated cells the API completed; not publisher edits)`, and persisted by `change_set_payload` as `recovered: N` **beside** `unresolvable`, not inside it — inside would assert the observation cannot be resolved when the cause is recorded in full. Both change sets now read `edited: 0 / recovered: 4`; new delta spec `gazette-reconciliation`. `--links` was all cache hits (724 dirs, newest 10-07): 686 resolved / 8 unresolved / 0 errors, no network, and only `crawl_log.tsv` and the payload were rewritten. Suite **705 + 1 skip**; `archive.verify()` clean apart from the two named duplicates.


**§27 the 2026-09-24 gazette restored; the chain is whole (2026-10-31)**: the quarantined file (`skipped since abnormal SN\核定案件-2026-10-02.pdf`, sha256 `5066b1085f72898f…` matching the poller's 2026-10-06 record, 統計至 115/9/24 Gregorian, 246 pages) was re-filed as `核定案件-2026-09-24.pdf` and ingested under `--recover-truncated` (`restore-2026-09-24-gazette`, tasks 4.1–4.2): **tripwire PASS, 1,436 records / 692 projects, all 22 publisher-truncated rows API-recovered, 0 residual** — 編號 182/999/1125/1200 here are 09-24's own coordinates of the recovery-four (the land cores match: R089213-02, 09610235/36, R091007-02, 09611281). The running page head (編號 1 restated on all 245 later pages, byte-exact copies) dedupes by content; the boundary regression test pins content-dedup against the v2 positional skip. Change sets: **08-27→09-24 created** (+8 new, +13 net, roc→gregorian, blocking empty); **10-01 re-ingested** so its change set re-derives against 09-24 — new approvals **4**, matching the 2026-10-07 superseded file exactly (the authoritative signal); net +7 (1,432→1,439) with the divergence explained (the predecessor read print-completes 18 of 09-24's 22 truncations, so its emitted count is 1,432, not the v1-era 1,435). Protocol deviation recorded: the re-ingestion's `ChangeSetStore.write()` overwrote the live 10-01 file before the rename; the gap-spanning 08-27→10-01 comparison (+16, withdrawn) was reconstructed verbatim from the session's captured probe into `2026-10-01.superseded-pre-09-24-restore.json`. The archive now holds **seven publications** (08-11, 08-20, 08-27, 09-24, 10-01, 10-06, 10-15), one live change set per transition, `predecessor_of` correct throughout; `verify()` names only 10-13 as on-disk-unindexed (10-23/10-30 were removed from the root by the OpenCode session; 10-30's digest is held under 10-15). **The calendar boundary is corrected in AGENTS.md and openspec/config.yaml**: ROC through 2026-08-27, Gregorian from 2026-09-24 — the "1151002" label was an artifact of the quarantine. P3.7 shipped: a corrected re-upload now appends a `re-store` index entry naming the superseded digest, and `verify()` treats a documented replacement as expected rather than damage. Forward re-emission (10-06 then 10-15 re-ingested with `--links --recover-truncated`): both exit 0, change sets re-derived, links 685/8/0 each, smoke test passing. Two findings, both named-not-silent: (1) **print completion refuses the 雙園段505 row** — the cut's dangling `579-` tokenizes as `579` while the candidate's `579-2` tokenizes whole, so the subset check fails despite prefix+count matching; the API-partial 75/77 recovery stands for 1005/1004 (follow-up: strip the dangling fragment before the subset check, spec-owned by truncated-row-recovery); (2) **編號 188 degraded to residual** during the 6.2 window — gis.uro.taipei's Get_updcase_list began timing out (~02:30, 4×90 s failures; healthy at 4.2's 01:30 run); the per-row degrade held, and the 永昌段46-4 family (a 1-member family off the recovered 188) is absent from this emission. Emission at close: **published_date 2026-10-15, 1,442 raw / 1,441 clean / 693 projects**, 編號 188 the single named residual — **rerun the 10-15 ingestion when the API recovers** to restore it (the 6.2 command, unchanged).

**§28 the poller is un-stalled; the channel verified healthy (2026-11-01)**: the user decided (inspection.md Wave "Decisions waiting on the user"): poller = one-off poll now + weekly schedule; `corrections.jsonl` = annotate as designed-but-unused. Executed: (1) one-off `scripts/poll_gazette.py` — **reuploaded, gazette 2026-10-15, sha256 `9b80a6bc…` byte-identical to the held member**, publisher stamp 115-10-21 08:34 (provenance only per D1); the 26.3-day stall is recorded as the D3 WARNING the design asks for ("a publication may have been missed" — none was: every PDF that arrived during the stall was filed by hand, verified in the 2026-10-31 restoration); (2) a **weekly scheduled task `urtpe-poll` created** (`schtasks /sc weekly /d MON /st 06:30`, running `scripts/poll_gazette.py` with the system interpreter; interactive-only logon mode — acceptable on this workstation) and test-run once (second `unchanged` record at 13:20, proving the command line works end to end); next run 2026-11-02 06:30. The acquisition channel is healthy and the stall cannot silently recur: every quiet week now writes its dated D3 record, and a missed check is visible in `poll_log.jsonl` instead of being inferred from absent files.

**§29 the version graph's timeline order repaired; the deploy found stale (2026-11-01)**: `fix-graph-timeline-order` (test-first, archived) fixed two compounding defects measured live in Chrome on 通化段四小段-336. (1) `buildConstructionChain` emitted execution dates in slash form (`2023/04/27`) while approvals carry ISO, and the timeline interleave compares strings — `/`(0x2F) > `-`(0x2D), so 建照/開工 sorted after every ISO date of the same year and landed at the newest end; both forms now normalise to ISO at build time, displayed back via `fmtDateReverse` (316 of 490 construction-bearing projects were mis-ordered). (2) The apparent "newest-at-top" descent traced to the stale per-node bindings: 336's three nodes all carried `links.taipei=["10011271"]`, so the case-id tie-break fell to recno order and put recno 1 (2026) first; with correct bindings the case_id-ascending draw is date-ascending by construction. Verified order top-to-bottom: 453 (2022-08-02), 370 (2023-03-21), 建照 2023/04/27, 開工 2023/07/03, 1 (2026-10-15). **The Chrome check then exposed a stale deploy**: `scripts/check_deploy.py` reports 3 of 4 artifacts STALE — the served `app.js` is still `?v=20261015e54d` (the 10-15 build), so Waves 1-6's viewer work is committed but not published. Nothing about the live page can be trusted until the next `--viewer` emission is pushed; the live-viewer acceptance for this change is deferred to that point.

**§30 the re-emission re-derived the case bindings; two defects found and one fixed (2026-11-02)**: the re-emission (`--links --recover-truncated`, API healthy, exit 0) ran to fix the 669 stale per-node case bindings the Chrome check had exposed. It reduced them only 633 → 484, which exposed the real root cause: **`_iso_date` did not zero-pad**, so the PDF's own unpadded Gregorian cell form (`2016/8/23`) became `2016-8-23` while case milestones yield `2016-08-23`; the two never string-compared equal, `_match_case_by_date` missed, and the attach fell through to the **positional fallback** (`city_case_ids[0]`) — binding date-matchable nodes to the wrong case, silently. Measured: 1,164 of 1,442 raw rows carry an unpadded Gregorian date. Fixed with a red test (`tests/test_iso_date_padding.py`, 6 tests) and a pad in `_iso_date`; a full re-emission then took the mis-bindings **633 → 484 → 23**, and the headline case (中山段二小段202地號等1筆 node 699) now binds `10412232` (核定 2020-04-15) instead of `10412231` (核定 2017-10-17). The residual 23 are a DIFFERENT shape, recorded not fixed: an **ambiguous same-date tie** — two cases matching one node's date (e.g. 榮星段六小段53: 09001120 權變 2005/11/03 and 09001123 核定 2005/11/03 both match node 1416). The matcher refuses ties by design (returns `""`), so those nodes fall to the positional fallback and wear the oldest case's badge. Options for a follow-up: keep the refusal and FLAG the node, or break the tie deterministically (核定日期 over 權變, then lowest case_id) with the tie recorded as provenance. Also observed: a node with NO matchable case (the 2026-10-15 node of 336, whose 11501034 has no 核定日期 yet) wears `city_case_ids[0]` — the same fallback, also unflagged. Emission restored to 1,442 records / 694 projects, tripwire PASS, INCOMPLETE 0; `tests/test_named_area_cases.py`'s PID constant updated to the post-slug-fix id (`等2筆`). Suite 760 passed / 1 skipped. **The deploy remains stale** (§29): this re-emission rewrote `viewer/projects.data.js` but the GitHub Pages push is still outstanding.

**§31 deploy verified fresh; the graph-order fix was incomplete and the real root cause is the no-match fallback (2026-11-02)**: after the user pushed, `scripts/check_deploy.py` reports **all 4 artifacts FRESH** (the earlier §29/§30 note about a stale site is resolved; the served asset-version string is unchanged — `20261015e54d` — because it hashes published_date+counts, so it cannot be used to tell whether new bytes were loaded; the presence of `fmtDateReverse`/`statusChip`/`fmtCell` in the page context is what confirmed the fresh build). Live re-check: **V2, V3 and V4 are confirmed working** — 32 grey chips rendering with exactly the two texts 審查中/撤回, no raw JSON in the detail cells (em dash present), and **all six sampled milestone dates in ISO** (0 ROC dots, 0 slashes remaining). **The graph-order fix (fix-graph-timeline-order) is NOT effective on the live data, and its task 3.2 acceptance claim was wrong.** Live order still reads 建照 2023/04/27, 開工 2023/07/03, node 1 (2026-10-15), node 453 (2022-08-02), node 370 (2023-03-21). Root cause found: node 1's own case (11501034) has **no 核定日期** (it is the newest approval, not yet approved), so `_match_case_by_date` returns `""` and the per-node attach falls to the **positional fallback** (`city_case_ids[0]` = 10011271, the 2022 case). That wrong key ties with node 453's key, and the string-recno tie-break puts `1` before `453` — so the 2026 node sorts above the 2022 node. The exec-event half of the fix IS working (建照/開工 now interleave at the top of the timeline rather than at the newest end), but the node half is defeated by the bad binding. **Scope measured dataset-wide: 92 nodes carry no case whose approval date matches their own; 43 of those are the project's newest approval; 59 projects' case-key render order breaks date-ascending.** This subsumes the "residual 23 ambiguous ties" from §30 as one class: a node the matcher cannot date-match silently wears `city_case_ids[0]`. Follow-up needs a decision (it changes badge semantics): leave such a node unanchored (no badge, empty key, sorts last), bind it to the case that is newest by any date (申請/審議), or bind the newest node to the newest case. Recorded, not guessed.

**§32 the board order's true root cause: a stale link cache, and the citation that proves it (2026-11-02)**: the user supplied the authoritative source for the 336 case — `https://gis.uro.taipei/r_progress_detail.aspx?case_id=10011271#data2` — and the target top-to-bottom order (453 → 10011271, 370 → 10011273, 1 → 11501034). Verified against the live API: `get_project168_top("10011271").uro_chk_date = 2022-08-02`, exactly the payload's 核定日期 (and exactly what the recovery pass records as "date exact (uro_chk_date)"); and `get_project168_top("11501034").uro_chk_date = 2026-10-15`, exactly node 1's date. **`Get_project168_second.ashx` also returns `核定日期 = 2026/10/15` for 11501034 today** — so the API holds the correct binding the whole time. The payload lacks it because **`data/.link_cache/大安區-通化段四小段-336地號等26筆/result.json` was written 2026-08-30, before 11501034 was approved**, and `discover_project_links` returns the cache hit without re-fetching — so the new milestone never reaches the payload, `_match_case_by_date` finds no matching case, and the attach falls to the positional fallback (`city_case_ids[0]` = 10011271). That single stale-cache step produces BOTH symptoms the user reported: node 1 wears the 2022 case's badge (應為 11501034), and the wrong key ties with node 453's so the string-recno tie-break puts 2026 above 2022. **Scope: 724 of 726 project caches predate the 10-15 gazette.** The fix is a cache-refresh pass (re-fetch the per-case milestones for the affected projects), not a matcher change — the matcher is correct and, per §31, the earlier "92 nodes with no matching case" and "59 projects whose order breaks" counts were inflated by a probe that checked only 核定日期 and not the 權變/概要 fields; the corrected count of genuinely mis-bound nodes is 24, all of the ambiguous-tie shape (§30). Cleanup of that loose end: 254地號等13筆's node 992 is CORRECTLY bound to 09811144 via 權變核定日期 2017/04/13.

**§33 the awaiting-approval cache refresh; the 336 order now matches the target (2026-11-02)**: `refresh-awaiting-approval-caches` (test-first, archived, new spec `cache-freshness`) closes the §32 root cause. The selection signal is offline: a cached case carrying an approval **application** (`申請核定日期`/`權變申請核定日期`) and no **approval** (`核定日期`/`權變核定日期`/`概要核准日期`) — measured **21 of 726 projects**, so the pass costs ~1–3 API calls each instead of a full re-crawl. The live refresh updated **8 case approval dates**: 中山區長春段一小段764 → 11503011 (2026/09/24), 信義區雅祥段一小段492 → 11405022 (2026/09/23), 北投區大業段四小段574 → 10909184 (2026/10/06), 北投區桃源段四小段424-8 → 11410019 (2026/09/29), 大安區懷生段四小段4 → 09610034 (2026/08/27), 大安區通化段一小段812 → 10609183 (2026/10/28), **大安區通化段四小段336 → 11501034 (2026/10/15)**, 萬華區華中段一小段247 → 09407303 (2026/09/15); 13 candidates are genuinely still awaiting approval and were reported unchanged. `scripts/refresh_awaiting_caches.py` is a durable undated tool (select → refresh → per-project before/after; `--dry-run` lists candidates); `urtpe/cli.py` now prints one freshness line per run. **Design correction caught during implementation**: D3's first draft compared a stored `published_date`, which **no real cache carries** (all 726 measured) — that check would have passed its own test while being inert in production, the exact class of bug this repo keeps finding; corrected to the cache file's **mtime**, with a test that fails if the check reverts to the inert form. Re-emission result: tripwire PASS, 1,442/694, and the 336 order is exactly the user's target — **453 (2022-08-02) → 10011271, 370 (2023-03-21) → 10011273, 1 (2026-10-15) → 11501034**, rendered top-to-bottom 453, 370, 建照 2023/04/27, 開工 2023/07/03, 1. The CLI reported "684 of 694 link caches predate this gazette" — the new freshness line, working. Suite 774 passed / 1 skipped; smoke passes.

**§33 addendum — 3.4 live-viewer check done (2026-11-02, after the push)**: `scripts/check_deploy.py` reports all 4 artifacts FRESH against HEAD (ad6b767). The live page `https://happypig.github.io/urTPE/viewer/` shows 694 專案 / 1442 筆記錄, 統計至 2026-10-15. The 336 graph renders exactly the §33 order top-to-bottom: 453 · 2022-08-02 擬訂 [施工中] → 370 · 2023-03-21 變更 → 建照核發 2023/04/27 → 開工 2023/07/03 → 1 · 2026-10-15 變更(第二次). Each of the three approval nodes carries a `node-milestone-badge` whose link names its case — 453→case_id=10011271, 370→case_id=10011273, 1→case_id=11501034 (the 1 node additionally carries the national badge); verified from the DOM (SVG text + badge hrefs + title tooltips), plus one screenshot. Two reader notes: the site root `/urTPE/` serves GitHub's 404 because the repo has no root index.html — the viewer lives at `/urTPE/viewer/`; and a stale cached 404 can keep rendering over the live page, so force-reload (ctrl+shift+R) before concluding anything.

**§34 the same-case row order fixed; the selector widened; the view page absorbed (2026-11-02)**: `fix-row-order-tiebreak-and-view-badges` (test-first, archived) closes the maintainer's 關渡段二小段-303 report — node 5 (2026-09-30) rendered above node 669 (2020-07-28) — and the view/621 pairing. **Root cause, two stacked layers**: (1) the D12 row sort tie-breaks shared case keys on `String(recno)` — 編號 is a newest-first coordinate, so any two real nodes sharing one case_id rendered newer-above-older (corpus: 30 of 39 same-case groups inverted); (2) the newest node usually could not date-match — 303's cache (2026-08-30) predates 11505020's approval (核定 2026/09/30, live-verified), so the positional fallback bound it to `city_case_ids[1]` = 10803151, node 669's case. The archived awaiting-approval selector missed the cache because 11505020 carries only 申請計畫日期/申請權變日期. **Fixes**: the tie-break compares node dates before recno (cross-key order untouched — 603/336 pins hold by construction); `_APPLICATION_FIELDS` widened to all five application fields (177 candidates); `refresh_project` re-runs the view-page absorb, merging (never replacing) `view_verified_case_ids` (140 of 177 refreshed caches backfilled); the payload emits `links.view_verified_case_ids` and the viewer badges view-verified nodes 國 (view/621 names 10803151+10105152 → nodes 829+669; view/900 names 10011273 → node 370, once its cache absorbs). **Live results**: refresh recovered 2 approval dates (314's 11507024 → 2026/09/17, 303's 11505020 → 2026/09/30), 0 failures; re-emission exit 0, 686 resolved / 8 unresolved, freshness line now "547 of 694 predate"; 303 renders 829 → 669 → 5 with 北10105152/北10803151/北11505020 and 國 on all three; 314 renders 933 → 714 → 45 → 10; the 336 order is intact. Suite 795 passed / 1 skipped; smoke passes; all 25 openspec items validate. **Residuals, recorded not guessed**: (a) 17 drift families (±2–7 days between the gazette date and every approval date — 大同447-2 +2d, 瑞安838 −2d, 南海164-2 +6d, 學府125 +7d) keep their fallback binding; a matcher-tolerance change is the archived design's open question; (b) 336's cache was correctly NOT a candidate (all cases resolved) and keeps `view_verified_case_ids: []` until a full-absorb pass or its next discovery — node 370's 國 waits for that; (c) the live check of the deployed page (3.4) runs after the push.

**§35 the 文德段615 twin: a publisher typo in one 地號 cell, repaired from the 案名 (2026-11-02)**: `repair-contradicted-single-parcel-cell` (test-first) answers why `內湖區-文德段二小段-615地號等1筆` and `…-1筆-2` did not merge. **Root cause**: 編號 759 (2019-10-16, page 128 of the 2026-10-15 gazette) prints 案名 `…615地號1筆土地…` and the 地號 cell `… 1 地號1筆土地`. The PDF itself carries the `1` (span-level check: normal font, no clipping), so the reader is not at fault; the city introduced the typo when the row first appeared (2026-09-24 gazette) and repeats it in every gazette since. Cleansing took `first_parcel=615` from the 案名 but `parcels=['1']` from the cell, so `merge.score(536, 759)` had Jaccard 0 → 0.65 < 0.70, and the family dedup appended `-2`. **Authority**: the platform API agrees with the 案名 — a live `Get_updcase_list(文德段二小段, 615)` returned all four cases (10410272, 10902221, 10902223, 11407024) with `615` in every name, and view/686 matched the unit on 615. The API is evidence only; cleansing stays offline. **Fix**: when the 案名 declares exactly 1 筆 and names its exact parcel, and the cell yields exactly one token that differs, `parcels` follows the 案名, with an auto_fix and a review flag quoting the printed cell. The rule is structural (tested on 大橋段 77/9, 南港段 520-2/8, 中山段 1251/2, 懷生段 7-3/3). **Census** over 1,442 records: it fires once (759). Recno 269 (cross-section, 39 tokens) and 957 (`518地號1筆(原15筆)` merge history) fail the one-token condition and stay as published. **Effect**: the repaired pair scores 0.95; the full re-merge changes exactly one project_id; 694 → 693 projects. Suite 803 passed / 1 skipped; smoke passes. **Process note**: a first acceptance run without `--recover-truncated` emitted 690 projects and dropped the four recovered rows (188, 1005, 1131, 1206); the standing emission uses the flag, so that run was redone. **Residual, recorded not guessed**: the rule trusts the 案名 over the cell. A mirrored typo (案名 wrong, cell right) at count 1 would be "repaired" to the wrong parcel. The review flag makes every firing visible, and the platform probe is the second witness for any flagged row.

**§36 case status re-derived from the case header; withdrawn dates dropped; closed cases no longer selected (2026-11-02)**: `refresh-case-status-and-drop-withdrawn-fields` (test-first, archived) answers the maintainer's check of the 13 cases §33 reported as "still awaiting approval" against the platform's own 基本資料 / data1 辦理進度 / data2 階段辦理過程 tabs. **Measured live first**: top `NAME` and data1 `name_progress_no` are identical on all 13; none carries an approval date; 3 are closed (南海687 11012301 and 信義142 11105301 自行撤回, 三玉672 09812232 駁回); and the viewer's 相關連結 badge disagreed with the platform on 8. **Defects, four**: (1) `schedule_from_top` read `…申請報府核定中` as 已核准 — the `"核定" in name` test fired on 申請報府**核定**中 — and the viewer omits the 已核准 badge, so an in-review case showed no status (corpus: exactly 8 cached 已核准 on a case with an application and no approval; which writer stored them is not provable — every `.link_cache_backup_*` predates the `case_schedules` field — so the values are *consistent with* the 2026-08-29 top-up through this mapper, not proven caused by it); (2) `refresh_project` never re-read a case's status; (3) its `{**before, **fetched}` merge kept dates the city withdrew (光華282 11408032's 申請核定日期 2026/08/18); (4) closed cases were re-selected every run (85 of 176 candidates) and reported as awaiting. Also, the search list writes approval as both 已核准 and 已核定 (739 / 14), and the viewer hid only the first. **Fixes**: the pending phrase maps to 審查中 before the approved test; the refresh re-derives each case's status from `get_project168_top.ashx` by a pure rule (`refreshed_schedule`: header wins when it says terminal/審查中/施工中; an "approved" header never downgrades 施工中/已完工/完成成果備查; an outcome-less header keeps the cached word unless the case's own milestones contradict an approved word, which is cleared); a non-empty milestone reply replaces the case's milestones, each removed label reported, a withdrawn **approval** date kept and reported as a conflict; the selector skips terminal cases (176 → 91); the report gains closed / status-change / removed / conflict buckets; the viewer omits both approved words. The status adapter defaults on only on the production path, pinned by a test that drives the default path (the §33 inert-in-production class). **Live results** (cache backed up to `data/.link_cache_backup_20261102_status` first): 91 projects, 0 failures, 17 status changes — all 8 of the maintainer's (68/128/764-6/191-4/121/268-2 and 光華282 已核准 → 審查中; 虎林38 10806141 cleared, NAME 無) plus 延吉85 10811021 已核准 → 施工中 and 8 previously unknown statuses filled — 6 dates removed (光華282's 申請核定日期; 雙連416-6 11103211's four hearing dates, live-verified absent), 0 conflicts, 23 cases closed without approval, 94 still awaiting. Re-emission exit 0, 1,442 records / 693 projects, links 685/8/0, never-approved 3 → 3 (the invariant held), 審查中-chip projects 56 → 67. Viewer verified twice from the DOM — on a 127.0.0.1 server (the Chrome extension refuses `file://`) and on the live page after `check_deploy.py` reported all 4 FRESH: 68 shows 10406283 `[審查中]` and 10406282 no badge; 128 shows 10304127 `[審查中]`; 南海687 shows 11012301 `[自行撤回]`; 光華282 11408032 `[審查中]`; 虎林38 10806141 no badge. Suite 820 passed / 1 skipped; smoke passes. **Residuals, recorded not guessed**: only refresh-selected projects get re-derived status, so a cached 審查中 on a since-approved case elsewhere stays (4 measured) until a corpus-wide status pass; and the refresh's view-page absorb runs once per case inside the case loop (pre-existing, harmless, a page fetch per case rather than per project). And the design's claim that a cleared status "cannot add a project to" never-approved holds only by measurement (3 → 3), not by structure: a cleared status is removed from `case_schedules`, so a project whose last non-terminal status clears would have only terminal values left and read never-approved.

**§37 re-filed cases recorded as superseded; the refresh finds case ids filed after the cache (2026-11-02)**: `supersede-headerless-cases-and-discover-new-ids` (test-first, archived). **Correction to §36**: §36 (and `docs/inspection.md`) recorded "立農163-2 correctly stays 審查中". That was wrong. 11211211's header reads `無` because the city re-filed the application as **11409026** (same 案名; its data2 map is a superset; 核定 2026/08/18), so 審查中 put a 審查中 chip on an approved unit. §36's rule kept the cached word for an outcome-less header; that rule is reversed for `無`. The maintainer's second example, 虎林38's 10806141 (`無`), is the same shape: it was re-filed as **11510017** (identical data2, 申請報府核定中), and 11510017 was absent from the cache (written 2026-08-30) because the refresh re-read only the ids it held. **Fixes**: (1) a header that exists and reads `無` clears 審查中 / 已核准 / 已核定 and keeps terminal or later words; a missing header row changes nothing; (2) the refresh records each header `NAME` (`case_headers`), and the selector skips `無` and superseded cases; (3) `find_superseding_case` records `superseded_by` only when exactly one same-project case has the identical header 案名, a greater id, and every dated label of the `無` case (≥ 3) with the same date — several → ambiguous, none → named in its own bucket; (4) the refresh repeats discovery's parcel search (anchor 地段 / 地號 / 案名 read from the payload, never parsed from `project_id`) and appends new case ids without re-ordering `city_case_ids`; a failed search is a failure. The payload carries `links.superseded_by` through `--from-js` (round trip pinned), and 相關連結 reads `已由 <id> 取代`. The view-page absorb now runs once per project (§36 residual closed). **Live results** (backup `data/.link_cache_backup_20261102_supersede`): 90 projects, 0 failures, 0 conflicts; 4 case ids added — 虎林38 11510017 (審查中), 吉林四小段705-3 11503012 (審查中), 雅祥一小段227-4 11510001 (審查中), 福和二小段472-1 11208191 (概要, 核准 2024/07/29); 2 superseded (11211211 → 11409026, 10806141 → 11510017); 2 `無` cases with no successor (雅祥227-4 11009142 vs 11510001 — same 案名, the 公展 dates differ because the exhibition was held again; 吉林705-3 10410012 vs 11503012 — same 案名, one 召開幹事會日期 differs); 4 projects not searched (stranded cache ids absent from the payload). Re-emission exit 0, 1,442 records / 693 projects, never-approved 3 → 3, `links.taipei` 1993 → 1997 (= the 4 added), orphan nodes 593 → 596 (11208191 bound 福和472-1's gazette node 219, which carried no case before), selector 90 → 89. Viewer DOM-verified on 127.0.0.1 and on the live page after `check_deploy.py` all FRESH: 立農163-2 has no 審查中 chip and 11211211 reads 已由 11409026 取代; 虎林38 shows 11510017 `[審查中]`, a 審查中 chip, and 10806141 已由 11510017 取代. Suite 838 passed / 1 skipped; smoke passes. **Residuals, recorded not guessed**: (a) the two no-successor cases are probably re-filings, but the strict date-subset rule refuses them; relaxing it (e.g. equal application dates instead of every date) is a decision, not a fix; (b) new-case discovery covers only refresh-selected projects — the 336 shape (a new case on a fully approved project) is still caught only by a full re-discovery; (c) a superseded case keeps its undated virtual node in the graph beside its successor; (d) a `fresh=True` re-discovery rewrites a cache without `case_headers` / `superseded_by` and would re-select the `無` cases; (e) the 4 stranded cache directories are still selected every run and reported as not searched.

**§38 a superseding case is matched on its application dates (2026-11-02)**: `match-superseding-case-on-application-dates` (test-first, archived) carries out the maintainer's decision on §37 residual (a). §37's rule required the successor to share **every** date of the `無` case and refused two probable re-filings. A re-filed case restates its filing and re-runs later steps, so the successor now needs the same header 案名, a greater id, at least 3 dated labels on the `無` case, and the same date for every **application** date the `無` case carries (≥ 1; the five `_APPLICATION_FIELDS`). Exactly one candidate is still required (several → ambiguous). The report now names every date that differs. Measured on the cache before the change: the relaxed rule matches exactly 4 cases, each with one candidate; the two other `無` cases carry no milestones and stay unmatched. **Live results** (backup `data/.link_cache_backup_20261102_appdates`): 89 projects, 0 failures; 吉林四小段705-3 10410012 → 11503012 (differ: 召開幹事會日期 / 權變召開幹事會日期), 雅祥一小段227-4 11009142 → 11510001 (differ: the four 公展 dates — the exhibition was held again), 虎林38 10806141 → 11510017 re-confirmed (differ: none); 0 `無` without successor, 0 ambiguous, nothing else changed. Re-emission exit 0, 1,442 records / 693 projects, never-approved 3, `links.taipei` 1997, orphan nodes 596 — all unchanged; `superseded_by` entries 2 → 4. Viewer DOM-verified on 127.0.0.1 and on the live page after `check_deploy.py` all FRESH: all four superseded cases read `已由 <id> 取代`. Suite 842 passed / 1 skipped; smoke passes. §37 residuals (b)–(e) stand.


**§39 a view-verified case id must belong to the project (2026-11-04)**: `reject-foreign-view-cases` (test-first, openspec change E = viewer-UX §8 = inspection board B7+B8) closes the §8 defect the maintainer reported on 2026-11-03: 3 nameless 孤 anchors carried **another project's** milestones, because the national view page's 相關連結 assertion was treated as unconditional (`orphan-case-anchoring`'s view-verified exception skipped the landcore gate entirely). **The rule (§8 decision 1): the city's own case name decides.** The label (check 1) only writes the reason; the platform's `CASE_NAME` (check 2, now persisted per case as `case_case_names`) is compared by land core at `LINK_THRESHOLD`: both match → accept; both mismatch → reject (shape A); label right + city wrong → reject (shape B — only the city's own name shows this, the 09511211-on-大安557 shape); label wrong + city right → accept with the label error logged (10906092-on-吉林898). A parcel-less city name (崇仁新村) is not decidable and does NOT reject; a missing name is no evidence and never rejects (the `header_has_no_state` rule) — reported "not confirmed" instead. **Never dropped silently**: every rejection is recorded in the cache (`view_rejected[cid] = {reason, shape, label_ok, city_ok}`) and in the payload (`links.view_rejected`), round-tripped through `--from-js` like `superseded_by`. **The offer (§8 decision 2)**: a rejected id whose city-name land core matches exactly one other cache's `land_core` is appended to that cache's `city_case_ids` (append-only — the positional fallback binds by index), milestones fetched when absent, `adopted_from_view[cid] = source` recorded on the target and the rejection backfilled on the source; zero or multiple matches → no move (the `project_aliases.json` no-guess rule). Matching uses the land core, never 編號 or `project_id` (both churn). **Live results** (cache backed up to `data/.link_cache_backup_20261104_viewgate` first; `scripts/verify_view_verified_ids.py` under `SingleWriterLock`, 146 caches holding view-verified ids, 0 failures): 4 rejections — 10202065 (中山254, A) → 大安辛亥163; 09608220 (犁和102, A) → 犁和165; 09511211 (大安557, **B**: label said 大安557, city said 吉林603) → 吉林603; 09807161 (龍泉169, A) → 內湖康寧262; 4 offers all landed with `adopted_from_view` recorded (3 targets already held the id — no duplicate appends); 1 label error accepted (10906092); 3 not confirmed (09112120/09112121 parcel-less). Re-emission exit 0, 1,442 records / 693 projects, **orphan nodes 596 → 592, nameless 3 → 0** — every orphan now carries a harvested name, stage and track; each wrong holder's `links.view_rejected` names its rejection, each owner's `links.adopted_from_view` names its adoption. Suite 870 passed / 1 skipped (17 new cases in `tests/test_view_case_ownership.py`: all four decision rows, parcel-less, missing name, offer move/already-held/no-match/ambiguous, refresh-on-fully-approved-cache, payload round-trip); smoke passes all checks. **Residuals, recorded not guessed**: (a) the gate runs only on caches holding view-verified ids at refresh time — C2's corpus-wide offline backfill (587 view.html files, 758 ids) has never run, and when it does, the gate decides those 557 new ids too; (b) a rejected id removed from `city_case_ids` leaves its cached milestones in place (`case_milestones[cid]`), harmless until the next refresh re-reads only listed ids; (c) the refresh drops a rejected id from `city_case_ids` even when a recno node anchors it — none does today (measured 0), so no node loses its case; (d) `discover_project_links` (the `--fresh` path) still writes `view_verified_case_ids` without the gate (B3's shape) — a full re-discovery could reintroduce a foreign id until B3 lands.

**§40 吉林676 merged through the ledger; `--ledger` now defaults on (2026-11-05)**: `ledger-confirm-merge` (test-first, board D5). New `confirm_merge` ledger entry links two records named by (land, date) before scoring, whatever the score; it sets no field. `--ledger` defaults to `DEFAULT_LEDGER_PATH` (empty string opts out). `apply()` now normalizes stored keys before matching (an operator copies the 地號 cell with its `、`; the 18-parcel cell never matched otherwise), `report()` names every applied entry, and `outcome.superseded` lists the entries a later one dropped (it was always empty). First ledger entries (by happypig): `confirm_merge` 1303 ↔ 1347 and `land_count` → 18 on 1303. PDF ingest of 2026-10-15 with `--links --recover-truncated`: applied 2, unmatched 0, **682 → 681 projects**; only `中山區-吉林段四小段-676地號等1筆` vanished; `…等18筆` holds 1347 + 1303; 0 fragment flags. A/B against the same run with `--ledger ""`: the D5 delta is that merge plus a review-flag order change in 大龍265-7. **Drift the PDF ingest also brought, not caused by D5** (HEAD's data came from three `--from-js` re-emits over an older PDF ingest): `stage_事業計畫`/`stage_權利變換` on 533 nodes each (`--from-js` does not restore them), 5 `clean.tsv` rows re-flagged (78, 204, 462, 507, 1242), 4 recovered rows regain `recovery`, and **青年130 (recno 78) loses its `implementation` payload** — present in the no-ledger baseline too; cause not yet found, left unpatched (no inference). The coverage guard printed nothing; the `…676地號等1筆` `.link_cache` directory is now stranded, the shape the design expects. The 2026-11-03 PDF in the archive root is unindexed (`verify()` warns); out of scope. Suite 1000 passed / 1 skipped; smoke passes.

**§41 the undated-orphan event order and the callout wrap height fixed (2026-11-10)**: `fix-undated-orphan-order` (no openspec change — viewer-only render defects found from four screenshots, two pytest cases added in `tests/test_viewer_labels.py` first, both failing before the fix, commit `9d1eeaf`). **Defect 1 (image 1, 桃源段四小段424-8)**: 建照 2021/10/28 and 開工 2022/07/27 rendered ABOVE recno 615's 2021-01-12 approval. Root cause: the timeline interleave read `mDate = m.date || clusterOfRecno[m.recno].effDate` — `effDate` is a SORT SENTINEL ("9999-12-31" for an undated-only cluster), so an undated orphan in a dated cluster interleave-anchored at its CLUSTER's date and every execution event stacked above it. Corpus before: 8 projects / 22 inverted event-above-approval pairs; after: 681 / 0 (browser sweep, all projects). The interleave key is now the same key the allMembers sort used: `m.date || ownEventDate(m, p) || ""`. **Defect 2 (images 2/3/4, 玉泉452-2, 雅祥599, 通化336)**: the last yellow implementation callout cut its wrapped value — the box height sized rows by `value.length > 20` while the browser wraps by WIDTH (事業計畫及權利變換計畫, 11 chars, wraps at 160px; a 21-char number does not). One width model (`cjkUnits`: CJK = 1 unit, ASCII = ½; measured against 975 rendered strings, max error 3.3px) now sizes the box width AND derives each row's line count (`implValueLines`); the label cell carries `flex-shrink: 0` so the rendered wrap matches the model (玉成545's 4-line 使用分區 was the residual, from a squeezed label). Corpus before: 96 clipped boxes on 77 projects; after: 0 on 681. **Defect 3 (image 1, data, recorded not fixed)**: the 桃源424-8 events carry provenance `案10510181·編號615` — case 10510181 (2021 核定) legitimately names 建照 2021/10/28 and 開工 2022/07/27 on the city platform while the project's newest approval is 2026-09-29 (case 11410019); the events belong to the FAMILY, the interleave bug alone placed them wrongly. **Two guard gaps the taller boxes exposed, closed in the same commit**: (a) `window.__LAYOUT_RECTS` was built BEFORE the callout loop set `c.leadY`, so the exported leader carried the box center while the drawn leader sat at its dodged y — the smoke guard policed a line nobody renders; the export now runs after the loop. (b) the leader dodge used an open y-interval while the guard's `segRectHit` is closed, so a dodged leader could land exactly on a band edge (懷生931, caught by `test_viewer_degrades`); the dodge now uses the closed interval too. **Also**: `viewer/index.html` now loads `app.css` with the same derived `?v=` cache-bust as the scripts — a browser otherwise pairs a fixed `app.js` with a stale cached `app.css` (measured during verification). Suite 1180 passed / 1 skipped; smoke all checks; degrade fixture clean; deployed after the Pages rebuild (check_deploy all FRESH).

**§42 the dashboard's spec restored from the shipped page (2026-11-12)**: `viewer/dashboard.html` shipped 2026-11-11 (`94cd3e8`) as a hand port of the Claude Desktop artifact `https://claude.ai/artifact/DMpCPHZGqougawwmvMxz2H` with no openspec change; the `dashboard-spec` change restores the spec from the code as a new capability `policy-dashboard` (10 ADDED requirements, 35 scenarios), pinned by `tests/test_dashboard_rules.py` (39 tests) through the new harness `scripts/dashboard_smoke.js`, which renders the real page in a stub DOM and reads the cards, stage bars, tables and chart tooltips back. Measured identically by the harness on the live payload and by the rules in Python (680 projects): stages 406 / 127 / 122 / 25, flags 231 / 33 / 10, review median 3.67. **Gap recorded, not fixed** (design D2, notes §14.-2): the page reads 開工日期 / 使照核發日期 from `case_milestones`, which never carry them; `milestones_taipei` does (508 / 332). 0 completion misses, 3 start misses (永昌132-2, 光華282, 龍泉771) — a follow-up change, since it moves three projects' stage.

**§43 the dashboard's review time re-anchored on the first approval's city case; five split families and two swapped stage labels found (2026-11-13)**: `dashboard-review-time` (test-first; MODIFIED requirement in `policy-dashboard`, 12 scenarios). The user's rule: first approval = the earliest 擬訂 node among 事業計畫 / 權利變換 approvals (else the earliest such node; 事業概要 never counts); application = min(申請計畫日期, 申請權變日期) on **that node's own city case**; line 1 ends at the case's 核定日期 / 權變核定日期; line 2 ends at the case 核定 date of the latest eligible node before the earliest 建照核發日期 (no permit → the latest node; permit before every node → absent). Every node already carries its case binding (`links.taipei`), so the rule is a lookup, not a date match. The 審議時間中位數 card shows line 2 and names line 1 and the total; the chart draws both lines with a legend; the caption counts the outline-only projects. Measured on the page (payload `5c81270`, 680): card 3.8 (n 664), line 1 3.0 (n 666), total 7.1 (was 8.0), 14 outline-only. Suite 1303 / 1 skipped. **Data defects found while measuring** (notes §14.-3): five families split from their own 擬訂 — 犁和段102/165, 萬隆段461/468, 萬隆段623/519, 華江段274/215-2, 萬大段519-2/萬華段519-2 — and 景美段501's rows 1423 / 1393 with swapped stage labels (the city case and the national page agree against the gazette). Nine ledger lines verified offline against `data/clean.tsv` (keys unique, pairs (851,1345) (1287,1387) (339,970) (854,1119) (404,993); stage/stage_index on 1423 and 1393), appended on the user's word and applied by a PDF ingest of 核定案件-2026-10-28.pdf: 13 applied / 0 unmatched, tripwire PASS, **680 → 675**, 669 links resolved / 6 unresolved / 0 errors. **Three gaps the ingest left, closed in the same commit:** the alias rebuild dropped the 12 earlier aliases whose cache dirs still exist (table restored to the union, 17); the alias union carries case ids and city milestones but not the national link, so 萬隆461 / 萬隆623 / 華江274 lost view/51 / 153 / 216 — recorded in `data/twur_overrides.json` (evidence: the former cache's view title) and the three current caches completed from their former directories, then a second `--from-js --links` re-emit carried them; and the PDF ingest's re-cleanse drift against the `--from-js` payload: 19 案名 NFKC folds (E1) and recno 998 變更 → 變更(第二次). Dashboard on the merged payload: card 3.8, line 1 3.0 (n 661), 14 outline-only; stages 121 / 25 / 126 / 403. **德惠段813-1 recno 986's gazette year fixed by `ledger-date-correction`** (test-first; ADDED requirement in `correction-ledger`: an entry may set `iso_date`, keyed on the printed day, printed text kept, `ymd` following; the value is validated at creation): one entry, a second PDF ingest, 14 applied / 0 unmatched, 675 projects, the family orders 943 → 986 (2018-05-10) → 793 → 415. The E4 live-payload badge counters re-pinned 1,186 / 800 → 1,192 / 801 (the reunified families' national pages bind six more nodes; one more 擬訂 node qualifies). Still as is: 1393's name-derived per-track stage fields.

**§44 the dashboard's review chart shows the spread behind its medians (2026-11-13)**: `dashboard-review-spread` (test-first; one ADDED and one MODIFIED requirement in `policy-dashboard`). The review chart's card gets a 中位數 / 完整 switch; 中位數 is the chart as it was and the default. 完整 draws, per year of first approval, `review2_years` as a fan (light band shortest–longest, darker band 25th–75th percentile, median line, straight segments, a year with no project crossed by the segment between its neighbours) and `review_years` as one box per year (thin line, box, dot at the median), with one tooltip per year listing the five values and the project count of both intervals. Percentiles are rank-interpolated (rank (n − 1) × p, PERCENTILE.INC) to one decimal; the median is still read by `median()`. Title, caption and legend follow the view in both languages; the view is `review=full` in the URL hash. **Not changed:** the derivation of both intervals, the 審議時間中位數 card, the 中位數 view. Three points settled by the user from measurements on the 2026-10-28 payload at `67f0f1c` (default view; connect across a missing year — none in the city view, some in all 12 districts; draw every year — 76 of 235 district-years hold one project). **Measured on the page (harness, city view):** 25 years; 0 of 50 medians/counts differ between the views; card 3.8 under both; 2026 reads 1.8 / 2.8 / 3.7 / 5.1 / 17.7 (n 32); the longest pre-permit value is 21.4, in 2007 (n 18). 15 new tests in `tests/test_dashboard_rules.py`; the harness gained `--press` and reads the switch, the tooltips' table, mark-class counts and path command letters. Seen in a browser and fixed before the commit: axis top 30 → 25, median dots overprinting at phone width, the tooltip header swatch, the legend swatch. Known and left: `dashboard.css` changed while the dataset-derived asset version did not, so a cached stylesheet can pair with the new script until the cache expires.

**§45 the doc pages' project counts re-synced to the 675-project payload; the domain model's measured facts re-measured (2026-11-13)**: the viewer and the dashboard have shown 675 projects / 1,444 records since the 2026-11-13 ledger merges (`600442a`), while three doc pages under 關於 still said 680 — `docs/coverage-report.html` and `docs/release-diff.html` (both generated 2026-11-12) and `docs/etl_process.md` + `.html` (hand-written). Both reports regenerated (`scripts/coverage_report.py`: 675, 216 on the 168 list, 459 not; `scripts/release_diff_report.py`: every release five lower, 2026-10-28 reads 673 PDF-only against the viewer's 675, transitions unchanged). The ETL write-up re-measured on the payload: 675 projects, 318 flagged nodes (was 321), 13 auto-fixes, 14 effective ledger entries (was 4); the method reproduces 321 / 13 on the 680-era payload at `5c81270`. **`docs/domain-model.html` §5 re-measured** with `scripts/probe_tab2_numbers.py` and `scripts/probe_tab1_numbers.js` on the 2026-10-28 payload (its figures were of 2026-11-01 on the 2026-10-15 payload, 694 units), and the re-measurement falsifies several of the page's own sentences, now rewritten with both dates: 1,476 bindings on 1,476 cases — **no case covers more than one record** (was 344), 30 records name more than one case (was 0), 0 ambiguously anchored markers (was 342), 4 markers on no record (was 225), 516 virtual entries all distinct (was 973 / 953), 2 ids both virtual and real (was 9), 5 recovered nodes (was 4). **Not re-measured, and labelled so:** the (段, 首宗地號) group figures (1,285 / 493 / 365 / 128 / 29) — no probe survives — and the date-inverted row pairs (479), whose probe replica sorts by the pre-§34 row order. `docs/domain_model.md` carries the same figures as a dated note and keeps its 2026-11-01 text. Left as is: the `viewer-related-links` spec's about-page requirement still names 680 projects at the 2026-10-28 gazette.

**§46 why 25 families left the gazette between 2026-08-27 and 2026-09-24, and where the causes are kept now (2026-12-16)**: `record-departure-causes` (test-first; one new spec, `departure-causes`). The release-diff report named the 25 families that vanished (692 → 672 projects, 25 left, 5 born) but not why. Traced by hand against two public uro.gov.taipei pages: the 更新審議辦理情形 status table (`cp.aspx?n=E06DCE2A43AF2B4F`, one table per district, `&s=` per district) and the 核定案 announcement list (`News.aspx?n=84B16ECE22E9FD00&sms=CC49E1BF66CBBEB8`, 1,412 notices, `&page=N&PageSize=200` works, 8 pages). **Result.** 23 of the 25 truly left the PDF: 15 expired 概要案 (事業概要業已失效), 4 abolished by a dated 公告廢止 (中山段三小段57 and 正義段二小段315 and 臨沂段一小段396, all June–July 2020; 迪化段三小段343-4, a 概要, 2021-02-20), 1 revoked by status only (辛亥段四小段277-1, no notice in the list), and 3 with **no stated cause** (關渡段二小段55, 延平段一小段314, 仁愛段四小段114). The other 2 never left: 懷生段三小段249 merged into its sibling family when the city corrected its district cell (中正區 → 大安區), and 永昌段四小段46-4 is still printed but its 地號 cell is publisher-truncated at `…114-`, so the reader excludes it (編號 182) and the report, which runs without `--recover-truncated`, read it as dead. **Base rates (all 1,425 rows of 2026-08-27, measured not sampled):** 事業概要業已失效 left in 16 of 18, 撤銷核准 in 7 of 8, 已完工 or 完成成果備查 in 9 of 445, and a case still in review in 2 of 2 (none stayed). A status class explains a departure only for the first two; completion explains almost nothing, so 仁愛段四小段114 (all three stages 已完工) is unexplained. **The three open cases.** 延平段一小段314: a real 公告核定 dated 109-02-27 exists, but the case is now a new 擬訂 case under 幹事會審查 with public exhibition in 2025, and no revocation notice exists. 關渡段二小段55: no 公告核定 exists for 111-09-14, the case has no 核定日期, and its application is dated 12 weeks before the gazette row, which points to a gazette row that was never an approval (the list tracks the gazette at 1.00–1.12 notices per row for ROC 101–114, so the absence is evidence; before ROC 101 it is 0.00–0.67 and is not). 仁愛段四小段114: approvals were real (a notice of 97-07-11), nothing explains the removal. **The dated action is years older than the departure**: the four abolitions were announced in 2020–2021 and the rows left on 2026-09-24, so the 09-24 edition reads as a bulk clean-up, not as a set of September events. **Kept in** `data/departure_causes.json` (tracked, add-only, un-ignored like `project_aliases.json`), filled by `scripts/build_departure_causes.py` from the live pages, and shown beside each 消失 family by the release-diff report (未記錄 where nobody looked). The link cache was *not* the source: its status for the three open cases was last written 2026-11-06 and it holds no announcements. It is read as a printed cross-check only (4 lines on the first run, none on a terminal status). The pure rules are in `scripts/departure_causes.py`; a case matches a family on land core (including a `(原N筆)` former count), stage and verb, because a withdrawn 變更 case does not explain a departed 擬訂 row. Not wired into the nightly cycle: a new transition's departed families read 未記錄 until the script is run.
