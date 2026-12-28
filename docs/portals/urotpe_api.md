# gis.uro.taipei `/ashx/` API inventory

**Probed:** 2026-10-25 · **Host:** `https://gis.uro.taipei` · **Base path:** `/ashx/`

Every endpoint below was discovered from the site itself — 11 pages (`Main.aspx`,
`R_progress.aspx`, `P_project168.aspx`, `ua_frmEasyQuery.aspx`, `ua_frmEasyCase.aspx`,
`P_ApplyMain.aspx`, `Meet.aspx`, `P_QAlist.aspx`, `P_MyProjects.aspx`, `P_Sitemap.aspx`,
`r_progress_detail.aspx`) plus the JavaScript those pages load — then called live.

**40 distinct endpoints · 37 live · 3 dead · 6 referenced by this repo (5 by the pipeline).**

None of them is documented by the city. §1 records that negative result, and the one API
family on this host that *is* registered — `UpdateAreaWebAPI`, a different namespace that
data.taipei indexes and that does not cover the gazette. The UDD GeoServer WFS, a second
host the recovery adapter reads, is documented in §6.

The integration narrative for the five used endpoints (why they were chosen, what they
replaced) is in [`final_results_json_api.md`](final_results_json_api.md); this file is the
complete inventory and does not repeat it. The server-rendered district case tables on
`uro.gov.taipei` are outside this 40-endpoint inventory; their request contract, comparison
with `P_project168.aspx` and measured data-quality findings are in
[`urotpe_district_pages.md`](urotpe_district_pages.md).
§7 (added 2026-11-26) extends the inventory with the parcel-identity endpoints —
parcel→case, case→full parcel list, and the 街廓-type field — each with a live-tested
example, plus the measured network block on the land office's 新舊地建號 page.
§8 (added 2026-11-27) answers where the parcels of a project case are kept: not on this
host for the tested 事業計畫 id, with the id-space limit of `GetUpdSect`, the open-data
datasets that hold parcels, and the measured coverage of the open-data old→new parcel CSV.
§9 (added 2026-11-30) repeats the question with direct HTTP probes across the URO and UDD
sites. It confirms 271 parcels for 劃定 case 091001, no parcels for 事業計畫 case 09407071,
and no case-to-parcel join on the inspected UDD services.
§10 (added 2026-11-30) lists the 完整街廓 units and their parcels from two bulk downloads,
maps the UDDPlanMap renewal layers to the WFS, and measures how many of our projects reach
a block.

---

## 1. How "live" was decided

An unknown `.ashx` on this host answers **HTTP 200** with a generic HTML *Error Page*
(`<title>Error Page</title>`, "Bootsnipp.com"). Status codes therefore prove nothing.

Body length is **not** a usable signature either: the same error page was measured at
**7,597** and **7,635** bytes for different paths (it varies with the requested URL).
Liveness here is decided by body content:

```python
def is_error_page(raw):
    txt = raw.decode("utf-8", "replace")
    return "<title>Error Page</title>" in txt or "Bootsnipp.com" in txt
```

Each endpoint was called twice — `POST` with `case_id=11501034`, and `GET` with no
parameters — and counted live only if **at least one** method returned a non-error body.
(Some endpoints only answer on `POST`: `GetUpdSect` returns `[]` on `POST` and the error
page on `GET`.)

The "Returns" column is what that probe actually produced, not a full contract: several
endpoints need parameters this probe does not know, and answer `[]` or `err` until given
them. Where the correct parameter set is known it is named.

### No official API documentation for these endpoints

Nothing on this host documents the `/ashx/` endpoints. Checked 2026-10-25:

| Probe | Result |
|---|---|
| `/swagger`, `/swagger/v1/swagger.json`, `/openapi.json`, `/api-docs` | 404 |
| `/Service.asmx`, `/WebService.asmx`, `/ws.asmx`, `/api.asmx`, `*.svc` | error page / 404 — no WSDL |
| `/robots.txt`, `/sitemap.xml` | 404 |
| `/ashx/`, `/ashx` | 403 — directory listing disabled |
| `/help`, `/Help.aspx`, `/P_Help.aspx`, `/P_Download.aspx` | 403 / error page |
| `P_Sitemap.aspx` | no developer section; "操作說明" points at the manual below |
| JS bundles loaded by `Main.aspx` | jQuery, Bootstrap, Swiper, SweetAlert2 — no doc links |

The site's only downloadable document is

```
GET ashx/Downloadoperate.ashx?filename=都市開發審議服務平台線上申請_操作手冊.pdf
```

9,265,211 bytes · 67 pages · a **UI operation manual** (系統登入 / 案件列表 / 線上申辦).
Its extractable text — the pages are mostly screenshots, only ~4,900 characters — contains
no occurrence of `API`, `介接`, `ashx`, `JSON` or `Web Service`.

So the inventory below is reverse-engineered from the inline JavaScript of the site's own
pages; there is no published contract to check it against. Two consequences worth keeping
in mind: a parameter rename would surface only as an empty response, and the `[]`/`err`
answers in the table cannot be distinguished from a changed contract without a known-good
call.

### The one registered API family — a different namespace

`data.taipei` does register an API on this host, but it is `UpdateAreaWebAPI`, not `/ashx/`,
and the registration is a three-row CSV rather than a specification. Dataset `00001791`
臺北市自行劃定更新單元查詢 (都發局更新處, updated 2026-09-08) contains only:

| ItemName | URL |
|---|---|
| 更新單元申請人資料 | `https://gis.uro.taipei/UpdateAreaWebAPI/api/People` |
| 更新單元地號資料 | `https://gis.uro.taipei/UpdateAreaWebAPI/api/Ward` |
| 更新單元案件資料 | `https://gis.uro.taipei/UpdateAreaWebAPI/api/Case` |

All three answer `200 application/json`, and all three are **double-encoded**: the body is a
one-element array holding a JSON string, so reading one takes
`json.loads(json.loads(body)[0])`. Their shapes:

| Endpoint | Bytes | Rows | Fields |
|---|---|---|---|
| `api/People` | 105,495 | 2,110 | `ID`, `ApplyPeople` (masked, e.g. `元******`) |
| `api/Ward` | 6,192,956 | 72,039 | `ID`, `Name`, `No1`, `No2` |
| `api/Case` | 1,051,079 | 2,651 | `ID`, `Dist`, `Define`, `Name`, `Status`, `CaseMode`, `Seat`, `Area`, `ApprovedDate`, `ApprovedNum` |

`api/Case` is malformed on top of that: the leading `[{` is missing (the string starts
`"ID":"115B13"`), and record `ID 102230` has unescaped quotes inside `Seat`, so no wrapper
repair parses the payload whole. Splitting on `},{"` and parsing each fragment recovers
2,650 of 2,651.

This is 自行劃定更新單元 data — designation of renewal units, not approvals. It does not
overlap the gazette, and nothing in `urtpe/` calls it. The catalogue behind it can be pulled
whole, which is how the negative result below was established:

```
GET https://data.taipei/api/frontstage/tpeod/dataset.download?format=json   # 2,815 rows, 4.5 MB
GET https://data.taipei/api/frontstage/tpeod/dataset.view?id=<uuid>         # one dataset's metadata
```

Of those 2,815 datasets, 11 come from 都發局更新處 and **none** is 核定案件: `核定案件`
matches zero titles, and the three 都發局 datasets that mention 核定 are statistics
(容積獎勵案件統計表, 住宅補貼受理情形, 都市設計審議案件核定數). The gazette therefore has
no open-data equivalent; the PDF the poller fetches remains the only source.

---

## 2. Endpoints used by this repository

Line numbers are `urtpe/links.py` unless stated. "Constant" is where the URL is defined;
"call" is where it is actually requested.

| Endpoint | Constant | Call site | What it supplies |
|---|---|---|---|
| `Get_updcase_list.ashx` | `:721` `TAIPEI_SEARCH_API` | `:817` | 地號 → case rows (`details` URL carries the numeric `case_id`) |
| `Get_project168_second.ashx` | `:723` `TAIPEI_STAGE_API` | `:1137` | 階段辦理過程 timeline (34 fields, `STAGE_FIELD_MAP` at `:735`) |
| `Get_project168_third.ashx` | `:724` `TAIPEI_THIRD_API` | `:1175` | 開工 / 使用執照 / 成果報備 dates |
| `Get_project168_fourth.ashx` | `:725` `TAIPEI_FOURTH_API` | `:1180` | 容積獎勵 breakdown |
| `get_project168_top.ashx` | `:722` `TAIPEI_TOP_API` | **recovery only** (`urtpe/recovery_sources.py`) | case header: `NAME`, `phase`, `uro_chk_date`, `uro_chk_date2` |

`TAIPEI_TOP_API` was scripts-only until the truncated-row recovery landed: the recovery
adapter now calls it for every name-matching candidate, because the approval date lives in
`uro_chk_date` or `uro_chk_date2` and only the header row carries both. The six dated
scripts below still call it directly:

| Script | Line |
|---|---|
| `scripts/curated_resolve.py` | `:235` |
| `scripts/resolve_via_view_links_20260829.py` | `:81` |
| `scripts/explore_twurless_status.py` | `:52` |
| `scripts/backfill_names_from_top_api_20260829.py` | `:49` |
| `scripts/resolve_chongren_exception_20260829.py` | `:37` |
| `scripts/schedule_topup_20260829.py` | `:69` |

The three pure consumers of a top row (`schedule_from_top`, `classify_case_outcome`,
`project_twur_class`, `:1387`/`:1407`/`:1422`) likewise have no production caller — they
are exercised from `tests/` and the dated scripts. Outside recovery the pipeline still
does not need the header row (the parcel search response carries `case_name`, the stage
timeline carries the dates); the recovery adapter needs it for the two date fields alone.

---

---

## 3. Full inventory (40 endpoints)

`Repo` = referenced by code in `urtpe/`, `scripts/`, `tests/` or `viewer/`. A mention in
`docs/` alone is not counted.

| # | Endpoint | Live | Returns (probe) | Role | Repo |
|---:|---|:--:|---|---|---|
| 1 | `Get_updcase_list.ashx` | ✅ | 2,413 B JSON with `qitem=qland&sectstr=<地段名>&monobuf=<母號>&sunobuf=<子號>` | 地號 → case search | **pipeline** `:721`/`:817`; `scripts/curated_resolve.py:149` |
| 2 | `Get_project168_second.ashx` | ✅ | 119,659 B — `Plan_Open_Date`, `outline_open`, … | 階段辦理過程 timeline | **pipeline** `:723`/`:1137` |
| 3 | `Get_project168_third.ashx` | ✅ | 841 B — `Eng_Start_Date`, `Ulic_Date`, `Report_Date` | 開工 / 使照 / 成果報備 | **pipeline** `:724`/`:1175`; `scripts/probe_third_6projects.py:9` |
| 4 | `Get_project168_fourth.ashx` | ✅ | 689 B — `name_reward_no`, `Park_Area`, `Park_Cars` | 容積獎勵 | **pipeline** `:725`/`:1180` |
| 5 | `get_project168_top.ashx` | ✅ | 666 B — `CASE_ID`, `CASE_NAME`, `NAME`, `phase`, `uro_chk_date`, `uro_chk_date2` | case header / status | **scripts only** `:722` + 6 scripts (§2) |
| 6 | `DownloadODFile.ashx` | ✅ | `?filename=<basename>` → the PDF; unknown name → **HTTP 404** | download a case document | — |
| 7 | `Downloadoperate.ashx` | ✅ | 0 B | file download for operator forms (contract unknown) | — |
| 8 | `Get_announcement.ashx` | ✅ | `err` | announcement list (needs paging params) | — |
| 9 | `Get_dlstTransition.ashx` | ✅ | 77 B — `[{"NO":"0","NAME":"正軌"},{"NO":"1","NAME":"轉軌"}]` | 正軌/轉軌 lookup | — |
| 10 | `Get_project168.ashx` | ✅ | 834 B with `type=project168&pageIndex=0&pageSize=3`; `TotalCount: 467` | paged 168-project list | — |
| 11 | `Get_project168_eighth.ashx` | ✅ | `[]` when the case has no documents; else rows carrying `OD_DOCPATH` | per-case document list | — |
| 12 | `Get_project168_fifth.ashx` | ✅ | 897 B — `VolumeTurn_Area`, `Case_921_311_Area`, `Old_Apart` … | 面積 / 戶數 | — |
| 13 | `Get_project168_First.ashx` | ✅ | 609 B — `District`, `Lie`, `Place` | case location / address | — (described in `final_results_json_api.md:85`) |
| 14 | `Get_project168_Ninth.ashx` | ✅ | 524 B — `Plan_Open_Date3`, `Plan_App_Date3`, `Publand_Ask_*` | 公展 / 申請 dates | — |
| 15 | `Get_project168_Ninth_bottom.ashx` | ✅ | 784 B — `t_no`, `t_name`, `stage_name`, `progress` | stage progress table | — |
| 16 | `Get_project168_release.ashx` | ✅ | `true` | `release` flag | — |
| 17 | `Get_project168_seventhafter.ashx` | ✅ | `[]` | 第七階段 (after) — empty for this case | — |
| 18 | `Get_project168_seventhbefore.ashx` | ✅ | `[]` | 第七階段 (before) — empty for this case | — |
| 19 | `Get_project168_sixth.ashx` | ✅ | 244 B — `Renew_Mon1`, `Renew_Mon2`, `Renew_Mon3` | cost fields (`Renew_Mon*`) | — |
| 20 | `Get_project168_ten.ashx` | ✅ | 0 B | unknown contract | — |
| 21 | `Get_project168_updcase.ashx` | ✅ | 98 B — `case_name` of the related unit | related 更新單元 | — |
| 22 | `Get_Stage_plan_bottom.ashx` | ✅ | `err` | stage-plan bottom table (params unknown) | — |
| 23 | `Get_Stage_plan_top.ashx` | ✅ | 46 B — `STYLE`, `PHASE`, `PROGRESS_NO` | stage-plan header | — |
| 24 | `get_Updated.ashx` | ✅ | `2024/12/9` | site data-update date | — |
| 25 | `get_urolink.ashx` | ✅ | 2,181 B nav tree | site navigation | — |
| 26 | `GetLogin.ashx` | ✅ | `sessionempty` | login state | — |
| 27 | `getRoadList.ashx` | ✅ | `[]` (needs `qitem` / `sec`) | road dropdown | — |
| 28 | `getSectionList.ashx` | ✅ | `[]`; with `qitem=SectionList_20&sec=<行政區>` → `AA48`/`KCNT`/`landname` | 地段 dropdown | — |
| 29 | `GetUpdApply.ashx` | ✅ | `[]` | apply-list query | — |
| 30 | `GetUpdCase.ashx` | ✅ | `[]` | case query | — |
| 31 | `GetUpdQuery.ashx` | ✅ | `[]` | query form | — |
| 32 | `GetUpdSect.ashx` | ✅ | `[]` on `POST`; error page on `GET` | section query | — |
| 33 | `getzoneList.ashx` | ✅ | 1,928 B — 12 行政區 with codes | 行政區 dropdown | — |
| 34 | `Login.ashx` | ✅ | `帳號密碼錯誤！` | login submit | — |
| 35 | `SetLoginInfo.ashx` | ✅ | `Session` | login session write | — |
| 36 | `SetSession.ashx` | ✅ | `false` | session key write — **commented out** in `Main.aspx` | — |
| 37 | `ucBrowseCountl.ashx` | ✅ | `err` | browse counter | — |
| 38 | `setLog.ashx` | ❌ | error page | access logging | — |
| 39 | `GetSession.ashx` | ❌ | error page | session read (`media/js/utils.js`) | — |
| 40 | `GetToday.ashx` | ❌ | error page | server date (`media/js/utils.js`) | — |

The three dead endpoints are all session/analytics plumbing, all referenced by the site's
own JavaScript, and none is needed to read public case data.

---

## 4. Request shapes worth knowing

**Parcel search** — `Get_updcase_list.ashx` (POST, form-encoded):

```
qitem=qland&sectstr=通化段四小段&monobuf=336&sunobuf=0
```

- `sectstr` is the **section name**, not the `AA48` code that `getSectionList` returns.
- Hyphenated parcels must be split: `424-8` → `monobuf=424`, `sunobuf=8`. Passing the
  whole string as `monobuf` silently returns no rows.
- The response's `case_id` is an internal code (`R097701-01`); the **numeric** id used by
  every other endpoint is inside the `details` URL
  (`r_progress_detail.aspx?case_id=10011271`).

**Document layer** — two calls, neither used by this repo:

```
POST Get_project168_eighth.ashx   case_id=<numeric>
  → [ { "OD_DOCPATH": "/…/<file>.pdf", … } ]

GET  DownloadODFile.ashx?filename=<basename of OD_DOCPATH>
  → the PDF; HTTP 404 if the name is wrong
```

**Section list** — `getSectionList.ashx` needs `qitem=SectionList_20&sec=<行政區>`;
calling it with `zone` instead returns `[]`.

**Compression** — responses may be gzip-compressed; check magic bytes before decoding
(noted in `final_results_json_api.md`).

---

## 5. Reproducing the probe

```powershell
# liveness (content, not length)
Invoke-WebRequest "https://gis.uro.taipei/ashx/Get_project168_second.ashx" `
  -Method POST -Body @{case_id="11501034"} |
  Select-Object -ExpandProperty Content | Select-Object -First 1

# parcel search
Invoke-WebRequest "https://gis.uro.taipei/ashx/Get_updcase_list.ashx" -Method POST `
  -Body @{qitem="qland"; sectstr="通化段四小段"; monobuf="336"; sunobuf="0"}

# a document (name from eighth.ashx)
Invoke-WebRequest "https://gis.uro.taipei/ashx/DownloadODFile.ashx?filename=<basename>.pdf" `
  -OutFile doc.pdf
```

None of the data endpoints requires a session. The only session-related endpoints are
`Login`, `SetLoginInfo` and `SetSession`, and the five endpoints this repo uses answer
without them.

---

## 6. UDD GeoServer WFS — the map service the recovery adapter reads

**Probed:** 2026-10-25/26 · **Host:** `https://zonegeo.udd.gov.taipei` · **Endpoint:**
`/geoserver/Taipei/wfs` (WFS 1.1.0, `outputFormat=json`)

Two layers matter to this repo; both are read keyed, never swept:

| Layer | Features | Fields | Supplies |
|---|---|---|---|
| `Taipei:uro-redevelop-ALL-5` | 7,588 | `ID`, `NO`, `layer` | case-boundary polygons, keyed `ID='<case>'` |
| `Taipei:LAND-ALL-TWD97` | 421,857 | `sect_name`, `land_no`, `land_pnum`, `land_snum` | the cadastral parcel layer, keyed `sect_name='<段小段>'` |

Measured behaviour baked into `urtpe/recovery_sources.py` (full record in
`openspec/changes/recover-truncated-rows-via-api/poc_findings.md` T8/T10):

- **The boundary id space is R-form and group-level.** ids look like `R089601`; numeric
  事業計畫 case ids (`09610233`) have **no** polygons on any probed layer. Correction
  (2026-11-30, §10.2): the R-form id is `R` plus a 6-digit 劃定 id, so `R091001` is unit
  091001, and a 劃定 id does have polygons. One id can return
  **several features** — `ID='R089305'` returns two, and *neither* is the 203-1 unit's
  boundary: the id spans sibling units (190/203-1/208/219/517). Any reconstruction
  therefore has to re-prove itself against the unit's own fragment; the adapter unions
  multi-feature returns and the calibrated checks refuse what does not fit.
- **CQL `BBOX` evaluates in native TWD97 metres** — a lat/lon bbox silently matches
  nothing. Pull the whole 段/小段 instead (1,076 and 1,033 parcels measured, far under
  `maxFeatures=3000`) and test containment in-process; coordinates come back as
  EPSG:4326 with `srsName=EPSG:4326` on the request.
- **Containment signal: ≥1 ring vertex strictly inside the boundary.** Centroid-in is
  not a membership test — 17 far parcels measure centroid-in with zero vertices inside
  (boundary artifacts). Membership = fragment ∪ {candidates sorting after the fragment's
  last visible parcel with ≥1 vertex inside}, accepted only when the count closes to the
  案名's declared count (虎林段 `R089601`: 148 candidates → exactly 138; 美仁段
  `R098505`: 75 ≠ 74 → refuse → the fragment stays, flagged partial).
- **The document route is not a recovery source:** `Get_project168_eighth.ashx` →
  `DownloadODFile.ashx` returned 0 documents for the A/B-zone cases probed.
- Requests need no session; the web console answers 403 — only the `/wfs` endpoint speaks.

```powershell
# a case boundary
Invoke-WebRequest "https://zonegeo.udd.gov.taipei/geoserver/Taipei/wfs?service=WFS&request=GetFeature&version=1.1.0&outputFormat=json&srsName=EPSG:4326&typename=Taipei:uro-redevelop-ALL-5&cql_filter=ID%3D%27R089601%27"

# a whole section's parcels (never a bbox filter — see the SRS trap above)
Invoke-WebRequest "https://zonegeo.udd.gov.taipei/geoserver/Taipei/wfs?service=WFS&request=GetFeature&version=1.1.0&outputFormat=json&srsName=EPSG:4326&typename=Taipei:LAND-ALL-TWD97&maxFeatures=3000&cql_filter=sect_name%3D%27%E8%99%8E%E6%9E%97%E6%AE%B5%E5%9B%9B%E5%B0%8F%E6%AE%B5%27"
```

---

## 7. Parcel→case and case→parcel endpoints, with tested examples (probed 2026-11-26)

This section extends the §3 inventory with the parcel-identity endpoints, each verified
live on a real gazette parcel. Six handlers matter for the land-core work; the shapes
below are measured, not inferred.

**Aim:** find how the city lets you search 街廓範圍 / 街廓編號, and what sits behind a
parcel that turned into a new parcel after construction.

### 7.1 The verified six

All POST, `Content-Type: application/x-www-form-urlencoded`, no session, no login.
A `Referer` header of the calling page is accepted but not required.

| # | Endpoint | Parameters (form body) | Returns |
|---|---|---|---|
| 1 | `getSectionList.ashx` | `qitem=SectionList_20&sec=<行政區>` | section codes + names for one district |
| 2 | `Get_updcase_list.ashx` | `qitem=qland&sectstr=<地段小段>&monobuf=<母號>&sunobuf=<子號>` | every case touching the parcel, both 劃定 and 事業計畫 stages |
| 3 | `GetUpdQuery.ashx` | `type=query&page_index=&page_size=&case_ward=<行政區>&ward_name=<地段小段>&ward_no1=<母號>&ward_no2=<子號>` | approved 自行劃定 units matching the parcel |
| 4 | `GetUpdCase.ashx` | `case_id=<id>` | one case record, `mode_name` carries the 街廓 type |
| 5 | `GetUpdSect.ashx` | `case_id=<id>` | the full parcel list of one **劃定** case. It answers `[]` for a 事業計畫 id (§8.1). |
| 6 | `Get_project168_First.ashx` | `case_id=<id>` | the 事業計畫 record: 實施者, `Place`, dates |

Tested live, 2026-11-26:

```
# 1 — sections of one district
POST ashx/getSectionList.ashx   qitem=SectionList_20&sec=松山區
→ [{"AA48":"0655","KCNT":"民生段","landname":"民生段"}, …24 rows]

# 2 — one parcel → all cases (民生段 1地號, the boundary that starts the 民生東路新社區 zone)
POST ashx/Get_updcase_list.ashx  qitem=qland&sectstr=民生段&monobuf=1&sunobuf=0
→ 2 rows: case_id 115512 (劃定/已公告,「民生東路新社區…暨更新計畫案」)
          case_id R-C111006 (整建維護,「莊敬里撫遠街公寓」, 已核定)

# 2 — a gazette parcel (西松段二小段 54地號等9筆 → its own 3 cases)
POST ashx/Get_updcase_list.ashx  qitem=qland&sectstr=西松段二小段&monobuf=54&sunobuf=0
→ 102514 劃定/已核准 · R104501 事業/已核定 · 115509 松山-5 市民大道沿線軸帶

# 3 — same parcel → the approved self-designated units
POST ashx/GetUpdQuery.ashx  type=query&page_index=1&page_size=20
     &case_ward=松山區&ward_name=西松段二小段&ward_no1=0054&ward_no2=0000
→ 1 row: case_id 102514, define_name=自行劃定, status=已核准

# 4 — case detail, with the 街廓 field
POST ashx/GetUpdCase.ashx  case_id=102514
→ {"case_id":"102514","define_name":"自行劃定","mode_name":"非完整街廓",
   "status_name":"已核准","case_area":0.2874,
   "case_approved_date":"2015-04-01","case_approved_num":"10330971400", …}
POST ashx/GetUpdCase.ashx  case_id=115512
→ mode_name "非完整街廓(跨)" — the (跨) marks a unit that spans 街廓

# 5 — the full parcel list behind a case
POST ashx/GetUpdSect.ashx  case_id=102514
→ 9 rows: 松山區 西松段二小段 0054…0062 — exactly the gazette's 「54地號等9筆」

# 6 — the 事業計畫 record, with the prose 街廓 description
POST ashx/Get_project168_First.ashx  case_id=11505015
→ Place: "臺北市松山區八德路四段245巷56弄以南、吉祥公園以西、八德路四段245巷52弄
   以北、吉祥路以東所圍街廓內之東側。"
```

Traps, measured:

- **`sectstr` takes the section name, not the `AA48` code.** `sectstr=0655` returns an
  empty body; `sectstr=民生段` returns rows. (§4 already noted this for §3 row 1;
  it holds for all parcel-keyed handlers here.)
- **`type=land` is not a valid `GetUpdQuery` mode** and answers `[]`. The parcel search
  runs under `type=query` with `case_ward`+`ward_name`+`ward_no1/2`.
- **`GetUpdSect` answers only on POST** (§1 already recorded the shape; now confirmed
  with a case that has 9 parcels).
- `ua_frmEasyCase.aspx?case_id=` (劃定 cases) and `r_progress_detail.aspx?case_id=`
  (事業計畫 cases) are the human pages; both load their data from `GetUpdCase` /
  `Get_project168_*` by AJAX, so the HTML carries nothing without JavaScript.

### 7.2 What the city publishes for 街廓範圍 / 街廓編號

**No 街廓編號 is published anywhere on this host.** The city publishes:

- the 街廓 *type* per case — `GetUpdCase.mode_name`: `非完整街廓`, `非完整街廓(跨)`,
  and `完整街廓` (measured for case 091001 on 2026-11-30), and
- a prose 街廓 *description* — `Get_project168_First.Place`, the 「所圍街廓內之東側」
  style of text above, and
- polygon boundaries — but on the UDD GeoServer, §6's `uro-redevelop-ALL-5` layer, not
  on this host. There is no block-number field on either source.

The 更新地區範圍圖 (`uro.gov.taipei/cp.aspx?n=3C7DB2F1081E962B`, 便民服務 →
更新地區範圍) exists only as per-district PDF downloads; no queryable geometry.

For urTPE the parcel list (`GetUpdSect`) is the closest thing to a 街廓範圍 the city
exposes for the tested **劃定** cases: the parcel set matches the gazette's 「等N筆」 for
case 102514 (9 parcels), and case 091001 returns 271 rows (§9.1). The tested 事業計畫 case
09407071 has no parcel list on this host (§8.1, §8.2). These examples do not prove the
response for every id.

### 7.3 The post-construction parcel-renumbering source — unreachable from here

`https://w2.land.gov.taipei/LBN/NOLB_V100.aspx` is the 新舊地建號查詢網頁 — the land
office's old-land-number → new-land-number mapping, which the URO pages themselves cite
for "the parcel was split or merged" ("可先行查詢地政局 新舊地建號查詢網頁"). This is the
source for the user's question: a parcel that turned into a new parcel after construction.

**It does not accept connections from this machine.** Measured 2026-11-26, curl
(Chrome, then curl, same result):

- `https://w2.land.gov.taipei/LBN/NOLB_V100.aspx` — connect to `210.241.73.246:443`
  **times out at the TCP level** (28 attempts across ~21 s each); HTTP times out too;
  connecting to the bare IP times out. Not a TLS or page error — no connection opens.
- Sibling hosts on the same department answer 200 fine: `land.gov.taipei`,
  `cloud.land.gov.taipei`, `lda.land.gov.taipei`, `daan.land.gov.taipei`,
  `w3.land.gov.taipei`. Only `w2.` is dark, so it is a per-host network block, not
  a machine-wide outage.
- The browser tool agrees: the tab dies on an error page, same as curl.

Consequence: the old→new parcel mapping cannot be probed from this machine at all.
Any work on post-construction renumbering needs a different network, or the open-data
route. The open-data route exists: `data.taipei` publishes the old→new parcel mapping as a
CSV, and it was downloaded and measured on 2026-11-27 (§8.5). `cloud.land.gov.taipei`
(地政雲) is also reachable and carries parcel layers.

Caveat carried by the URO's own pages: 「地號資料係申請當時之資料，僅供參考」 — the
parcel lists above are as of application, so a built project's parcels may have been
merged or split since; NOLB (or its equivalent) is the authority for the after picture.

---

## 8. Where the parcels of a project case are kept (probed 2026-11-27)

**Question.** Does `gis.uro.taipei` keep the full parcel list of a 事業計畫 case, so that a
twur page match could be checked by comparing parcels instead of by title?

**Answer.** No parcel-list response was found for the tested 事業計畫 case. The host returned
parcel lists for the two tested 劃定 cases (102514 and 091001). The project list remains in
the gazette and, maybe, on the twur view page (not checked). The one open-data source that
records parcels after construction is the old→new parcel CSV on `data.taipei` (§8.5). All
calls below were read-only. The project test case is 09407071 (南港段一小段 520-2地號等18筆,
a 事業計畫 case that twur shares). The scope is these tested ids, not every id on the host.

### 8.1 `GetUpdSect` and `GetUpdCase` answer only for the tested 劃定 ids

| Id | Example | `GetUpdSect` | `GetUpdCase` | In `UpdateAreaWebAPI/api/Ward` |
|---|---|---|---|---|
| 劃定 id (6 digits) | 102514 | 9 rows | a record | yes |
| 劃定 id (6 digits) | 091001 (南港經貿園區特定專用區R13街廓) | 271 rows (§9.1) | a record (§9.1) | 271 rows |
| 事業計畫 id (8 digits) | 09407071, 10209291, 09303021 | 0 rows | `[]` | no (09407071, 09407070) |
| R-form id | `R104501` | 0 rows | not tested | no (the 劃定 id is `104501` without the `R`, §10.2) |

The 8-digit ids are the ones the `Get_project168_*` handlers take and the ones twur view
pages carry. The same parcel search (`Get_updcase_list`, 南港段一小段 520-2) returns both
kinds side by side: the 劃定 街廓 case 091001, the 事業概要 case 09407070 and the 事業計畫
case 09407071. The `case_name` of 09407071 says 「等18筆」, which is our count. The twur title
of the same project says 等16筆. So the count drift is on the twur side.

### 8.2 The `Get_project168_*` handlers for 09407071 carry no parcel list

| Handler | What it carries for this case | Parcels? |
|---|---|---|
| `get_project168_top` | case header, `CASE_NAME`, phase and approval dates | no; the 地號 text is inside `CASE_NAME` |
| `Get_project168.ashx` | paged list, not case-keyed; called with `case_id` only, it returned 3 bytes. It needs `type=project168&pageIndex=&pageSize=` (§3 row 10), so this is not a valid negative test. | not tested validly |
| `First` | 實施者, `District`, `Lie`, `Place` (a short block description), contacts, dates | no |
| `second` | 782 rows (756 KB) of stage dates | no |
| `third` | land use and areas (`Landkind1–3`, `*_Area`, `Base_Area`), owner counts (`Land_Owners_Pir` 35, `Land_Owners_Pub` 0), 開工 / 使照 / 成果報備 dates | no; counts and areas only |
| `fourth` | 容積獎勵 fields. The `ward_no` substring in the response is `name_reward_no`, not a parcel field. | no |
| `fifth`, `sixth` | floor areas and units; fees and costs | no |
| `seventhbefore`, `seventhafter` | base64 images (1 row and 21 rows) | no |
| `eighth` | `[]` (no documents) | no |
| `Ninth`, `ten` | 0 bytes for this case | no |
| `Ninth_bottom` | 5 rows of stage progress | no |
| `updcase`, `release` | the related unit's `case_name`; a flag | no |

Fresh POST calls on 2026-11-30 covered all 16 family members named above for both 09407071
and 102514. None returned a structured parcel list. Only 15 of these are valid tests;
`Get_project168.ashx` needs paging parameters (see its row). For 102514 the family generally returned
`[]` or an empty body; `Ninth_bottom` returned stage progress, not parcels. Parcel-shaped
matches in `top` were the land core in its title or dates, and in `First` were telephone
numbers. They are not parcel records.

The case page `r_progress_detail.aspx?case_id=09407071` names no handler outside the
inventory of §3. Its only parcel pointer is a link to 「地政局地號查詢」, which is the blocked
page of §7.3. `Get_Stage_plan_top` and `Get_Stage_plan_bottom` are named by the page; they
were not called with this id (the inventory shows header fields only).

### 8.3 Where a parcel table does exist on this host

- **`UpdateAreaWebAPI/api/Ward`** — 72,126 rows and 2,468 distinct ids on 2026-11-27 (the
  72,039 rows of §1 were read on 2026-10-25). Fields `ID`, `Name`, `No1`, `No2`. The ids are
  劃定 ids (`089001`, `091001`, `102514`), never project ids. 790 rows name 南港段一小段.
  Decoding is in §1. A fresh download on 2026-11-30 again returned 72,126 rows. Filtering
  locally on `ID` gave 9 matches for 102514, 271 for 091001 and none for 09407071 (§9.1).
- **The map page behind a project case** (`https://bim.udd.gov.taipei/UDDPlanMap/?r=09407071`,
  the `map` field of the parcel search) names three other hosts. On 2026-11-30,
  `bim.udd.gov.taipei/QLandSegment/QueryData.aspx?case_id=<id>` returned `[]` for both
  09407071 and 102514 (§9.3). `webgis.udd.gov.taipei/planMap/showproj40_uro.aspx` answered
  404 or timed out on 2026-11-27. `60.251.111.29/HandBIM2/projectequipment.aspx` has no
  recorded response. Neither is a verified parcel-list API.

### 8.4 Open-data sets (`data.taipei`) that hold parcels

Catalogue read 2026-11-27 (2,806 datasets). Only the metadata was read, except for §8.5.

| Dataset | Provider | What it holds |
|---|---|---|
| 臺北市各行政區新舊地號對照資料 | 地政局 | old→new parcel mapping, CSV (§8.5) |
| 臺北市市有土地參與都市更新案件進度表 | 財政局 | the **city-owned** parcels of each project, not the unit's parcels |
| 臺北市市有土地參與都市更新完工或結案案件表 | 財政局 | city-owned parcels before and after (更新前, 更新後) |
| 臺北市政府財政局主導辦理都市更新案件進度表 | 財政局 | city-owned parcels of city-led projects |
| 臺北市公有土地資料 | 地政局 | public-land parcels (monthly CSV) |
| 臺北市數值地籍地段圖 | 地政局開發總隊 | section boundaries (SHP) |

None of them lists the whole parcel set of a 事業計畫 case.

### 8.5 The old→new parcel CSV — downloaded and measured

```
GET https://data.taipei/api/dataset/05359dfb-6347-4e0a-ad84-34b306896756/resource/900696f2-7202-4501-97cf-fbcd6c72ddfe/download
```

22,983,513 bytes, `text/csv;charset=UTF-8` with a BOM, 342,894 rows, no date field. Metadata:
dataset updated 2026-10-07, update frequency 不定期更新. Fields: `行政區`, `新段名`, `新母地號`,
`新子地號`, `舊段名`, `舊母地號`, `舊子地號`. Numbers are zero-padded to four digits. A mother and
sub number of `0001`/`0000` is parcel `1`; `0328`/`0005` is `328-5`.

**What the rows are.** 320,110 rows change the section name (for example 龍口段二小段 →
永昌段一小段), 21,857 renumber inside one section, 927 are identical. 36,447 new parcels are
fed by more than one old parcel (merges) and 19,344 old parcels map to more than one new
parcel (splits).

**Method.** Key = (section, mother, sub). For each of the 677 projects in `data/projects.json`,
take the current node's `parcels` and `first_parcel`. A parcel is *renumbered* when its key
is an old key whose new key differs and lies in the same section. Built = `implementation.Ulic_Date`
(使用執照) is set: 318 projects. The scripts were scratch files and are not kept.

**Does it record renumbering after construction? Yes.** Age-matched, by the approval year
of the current node:

| Approved in | Built projects: parcels renumbered | Unbuilt projects: parcels renumbered |
|---|---:|---:|
| 2016–2018 | 713 of 1,170 (60.9%) | 0 of 33 (0.0%) |
| 2019–2021 | 565 of 917 (61.6%) | 52 of 1,210 (4.3%) |
| 2022–2024 | 465 of 975 (47.7%) | 47 of 2,438 (1.9%) |
| 2025 or later | 2 of 433 (0.5%) | 17 of 2,214 (0.8%) |

Over all projects, 17.5% of a built project's gazette parcels still exist as a current
parcel, against 60.9% for an unbuilt project.

**Completeness per built project** (318 projects, share of its parcels with a mapping): 91 at
100%, 94 at 90% or more, 11 at 50–90%, 15 below 50%, 198 with none. Examples: 漢中段二小段
328地號等110筆 (使照 2017) → 2 new parcels (977, 978); 玉泉段一小段 11地號等73筆 (使照 2012) →
1 new parcel (1014); 萬大段二小段 468地號等49筆 (使照 2015) → 1 new parcel (602).

**Lag and coverage by 使用執照 year** (share of the project's parcels renumbered):

| 使用執照 year | Projects | Parcels renumbered |
|---|---:|---:|
| 2014 or earlier | 77 | 37.4% |
| 2015–2017 | 46 | 71.8% |
| 2018–2020 | 53 | 58.0% |
| 2021–2022 | 46 | 61.7% |
| 2023 | 30 | 43.7% |
| 2024 | 36 | 1.6% |
| 2025 or later | 30 | 0.5% |

Renumbering appears in the data about one to two years after the 使照 date. A project
licensed in 2024 or later has almost no rows yet. The partial coverage for 2014 and earlier
is not explained (the old numbers may have changed before the dataset began, or the dataset
may not hold them).

**Gotchas in the file.**

- A private-use glyph (U+E0EA) stands for 犁 in 犁和段. Fold it before matching.
- 興福段 and 興褔段 both appear, with 6,410 rows each.
- 19 rows have a non-numeric number (for example `新登` / `記土`).
- 12 of our 280 sections are in neither the new nor the old column (for example 仁愛段五小段,
  吳興一小段, 城中段三小段, 崇仰段三小段, 桃源段五小段).
- A hit does not prove that construction caused the renumbering. The unbuilt control shows
  the background rate: 0–4% for projects approved in 2016–2024.

**What it does not explain.** The 12 construction-stage projects without a twur view id
(board Part IV, `docs/inspections/optimization.md`) are not a renumbering problem: only one of
them, 南港段一小段 560 (16 parcels → 1 new parcel, 1319), has a mapping, and it is a page-2 miss
that the change `twur-sweep-coverage` fixes, not a renumbering case. Several were built long ago (384 in 2012, 527 in 2013, 大龍段二小段 15 in 2008) and
have no rows.

### 8.6 Reproduce

```powershell
curl.exe -sL -o newold.csv "https://data.taipei/api/dataset/05359dfb-6347-4e0a-ad84-34b306896756/resource/900696f2-7202-4501-97cf-fbcd6c72ddfe/download"
```

Save the file in its own new folder and read it with `python -I`. Open it with
`encoding="utf-8-sig"` to drop the BOM. Probe a case id:

```powershell
Invoke-WebRequest "https://gis.uro.taipei/ashx/GetUpdSect.ashx" -Method POST -Body @{case_id="09407071"}
# → [] ; case_id=102514 returns 9 parcels; case_id=091001 returns 271 (§9.1)
```

### 8.7 Still unknown

- Whether the 2014-and-earlier partial coverage is real or an artefact.
- Whether the two remaining map-page applications of §8.3 expose a project parcel list.
- Whether a twur view page lists the parcels of its project.
- How often the CSV is refreshed. The catalogue says only 不定期更新.

---

## 9. Direct HTTP probes of the URO and UDD sites (2026-11-30)

**Question.** Does an API on the URO or UDD web estate return a parcel list for an
urban-renewal `case_id`? This section records direct HTTP calls, not endpoint descriptions
copied from another document. All calls were read-only and used no login.

**Result.** `GetUpdSect.ashx` is the only confirmed direct case-to-parcel API. It returned
parcels for both tested 劃定 ids and none for the tested 事業計畫 id. The bulk
`UpdateAreaWebAPI/api/Ward` also supports parcel lookup by case id after client-side
filtering. No inspected UDD service joined the tested 事業計畫 id to parcels.

### 9.1 Confirmed parcel responses

| Source | Request | 09407071 (事業計畫) | 102514 (劃定) | 091001 (劃定) |
|---|---|---:|---:|---:|
| `ashx/GetUpdSect.ashx` | POST form `case_id=<id>` | `[]` | 9 rows | 271 rows |
| `UpdateAreaWebAPI/api/Ward` | GET; filter rows locally on `ID` | 0 matches | 9 matches | 271 matches |

The direct response for 102514 starts with this genuine parcel record, not a case-title
match:

```json
{"ward_area":"松山區","ward_name":"西松段二小段","ward_no1":"0054","ward_no2":"0000"}
```

Its nine rows run from `0054`/`0000` through `0062`/`0000`. The 091001 response runs from
`0366`/`0000` to `0622`/`0000`, including sub-parcels. Repeat POSTs reproduced the counts 0
and 9. For 091001, `GetUpdSect` and the Ward dataset agree on 271 rows.

The Ward response contains 72,126 rows with fields `ID`, `Name`, `No1` and `No2`. It accepts
no `case_id` request parameter. The caller downloads the dataset and filters it. It is a
second parcel source, not a second case-id lookup endpoint. Decode its double-encoded body
as described in §1.

`GetUpdCase.ashx` returned case metadata but no parcel list for both 劃定 ids. It returned
`[]` for 09407071. The 091001 record supplied the previously unconfirmed 街廓 type
`mode_name="完整街廓"` (§7.2).

```powershell
Invoke-WebRequest "https://gis.uro.taipei/ashx/GetUpdSect.ashx" `
  -Method POST -Body @{case_id="091001"}
# → 271 parcel rows; case_id=102514 → 9; case_id=09407071 → []

Invoke-WebRequest "https://gis.uro.taipei/UpdateAreaWebAPI/api/Ward"
# → double-encoded bulk JSON; filter the decoded rows by ID
```

### 9.2 URO pages and handlers that did not supply case parcels

| Page or handler | Direct observation |
|---|---|
| `GetUpdQuery.ashx` | POST with `type=query&page_index=1&page_size=20&case_id=<id>` ignored `case_id`. All three ids returned the same first case-list page. Parcel text occurs inside `case_name`, not in parcel fields. A request without the paging parameters returned `[]`; that is not a valid negative parcel test. |
| 核定案 list, `uro.gov.taipei/News.aspx?n=84B16ECE22E9FD00&sms=CC49E1BF66CBBEB8` | Server-rendered titles contain land-core parcel summaries. No `case_id` parcel API is exposed. |
| 事業計畫核定一覽表, `uro.gov.taipei/cp.aspx?n=963B15B39CADB94E` | The case-data link is the gazette PDF. |
| 更新地區範圍, `uro.gov.taipei/cp.aspx?n=3C7DB2F1081E962B` | District PDF maps, not a case-keyed parcel query. |
| All 16 `Get_project168_*` handlers | No structured parcel list for 09407071. 15 are valid tests; `Get_project168.ashx` was not (§8.2). |

The main URO site links `gis.uro.taipei/Main.aspx`,
`gis.uro.taipei/ua_frmEasyQuery.aspx` and
`cloud.land.gov.taipei/urland/ur_index.html`. The last is the 都更／地政資訊平台. The
hostname `gis.uro.gov.taipei` did not resolve; the working hostname is `gis.uro.taipei`.

### 9.3 UDD services and catalogues probed

| Service | Result for the case-id question |
|---|---|
| `bim.udd.gov.taipei/QLandSegment/QueryData.aspx?case_id=<id>` | `[]` for both 09407071 and 102514. |
| `bim.udd.gov.taipei/uddZone/QueryData_Zone.aspx?case_id=09407071` | HTML page, not parcel data. |
| `zonegeo.udd.gov.taipei/geoserver/Taipei/wfs`, layer `Taipei:uro-redevelop-ALL-5` | Zero features for all three ids through each of the filters `ID='<id>'` and `NO='<id>'`. Its schema has geometry, `NO`, `ID` and `layer`; no parcel fields. |
| WFS layers `Taipei:LAND-ALL-TWD97` and `Taipei:LAND-ALL-TWD97-TEXT` | Schemas contain `sect_id`, `dist_name`, `sect_name`, `land_no`, `land_pnum`, `land_snum` and map-number fields. They contain no renewal `case_id` with which to select one case's parcels. |
| WFS layer `Taipei:115PublicPlanREArea-5` | Geometry, 行政區 and `113編號`; no parcel list. §6 does not cover this layer. |
| WFS layer `Taipei:Redraw-Polygon` | Geometry and rezoning-level fields (`lev_code`, `lev_name`, style fields); no parcel list. |
| `www.historygis.udd.gov.taipei/arcgis/rest/services` | Catalogues inspected: `UrbanPlan2`, `Urban`, `Urban_97`, `udd4_02`, `Hosted` and `True`. The `Urban/UrbanPlan` service is zoning-only. |
| ArcGIS `Urban/Land_Dynamic/MapServer/4,5` and `Urban/Land_tmp/MapServer/4,5` | Cadastral layers. Their id-like fields (`sect_id`, `land_no`, `land_pnum`, `land_snum`, map numbers) were queried with 09407071, 102514 and 091001: no features. `OBJECTID` queries returned an error. Their schemas have no renewal-case field. |
| `cloud.land.gov.taipei/urland/urban.html` and its application scripts | The scripts name general parcel, zoning and land-price APIs (`tmap.land.gov.taipei/LNCL_API/...`, `maps.land.gov.taipei/...`). The names were read from the scripts; the APIs were not called (§9.4). This is a linked land-agency application, not a host on the URO or UDD domain. |
| `udd.gov.taipei/collection/phym13f` | Online-query navigation. No renewal-case parcel endpoint. |

The WFS requests used `service=WFS`, `request=GetFeature`, `version=1.1.0`,
`outputFormat=json`, `srsName=EPSG:4326`, `maxFeatures=5` and
`propertyName=ID,NO,layer`. `DescribeFeatureType` supplied the schemas. A `GetCapabilities`
request with Python's default user agent received HTTP 403. The same request with a browser
user agent answered 200. Send a browser user agent to this host.

### 9.4 Scope and unresolved surface

The positive result applies to the two tested 劃定 ids. It does not prove that every
six-digit id works. The negative result applies to the tested 事業計畫 id and the endpoints
listed above. It does not prove that no private, newly deployed or undiscovered service
exists.

Not probed:

- **The 都更／地政資訊平台 data views.** `cloud.land.gov.taipei/urland/Map/agsjs/MainLayer.js`
  calls `../HandlerSimpleDataURL.ashx?tempURL=https://maps.land.gov.taipei/urlandwa/api/<view>`
  for the views `LN_EXPRLANDv` (`?EL00=`), `LN_EXPRRBLOWv` (`?EBNAME=`), `LN_VLN_CSNv` and
  `LN_VZN_EPNv`. Their parameters are not explained. Some calls in the same script send a
  Bearer `reaimToken`, so a token may be needed. These views are the most plausible
  remaining lead.
- **`gis.iot.gov.taipei`.** It did not resolve from this machine, so its GeoServer could not
  be inspected.
- **The historygis catalogue folders not opened:** `Aerial`, `Aerial_97`, `Image`, `RB3D`,
  `TOPO`, `TOPO_97`, `TP_History`, `Utilities`, and the root service `CP2`.
- **The two remaining map-page applications of §8.3.** Neither yielded a verified
  parcel-list API.
- **A twur view page.** It has not been checked for a project parcel list.

An automated research workflow assisted source discovery but its verifier encountered
provider rate limits. The results above come from subsequent direct HTTP probes, repeated
positive calls and inspection of the returned JSON fields and service schemas.

---

## 10. 完整街廓 units, their parcels, and the UDDPlanMap renewal layers (2026-11-30)

**Question.** Can we list every 完整街廓 (complete planned street block) unit with its
parcels, and use the block to tell whether two cases with different title parcels are in the
same block? All calls were read-only. The measurement scripts were scratch files and are not
kept.

**Answer.** Yes for the list: two bulk downloads give 534 完整街廓 units and 38,789 parcel
rows, with no per-case calls. But the block reaches only 233 of our 677 projects, and most of
those blocks are large city-designated renewal areas. It is a weak extra signal, not a merge
key (§10.3).

The legal basis is 臺北市都市更新自治條例 Art. 12 §1 item 1, 「為完整之計畫街廓者」: one of the
ways to draw a renewal unit. Cross-block units are a separate way (`(跨)`).

### 10.1 `api/Case` `CaseMode` is the 街廓 type

`GET https://gis.uro.taipei/UpdateAreaWebAPI/api/Case` (decode as in §1; split on `},{"`)
parsed to 2,655 records, 1 unparsed. `CaseMode` was checked against the live
`GetUpdCase.mode_name` for 3 ids per value: 15 of 15 equal.

| `CaseMode` | Units |
|---|---:|
| 非完整街廓 | 1,921 |
| 完整街廓 | 523 |
| 非完整街廓(跨) | 158 |
| 完整街廓(跨) | 11 |
| blank (`" "`) | 42 |

`Define`: 自行劃定 1,958, 市府劃定 688, 都市計畫劃定 7, 內政部劃定 1. `Status`: 已公告 1,240,
已核准 558, 已失效 251, 已駁回 177, 已撤回 175, 單元階段已審查完畢 133, 申請中 74, others small.

The **534 完整街廓 units** (with `(跨)`) are 292 自行劃定, 239 市府劃定 and 3 都市計畫劃定. 528 of
them have rows in `api/Ward` (38,789 rows). Parcels per unit, median and 90th percentile:
自行劃定 20 / 48, 市府劃定 56 / 387, 都市計畫劃定 81 / 271.

Ground truth: unit 101609 (犁和段二小段470地號等20筆, 完整街廓, 已核准) returns exactly 470–479
and 481–490 in `api/Ward`; 480 is absent, as the unit's own document says.

`GetUpdQuery` and the `ua_frmEasyQuery.aspx` form have no 街廓 filter. Filter `api/Case` on
`CaseMode` instead.

### 10.2 How UDDPlanMap serves the 都市更新審議 layers

The menu is a static config: `https://bim.udd.gov.taipei/UDDPlanMap/bim/Layer_Redevelop.json`
(siblings: `Layer_Basic`, `Layer_Advanced`, `Layer_business`, `layer_Rebuild`,
`Layer_buildmore50y`, `Layer_Bim`, `Layer_OldAge`, `Layer_Disaster`). Almost every sublayer
is the §6 WFS layer `Taipei:uro-redevelop-ALL-5` with `cql_filter=layer=<code>`. Its pop-up
opens `https://gis.uro.taipei/showproj_uro.html?case_id=${ID}`. The layer has only `ID`, `NO`,
`layer` and geometry: no parcels, no 街廓 type. A full download returned 7,624 features (§6
counted 7,588 on 2026-10-25).

**The `ID` is `R` + the `api/Case` id.** Strip the `R` (and any `-NN` suffix) to join to
`api/Case`, and through it to `CaseMode` and `api/Ward`.

| Menu label | `layer` | Distinct ids | Joined to `api/Case` | Note |
|---|---|---:|---:|---|
| 公劃更新地區(依都更條例) | 10 | 86 | 77 | |
| 公劃地區內事業(權變案件) | 12 | 934 | 776 | ids like `R091001-08`; suffix meaning not checked |
| 廢止89.91年公劃更新地區 | 17 | 194 | 194 | all 市府劃定 / 完整街廓 / 已公告 |
| 公告自劃單元(自劃事業(權變)計劃案件) | 20 | 570 | 436 | |
| 核准自劃單元(自劃事業(權變)計劃案件) | 30 | 511 | 458 | |
| 都市計畫劃定更新地區 | 40 | 27 | 9 | ids mostly `P…` (plan ids) |
| (停止適用)107年公劃更新地區 | 42 | 85 | 82 | |
| 高氯離子混凝土建築地區 | 44 | 125 | 115 | |
| 迅行劃定更新地區 | 48 | 59 | 58 | |
| 已失效/廢止 | 50 | 276 | 251 | 已失效 113, 已核准 72, 已駁回 28, 已撤回 18 |
| 115年修訂公劃更新地區 | 52 | 93 | 93 | also `Taipei:115PublicPlanREArea-5` (`113編號`) |
| 臺北好好看系列二 | 55 | 78 | — | ids like `52(98)` |
| 都市更新單元及事業計畫併送案 | 57 | 179 | 128 | 已公告 49, 申請中 26, 單元階段已審查完畢 25 |
| (not in the menu) | 22, 26, 28, 34 | 74 | — | `R-C…` ids, 整建維護 cases |

The other sublayers are not on this WFS layer: 整建住宅 is
`taipei/geojson/113_RenovateHome.geojson` (name only), 63年以前建築物 is WFS `Taipei:63yAgoBud`,
and 產業生活特定專用區 is `queryData_Tudd.aspx?qitem=rs` (one plan, `P108005`). 422 of the 534
完整街廓 units have a polygon on `uro-redevelop-ALL-5`.

A project case (8-digit) has no polygon of its own. The parcel search ties it to its block:
`Get_updcase_list` for 南港段一小段 520-2 returns block 091001 and seven project cases, among them
09407070/09407071/09407073 (520-2地號等18筆), 522地號等45筆, 467地號等41筆, 403-2地號等28筆 and
561地號等5筆.

### 10.3 Coverage over our projects

Method: for each of the 677 projects in `data/projects.json`, take the current node's
`section`, `first_parcel` and `parcels`. Key = (section, mother, sub), with 犁/犂, the U+E0EA
glyph, 褔/福 and 台/臺 folded. Look the key up in `api/Ward`, keep units whose `CaseMode` is
完整街廓 or 完整街廓(跨).

| First title parcel reaches | Projects |
|---|---:|
| one 完整街廓 unit | 226 |
| several | 7 |
| none | 444 |
| — parcel only in a 非完整 / blank unit | 370 |
| — parcel in no 劃定 unit at all | 74 |

Any parcel instead of the first: 241 / 9 / 427. Dropping units that are 已失效, 已駁回, 已撤回 or
編輯中: 224 / 4 / 449. 4 projects have a section that `api/Ward` does not hold.

The label 完整街廓 covers three kinds of designation:

| Designated by | Projects | Blocks | Parcels per block (median / max) | Projects sharing a block | All project parcels inside |
|---|---:|---:|---:|---:|---:|
| 自行劃定 (a unit) | 47 | 46 | 15 / 72 | 2 | 31 |
| 市府劃定 (089/091 renewal areas) | 173 | 113 | 87 / 1,052 | 98 | 76 |
| 都市計畫劃定 | 13 | 2 | 271 / 271 | 12 | 6 |

- All 173 市府劃定 hits are 089/091 renewal areas, which span many street blocks (089B02, 捷運北投站東側,
  694 parcels). Block 091001 alone holds 12 of our projects.
- Of the 233 reached projects, 113 have all their parcels inside the block and 120 only part
  (median 83%). Renumbering after designation or a project larger than its unit may explain
  this; not checked.

**What it means.** A different block rules a same-unit match out, for about a third of the
projects, and coarsely for the 089/091 areas. A same block proves nothing: 98 of 173 projects in
city areas share theirs. 444 projects (66%) have no block. Use it as an extra signal beside the
similarity score, never as a merge key. The 47 projects inside a 自行劃定 unit may get their full
parcel list from that unit; not measured.

### 10.4 Also closed: the 都更／地政資訊平台 `LN_*` views

§9.4 named `maps.land.gov.taipei/urlandwa/api/LN_*` as the most plausible remaining lead. Probed
2026-11-30, direct and through `cloud.land.gov.taipei/urland/HandlerSimpleDataURL.ashx?tempURL=`:

| View | Page use | Result |
|---|---|---|
| `LN_VZN_EPNv` | 區段徵收範圍 | HTTP 500 both ways |
| `LN_VLN_CSNv` | 市地重劃範圍 | 55 readjustment districts via the proxy (`LN_ID`, `LN_NAME`, `LN_STATUS`, …); 500 direct |
| `LN_EXPRRBLOWv?EBNAME=` | 徵收土地 by name | `[]` for empty, 都市更新, 南港 |
| `LN_EXPRLANDv?EL00=` | parcels of an expropriation | `[]` for 09407071, 102514, 091001 |

They cover expropriation and land readjustment, not urban renewal. The Bearer token in the
script belongs to `ltgis.info/resim` (real-estate agents), not to these views.

### 10.5 Not done

- ~~What the `-NN` suffix of a layer-12 id points to~~ — answered in §10.8.
- Why 120 projects are only partly inside their block (§10.6 explains the 自行劃定 share).

### 10.6 Do the 47 projects inside a 自行劃定 unit match that unit's parcels? (2026-11-30)

Method: the 47 projects of §10.3 whose first title parcel reaches a 完整街廓 unit designated
自行劃定 (46 units). Compare the current node's `parcels` (folded as in §10.3) with the unit's
`api/Ward` rows. Read-only; the script was a scratch file.

| Match | Projects | Meaning |
|---|---:|---|
| exact | 23 | the project's parcels are exactly the unit's |
| unit ⊂ project | 9 | the project has extra parcels, nearly all sub-parcels (`17-1`, `86-2`) |
| project ⊂ unit | 8 | the unit is larger than the project |
| overlap | 7 | each side has parcels the other lacks |

The project's declared count (等N筆) equals the unit's row count in 25 cases. The count in the
unit's own name equals its `api/Ward` rows in 41 of 46 units; the other 5 names carry no count.

**Why the other 24 differ.**

- **A project-only parcel is a split after designation.** 79 parcels are in a project and not
  in its unit. For 77 of them the unit holds the same mother number (the unit lists 西松段一小段17,
  the project lists 17 and 17-1).
- **A unit-only parcel is mostly land the project did not take.** 196 parcels are in a unit
  and not in its project; only 4 share a mother number with a project-only parcel. Two shapes:
  a lapsed or rejected unit that a smaller project followed (102613 已駁回, 72 parcels, project
  11; 103B24 and 101101 已失效), and a large unit around a small project (金華段一小段719, 1
  parcel in a 16-parcel unit).
- **One unit, two projects.** Unit 102610 (雅祥段一小段, 30 parcels, 已失效) holds 599地號等22筆
  (21 of 22 inside) and 614地號等10筆 (9 of 10 inside). The two share no parcel and nearly fill
  the unit; the outside parcels are sub-parcels (606-1, 618-3). The block links them; the parcel
  sets keep them apart.

**Gap filling.** 2 projects show fewer parcels than they declare. The unit fills the gap
exactly for 1: 漢中段三小段24地號等39筆 shows 37, and unit 101101 adds 75 and 76.

**What it means.** For a project inside a 自行劃定 完整街廓 unit, the unit's `api/Ward` list is
a good full parcel list: exact half the time, and nearly always equal by mother number. It
reaches only 47 of 677 projects. Prefer 已公告 / 已核准 units; 已失效 and 已駁回 units are often
larger than the project that followed. The bearing on the S3/S5 choice is recorded in
`docs/inspections/optimization.md` Part II (M5).

### 10.7 The 區位 column: a 街廓 statement for project cases (2026-11-30)

`api/Case` (§10.1) gives the 街廓 type only for 劃定 units. The URO page 更新審議辦理情形,
`https://uro.gov.taipei/cp.aspx?n=E06DCE2A43AF2B4F`, gives a free-text 區位 for 8-digit
project cases. It is server-rendered HTML with 12 district tabs (`&s=<code>`), columns 行政區,
案件編號, 案名, 區位, 實施者, 目前辦理情形. Read-only; the script was a scratch file.

**What the page holds.** 2,424 distinct case ids, ROC year 100 (2011) to now. It is a long
record, not only cases under review: 374 rows are 施工中, 已完工 or 成果備查. The 區位 text says
完整街廓 in 189 rows and 非完整街廓 in 703. 1,532 rows say neither and only name the bounding
roads.

The negative wording varies: 「非屬完整街廓」, 「屬於非完整街廓」, 「非為完整街廓」, 「所圍不完整街廓」.
A rule that looks only for 完整街廓 reads these as positive. Case 11012303 says 「非為完整街廓」.

**Join.** Join by the land core of the 案名 (section + first parcel) against every node of our
projects. No page row matches more than one project. ~~Do not join by case id: 252 page ids are
held in more than one project's links, so an id join crosses projects.~~ Corrected in §10.9: the
252 came from a match over every 8-digit string in `links`, which includes the ids the search
guard refused (`links.search_rejected` keys). Counting only held ids, 9 page ids are in two
projects, and an id join reaches 513 projects (38 完整, 181 非完整, 292 neither, 2 conflicts).
The land-core result below is unchanged.

| Result over our 677 projects | Projects |
|---|---:|
| on the page | 508 |
| — 區位 says 非完整街廓 | 190 |
| — 區位 says 完整街廓 | 40 |
| — 區位 says neither | 277 |
| — cases disagree | 1 |
| not on the page (mostly approved before 2011) | 169 |

The disagreement is 吳興段二小段871-13: three cases say 完整街廓 and the 2021 case says
非完整街廓, while the parcel count moved (原4筆 → 3筆 → 6筆).

**Against the 劃定 block of §10.3:**

| 區位 says | 完整街廓 block found | No block |
|---|---:|---:|
| 完整街廓 | 32 | 8 |
| 非完整街廓 | 46 | 144 |

The 8 are 完整街廓 projects that §10.3 did not reach. The 46 fit §10.3: most of those blocks are
089/091 renewal areas over many street blocks, not the project's own block.

**What it means.** The column gives a 街廓 statement for 230 projects, project ids included,
which `api/Case` cannot. It gives no parcels: for the 40 完整街廓 projects the block's parcels
still come from a matching `api/Ward` unit (32 of 40). A 非完整街廓 project covers part of a
block, so the block's parcels are not the project's. It does not change §10.3: the block is a
filter, not a merge key, and it does not fill project parcels.

### 10.8 The `-NN` suffix: one 事業計畫 project inside a 劃定 unit (2026-11-30)

810 `uro-redevelop-ALL-5` ids carry a suffix (`R091001-08`): 800 on layer 12 (公劃地區內事業(權變案件)),
9 on layer 22 (整建維護) and 1 on layer 57. The map pop-up
`https://gis.uro.taipei/showproj_uro.html?case_id=<layer ID>` resolves them through a handler
the §3 inventory does not list:

```
POST https://gis.uro.taipei/ashx/Get_updcase_id.ashx?case_id=<layer ID>    (empty body)
→ [{item, case_id, case_name, schedule, details, map}]
```

`details` names the case page: `r_progress_detail.aspx?case_id=<8-digit project id>`,
`ua_frmEasyCase.aspx?case_id=<劃定 id>`, or `m_progress_detail.aspx?case_id=M…` (整建維護).

**What the suffix means.** It numbers the 事業計畫 projects drawn inside one 劃定 unit. Each
suffixed feature is that project's footprint:

| Layer id | Returns |
|---|---|
| `R091001` (no suffix) | unit 091001, then every 概要 and 計畫 case filed in it (21 rows; approved, lapsed and rejected) |
| `R091001-01` | 09407070 + 09407071, 520-2地號等18筆 (概要 and 計畫) |
| `R091001-02` | 09606233, 366地號等21筆, 施工中 |
| `R091001-03` | 09607091, 379-1地號等43筆, 已核定 |
| `R091001-04` | 09407112, 379-2地號等18筆, 已駁回 |
| `R091001-05` | 09404141, 384地號等11筆, 完成成果備查 |
| `R091001-06` | 09607092, 388地號等113筆, 已失效 |

The number is a sequence, not a stage: one suffix can hold a project's 概要 and 計畫, and a
變更 plan can take its own number (`R089714-01` 擬訂, `R089714-02` 變更, both 龍泉段一小段712).

**All 810, called at one request a second, no errors:**

| Rows per id | Ids |
|---|---:|
| 0 (`[]`) | 83, all layer 12 |
| 1 | 687 |
| 2–7 | 40 |

- 778 rows point to a project page and 9 to a 整建維護 page (`R-C…-NN`, `M…` ids).
- They name 773 distinct 8-digit project ids. Only one id is reached from two suffixes
  (`10805101` from `R089004-08` and `R089004-11`).
- Stages per suffix: 計畫 554, 概要 100, 權變 57, mixed 16.
- ~~**280 of our 677 projects hold an 8-digit id that a suffix reaches**~~ — corrected in §10.9:
  **250**. The 280 counted ids the search guard refused. So 250 projects have a project-level
  polygon. 09407071 is `R091001-01`.

**Behaviour.** The handler answers only for R-form layer ids. It returns `[]` for 09407071,
091001, `R091001-99` and `R999999`. It ignores letter case and trailing spaces. For a base id,
the first row is sometimes a *different* 劃定 id: `R100605` → 100606, `R109205` → 109207,
`R110A23` → 110A26, `R100606` → 100607. So not every layer id equals its unit's `api/Case` id.
That may explain part of the unjoined ids in §10.2; not checked.

**This corrects §10.2.** An 8-digit project id has no polygon under its own id. Inside a city
劃定 area it does have one, under `R<unit>-NN`.

**Use for parcel drift.** A project footprint can be overlaid on the cadastral WFS
(`LAND-ALL-TWD97`, §6) to rebuild the project's parcel list, the same method the recovery
adapter uses at unit level. It covers only projects drawn inside a city 劃定 area (layer 12),
and the footprint is the map's drawing, not a survey. Not measured: how closely an overlaid
footprint reproduces a known parcel list.

### 10.9 The suffix against S3/S5, and the suffixes that span projects (2026-11-30)

Offline, from the §10.8 results (`suffix_all.json`) and `data/projects.json`. No new requests.

**Which ids a project holds.** A project *holds* a case id when the id is in `links.taipei`,
in a node's `links.taipei`, or in `links.orphan_nodes[].case_id`. A match over every 8-digit
string in `links` is wrong: it also finds the keys of `links.search_rejected` (ids the search
guard refused for that project) and of `links.candidate_names`. That loose match made the first
counts in §10.7 and §10.8 too high. The table shows both:

| Measure | Loose match | Held ids |
|---|---:|---:|
| Projects that hold an id a suffix reaches | 280 | **250** |
| 劃定 units that reach our projects | 207 | **179** |
| … reach one project / 2 / 3 / 4 / 5 / more | 136 / 36 / 18 / 12 / 3 / 2 | **133 / 28 / 12 / 4 / 1 / 1** (10) |
| Suffixes whose ids are held by 2+ projects | 105 | **5** |
| 區位 page ids (§10.7) held by 2+ projects | 252 | **9** |

335 `search_rejected` entries name an id that a suffix reaches. In 95 of them another project
holds that id, so there the guard refused a case that belongs elsewhere.

**The five suffixes held by two projects:**

| Suffix | Case ids | Held by | Reading |
|---|---|---|---|
| `R109301-01`…`-04` | 10908271–10908274 (265地號等27筆 A區/B區, 擬訂 and 變更) | `大龍段一小段-265地號等30筆` (in its nodes) and `大龍段一小段-265-7地號等2筆` (only in its project-level `links.taipei`) | Over-attached link. The 265-7 project (2008–2012, parcels 265-7 and 265-39) also lists 11411016/7 at project level. Its nodes hold only 0960321x. Not a missed merge. |
| `R089305-10` | 09512122 (208地號等55筆 權變) and 10408242 (517地號等31筆 變更) | `雙連段二小段-208地號等55筆` and `雙連段二小段-517地號等31筆`, each in its own nodes | The city draws two projects under one footprint. Parcel sets differ (203–212 against 517/518-x). The suffix is not always one project. |

The same two 大龍 projects hold 6 of the 9 shared 區位 page ids. The other 3 are 玉成段二小段
253/253-1/166. These were not examined.

**The S3/S5 drift cases.** The four strict xfails (`tests/test_membership_verdict.py:205`) are
華中247 and 吳興163-2. The orphans that S5 refuses today are the M4 list
(`docs/inspections/optimization.md` Part II): 華中247 `09305080`, and 吳興163-2 `09102222`,
`10103231` and `11510019`. **No suffix reaches any of them.** The suffixes reach only the
cases these projects already hold in nodes:

| Project | Cases reached by a suffix (held, not orphans) | Suffixes |
|---|---|---|
| 華中段一小段247 | 09305081, 09305082, 09407301, 09407303, 09407304 | `R089113-01`, `-02`, `-03`, `-05`, `-06` |
| 吳興段二小段163-2 | 09102220, 09102221, 10405235 | `R091601-01`, `-02`, `-03` |

The orphans are listed under the **base unit id**. Two read-only calls on 2026-11-30:

| Call | Rows |
|---|---|
| `Get_updcase_id.ashx?case_id=R089113` | 089113 寶興街、長泰街附近更新地區, then **09305080** (概要, 已失效), 09407302, 09407303, 09407304 |
| `Get_updcase_id.ashx?case_id=R091601` | 091601 吳興街二期整宅更新地區, then **09102222** (概要), **10103231** (自行撤回), **11510019** (審查中) |

So a unit test for S5 must read the base id, not the suffixes. The §10.8 run called only
suffixed ids; the base ids were not swept. In both units, only one of our projects holds a
case. Each stage of 華中247 has its own suffix, so the key that holds the project together is
the unit (`R089113`), not `R089113-NN`. Both units are 市府劃定 renewal areas over several
street blocks (M5), so "one project in the unit" is a fact about our data, not about the city's.
臨沂412's `10010221`, the fifth drifted M4 orphan, was not checked.

**What this means for S3/S5.** This is evidence, not a decision. S3/S5 stays open.

- A case id is held at S5 (the orphan has one). So "the orphan is listed under a unit whose
  cases only this project holds" is a test that the title parcel cannot break. With the base-id
  listing, it would accept the four drifted orphans of 華中247 and 吳興163-2. With the suffixes
  alone, it accepts none of them.
- The unit base is a filter, like the 完整街廓 block (§10.3): 46 of 179 units reach two or more
  projects.
- Coverage: 250 of 677 projects. Projects outside a city 劃定 area get no help, and 83 suffixes
  return nothing.
- The rule needs a stored snapshot (the base ids as well as the 810 suffixed ids) or a live
  call per case.
- The S3 offer step works from names before a case is held, so the id is not always there.
- Not measured: how many of today's orphans (`links.orphan_nodes`) the rule would accept, and
  whether any of those would be wrong.

Scripts (scratchpad): `suffix_s3s5.py`, `suffix_shared.py`, `suffix_strict.py`,
`measure_quwei_held.py`.

**Addendum 2026-12-17: 華中247 is two city chains, A區 and B區, and the payload already holds both.**
Source: the five pop-ups of the UDDPlanMap click on the 華中段一小段 247 marker, then read-only
calls to `Get_updcase_id.ashx`. One person checked one project. This is not a population measure.

The click point returns five features from `Taipei:uro-redevelop-ALL-5`
(`INTERSECTS(POINT)`, the same call the pop-up makes). Each pop-up opens
`https://gis.uro.taipei/showproj_uro.html?case_id=<ID>`:

| Pop-up id | Layer | Case list |
|---|---|---|
| `R089113-01` | 12 | 09305081 擬訂, 計畫案-**A區** |
| `R089113-03` | 12 | 09407301 變更, 計畫案-**A區** |
| `R089113-05` | 12 | 09407303 變更(第二次), 計畫及權變案-**A區** |
| `R089113` | 17 (廢止89.91年公劃) | 089113 (the area), 09305080 (概要, 已失效), 09407302 變更 **B區**, 09407303 **A區**, 09407304 變更(第二次) **B區** |
| `R115109` | 52 | 115110 萬華-8 捷運加蚋站暨南機場一、三號基地整建住宅周邊更新地區 (已公告): another area, no case of this project |

The two polygons that the marker does not touch hold the B區 cases: `R089113-02` is 09305082
(擬訂, **B區**) and `R089113-06` is 09407304. `R089113-04` returned an empty body. So 09407302,
the 變更 of the B區, is reached only through the base id.

Every case carries the same title parcels, 「華中段一小段201-2、352地號等26筆」. Parcel 247 is
inside the 26 and is not named first. This is the anchor-parcel drift of the four strict xfails.

| Stage | A區 case | B區 case | Node of the payload project (`萬華區-華中段一小段-247地號等26筆`) |
|---|---|---|---|
| 擬訂 | 09305081 (`-01`) | 09305082 (`-02`) | 2014-04-25 holds both |
| 變更 | 09407301 (`-03`) | 09407302 (base id only) | 2015-10-02 holds both |
| 變更(第二次) | 09407303 (`-05`) | 09407304 (`-06`) | 2026-09-15 holds both |

- The gazette prints one row per stage, with no 區 suffix. The city keeps two cases per stage.
  The payload already pairs them: each node's `links.taipei` has one A區 id and one B區 id.
  The project-level `links.taipei` also holds the 概要 09305080.
- So the A區/B區 split does not cause a missing or wrong membership here. It does mean that two
  city ids belong to one node, so a rule that expects one id per node must allow two.
- The 華中247 line of the table above lists five suffixed ids. It leaves out 09407302 because no
  suffix reaches it. The project holds it all the same.
- Pop-up 5 (`R115109`) shows how a shared point pulls in an unrelated area. A shared point is a
  filter, not a proof (see M8).
- Not checked: the pop-ups of any other project.

*The five pages, opened in a browser (same day).* Each `showproj_uro.html?case_id=<ID>` page
shows the handler rows and nothing more: the same ids, titles and 案件進度, a count line
(「該位置附近共查到 N 筆案件」: 1, 1, 1, 5 and 1) and one 詳細 link per row. The base page
`R089113` lists 4 cases and the area. It leaves out 09305081, 09305082 and 09407301, which only the
suffix pages show. The base page of `R091601` does the same (below). So neither the base id nor
the suffixes give the full list alone; a check must read both.

*吳興163-2 has no A/B shape (same day).* One chain, one id per stage, no 區 suffix in any title:

| City id | Case | 案件進度 | Where the payload project (`信義區-吳興段二小段-163-2地號等2筆`) holds it |
|---|---|---|---|
| `R091601-01` | 09102220 擬訂 計畫案 | 施工中 | node 2004-06-24 |
| `R091601-02` | 09102221 變更 計畫及擬訂權變案 | 施工中 | node 2009-06-10 |
| `R091601-03` | 10405235 變更(第二次) 計畫及變更權變案 | 施工中 | node 2020-03-19 |
| base `R091601` | 09102222 概要 | 已核准 | project level only |
| base `R091601` | 10103231 變更(第二次) 計畫及變更權變案 | 自行撤回 | project level only |
| base `R091601` | 11510019 變更(第三次) 計畫及變更(第二次)權變案 | 審查中 | project level only |

`R091601-04` returned an empty body. Every city title names 「吳興段二小段247地號等2筆」, not
163-2: the anchor-parcel drift again, here with the city's own name. The three project-level
cases are the S5 orphans of M4. 華中247 has one such case (the 概要 09305080), 吳興163-2 has
three (概要, 撤回, 審查中). Reading of the pair: the A區/B區 split is a feature of 華中247 alone.
The drift differs in shape: 華中247's anchor parcel 247 is inside a 26-parcel title that names
201-2 and 352 first; 吳興163-2's city titles name 247 and not 163-2. Why the payload name says
163-2 was not checked.

*華中247: the footprints and the 地籍圖 (same day, read-only).* The polygons of `R089113-01` to
`-06` (layer 12) against the parcels of the 地籍圖 `Taipei:LAND-ALL-TWD97`, section 華中段一小段,
in EPSG:3826. A parcel counts as inside when the mean of its outer-ring vertices is inside, the
rule of M11. Script (scratchpad): `footprint_parcels.py`. The WFS answered 403 to a request with
the default Python User-Agent; a `Mozilla/5.0` header, as in `urtpe/recovery_sources.py`, worked.

| Polygon | Cases it carries | Parcels inside |
|---|---|---|
| `R089113-03`, `-05` | A區 變更, 變更(第二次) | 14: 201-2, 201-3, 202, 240–248 (247 is here) |
| `R089113-02`, `-06` | B區 擬訂, 變更(第二次) | 12: 352–355, 362, 362-1, 363–365, 366-11, -12, -13 |
| `R089113-04` | none (empty case list) | the same 12 as `-02` and `-06` |
| `R089113-01` | A區 擬訂 (two features, 6703 and 6704) | 26: the A and B sets together |
| `R089113` (layer 17) | the 劃定 area | 72 |

- The A區 set and the B區 set share no parcel. 14 + 12 = 26, and together they are exactly the 26
  parcels of every payload node.
- So the title 「201-2、352地號等26筆」 names the **first parcel of each zone**. 247 is inside A區
  and is first in neither. This is the reason for the anchor-parcel drift of the four xfails.
- `-04` has the footprint of the B區 and no case in its list. By the stage order it is the B區
  變更 (09407302, which only the base id lists). That is an inference; the city does not say it.
- Against `-01` alone, 24 of the 26 payload parcels are inside. `-01` also holds 247-1 and 364-1,
  which are not in the payload. The payload's 241-2 and 366-13 are inside `-03` and `-02`, not
  `-01`. This fits a split of parcels after the 擬訂 filing. It was not verified.
- The layer-17 polygon (72 parcels) cannot tell projects apart. Only the layer-12 footprints can.
- Limits: one project; today's 地籍圖; no footprint exists for the 概要 09305080.

*吳興163-2: the same check (same day, same script with `R091601`, section 吳興段二小段).*

| Polygon | Case | Parcels inside |
|---|---|---|
| `R091601-01`, `-02`, `-03` (layer 12) | 09102220, 09102221, 10405235 | the same 5 each: 163-2, 247, 247-1, 247-3, 247-4 |
| `R091601-04` | none | no polygon (the layer returns no feature) |
| `R091601` (layer 17) | the 劃定 area | the same 5 |

- All three stages have one footprint, and it is the whole 劃定 area. There is no zone split. The
  unit holds this one project, which agrees with the "only one of our projects holds a case" of
  the base-id listing above.
- Every payload node holds the two parcels 163-2 and 247 in its cell
  (`land` = 「吳興段二小段163-2、247地號等2筆土地」), and both are inside the footprint.
- **The name 163-2 is an ordering effect, not a renumbering.** The 2004 and 2009 案名 name 247
  first, and so do all the city titles. The 2020 案名 names no parcel, so the node reads the cell,
  whose first parcel is 163-2. The project id takes its land core from the latest approval, hence
  `…-163-2地號等2筆`. The city titles and the gazette cell name the same two parcels in a different
  order. This closes the "why 163-2" point left open above.
- The footprint holds 247-1, 247-3 and 247-4, which the cell does not name (5 parcels against the
  count 2). A split of 247 after the filing fits this. It was not verified.
- So the two xfail projects drift for two reasons: 華中247 names the first parcel of each of two
  zones (201-2 and 352) while the anchor 247 is inside the first zone; 吳興163-2 names the same
  two parcels in another order. Neither is a renumbering with 原 (M6's risk).

### 10.10 The parcel search for the projects whose id parcel is not in the 案名 (2026-12-23)

**Question.** Does the parcel search (`Get_updcase_list.ashx`) return different cases when it gets
the parcel of the `project_id` and when it gets the other parcels of the same project?

**Which projects.** The payload of the 2026-12-17 gazette has 681 projects. The first parcel of the
`project_id` was compared with the first parcel of the project's current 案名. One project differs
(華中247). Three have no parcel in the 案名 (吳興163-2, 崇仁新村711-3, 實踐641). The older 案名 of
all 681 projects were not compared.

**Method.** One live POST per parcel, `qitem=qland&sectstr=<地段小段>&monobuf=<母號>&sunobuf=<子號>`.
For 華中段, 吳興段 and 實踐段 the zero-padded form (`0247` / `0000`) was also sent; it returned the
same cases.

| Payload project | Parcel searched | Rows | Project cases | 劃定 cases | Does a project-case title name the parcel? |
|---|---|---|---|---|---|
| `萬華區-華中段一小段-247地號等26筆` | 247 | 8 | 6 (no 09305082) | 089113, 115110 | no |
| | 201-2 | 8 | the same 6 | the same 2 | yes |
| | 352 | 8 | 6 (no 09407301) | the same 2 | yes |
| `信義區-吳興段二小段-163-2地號等2筆` | 163-2 | 7 | 6 | 091601 | no |
| | 247 | 7 | the same 6 | 091601 | yes |
| `萬華區-崇仁新村青年段一小段-711-3地號等2筆` | 青年段一小段 711-3 | 3 | 2 | 089106 | no |
| | 青年段二小段 18 | 3 | the same 2 | 089106 | no |
| `文山區-實踐段二小段-641地號等1筆` | 641 | 2 | 1 | 090801 | no |

*華中247, case by case.* The `item` column of each row is in brackets; "base" is `R089113`.

| Case | Stage | 案件進度 | 247 and 201-2 | 352 |
|---|---|---|---|---|
| 09305080 | 概要 | 已失效 | yes (base) | yes (base) |
| 09305081 | 擬訂 A區 | 已核定 | yes (`-01`) | yes (`-01`) |
| **09305082** | 擬訂 B區 | 已核定 | **no** | yes (`-02`) |
| **09407301** | 變更 A區 | 已核定 | yes (`-03`) | **no** |
| 09407302 | 變更 B區 | 已核定 | yes (base) | yes (base) |
| 09407303 | 變更(第二次) A區 | 已核定 | yes (`-05`) | yes (base) |
| 09407304 | 變更(第二次) B區 | 已核定 | yes (base) | yes (`-06`) |

- The result agrees with the footprints of §10.9. A search returns the four cases of the base id,
  plus the cases of each suffix whose polygon holds the parcel. 247 and 201-2 are in the A區
  polygons, 352 is in the B區 polygons, and `-01` covers both zones.
- **No single search returns all 7 project cases.** One parcel from each zone is necessary: 352,
  and 247 or 201-2.

*The other three, case by case.* Every search of a project returned all the cases in its row.

| Project | Project cases (案件進度) |
|---|---|
| 吳興163-2 | 09102222 概要 (已核准), 09102220 擬訂 (施工中), 09102221 變更 (施工中), 10103231 變更(第二次) (自行撤回), 10405235 變更(第二次) (施工中), 11510019 變更(第三次) (審查中) |
| 崇仁新村711-3 | 09112120 擬訂 (已完工), 09112121 變更 (已完工) |
| 實踐641 | 09009032 擬訂 (完成成果備查) |

**Findings.**

- The payload already holds every project case in these tables, 華中247's seven included.
- In all four projects the parcel of the `project_id` is not in any project-case title. A check
  that wants the searched parcel in the title would reject every case that search returns.
- **`sectstr` must be the section name alone.** `崇仁新村青年段一小段`, the section in our payload,
  returns an empty body; `青年段一小段` returns the 3 rows. The gazette cell prints the community
  name before the section name.
- The two 崇仁新村 nodes hold `parcels: ["711-3"]`. The cell also names 青年段二小段 18, which is in
  a second section and is not in the list.
- 實踐641's 劃定 title (090801, 「實踐段二小段641地號等1筆（原國泰攬翠天廈）更新單元」) names the
  parcel, and it shares 「原國泰攬翠天廈」 with the project case, whose title names only a road.
- Not checked: whether other projects have a community name in the section, or lose the parcels of
  a second section.

### 10.11 The parcel search for the eight parcels of 大龍265-7 (2026-12-23)

**Question.** The 擬訂 of `大同區-大龍段一小段-265-7地號等2筆` names 8 parcels (265-7, 265-39, 299-4,
299-7, 299-17, 299-18, 299-20, 299-21). Does each parcel return the project's cases? Same request as
§10.10, one POST per parcel, plus 265 (the neighbour project `大龍段一小段-265地號等30筆`).

| Parcel searched | Rows | Cases of 265-7 | Cases of the neighbour 265 | Other rows |
|---|---|---|---|---|
| 265-7, 265-39 | 15 each | all 5 | 6 | 11309191, 11411019, 劃定 089306, 109308 |
| 299-4, 299-7 | 3 each | 09603210, 09603212 | none | 劃定 089306 |
| 299-17, 299-18, 299-20, 299-21 | 2 each | 09603210, 09603212 | none | none |
| 265 | 11 | 09603210 only | 6 | 11309191, 11411019, 劃定 089306, 109308 |

| Case of 265-7 | Stage | 案件進度 | 265-7, 265-39 | The six 299 parcels |
|---|---|---|---|---|
| 09603210 | 概要 (8筆) | 已核准 | yes | yes |
| 09603212 | 擬訂 (8筆) | 完成成果備查 | yes | yes |
| 09603211 | 變更 (2筆, 原8筆) | 完成成果備查 | yes | no |
| 09603213 | 變更(第二次) (2筆, 原8筆) | 完成成果備查 | yes | no |
| 09603214 | 變更(第三次) (2筆, 原8筆) | 完成成果備查 | yes | no |

- **A parcel that left the project finds only the stages that held it.** The gazette cell has 8
  parcels on 2008-01-25 and only 265-7 and 265-39 from the 變更 of 2008-06-12.
- The `item` column of a project-case row is the case id itself for a 299 search (`09603212`), and
  an R code for a 265-7 search (`R089306-02`). So the two searches may match in different ways, for
  example a filed parcel list against a polygon. That is an inference; the city does not say it.
- A 265-7 search returns 8 cases of other projects: the neighbour's six (10908271–10908274,
  11411016, 11411017), 11309191 (大同段一小段 396, 自行撤回) and 11411019 (大龍段三小段 40, 審查中).
  **A returned row is not proof of membership.**
- The neighbour's six are the over-attached ids that §10.9 records on 265-7. The gazette cells of
  the neighbour name neither 265-7 nor 265-39. The parcel search is a likely source of the wrong
  link; the path through the pipeline was not traced.

### 10.12 Projects with more than one zone (2026-12-23)

**Question.** How many projects are split into zones, as 華中247 is (§10.9, §10.10)?

**Rule.** A project counts when the city titles of its own cases carry two or more zone labels
(`-A區`, `-北區`, `(B基地)`). Source: `links.taipei` and `links.candidate_names` in the payload of the
2026-12-17 gazette, 681 projects. This is a count of labels in titles, not of footprints.

**Result: 18 projects.**

| Zones | Projects |
|---|---|
| 5 (A–E) | 中正段一小段 446-1 |
| 3 (A, B, C) | 木柵段三小段 623, 萬隆段二小段 463 |
| 2 (A, B) | 吉林段四小段 508, 南港段二小段 528, 玉成段三小段 560, 玉成段二小段 166, 大龍段一小段 265, 懷生段二小段 16, 萬慶段二小段 6, 寶清段二小段 353-2, 敦化段四小段 363-1, 民生段 134-6, 華中段一小段 247, 雙園段二小段 505 |
| 2 (北, 南) | 榮星段六小段 53, 蘭雅段一小段 52 |
| 2 (東, 西) | 懷生段一小段 931 |

Near the rule, not counted:

- 成功段三小段 3: two cases, split by building (住宅棟 11505036, 辦公棟 11505038), not by a named zone.
- 逸仙段二小段 151: its three cases all say B區. A live search for parcel 151 returned no A區 case.
- 大龍段一小段 265-7: its A區 and B區 cases are the neighbour's (§10.11).

Notes and limits:

- The label can change between stages of one project. 木柵623 uses A區/B區/C區, 甲區段/乙區段 and
  A1/A2/B基地; 寶清353-2 uses A區/B區 and then A基地/B基地.
- A site with separate areas and no label in its titles is not in the count.
- Five projects hold 8 ids with no stored title: 玉成166, 萬隆463 (both counted above), 玉成253-1,
  復興3 and 懷生928. A label could be hidden in the last three. The two untitled ids of 玉成253-1
  (10203261, 10203262) are the A區 and B區 擬訂 cases of 玉成166.
- **A search with one parcel can miss a case of another zone**, as in 華中247. §10.13 runs the
  parcel search for the other 17 projects.

### 10.13 The parcel search for the other 17 multi-zone projects (2026-12-23)

**Question.** Does the parcel of the `project_id` return every case of a multi-zone project, or does
it miss cases of another zone, as in 華中247 (§10.10)?

**Method.** One live `Get_updcase_list.ashx` POST for each parcel that any node of the 17 projects
names in its `land` cell: 377 parcels. The result was compared with `links.taipei` of the project in
the payload of the 2026-12-17 gazette ("held"). 346 parcels answered.

**Result: in 5 of the 17 projects the id parcel misses at least one held case.** With 華中247, 6 of
the 18.

| Project | Answered | Held cases the id parcel finds | Held cases it misses | A parcel that finds all held cases |
|---|---|---|---|---|
| 玉成段二小段 166 | 12 of 12 | 3 of 6 | 11412011 (B區 變更(第二次)), 10203261, 10203262 (A區, B區 擬訂) | none |
| 懷生段二小段 16 | 6 of 6 | 8 of 11 | 09503201, 09503202, 09503207 (A區) | none |
| 木柵段三小段 623 | 38 of 39 | 8 of 10 | 11509003 (A2基地), 11509004 (B基地) | none answered; 664 finds 9 |
| 萬隆段二小段 463 | 5 of 5 | 3 of 6 | 09205141 (A區), 09205142 (B區), 09210151 (A區) | 466, 500 |
| 雙園段二小段 505 | 51 of 77 | 6 of 7 | 09610232 (A區) | 50 parcels, 506 among them |

The id parcel finds every held case in the other 12: 吉林段四小段 508, 榮星段六小段 53, 中正段一小段
446-1, 南港段二小段 528, 玉成段三小段 560, 蘭雅段一小段 52, 大龍段一小段 265, 懷生段一小段 931,
萬慶段二小段 6, 寶清段二小段 353-2, 敦化段四小段 363-1, 民生段 134-6. In five of these, some other
parcels miss cases: 榮星53, 懷生931, 萬慶6, 敦化363-1 and 民生134-6.

- **懷生16 is a clean zone split.** 16, 17-1 and 17-5 (B區 in the gazette cell of 2024-02-29) miss the
  three A區 計畫 cases. 44, 45 and 45-2 (A區) miss five B區 cases. One parcel from each zone is
  necessary.
- **玉成166:** 11412011 (`P101007-03`) comes only from 167-7, 167-8, 167-12 and 167-13. No parcel
  returns 10203261 or 10203262, although the payload holds both.
- **木柵623:** 11509003 comes only from 664. 11509004 comes from 664 and ten parcels from 680 to 692.
- **A zone label does not predict a gap.** 吉林508 and 中正446-1 (five zones) return all their cases
  from every parcel.

**Three cases that the payload did not hold.** The titles name these projects, and at the time of the
search the ids were in neither the payload nor the `result.json` of the two projects. Commit
`9500507` added all three later the same day, so the "held" counts above are the counts before it:

| Case | Project | Stage | 案件進度 | Returned by |
|---|---|---|---|---|
| 09503209 | 懷生段二小段 16 | 變更(第二次) 權利變換 A區 | 已核定 | 44, 45, 45-2 |
| 11301131 | 懷生段二小段 16 | 變更(第三次) 權利變換 A區 | 已核定 | 44, 45, 45-2 |
| 09210152 | 萬隆段二小段 463 | 擬訂 事業計畫 B區 | 已完工 | 466, 471, 500 |

The id parcel returns none of the three. ~~This fits a discovery that searched only the id parcel, but
the cause was not traced.~~ **Traced the same day, by a replay of the code on a copy of the two caches:**

| Route | Why it missed the three cases |
|---|---|
| Parcel search | Discovery and the standing refresh ask for the id parcel only. `refresh_project` can ask for every parcel since `0678b29`, but `load_search_keys` (`scripts/refresh_awaiting_caches.py`) passes it only the first. With the full list the replay found all three. |
| Id-stem walk (F4) | It probes only between the held digits of a stem. 09503209 and 09210152 are one digit past the highest held one, and no 1130113x id was held. |
| Node resolver | It returns from the name step, because each date already had a case of another zone. It never reaches its own probe or its all-parcel search. |
| View pages, 168 list | They do not name the three ids. |

- The daily refresh would not have visited these projects even with the full list: no case of theirs
  awaits an approval. The whole-corpus checkpoint also marks both as finished.
- **The search guard is too wide for a search over every parcel.** It admits the searched parcel and
  its stem without a count test. Over the answers of these 17 projects it would admit 09703171 and
  10002011 (中正446-1) and 09701111 (蘭雅52), which are other applications on part of the land. The
  unit rule of the §8 gate admits none of them, and it accepts all 13 held cases that the id parcel
  does not return, the three above included.
- **The first and the last parcel together return 111 of the 112 own cases** that the parcels in the
  payload reach, against 99 for the first alone. The exception is 木柵623's 11509003 (664 only).
- The fix is the OpenSpec change `refresh-searches-every-parcel`: first discovery and the whole-corpus
  refresh ask for 2 more parcels per project and run, and `scripts/search_unit_parcels.py` covers the other
  projects. The daily refresh can do the same (`--extra-parcels`), but its default is 0 until the user raises
  it (optimization board, step 5f). An
  offline replay over these 17 projects found the three cases in its first 17 searches and nothing else in
  the other 343. The live round over the corpus is §10.14.
- **"No case" is an empty body with status 200**, not `[]` (two requests, 2026-12-23). A body that is not
  empty and not JSON is a block or error page, so a caller that remembers answers must not read it as empty.

**Limits.**

- 31 parcels gave no answer: 懷生段一小段 945–948, 木柵段三小段 691 and 26 parcels of 雙園段二小段. None
  is an id parcel, so the count of 5 does not depend on them. 木柵 691 could still be a parcel that
  finds all ten cases.
- **The handler stalls at times.** Most requests answer in 0.1–0.4 s, then a run of requests times out.
  The cause is not known. 945 failed on every try, once with a 45 s limit. A slow pass (one request
  at a time, a pause after each failure) got most of the rest. An unanswered request is not an empty
  result: record it as unanswered.
- "Held" is the payload's own list, so a case that is in neither the payload nor any answer is not seen.

### 10.14 One additional parcel for every project (2026-12-23)

**Question.** How many cases does the corpus miss because discovery and the refresh ask for the first
parcel of a unit only?

**Method.** `scripts/search_unit_parcels.py --apply`, one round: one additional parcel (normally the last
one) for each of the 600 payload projects that have more than one parcel. The first run stopped at its time limit of
30 minutes after 417 searches; a second run did the other 184. Together 601 searches, one of them a
repeat of the only parcel that gave no answer. Each found case was then compared with a live search of
the first parcel of its project.

**Result: 22 cases in 19 projects joined.** They are of two kinds:

| Kind | Cases | Projects | Per 100 searches |
|---|---|---|---|
| Listed under the additional parcel, not under the first | 11 | 8 | 1.8 |
| New application (審查中) that the first parcel returns too | 11 | 11 | 1.8 |

The first kind is what the first-parcel search misses:

| Project | Cases | What they are |
|---|---|---|
| 逸仙段二小段 151 | 09912101, 10306301, 10306304 | the three A區 cases, 施工中; only the other zone was held |
| 金華段四小段 455-3 | 09112270, 10912111 | the 概要 under the old first parcel 508; a withdrawn 變更 |
| 長安段二小段 63 | 09812041 | 概要, 已失效 |
| 振興段四小段 166-2 | 10211301 | the first 事業計畫 application under the old parcel 168-3, 已駁回 |
| 南港段一小段 619 | 09409282 | 概要, 已核准 |
| 市府段一小段 764-6 | 10810201 | 變更, 已駁回 |
| 雙連段三小段 689 | 09908061 | 概要 under the old first parcel 726, 已核准 |
| 萬慶段三小段 483-3 | 09408230 | 概要, 已核准 |

- **Every joined case is of its unit** (all 22 checked by name and lead parcel). No case has a second holder.
- **The second kind has another cause.** The daily refresh reads only the projects with a case that awaits an
  approval. These 11 had none, so a new application was not seen. The date of their last real read is not recorded: ten of the
  cache files carry the time of a local backfill (2026-11-15, `91f7088`), which asked the city nothing. The joined case makes the project a candidate again (89 candidates before the round, 100 after).
- **More parcels in the daily refresh would find little of the first kind:** it selected 1 of the 8 projects.
- The unit rule refused 480 different cases; 200 of them are held by another project. 41 of the other 280
  start at a parcel of the unit that was asked, for example 永昌段四小段 48地號等133筆 for 46-4. They look like
  earlier applications on another division of the land. They were not examined one by one.
- In three projects (振興166-2, 雙連689, 金華455-3) the case under the old first parcel joined the list, but the orphan
  rule compares the whole land core and refuses to draw it (0.35 against 0.70). The record carries a review flag.
- 文德段二小段 232: the rewards card then read the new application 11511010 (F 1,104.19) and not the approved
  10311011 (F 4,965.93), because `select_best_payload` takes the payload with the most fields. *Corrected the same
  day (`approved-case-supplies-card`): a case that is under review, withdrawn, rejected, lapsed or revoked supplies
  a card only when no other case has figures. 21 rewards cards and 19 implementation cards changed.*

**Speed.** 4.3 s per search in the first run and 3.0 s in the second, with a pause of 1 s before each request.
A round of 600 needs 30 to 45 minutes.

**The daily refresh with 2 additional parcels, one run by hand after the round:** 100 projects selected, 172
additional searches, 162 of them for a parcel not asked before (82 projects), 0 cases found. The step took
306 s, inside its limits. The round had already asked one additional parcel of these projects, so this
measures the second and third parcel of 82 projects, not the first.

**A second round (2026-12-23, 14:57 to 15:20):** one more parcel for each of the 468 projects that had only one
additional parcel asked and had more parcels left. 469 searches (one repeat after a time-out), 1 case found:
`11512001`, a new application (審查中) of 文林段三小段 838-1 that the first parcel returns too. The unit rule
refused 374 different cases.

| Additional parcel | Searches | Cases that the first parcel does not return |
|---|---|---|
| the first one (normally the last parcel of the cell) | 601 | 11 |
| the second and third (this round, and the daily refresh with 2) | 631 | 0 |

So the first and the last parcel of a unit find the cases that a parcel search can find. More rounds are not
worth their searches.

**Two cases that no parcel returns (found the same day, joined by hand).** 玉成段二小段 253-1 (16 parcels, each asked) has two
cases of its own that `get_project_4search` returns under none of them: `10405042` (擬訂, 核定 2022/01/04, 施工中) and
`10405044` (變更, 審查中). The city's district pages list both (`urotpe_district_pages.md`), and their headers
name the unit. So a parcel search with no own case is not evidence that a unit has no case. The unit held three
cases of its neighbours instead; they and six foreign cases of 大龍265-7 (§10.11) left the two projects
(`remove-foreign-cases`).

**Limits.** After the three, 9,287 parcels in 518 projects still have no answer. §10.13 measured on 18 multi-zone projects that the first
and the last parcel together reach 111 of 112 own cases; no such figure exists for the whole corpus.

### 10.15 The second section of eight units (2026-12-23)

**Question.** Eight projects have a 地號 cell with land in two sections. Does a search of the second section find a case that the
project misses (board step 5i)?

**Answer: no.** Each parcel of the second section was asked under its right section: 126 searches, 126 answers, 2026-12-23.

| Project | Second section | Result |
|---|---|---|
| 中正段一小段446-1 | 中正段三小段 | two old cases of other units: `09703171` (21地號等25筆, 2008, rejected), `10002011` (21地號等5筆, 2011, lapsed) |
| 玉成段三小段545 | 南港段四小段 | `11412065` (474-1地號等12筆, application of 2025-12-29, under review) |
| 康寧430-48, 康寧262, 成功3, 中正44, 公訓360, 崇仁新村711-3 | six others | no new case; `11310203` of 成功3 was known (see below) |

- A two-section unit files its cases under its first core. All its cases are found under the first section.
- `11412065` is not a case of 玉成545. That unit gave the site up in its change of 2020-09-14, and its count went from 20 to 4
  parcels. The site has a new application and no gazette row yet.
- Three more cases came back that no project holds. `11310203` (成功3, `…-臨沂段`, 審查中) is on the review list of
  `find_new_cases.py` already. `09308111` (rejected) and `09508171` (lapsed) are of 康寧段三小段469.

**Use.** Do not search the second section again for these units. The parcel list of a record holds its own section only
(`parcels-of-own-section`), because the search, the unit rule and the permit match read each parcel with one section name.

### 10.16 The six permit decisions without city evidence (2026-12-23)

**Question.** Step 5n kept the use permit of three projects and removed it from three others, and no local date confirmed the
decision (board step 5p). What does the city state, and whose building is each permit?

**Answer.** All six permits are of another building. The ten cases were read live (header and milestones, 20 requests). The city calls
each one approved (`業經本府核定`). It states no 開工日期 and no 使照核發日期 for any of them.

| Project | City case | Permit | Parcels of the permit | Own parcels on the same 母號 |
|---|---|---|---|---|
| 南港379-1 | `09607091`, `10808301` | 111使字第0145號 | 375-16, 531 | 375, 375-3, 375-4, 375-9 to 375-11, 375-13 |
| 雙連208 | `09512121`, `09512122` | 110使字第0179號 | 233 | 233-2, 233-20 |
| 金華455-3 | `10912112`, `09201071` | 108使字第0158號 | 515, 518-7, 519, 519-6 | 518-1, 518-3, 518-4, 518-8 |
| 長春773 | `10612221` | 114使字第0130號 | 775 | 775-1 |
| 中正68 | `10406282`, `10406283` | 112使字第0047號 | 66, 67, 73, 73-4, 84 to 87, 86-1, 89 | 73-3, 73-7 |
| 大業五小段1-2 | `11409039` (建照 2026/03/04) | 115使字第0077號 | 1-3, 1-11 | 1-2 |

**Cause.** The match compared the 母號 only. The permit files write the full number (`0375-0016`), so the match can compare it
(`permit-full-parcel-numbers`).

**Use.** A permit with no full parcel number of the project is not evidence about that project.

**One case stays open.** 福和165 shares 8 full numbers with 110使字第0068號, but that permit lists exactly the 26 parcels of 福和10-1.
Its own building is 105使字第0024號 (2016-01-26, start 2012-10-22, the dates of both portals). That permit names 10-7, 914, 915 and 916,
which the gazette never lists for 福和165.
*Closed by `permit-of-another-project` (board step 8m, 2026-12-28):* a permit whose licence is of a later year than the project's own
construction belongs to the project that holds more of its parcels. 福和165 then shows no permit, and the date of the portals stays.
