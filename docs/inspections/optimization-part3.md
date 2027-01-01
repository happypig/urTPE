# Optimization board — Part III: gen-2 viewer, plus appendix, corrections and provenance

> Part of the optimization board. The order table and the open questions are in `optimization.md`, the
> decided ones in `optimization-decisions.md`. Item ids (U, A, M, D, O, N) are unchanged.
>
> **The state of every item is in the "Status register" of `optimization.md` (started
> 2026-12-14).** The paragraphs below are true on their dates only.

## Part III — Gen-2 viewer: one `project_uid` for applications and approvals (O1–O9)

Eleven items. O1–O7 explore whether the current Viewer interface can be reused for a
generation-2 Viewer that holds district-page applications and gazette approvals under one
stable `project_uid`. O8 and O9 were added on 2026-11-20 from the design discussion. O10 and
O11 were added on 2026-11-21 at the user's request. They are proposals, and each one says
what was measured. Priority P3: it adds a source and an identity layer, and it waits for
Part II. Everything below was measured offline unless it says it made requests. The
2026-11-20 re-measurements read three live case headers (3 requests, read-only).
*Added 2026-12-25:* O12, O13 and O14, so there are fourteen items. The design of O8 is
[`docs/viewer/applications-page-design.md`](../viewer/applications-page-design.md), and it changed O4, O9 (part 2) and O10. "The design" below is that document.
*Added 2026-12-29:* O15, the fifteenth item.
*Added 2026-12-29, later on the day:* O16 to O19, and the talk about part C in O9.

### O1 — one `project_uid` for applications and approval records

**The question.** Can one Viewer show an application from the district pages and an
approval from the gazette as entries of the same project history?

**Measurement.** No repository code assigns a stable unit id across the two sources. The
Viewer keys on `project_id` (the slug of the latest approval's land core), and every node
carries `recno`. District-page rows carry neither. They carry `case_id`, `case_name`,
`district`, `place`, `implementer` and a status.

The Viewer holds three ids that the district tables do not: `11510011`, `11510014` and
`11510015`. They are not extra projects. They are the 松山 cases' own ids (O2).

| Identifier | Meaning | Stable? | Safe as a durable key? |
|---|---|---|---|
| `project_uid` | Stable id of one renewal unit | yes, if assigned by evidence | **yes** |
| `project_id` | Slug of the latest approval's land core | churns (~11% of families moved) | no |
| `case_id` | Taipei portal lookup key per application | four printed ids conflict (O2) | no |
| `recno` | Gazette row coordinate within one PDF | not assigned to district rows | no |

**Proposed form.** Each pending application and each approval record points to one
`project_uid`. One unit can hold several applications. A later `project_id` change never
moves the UID. The assignment lives in an append-only ledger, so a wrong match can be split
or merged later.

**Recommendation: build gen-2 on a new identity layer.** Do not reuse `project_id` or
`case_id` as the durable unit key.

**Built 2026-12-23** as the OpenSpec change `identity-ledger` (state: see the status register). The ledger holds
approvals only. Its first entries are O7. Applications come with O2.

### O2 — `case_id` is an application key, not a project key

**The question.** Can the Viewer's `links.taipei` set stay as it is under one `project_uid`?

**Measurement.** Four ids print two cases each on the district pages. The live header of
the printed id names only one of the two. For three of the four, the other id is known.
The Viewer holds `11510011`, `11510014` and `11510015` on the 松山 projects. On 2026-11-20
their live headers named the same 松山 cases whose rows the district tables print under
`11509011`, `11509014` and `11509015`. The case header answers under a different id than
the one the district table prints. This board does not say why.

| Printed `case_id` | Row A | Row B | Header of the printed id names | The id of Row B |
|---|---|---|---|---|
| `11509011` | 大同區 大同段一小段393地號等19筆 (品陽建設) | 松山區 敦化段二小段449-12地號28筆(原25筆) (金朋建設) | Row A | `11510011`; header application date 2026/08/31 |
| `11509014` | 大同區 圓環段一小段184地號等30筆 (柏合投資) | 松山區 寶清段二小段353-2地號等21筆 (A基地) (北碁建設) | Row A | `11510014`; header application date 2026/10/08 |
| `11509015` | 中正區 臨沂段一小段357地號等16筆 (璞永建設) | 松山區 寶清段二小段353-2地號等21筆 (B基地) (北碁建設) | Row A | `11510015`; header application date 2026/10/08 |
| `11510016` | 信義區 信義段二小段133地號等12筆 (友座建設) | 大安區 仁愛段五小段480地號等2筆(原1筆) (合作金庫資產管理) | Row B (大安) | not established for the 信義 row |

The headers of `11510014` and `11510015` carry the same case name, with no A基地 or B基地
suffix, so the headers do not tell the two apart. The pairing comes from the Viewer's
`candidate_names`: `11510014` is named `…(A基地及道路用地)` and `11510015` is named
`…(B基地)`. The district rows carry `(A基地)` and `(B基地)`. For `11510015` the names are
exactly equal. For `11510014` they differ by the suffix `及道路用地`. The Viewer holds both
ids on one project, `松山區-寶清段二小段-353-2地號等21筆`.

**Proposed form.** Each application keeps its own `application_id` and `case_id`.
`case_id` links to `r_progress_detail.aspx?case_id=<id>` for status. `project_uid` groups
applications by unit evidence, not by `case_id`. The four conflicts stay flagged. The
evidence above supports the three 11510xxx ids; this board corrects no id by inference.

**Recommendation: treat `case_id` as one application's portal key.** One project can hold
several `case_id` values. Do not group pending applications by `case_id` alone.

**Built 2026-12-23** as the OpenSpec change `application-identity` (state: see the status register). The four conflicts
are the same on that day's 3,670 rows. A name alone is no key either: 316 names stand under two or more ids.

*Decided and built 2026-12-25:* the key is the case number and the 行政區 of the page (O-D14, see O14), in place of the case number and the case name.

### O3 — meeting-label records cannot join projects

**The question.** Do the three `審議會` rows count as pending cases?

**Measurement.** All three sit in 大安區. Their headers repeat the label. They are not case
names, and no land core parses from them.

| `case_id` | 案名 | District status | Header status | Note |
|---|---|---|---|---|
| `11011301` | `516次審議會` | 事業計畫階段─業經幹事會審查 | same | no applicant, location or date |
| `11011021` | `511次審議會` | 事業計畫階段─業申請審議會審議 | same | same |
| `11010261` | `第522次審議會` | 事業計畫階段─業申請審議會審議 | same | same |

**Proposed form.** Keep them out of project counts. Keep them as labelled rows if gen-2
ever lists district rows verbatim.

**Recommendation: exclude meeting-label records from pending-project counts.** They need
separate review before any identity assignment.

**Built 2026-12-23** as the OpenSpec change `meeting-label-rows` (state: see the status register). The identity ledger
refuses a label as a member. If the city gives the row a case name, that is a new application (O2).

### O4 — the Viewer graph assumes `recno`; district pages have none

**The question.** Can `viewer/app.js` render district rows without changes?

**Measurement.** `viewer/index.html` and `viewer/app.js` read `project_id`, `anchor_recno`,
`member_recnos`, `nodes[].recno`, `published_date`, `implementation`, `rewards`, `edges` and
`links.taipei`. The pipeline fills every node's `recno` and every project's `anchor_recno`.
`viewer/app.js:147` checks `(node.links || {}).taipei` for badge membership. Line 935 uses
`p.member_recnos.length`. Line 1359 prints `共 ${p.member_recnos.length} 筆`. District rows
carry none of `recno`, `anchor_recno`, `member_recnos`, a gazette date, an approval stage or
an edge history.

**Proposed form.** Gen-2 can reuse the list layout and the graph drawing code. Its payload
differs:

- `application_id` instead of `recno` per row
- `application_date` instead of the gazette approval date
- a pending-review stage vocabulary instead of the gazette stage
- `links.taipei` still works as a `case_id` set for the detail link
- no `member_recnos`; use `member_applications`, or leave it absent
- no edges until an amendment links to a base application by unit evidence

**Recommendation: gen-2 needs its own payload and its own field handling.** Reuse the UI
components, not the schema. This step comes after O6 and O8.

*Corrected 2026-12-25 (the design, §1 and §7).* This step (17) comes before O8 (step 16) and after O12 (step 21), and not after O8. Two points above are
too strong. The unchanged `viewer/app.js` already drew 1,066 of the 1,070 pending units: it draws an application without `recno` as a dashed "orphan" node.
So gen-2 needs no viewer of its own. What stays of O4 is a small step: `escapeHtml`, `districtColor`, the windowed list and the dropdown move out of `init()` into
`viewer/ui.js`, so that step 16 and other pages use one copy.

### O5 — attach amendments to units by land core, through `membership_verdict`

**The question.** Can an amendment join an existing unit under one `project_uid`?

**Measurement (2026-11-20, offline dry run).** The existing `gate` policy of
`membership_verdict` (`urtpe/links.py:1582`) ran over the 497 active-review rows of the
district screen. Each of the 676 projects supplied one `Unit`: the land core from its
project id, the parcels and counts from its nodes. Only units of the same district were
tried.

| Rows | Result |
|---|---|
| 485 new (擬訂) applications | 484 match no unit. 1 matches one unit by the own-parcel rule: `11510012` → `信義區-雅祥段一小段-6地號等21筆`. The counts are equal (21). It is not judged. |
| 9 amendments (變更) | 8 match exactly one unit. 1 matches two: `11511010` matches `內湖區-文德段二小段-232地號等4筆` by land core and `…-231-3地號等4筆` by the own-parcel rule (equal count 4). |
| 3 meeting labels | no land core parses |

By district, section and first parcel, each of the nine amendments names a unit that the
Viewer already holds. Three of the nine (`11509011`, `11509014`, `11509015`) are the 松山
rows of O2. The Viewer holds them under `11510011`, `11510014` and `11510015`. The district
screen counted them as absent for two reasons. The printed id differs. The probe also
compared names against node case names only, and it did not read `candidate_names`.

**Recomputed 2026-11-20** on the saved distinct rows and the current payload, with the
candidate names read. The active-review rows fall from 497 to **493**, and those outside the
168 list from 421 to **417**. The new applications stay at 485. The amendments fall from
nine to **five**. Four are held in the Viewer under another id and drop out: `11508005`
(`10806012`), `11509011` (`11510011`), `11509015` (`11510015`) and `11505026`
(`11510009`). `11509014` stays because its name differs by a suffix. So O5's population is
five amendments that the Viewer lacks and four that it already holds under another id.
The table above ran on the older screen, so its first row and third row are unchanged.
Also, 387 of the 485 new applications sit in a section where the Viewer holds a
unit, on other parcels. Those are separate units, not amendments.

Two limits. The unit's land core came from the project id, not from the cache. The
own-parcel rule is the one whose width Batch F measured (F7, M-series below): it can admit
a neighbour. The ambiguous row `11511010` shows it.

**Re-measured 2026-12-24** (12 requests to the district pages, 3,670 rows, payload at `405f42f`, read-only).
The applications under review are the rows with one of the eleven phrases of
`docs/portals/urotpe_district_pages.md` §5, without the three meeting labels: 621.

*The parcel number.* The user pointed out that 文德232 (232, 232-14, 232-15, 232-16) and 文德231-3 (231-3, 231-4,
231-6, 232-4) share no parcel. `11511010` fitted both because the own-parcel rule also reads 232-4 as 232, the
number before the hyphen. Three rules were compared:

| Rule | Approvals that fit two projects (of 1,457) | Remark |
|---|---:|---|
| the `gate` policy | 12 | |
| full parcel numbers only | **5** | 福和10-1 with 福和165 (3) and 萬隆519 with 萬隆623 (2): both units own the same full parcel |
| a land-core match wins | 0 | puts 編號 983 and 423 on 萬隆519, while 萬隆623 holds them |

The short number gave false matches only. In the district rows it added a wrong neighbour to 12 cases (文德232: 5,
南港531: 6, 寶清57: 1). With full numbers all 12 fit one project, and no approval or city case loses its only fit.
Of the 1,457 approvals, those that `identity.draft` leaves for a person fall from 35 to 28.

*Added 2026-12-25 (step 24):* 福和165 no longer owns 10-1, because its latest approval does not hold it. 福和10-1 fits one
project, the last count is 25, and 萬隆519 with 萬隆623 is the only pair with the same full parcel, until the next ingest joins the two.

With full parcel numbers, the 621 applications are:

| Kind | Fits one project, held | Fits one, not held | Fits none, not held | Fits none, held by its id |
|---|---:|---:|---:|---:|
| 變更 | 99 | 4 (`11505026`, `11509011`, `11509014`, `11509015`) | 0 | 0 |
| 擬訂 | 26 | 4 (`10405281`, `11310201`–`11310203`) | 486 | 2 (`11501007`, the 信義 row of `11510016`) |

None fits two. `11510012` fits no project: the match with 雅祥6 in the table above was a count (21筆) read as a
parcel (fixed in `40c555b`). Five of the nine amendments are now held under their printed id: `10405044`,
`11508005`, `11509024`, `11511007` and `11511010`.

*The applicant.* The user asked to compare the applicant for units that have no approval. The district table prints
it (實施者), and 6 of the 486 new applications have none.

| Question | Result |
|---|---|
| Does it change between two filings before the first approval? | in 121 of 925 steps (13%), spelling variants included |
| Does it change between two approvals? | in 88 of 776 steps (11%) |
| Two held cases of one section, different land cores, the same applicant: the same project? | in 21 of 287 pairs (7%) |
| The nine amendments: is it the implementer of the unit's latest approval? | yes in 8; `11508005` prints none |

So the applicant cannot replace the parcels. 聖得福 has three applications under review in 文德段二小段 (521, 546-6 and
570). 雙連段一小段3地號等44筆 went from 大陸建設 to 皇翔建設. But it finds what the parcels miss: 青年段一小段136 was rejected,
and the same applicant filed 136-3 for the same place.

The 1,545 applications that fit no project and that no project holds form 1,071 groups by land core; 472 groups have
a case under review. No group has two applicants under review at the same time.

**Proposed form.** Add one named policy to `membership_verdict` for "application to unit".
Add a golden table over the nine amendments and the one new application. Pair an
amendment with its base unit by:

1. the land-core rule of the `gate` policy,
2. the same district and section,
3. a shared implementer where the district row carries one,
4. manual review for every ambiguous match and for the conflicting ids.

Do not use `case_id` equality. A基地 and B基地 stay separate applications inside one unit's
pending history.

*Corrected 2026-12-24: the form of the policy, after the two points above. O-D2 does not change.*

1. Against a project: the same district and section, and the land core or a **full** parcel number (with the count
   rule). If only the number before the hyphen fits, a person decides. Two units, or a conflicting id, go to a
   person. The applicant is shown as evidence and never decides.
2. Between applications without a project: the land core makes one pending unit, also when the applicant changed
   (the change is marked).
3. A different land core, the same section and applicant, an earlier group whose cases all ended, and a later filing
   under review: "possible same unit", for a person (25 pairs on 2026-12-24). The rule never joins them.
4. Two applications under review with different land cores are two units. A blank applicant is no evidence.
5. `search_guard`, `gate`, `offer` and `node_tier3` do not change. `identity.draft` uses the new policy for its
   doubt check, with a delta to `renewal-unit-identity`.

**Built 2026-12-24** as the OpenSpec change `application-to-unit` (state: see the status register). Two figures differ from the ones above. 1,546
applications fit no project and are held by none, and 487 of them are under review: the 信義 row of `11510016` is one, because the project that holds
that number holds the other case. "Possible same unit" gives 24 pairs and not 25: a 25th needs the status 無 to count as ended (北投振興23 / 15).

**Recommendation: match by land-core evidence, through the one membership function.** Wait
for D11 and M4: if S5 moves onto the gate rule, this policy moves with it.

### O6 — a separate pending dataset is the safe first shape

**The question.** Should pending applications merge into the approved-project graph?

**Measurement.** The approved graph has strict invariants. Every node has `recno`. Every
project has `anchor_recno`. Stages are gazette-approval stages. The tripwire and coverage
guards run over the emitted caches. A row with no `recno` in that graph corrupts it
silently rather than raising.

**Proposed form.** A separate dataset, for example `projects.pending.json` (name to be
decided), keyed by `project_uid`, holding:

- one entry per pending unit,
- one entry per application: `application_id`, `case_id`, status, district, applicant,
  location, application date,
- links to an approved Viewer project only where evidence supports it,
- flags for conflicting ids, missing headers and meeting-label names,
- the observation time, so the age of a status is visible.

The Viewer can render both datasets from one shell page. They remain two payloads with two
contracts. Acquisition stays separate from ingestion (`gazette-cadence`): the poller of
district pages must not write the emitted dataset.

**Recommendation: keep a separate pending dataset.** Merge only after the identity ledger
and the membership rule have run on known approvals. Refresh it at the pace of A6.
*Corrected 2026-12-23: at its own cadence (O-D6, ratified 2026-11-22). O6 does not wait for A6, which is parked.*
*Corrected 2026-12-24: "keyed by `project_uid`" holds only for an application that fits a project in the identity
ledger. The 486 new applications have no uid. They are keyed by `application_id` and grouped into pending units by the
O5 rule, and a group number is not an identity. The dataset keeps all applications, with a mark for those under
review, because O8 must show the ended ones too. The district table gives no application date: the field stays empty
with a flag, and O6 makes no header request.*

**Built 2026-12-24** as the OpenSpec change `pending-dataset` (state: see the status register): `pending/projects.pending.json`, made by
`scripts/pending_applications.py`. It holds 3,667 applications in one list, 1,070 pending units and 24 pairs. The known limit of O2 is settled: a corrected number is reported with its new one.

### O7 — gen-2 proof population: the nine matched units

**The question.** Which units prove the UID design without guessing?

**Measurement (2026-11-20).** The nine amendments of O5 name nine applications on eight
units, plus one conflicting id on a ninth unit. Each unit exists in the Viewer.

| Viewer project | Application | Note |
|---|---|---|
| `北投區-大業段三小段-184-1地號等10筆` | amendment `11509024` | application date 2026/09/22 |
| `南港區-玉成段二小段-253-1地號等16筆` | amendment `10405044` | header status moved on to 業經幹事會審查 |
| `內湖區-文德段二小段-232地號等4筆` | amendment `11511010` | **ambiguous** under the own-parcel rule (O5) |
| `內湖區-東湖段一小段-14-2地號等1筆` | amendment `11508005` | no applicant on the district table |
| `大同區-雙連段三小段-98地號等25筆` | amendment `11511007` | `等25筆(原23筆)` |
| `松山區-寶清段二小段-353-2地號等21筆` | amendments `11509014` (A) and `11509015` (B) | held as `11510014` and `11510015`; one unit, two applications |
| `松山區-敦化段二小段-449-12地號等28筆` | amendment `11509011` | held as `11510011` |
| `大安區-仁愛段一小段-92地號等11筆` | amendment `11505026` | no header row on the live check |
| `大安區-仁愛段五小段-480地號等2筆` | conflict row `11510016` | the 大安 row; the 信義 row has no Viewer unit |

These units cover the amendment shapes and the one conflict whose second id is not
established. The other three conflict rows (大同 393, 大同 圓環184, 中正 臨沂357) and the
信義 row have no Viewer unit. They are new applications.

*Corrected 2026-12-24: `11511010` is not ambiguous with full parcel numbers (O5), so the rule decides the approvals of
all nine units. For a person: the four conflicting ids (`11509011`, `11509014`, `11509015`, `11510016`) and `11505026`,
whose exact name also stands under `11510009`. `identity_ledger.py draft` cannot limit a rule-made draft to named units
yet.*

**Recommendation: prove gen-2 on these nine units first.** Add units only by user decision
after each match is checked.

**Built 2026-12-24** as the OpenSpec change `draft-named-units` (state: see the status register). The draft, the evidence for the five and
the append commands are in [`identity-draft-2026-12-24/`](identity-draft-2026-12-24/README.md). The rule decided 18 approvals and 33 applications.
Exactly the five above are for a person. The proof ran on a temporary ledger. The user decided the five
as recommended, and the live ledger holds all 23 entries since 2026-12-24.

### O8 — what the gen-2 Viewer shows

**The question.** What does a reader see once one unit holds both pending applications and
approvals?

**Measured 2026-11-20.** The district table gives each application one of many statuses. The
mix over the 3,655 rows is far wider than "pending":

| Status in the district table | Rows |
|---|---:|
| 業經本府核定 / 業經本府核准 | 726 / 236 |
| 事業概要業已失效 | 498 |
| 實施者自行撤回 / 申請人自行撤回 | 364 / 75 |
| 執行階段 (completed, finished, under construction) | 295 / 259 / 194 |
| 業經本府駁回 | 236 |
| 業已提出申請審查 | 178 |
| 無 | 120 |
| 業已辦理公開展覽 | 102 |
| 業經幹事會審查 | 85 |
| 業申請幹事會審查 | 45 |

The 168 list holds 468 of the 3,651 district ids (12.8%). So an application can end
approved, withdrawn, rejected or expired. A gen-2 page must show all of these. It must not
call every district row "pending".

**Proposed form (not measured).** One timeline per unit. Each application is one entry.
Each approval is one entry. An entry carries its source: the district table, the live
header, or the gazette. The reader sees:

- a filter for pending only, approved only, or both;
- a filter for the review stage (the eleven phrases of the screen) and for the closed
  outcomes;
- the district, applicant and location;
- a link to `r_progress_detail.aspx?case_id=<id>`;
- a flag on a conflicting id, a missing header or a status that the district table and the
  header disagree on (82 of 495 active rows on 2026-11-19).

A district status and a gazette approval stay on separate lines. A pending application must
never read as an approval. The district table and the header are two observations. Store
both with their times, and do not pick one as the single current status.

**Limits.** An application can end withdrawn or rejected and never reach a gazette.
Several applications can run in one unit at the same time (O5: A基地 and B基地). A wrong
`project_uid` needs a split entry in the ledger, so the ledger must support split and merge.

**Recommendation: design the page from the status mix, then build a read-only page on the
pending dataset.** Do this after O6 and O7.

**Designed 2026-12-24 and 2026-12-25, and decided by the user (O-D9, O-D12, O-D13).** *This replaces the proposed form and the recommendation above where they differ.*
Gen-2 is **the existing viewer and no page of its own**. The first design proposed a page of its own, and the user did not accept it.

- **One list, two looks.** 681 projects and 1,081 units without a project (reading of 2026-12-24). An application has a dashed dot and a dashed violet bar, in the list and in the table below the graph.
- **First view:** the projects and the 473 rows under review (472 pending units and one case for a person), the newest date first. The 608 other units are one click away.
- **One graph and one table for both.** The case number alone is no key, because four numbers name eight cases. The key is the case number and the 行政區 (O14).
- **Filters** in groups: 顯示, 共用, 核定, 申請, 排序. One application must pass all filters of 申請.
- **The newest case under review is open below the table**, with its dates, plan data and rewards from the 審議平台. The cards of the approved case stay.
- **Two observations, each with its source and its time:** 「目前辦理情形（更新處列表）」 and 「目前辦理情形（審議平台）」. They differ for 105 of the 574 newest cases under review.
- **The kind in the case name selects the application date** (O-D12). All 2,051 held cases have the date that the rule asks for.

*Decided 2026-12-25 (O-D13):* in 7 cases the 審議平台 says 自行撤回 or 駁回, and the list still says 審議中. They stay under 審議中, with a warning in the row and in the detail.

**Form.** An OpenSpec change on `viewer/app.js` (step 16), after O12 and O4.

**Built 2026-12-25** (`applications-in-the-viewer`). Without application data the page is the same as before, so the change can go to `main` before step 14b. The design, §10, lists what differs from the mock.

### O9 — fit the pending lane into the ETL and the update cycle

*Split 2026-12-24 (O-D8). Part 1 (step 14) is a daily local run: read the pages, compare, build when needed, record. It does not join the
gazette cycle, so the row U1 below does not apply to it: the cycle gains no step. Part 2 (step 14b) is the publication (U5, U6), and it runs with O8.*

**Part 1 built 2026-12-24** as the OpenSpec change `pending-daily-run` (state: see the status register). U3 as built: the row check counts the applications that are gone,
and not the rows, because new rows hide a loss. More than 5 on one page is a refusal. No header is asked, so the "header check" of Lane B does not exist.

**The question.** If the district tables join gen-2, what changes in the full ETL and in the
Part I cycle?

**Proposed form.** Gen-2 adds a second lane. It does not change the first.

```text
Lane A (approved, unchanged)  poll_gazette → archive → ingest → refresh → rebuild → payload
Lane B (pending, new)         district crawl → snapshot → parse + dedup → header check
Join   (new, after rebuild)   identity ledger + membership policy → pending dataset
Publish                       post_ingest_check → one commit → push → check_deploy
```

Lane B follows the existing rule that acquisition never ingests. The crawl saves a
snapshot, as the 168 poller does. A separate step builds the pending dataset. The approved
graph, `projects.json` and the four PDF-derived layers do not change.

**Effect on Part I.**

| Item | Effect |
|---|---|
| U1 | The cycle gains a second acquisition step (the district snapshot) and a join step after the rebuild. A new gazette hash or a new district hash can start a cycle. |
| U2 | Three new layers: the district snapshot (owner: the crawler), the pending dataset (owner: the join step) and the identity ledger (owner: a person appends). |
| U3 | The processed-state record names both hashes and the payload revision the join step read. The crawl needs a completeness gate: all 12 districts fetched, no rejected rows, and a row-count check against the last snapshot. On failure it writes nothing. |
| U4 | A Lane B failure stops Lane B. Lane A may still publish. The old pending file stays and is marked stale (O-D4). |
| U5 | *Replaced 2026-12-25; before, this row said that the pending dataset joins the commit's owned paths.* There are two ways of publication, each with its own commit. See "Part 2 designed" below. The files of the pending lane must **not** be in `cycle.OWNED_PATHS`, because a failed publication would then stop the gazette cycle (exit 6). |
| U6 | New proofs: an unchanged district hash causes no rebuild; Lane B writes nothing under `data/`; the pending file names its payload revision. |
| U7 | The district hash is a better trigger for a city-only cycle than the 168 hash, which covers 12.8% of district ids. Option B then means a district-hash cycle that runs Lane B and the join only, with no PDF layers. |
| U8 | No change. An ambiguous match goes to a person through the ledger. |

**The identity ledger follows the correction ledger.** `correction-ledger` entries are
append-only, keyed on land core and approval date, never on 編號, and a mistake is
corrected by a superseding entry. The 14 entries on file carry `match_land_core`,
`match_iso_date`, `field`, `to`, `why`, `by`, `at`, `supersedes` and the two merge
flags. An identity entry needs different fields (a `project_uid`, the evidence and a
split or merge action). Decide that in O-D1.

**The full ETL from scratch** gains Lane B: crawl, parse, dedup, screen, header check,
match, ledger, emit. `docs/pipeline/etl_process.md` §11 needs a matching section. It stays
untouched until a change opens.

**Measured 2026-11-20:** a re-run of the crawl gave the same counts as 2026-11-19: 3,655
rows, 3,651 ids, 497 active-review rows. I compared counts only, not row content.
**Not measured:** how often the district tables change, and how long a full header pass
takes. O-D6 waits for the first.

**Recommendation: build the pending lane as its own lane, with its own tree and lock.**
Open it as one OpenSpec change after O6, because it extends `gazette-cadence`.

**Part 2 designed 2026-12-24 and 2026-12-25 (step 14b; O-D10; the design, §6).** The user decided the two ways. The snapshot, the rules of the publisher and the regular read of the
審議平台 are proposals, and the OpenSpec change settles them.

| | Applications without an approval | Applications of a project with approvals |
|---|---|---|
| File | `viewer/applications.data.js` and `viewer/applications.stamp.js` | `viewer/projects.data.js` and `data/projects.json` (`links.applications`, `project_uid`) |
| Who commits | the pending lane, each day after its run | the gazette cycle, with the emission |
| Age | less than a day; a banner after 36 hours | up to the next gazette (7 to 12 days between the last emissions); the page prints the time |
| Applications on 2026-12-24 | 1,601 | 2,066 |

- **The line between the two:** an application is in the daily file, unless its `application_id` stands in the published payload. The question is not "is it approved?" and not "does the payload know the number?".
- **The snapshot.** The cycle and the sweep rebuild the payload with `--from-js`, and the loader keeps none of the new fields. The sweep's publisher refuses every change that is not a national link (A11).
  So the ingest copies the newest good reading, with the UIDs of that moment, to a git-ignored `data/applications_snapshot.json`, and each rebuild reads only that file. The pending lane itself still writes nothing under `data/` (O-D5).
  Without a good reading, the ingest keeps the old snapshot with its time, and the cycle goes on (O-D4).
- **The answers of the 審議平台.** The order needs the application date, and the open case needs its details. The district pages have neither. The cache holds 98 of the 101 newest cases of the projects, but only 6 of the 473 units.
  A read of 470 cases on 2026-12-25 (1,880 requests, 35 minutes, no failure) gave the date for 470 of the 473 units. For the regular run: a first read that a person starts, then about 70 cases each day.
  The case name decides if an answer belongs to the case: `11510016` opens the other case of that number.
- **"The approved graph, `projects.json` and the four PDF-derived layers do not change" (above) is no longer true for `projects.json`:** its projects get two new fields. The TSV files do not change.

**Before step 14b: the key of an application (step 23, O14).** The links, the snapshot and the identity ledger hold it. The user decided it on 2026-12-25 (O-D14). *Built the same day:* the change `application-key` (see O14).

**Part C: the talk of 2026-12-29 (O-D17). The user decided on the same day: no.** Part C moves the applications of approved projects from the daily file into the payload. The user asked for the reasons, and whether a nightly replacement or a join is better.

| | Applications of approved projects, 2026-12-29 |
|---|---:|
| in the daily file | 2,111 |
| on a gazette circle of the payload | 1,512 |
| on a dashed circle of the payload | 546 |
| drawn from the daily file only | 53 |
| drawn in two projects | 0 |

- **What the page does today.** It joins the two files each time it loads (`mergeRows`, by case number and 行政區) and draws one circle for each case. The payload gives the approval, or a short record of the case. The daily file gives the word of the city's list, the applicant and the marks.
  So the same case in both files is two facts and no error. When the two sources of the city disagree, the page shows both and names them.
- **Why not part C.** (1) The reader gets nothing new. (2) The short record stays in the payload, so the case still stands twice. (3) The rebuild of the gazette night gets one more step; today a fault of the applications cannot stop a gazette.
  (4) The download does not get smaller: 1,285 KB today and 1,314 KB with part C, compressed (measured for the design on 2026-12-25). (5) The word of the list would get as old as the gazette, so the page would first need the rule "the newer reading wins". (6) The UIDs do not need it (O18).
- **What a no costs.** Without the daily file the page shows no applications. `projects.json` alone does not hold them. The daily file stays at 3 MB and not 1.5 MB.
- **No reason for or against:** the status of the 審議平台. For approved projects it is not newer without part C either (O16).
- **Also examined: the 03:00 job replaces the applications in the payload each night. Not recommended.** The payload belongs to the paths of the cycle, so a failed night can leave a change that stops a gazette (`dirty_tree`). It is against O-D4 and O-D5. The dataset names the digest of the payload, so a write would make it
  old at once. And the loader of `--from-js` keeps none of the new fields, so the next rebuild would lose them (D8 of the design; not tried). Step 8 will write the payload at night, with a safe way back of its own.
- **Also examined: the word of the daily file in the list of links and in the lines of succession. Not recommended.** The two words come from two sources. `11112064` (百齡212-1) reads 自行撤回 at the 審議平台 and 業已辦理公開展覽 in the list. Only a label is missing (O17).
- **After the no:** task 8.1 of the change takes the two requirements and the groups 6 and 7 out, and point 7 of O15 falls away.

### O10 — a reconciliation page: from the release-diff count to the Viewer count

**The question.** The release-diff report and the Viewer give two counts for the same
gazette. Which steps lie between them, and how does a reader see each step?

**Measured 2026-11-21** (payload at `6b97a83`, report of 2026-11-20 02:06 +08:00):

| Step | Projects | Records | Owner |
|---|---:|---:|---|
| `docs/release-diff.html` reads the 2026-11-12 PDF | 674 | 1,444 | `scripts/release_diff_report.py` |
| The reader refuses 4 truncated rows (編號 194, 1011, 1137, 1212) | — | — | already inside the report as "excluded" |
| Ingest completes those 4 rows from the city API (`recovery` nodes) | +2 | +4 | `--recover-truncated` |
| The Viewer payload | 676 | 1,448 | `data/projects.json` |

The four recovery nodes carry the same four 編號 that the report excludes. Two of them
make a project that has no other record (`中正區-永昌段四小段-46-4地號等117筆`,
`南港區-南港段一小段-720地號等105筆`). The other two join a family that the PDF already
holds (萬華 雙園段二小段-505, 文山 萬隆段二小段-623). So +4 records and +2 projects.

The 14 ledger entries do not move either count. The report applies the same ledger to every
release, so both sides hold it.

*Read again on 2026-12-14: see the status register (row "O10 step 3"). The defect is still
there. The note now reads "653 個家族是復原列自行成立的" (page read 2026-12-14).*
*Read again on 2026-12-16: the page of the 2026-12-09 gazette shows no gap note, because that
payload has no recovered rows. The defect stays in the code, now at
`scripts/release_diff_report.py:670-683`, and shows again with the next recovered row.*
*Read again on 2026-12-25: "the ledger entries do not move either count" holds only when the ledger did not change after the
ingest. The report applies the ledger of today, and the payload holds the ledger of its ingest: 680 against 681 on
2026-12-24. The chain is now the first section of `docs/release-diff.html` (change `gazette-count-chain`, the user's choice
instead of a page in the Viewer).*

*Fixed 2026-12-23 (`gap-note-one-key`): see the status register.*

**A defect in the report, found while reading the step above.** The gap note on
`docs/release-diff.html` says "652 個家族是復原列自行成立的". The right number is 2. The
code (`scripts/release_diff_report.py:656-668`) builds the PDF-side key from the 案名's land
core (`content_key()`) and the payload-side key from the normalized 地號 cell. The two keys
have different shapes, so 652 of 676 projects find no match. The note then lists them as
"created by recovery". The page names 652 families under a total that moves by 2. I read the
code and the printed note. I did not re-run `_render_payload_note` with a corrected key.

**Proposed form.** A page in the gen-2 Viewer, "數字從哪裡來", that walks the chain above for
the current payload. Each row names its step, its owner, the count in, the delta, the count
out, and the rows that make the delta (編號, land core, approval date). It reads the
payload and the archive. It holds no copy of the numbers.

It extends to the pending lane (O9) with a second chain: district rows (3,655) → distinct
`case_id` (3,651) → active-review rows → rows outside the 168 list → pending units. The
page shows each step with the same layout.

*Replaced 2026-12-25: the pending chain above.* It counts `case_id`, which is no key: four numbers name two cases each (O2), so the chain loses four applications. The rows outside the 168 list are not a step
of the publication. This chain counts applications, and it adds up (reading of 2026-12-24 07:33):

```text
3,670 rows of the 12 pages  −  3 meeting labels (O3)  =  3,667 applications
3,667  =  2,101 in a project  +  20 for a person  +  1,546 without a project (1,070 units)
3,667  =  2,066 in the payload  +  1,601 in the daily file
621 under review  =  22 with a gazette approval of that case  +  599 without one
```

The third line needs step 14b, so the pending chain comes after it, as step 19b. The gazette chain does not wait: since 2026-12-25 it is step 19, a section of `docs/release-diff.html`.

**How the page mitigates the gap.**

1. **Name the delta.** A reader who sees 674 and 676 finds the two projects and the four
   rows that explain them.
2. **Refuse a chain that does not sum.** `post_ingest_check.py` (or the page build) checks
   that read count + recovered rows = the Viewer's record count, and read count +
   recovery-only projects = its project count. A mismatch stops the page. It does not print
   an estimate.
3. **Fix the report first.** Use one key shape on both sides of the comparison. Add a test
   that the "created by recovery" count equals the project delta.
4. **Show what the report cannot see.** The report reads PDFs only. The page says so and
   points at the stages after the PDF: recovery, targeted refresh, ledger.

**Form.** Step 3 is **fix only** and independent of gen-2: it can land now. Steps 1, 2 and
the pending chain are a design, then a read-only page, after O6 and O8.

**Not measured:** whether the chain still sums for the older releases. The report re-reads
them under today's reader, so recovery rows there are not tied to a payload.

**Recommendation: fix the 652 note first. Then add the chain as the first page of gen-2.**

### O11 — marks on patched values, with the original value on hover

**The question.** The Viewer shows a value that a patch changed. How does a reader tell, and
see what the city printed?

**Measured 2026-11-21 on the 1,448 nodes of the payload at `6b97a83`:**

| Patch | Where it is today | Count | Original value in the payload? |
|---|---|---:|---|
| API completion of a truncated row (`recovery`) | node field `recovery` | 4 nodes | no. The node holds the completed 地號 cell. The printed fragment is not kept. |
| Cleanse fix (`auto_fixes`) | node field `auto_fixes` | 13 nodes | partly. `name_raw` keeps the printed 案名. It differs from `case_name` on 37 nodes, more than the 13 fixes. |
| Manual correction (`corrections.jsonl`) | outside the repository | 14 entries | no. An entry holds `to` and `why`, not the old value. |
| Review flag (`review_flags`) | node field | 322 nodes | not a patch. A flag names a doubt and changes no value. |

*Corrected 2026-12-24 (step 20):* the four `recovery` nodes kept their printed fragment, so the recovery changed no value on them. The cells of the PDF and the nodes of
the payload are equal in all four, at `6b97a83` (gazette 2026-11-12) and at `8a547f9` (2026-11-25). The payload of 2026-12-17 has no such node, because the city
printed the cells in full.

So a hover with the original value needs data that the payload does not carry. `auto_fixes`
holds a reason only, as text (for example "案名補事業(都市更新計畫案簡寫)", 10 nodes). The
ledger records the new value and its reason, not the value that the PDF printed.

**Proposed form.**

- One mark per patched value, in three kinds that look different: 復原 (API), 自動修正
  (cleanse) and 人工修正 (ledger). A fourth mark, 待查, is for a review flag. A flag must not
  look like a patch.
- On hover or focus: the original value, the new value, the reason, the source and the date.
- A touch screen has no hover. The mark must also open on tap, and a `title` attribute alone
  is not enough.
- The mark goes on the field it changed (案名, 地號, stage, date), not on the whole node.

**Where the original value lives (O-D7).** A sidecar file, keyed by land core and approval
date (never 編號), built at emission from its sources. It does not rewrite
`projects.json`. A node field is the alternative. It changes the gen-1 payload shape, so it
needs an OpenSpec change under `history-graph`.

**Limits (corrected 2026-12-24).** This item said that a person must supply the originals of the 14 old ledger
entries. That was wrong. The ledger is applied again on every PDF ingest, to records that were just read, so the value
that it replaces is in hand each time, for an old entry too. The ledger has 15 lines: 6 field corrections and 9 merge confirmations (one of
them superseded), and a confirmation changes no value. All six originals are read from the gazette of 2026-12-17. They are the values that
the pipeline *read* from the print: `stage`, `stage_index` and `land_count` are parsed from the 案名, and the date is in ISO form. So the ledger
needs no new field. An original that is not known is still "not recorded", and never inferred.

**The key (2026-12-24).** The land core of the 案名 and the approval date, both as the payload shows them, as in the identity ledger (O1). For 德惠813-1 this is
the corrected 2018-05-10, and the printed 2017-05-10 is the original of its `date` entry. Two keys of the 2026-12-17 gazette name two records each (逸仙294-4 and
民生134-6). The entry says so, and the 案名 decides.

**The fourth source (measured 2026-12-24).** This item said that nobody measured whether the payload carries the cross-release completion. It does.
The payload of 2026-11-25 had 18 地號 cells that the reader completed from the gazette of 2026-08-11. The payloads of 2026-12-09 and 2026-12-17 have none. The
user decided on the same day that the sidecar covers this source too (`completion`). Part 2 needs a mark for it: it is the kind 復原, but from a gazette and not from the API.

**Form.** In two parts since 2026-12-24. Part 1 (step 20) is the OpenSpec change `patched-value-sidecar`: a PDF ingest writes `data/patched_values.json`, which is
git-ignored. Part 2 (step 20b) is the mark and the hover, after O6 and O8. It must first decide how the file reaches the page, because no publisher takes it.

**Recommendation: record the original value at apply time, in a sidecar keyed by land core
and date. Then draw the marks from it.**

### O12 — the change boxes of the history graph

*Added 2026-12-25 (step 21), from two points of the user on 2026-12-24.*

**The question.** Does a reader see which node a change box (異動摘要) belongs to, and can the reader compare the sections of one node (A／B 基地)?

**Measured 2026-12-24** on the 681 projects of the payload of 2026-12-17, in a window of 1,500 pixels. "New" is the mock of the design.

| | Today | New |
|---|---:|---:|
| Lines from a box to its node that a reader can see | 0 of 964 | 964 of 964 |
| Lines that end at their node | 539 of 964 | 964 of 964 |
| Projects with a label or a box that is cut off | 92 | 0 |
| Nodes with two or more sections, drawn side by side | 0 of 44 | 44 of 44 (19 projects) |

**The cause.** `viewer/app.js:1547` draws the line with the class `callout-leader`, and no style sheet has a rule for that class. The spec `viewer-graph-layout` already asks for a line to the
node's own circle, so this is a defect. The smoke check compares coordinates only, so it could not find it.

**Form.** An OpenSpec change on `history-graph` and `viewer-graph-layout`: a dashed line to the circle, one column for each section, and a canvas that cuts off nothing. It needs no new data. A new check must show that the line is **visible**.

**Limit.** The text gets smaller in 8 of the 681 projects, by 17% at most. It gets larger in 642.
*Measured again 2026-12-25, on the change itself:* smaller in 4, by 10% at most, and larger in 653. The canvas now follows the longest label, and the free place that it kept beside the execution dates is gone. The 44 nodes with sections draw
38 boxes: 6 nodes repeat the values of the node before, and such a node has no box. All 92 cut-off labels were execution dates with a permit number.

### O13 — a UID for each unit under review

*Added 2026-12-25 (step 22), from a decision of the user on 2026-12-24 (O-D11).*

**The question.** Does a link to a unit still work after its approval, and after the city corrects a case name?

**Measured 2026-12-24.** 472 of the 1,070 pending units are under review. None has a UID, because `identity_ledger.py draft` makes no entry for a unit without a project. A link uses the `application_id` of the newest application. It
still opens after the approval, inside the project.
*Corrected 2026-12-25:* with the key of O14 the link also opens after the city corrects a name. A UID still adds two things: it stays the same when the city corrects the **number**, and it names the whole unit and not one application.

**Proposed form.** Extend `draft` to pending units. The ledger format allows it already. Checked in memory: a later approval can join the same UID, and after a `merge` entry the application has the UID of the project.
A merge retires a UID, so the published file must also give the retired ones. The user appends (O-D1). New units come with each reading, so this is a regular act and not one time.

**Limits.** The 598 other pending units get none. The UIDs of the 664 approved projects are another item with no step (see the status register): the existing rule drafts them, after step 23 (O14) and after the next ingest of a gazette, which joins 萬隆519 and 萬隆623.

*Added 2026-12-29, from a trial in memory on 2026-12-28 (the unit 福和段二小段60-19地號等6筆, three applications, one invented entry).* The sentence "The ledger format allows it already" is right, but the format alone is not enough:

- `pending_dataset.build()` gives the three applications the action `unit` with an empty `project_id`. The unit leaves the pending units (1,072 to 1,071), and its pairs of "possible same unit" go with it.
- `application_records.document()` then makes three units of one member each, and `problems()` reports nothing.
- `identity.draft()` does not look at a uid that only applications have. An invented later approval of the same land gets **another** uid, and nothing goes to a person. After that, the three applications stay off the approved project until a `merge`. Without the uid they join it by the rule.

So the change needs code in these three places, and tests for them, before the first entry. **Append nothing before it.**

### O14 — the key of an application: case number and 行政區

*Added 2026-12-25 (step 23), from an idea of the user of 2026-12-24 (O-D14).*

**The question.** What names one application, so that a corrected case name does not make a new one?

**Measured 2026-12-25** on the reading of 2026-12-24 07:33 (3,667 applications without the 3 meeting labels) and on the live identity ledger:

| | Result |
|---|---|
| Different case numbers | 3,663 |
| Different keys of number and 行政區 | 3,667, so the key is unique in this reading |
| Case names without a district | 3 (`08911041`, `09910151`, `08902251`); corrected below: 2 |
| Names whose district is not the one of the page | 0 |
| Applications in a project of another district | 0 of 2,101 |
| Application members in the live ledger | 38. All names give a district, and the 38 new keys are different |
| Application members in the scratch draft for the 664 projects | 2,001 |

**Not measured:** how often the city corrects a name. The daily read of 2026-12-25 03:00 found no change in 3,670 rows, and one day is too short. `pending/changes.jsonl` will show the corrections.

**Decided.** The key is the case number and the 行政區 of the page that prints the row.

**Proposed form.** An OpenSpec change on `renewal-unit-identity` and `pending-dataset`. It must answer these points:

- New ledger entries hold the 行政區 in a field of its own. The 38 old members stay, because the ledger is append-only, and the reader translates them.
- Two different names under one number and one 行政區 are two applications today. With the new key they would become one without a word. The code must refuse or flag them.
- When the name under one key changes to other land, a person must look at it. If not, a number that the city uses again would move a UID to another case.
- The case name stays in each entry as evidence.
- `pending_daily.compare` pairs a renamed case today. With the new key only a corrected number needs a pair.
- After the change, a person runs `build` by hand, because the daily run compares the source files and not the code.

**Limits.** The key still changes when the city corrects a number. This occurs: the 松山 cases of O2 have a second number.

**Built 2026-12-25** as the OpenSpec change `application-key` (state: see the status register). Its answers to the points above: a member of the ledger holds the 行政區 and the case name, and only the number and the 行政區 are compared. The reader takes the
行政區 of the 38 old members from their name, and the file does not change. Two names under one key are **flagged** and not refused, because a refusal would stop the lane for all other cases until the city corrects one row. The uid stays while the printed name
states the land of the ledger's name (the land-core rule of the pending units); otherwise a person decides, and `identity_ledger.py draft --application` drafts the new name for the same unit. The daily log marks such a name with `other_land`.
*Corrected 2026-12-25:* two case names hold no district, and not three. `09910151` states 中山區 without 臺北市.

**When.** Before the append of the 664 project UIDs and before step 14b. It does not wait for an ingest: the ingest does not read the identity ledger, and no entry there names 萬隆519 or 萬隆623. The append waits for both. It changes no file under `viewer/`.

### O15 — applications of a unit that declare another parcel count

*Added 2026-12-29 (step 25), from decisions of the user on that day (O-D16).*

**The question.** `10202232` names 振興段四小段168-3, and 168-3 is in all five approvals of 振興166-2. Why does it stand outside the project?

**The cause.** The rule of O5 asks for two things: a full parcel number of the unit, **and** a parcel count that the unit declared. 振興166-2 declared 34 and 35 (`166-2(原168-3)地號等34筆(原35筆)`). `10202232` declares 42, so the rule
refuses it. The next plan, `10211301`, names the same parcel with 35 and is in the project. So the land is right, and the unit became smaller between the outline and the plan. The rule cannot tell this from a neighbour, and it leaves such a case outside.

**Measured 2026-12-29**, offline, on the payload of the 2026-12-17 gazette and the reading of 2026-12-24:

| | Result |
|---|---|
| Applications outside each project that name a parcel of one | 60, for 43 projects. None is under review |
| Refused because of the count only | 58. With a declared count the rule accepts each of them |
| Refused because of the count and of the fault of step 8q | 2 (`09710091`, `09712101`: the reader dropped 546 from the latest approval of 學府516) |
| Applicant is another one than those of the project | 38, for 29 projects |
| Applicant is the same | 22, for 16 projects (2 projects are in both groups) |
| The named parcel is in every approval of the project | 57. The other three are the two cases of 學府516 (step 8q: the gazette prints 546 in all three approvals) and `09206051` of 萬隆623, where 623 is the new number of 519 |

The first and the last row need a word of care. The 60 were found by their named parcel, so "in one approval" holds by construction, and only "in every approval" is a finding. The other parcels of a case are not proven by it. The city gives no parcel list for a
project case, so its parcel search was asked for 4 to 12 parcels of each of the 29 projects on 2026-12-28 and 2026-12-29. A row with only the number of a renewal area (`R091207`) proves nothing.

**The notice.** Three strengths, tried on a copy of the page:

| Code | Notice | Cases of another applicant |
|---|---|---:|
| `parcels_most` | 抽查的地號多數相同，筆數相近 | 6 |
| `parcels_part` | 抽查的地號有相同者，但筆數不同，可能是範圍調整 | 11 |
| `parcel_named` | 只確認案名的地號在本單元內，其他範圍未確認 | 21 |

Each notice also says that a person joined the case, whether the applicant differs, both parcel counts, and whether the case number is later than the first application of the project (8 of the 38). The row of the project gets the mark 含人工併入的申請, and 標記 gets a filter for it.

**The cases.** Project: applications.

- `parcels_most`: 大業712-1: `10203011`; 振興166-2: `09511191`; 臨沂363: `09306292`; 長安356: `09511241`; 南港412-2: `09407113`; 大安421: `09803282`.
- `parcels_part`: 石潭479: `09410071`; 正義115: `09612141`; 學府516: `09710091`, `09712101`; 南港379-1: `09407112`, `09607092`; 玉成711-3: `09306171`; 玉泉874: `09603091`; 萬大468: `09607181`; 敦化41: `09505150`, `09505151`.
- `parcel_named`: 永昌446-1: `09412011`; 永昌46-4: `09706301`, `09812282`, `09902021`; 永昌332: `09308180`, `09308181`; 通化336: `09702270`, `09702271`; 懷生475: `10105212`; 三玉449: `09701171`; 雙連208: `09611291`; 南港522: `09509071`;
  南港720: `09306280`; 木柵65: `09205231`; 長春559-5: `09012312`; 萬隆623: `09206051`; 市府613: `08909241`; 北安877: `09703011`; 南港601: `09709251`, `09804121`, `09905041`.
- Same applicant, strength **not measured** (except `10202232`: the city lists it on 31 of 32 asked parcels, so `parcels_most`): 振興166-2: `10202232`; 福和10-1: `09508300`, `09508301`; 雙連203-1: `10412151`; 市府613: `10105161`; 圓環103-2: `09907161`; 橋北574-1: `09808291`;
  正義418: `09810291`, `09909011`, `09909131`; 青年130: `10301111`; 犁和302: `11212191`; 光華508-6: `09710301`; 蘭雅52: `09701111`; 康寧430-48: `09308111`, `09508171`; 康寧626: `09212311`; 新光134: `09503230`, `09503231`; 木柵388: `09705260`, `09706061`; 興隆555-6: `09612210`.

**Rehearsed 2026-12-29** with the 38, on a copy of the ledger. In a project: 2,106 to 2,144 applications; pending units: 1,072 to 1,042, and none loses only a part of its cases. `problems()` of the published file finds none. On a trial page each of the 38 shows its notice, and
the graph draws no line of succession from or to a joined case. Without the trial code the page shows the joins and no notice.

**Design points for the change.**

1. **The order.** The notice comes to `main` first, and the entries after it. The lane builds again when the digest of the ledger differs, so an append is public after the next 03:00 run.
2. **Where the strength is held.** The parcel search gave it, so no build can compute it. The field `evidence` of the entry takes the code (`replay` accepts any text there), and `why` holds the facts. `identity.State` gives only the uid and the name of a member today; it must also give this.
3. **A field of its own in the record.** Not `why`: that one prints 待人工確認 and sets its filter, and here a person has decided. Strength and applicant are two facts, because the 22 have the same applicant.
4. **The tool.** `identity_ledger.py draft --application` refuses all 60 ("no application fits"). It needs a way for a person to name such a case with its strength. One entry for each case, so that one can be withdrawn alone.
5. **Neighbours.** An application has one unit. `09407113`, `09607092` and `09509071` were also found on parcels of other 南港 projects. 福和10-1 and 福和165 both held 159 in an approval; the applicant and the latest parcels name 福和10-1.
6. **No private name** in the ledger, in this board or in a notice.
7. ~~**Part C of 14b.** When the payload carries the applications, it must carry this field too.~~ *Falls away: part C does not come (O-D17, 2026-12-29).*
8. **The specs.** `renewal-unit-identity` holds the rule and the draft. `viewer-applications` and `applications-publication` exist only in open changes, so their requirements are ADDED ones.

**Not in this item.** The placement rule stays as it is. A wider rule would also take neighbours, and nobody measured how many.

**Coordination (2026-12-29, the session of O9).** The eight design points were read against the code of the lane, and no conflict was found. Nothing was built or tried again.

- **Point 7** falls away: the user said no to part C (O-D17).
- **Step 29 (O19)** gives the detail a new rule. The notice must stay visible after it: in the graph, in the table and in the notes below them.
- **Point 2 and step 22** change the same part, `identity.State`. So 25 comes first, and 22 uses its result.
- **One after the other with 28, 27 and 26:** see reason 16 of "Why this order". The published record and the page belong to the change of 14b, so its session (O8) is the one to ask.
- **What replaces what:** the plan of 2026-12-28, one entry for `10202232` alone and `09511191` left separate, is replaced by O-D16.
- **The files of the draft** are git-ignored and exist in `D:\project\urTPE\docs` only: `temp.join-38-draft-not-yet.jsonl` (the first 38), `temp.same-applicant-candidates.csv` (the 22) and two pictures of the trial page. Append none of them before the notice is on `main`.

**How often the applicant changes (measured 2026-12-28 by the ledger session).** 29 of the 680 projects have an application of another applicant outside the project; these are the 38 cases above. In 102 projects the applicant changes inside the project: in 56 between approvals, in 46 in an application only.
Three projects are in both groups, so it is 128 projects. *Limits:* another applicant on the same land can be a competitor and no handover. 17 doubtful projects (a possible rename) are left out, and nobody read a company register.

*Built 2026-12-29 (session of the ledger, branch `join-other-count`).* The parcel search of the 22 cases with the same applicant is done: 181 questions, no failure. The strength of all 60: 14 `parcels_most`, 15 `parcels_part`, 31 `parcel_named`. The strength stands in the field `evidence` of the ledger entry,
and the page says it in the graph, in the table and in the notes. Pending units go from 1,072 to 1,026 on the copy. The full suite passed on `2f86900` (3,821); after it only a message, one test and documents changed. With today's ledger the published file stays the same byte by byte; with all 60 on a copy, exactly 60 records change. *Checked by the coordinator:* the 60 are different cases in 43 units, and none is in the live ledger. For step 29: the cards must not be the only place of the notice.
*After the 72 other entries* (the cases that the UID draft of 2026-12-27 left for a person), `node scripts/viewer_smoke.js viewer/projects.data.js <folder>` fails at "related-links list" (3 expected, 1 marked). The page is right: `10205151` and `09608222` have a circle then, and the check did not read the daily file. The corrected check is on the branch of step 22. The gazette cycle gives no folder and does not see it.

### O16 — the status of the 審議平台 for the open cases of approved projects

*Added 2026-12-29 (step 26). From the session of O9, in the talk about part C. Proposed.*

**The question.** How old can the status be that the page shows for an application of an approved project?

**The cause.** Two sources give a status. The city's list is read each night. The 審議平台 is asked by the lane only when the link cache does not hold the case (`platform_answers.wanted()`), because "the gazette night reads those again". So for an approved project its answer gets as old as the last refresh.
Example: the platform states an approval of 2026-12-23 for `10304127` (振興128), and the list still says 申請報府核定中. The page knows it because a refresh by hand read the case on 2026-12-25.

**Measured 2026-12-29**, on the files of that night:

| | |
|---|---|
| Open applications in approved projects | 133, in 118 projects |
| Projects with a newest open case that no gazette row holds | 101 |
| When the platform was read for the 133 | 2026-12-25: 29; 2026-12-27: 101; never: 3 |
| Records of projects that changed in the two scheduled nights | 0 of 68 each |
| Questions in seven days | 476 today, 572 with these cases: 82 a day in place of 68 |

**Step 8 covers a part of it.** It asks each project at least once in 28 days, and first the ones whose row in the list changed. A status that changes at the platform only can then be 28 days old.

| Way | What | For | Against |
|---|---|---|---|
| A, alone (recommended) | the daily lane asks about these cases too, each once in seven days | about 14 more questions a day, one request each, less than 30 seconds; writes only under `pending/`, so a fault cannot touch the payload; the answer is public the same night; it does not wait for step 8 | two jobs read the same cases; it needs the rule "the newer answer wins"; the list of links and the cards of the payload stay old until step 8 asks the project |
| B, inside step 8 | a third group: projects with an open case, each once in seven days | one reader and one time for the whole project; it also renews the dates, the cards, the permits and the list of links | about 13 more projects a night, about 100 requests and 2 to 3 minutes, for a status that seldom changes (0 changes of the list in the five days to 2026-12-29); it changes the payload, with a rebuild and a commit; step 8 has no code yet |
| C, step 8 as it is | no work of its own: every project once in 28 days, first the ones whose row in the list changed | nothing to build | a status that only the platform knows can be 28 days old, and this is the case of the question |

*The numbers of B:* 101 projects on six nights are 17 a night. The normal turn of 28 days already takes about 4 of them. One project is 8.1 requests (design of `nightly-city-refresh`).

**A and B do not exclude each other.** A can come first, because it is small. After step 8 is observed for four weeks, compare the two ages and drop A if it adds nothing.

**Design points for A.** (1) The newer of the cache and the answer wins; today `application_records` takes the cache when it holds the case. (2) Only one of the 96 cases has a stored answer, and a case without an answer comes first with up to four questions. That is more than the 300 seconds of one night, so spread the first round.
(3) It changes "about 68" of O-D15. (4) The requirement stands only in the open change `applications-publication`, so this change comes after its archive. (5) An answer still counts only when `same_case()` says yes.

*Added 2026-12-29 (evening), from the user's points on the mock of step 29:* a case is open when one of the two pages says so. So (6) 18 sections of projects have no 執行階段 and no 獎勵資料 today, because the link cache holds the case and only its dates: ask these first. (7) `leads()` reads only the word of the list and skips `11506010` (延吉85),
which only the platform calls open. Step 29 shows these data, so step 26 comes before it.

**Built 2026-12-30** as the OpenSpec change `platform-answers-of-projects` (state: see the status register). Way A. Measured on copies, with a stub of the city: 100 cases need a first answer; at 20 a night the round takes five nights with 163 questions each, and the last question starts at 234 of the 300 seconds. After it a night has 83 questions.
On the day of the merge one published record changes (`11506010`). Two of the 18 cases without figures (`11510011` 敦化449-12, `11510015` 寶清353-2) needed one more rule: the list prints them under numbers that are other cases at the platform (O2), so the lane now asks about the number of the project too.
The plan of an open case in the link cache has no known time: a refresh passes over it and still notes the time `permits` for the project.

### O17 — the source of a status in the list of links

*Added 2026-12-29 (step 27). From the session of O9, in the talk about part C. Proposed.*

**The question.** Why can the list of links (相關連結) say something else than the circle of the same case? The list of links shows the word of the 審議平台 from the payload (`case_schedules`), and it names no source. A circle of an application shows the word of the city's list. Both are right for their source.

**Proposed form.** A short label, for example 「審議平台：自行撤回」. It needs no new data. It stands behind `hasApplications()`, because the page without application data must not change (step 16). Do not replace the word with the one of the list: `11112064` would then read as open, and the platform calls it withdrawn.

### O18 — the UID of a project in the daily file and on the page

*Added 2026-12-29 (step 28). From the survey of the session "UID in gen-2 viewer" on 2026-12-28. Proposed.*

**The question.** All 680 projects have a `project_uid` since 2026-12-27. How does it reach the page without a new gazette? The design of 14b gives it to the payload with part C. The daily file can carry it instead: a list "project to UID".

**Measured 2026-12-28**, in memory: 680 projects, 680 different UIDs, 43,408 bytes beside a file of 3 MB, 0.04 s.

**Design points.**

1. Make the list in `document()`, from the ledger whose digest was checked. A field that `build()` makes would wait for the next change of an input, because `build_reasons()` compares digests and no code.
2. One project on each line. `data_file()` writes every other key into the first line, and one change would then rewrite all of it.
3. A check of its own: `problems()` looks at applications and units only. Leave out a doubtful UID and name it; do not refuse the whole publication for it.
4. After a gazette night the payload is newer than the list until 03:00. So the page checks that the project exists, and `#uid=` falls back to `#project=`.
   *Corrected 2026-12-29 (session "UID in gen-2 viewer"):* a link with the UID alone gives nothing to fall back to. The draft writes `#project=<project_id>&uid=<uid>`: the UID decides, then the project. `#uid=<uid>` alone opens too.
5. A merge retires a UID, so the file must also give the retired ones, or an old link finds nothing. There is none today.
   *Added 2026-12-29:* "name it" (point 3) needs one more line of code: today the lane keeps the text of the publisher only after a failure. *Measured by the same session* over the payloads of the last seven gazettes: nine `project_id`s went away, and each UID stands on another id; no `project_id` came to name another UID.
6. No new number of a schema is needed. Do not raise the one of `pending_dataset`: it refuses every kept reading.

### O19 — one graph, one list and one detail for the three kinds of rows

*Added 2026-12-29 (step 29), from the user's word of that day:* "consolidate the graph, list, detail follow Gen2 viewer between approval only/approval with application/application only, only show newer and open application in detail as long as there're any approval".

**The question.** A row is a project with approvals only, a project that also has other applications, or a unit without an approval. Do the three look and read the same way?

**Measured 2026-12-29**, offline, on the payload of the 2026-12-17 gazette and the daily file of that night. "Other" is an application that stands on no gazette circle.

| Row | Rows | What the detail shows today |
|---|---:|---|
| project, every application is on a gazette circle | 278 | graph, table, the cards of the approved case |
| project with other applications, all closed | 301 | the same; the closed ones are dashed circles and rows of the table |
| project with an open application | 101 | also the block of the newest open one, above the cards |
| unit with an application under review | 473 | graph, table, the block |
| unit with closed applications only | 606 | graph and table. No card, because nobody asked the 審議平台 about them |

So the same facts have two forms: the cards of an approved case, and the block of an open one (`renderLead`). The list and the graph already have one form since step 16.

**The rule of the user:** with an approval, the detail shows only an application that is newer **and** open. Without an approval it has no such limit.

| | Applications | Projects |
|---|---:|---:|
| Other applications of the 680 projects | 599 | 402 |
| of these: closed | 488 | |
| of these: open | 111 | 101 |
| open, with a higher case number than each approved case | 106 | 98 |
| open, with a later application date than the latest approval, or without a date (4) | 105 | 97 |

The five open ones with a lower number are `11310201` to `11310203` (成功3), `10806141` (虎林38) and `10405281` (西松54). All five read 申請報府核定中 in the list, and for two (`11310203`, `10405281`) the 審議平台 already states an approval. The one that only the number finds is `10705046` (通化497): open, filed before the latest approval.

**Decided 2026-12-29 (O-D18):** the graph and the table keep every application. Only the cards follow the rule.

**What is "newer"? Decided 2026-12-29: either one,** a later date or a higher number. Measured before on the user's word. The history gives the test: 776 approvals followed an approval of an earlier day in the same project. Each one was an open application before. Which rule would have shown it then?

| Rule | Hidden, of 776 | Today: shown, of 111 |
|---|---:|---:|
| case number higher than each approved case | 35 (4.5%) | 106 |
| application date later than the latest approval | 10 (1.3%) | 101, and 4 without a date |
| **either one** | **4 (0.5%)** | **106** |

- **The number alone fails** when the city approves two parts of a unit out of their order. *Limit:* the numbers are the ones of today, and the city gives some cases a new number at the approval, so the real result of the number is not better than this.
- **The date alone fails** when two plans were filed together. `10705046` (通化497) was filed on 2023-09-18, three weeks after the plan that was approved on 2024-08-15. It is still in 聽證, and the date would hide it.
- **The 5 that either rule hides are not open any more.** Each has the application date of a case that is approved in the same project: `11310201` to `11310203` with `11505036` to `11505038`, `10806141` with `11510017`, `10405281` with `11505015`. The city's list still prints the old number.
- An application without a date is judged by its number.
- **Proposed correction, 2026-12-29 (measured; the user decides with step 29):** compare the first seven digits only, and count the same seven digits as newer. The cases of one unit share them, and the last digit is not a safe order (`09608222` is the outline of 2007, `09608220` the plan of 2008; found by the ledger session). In pairs with the same seven digits, the higher last digit was filed later in 1,293, earlier in 64, and on the same day in 195 (counted by O8, who repeated the test of this rule with the same result).
  Together with the date it shows the same 106 today, and it would have hidden 1 of the 776 in the past, not 4. "Higher only" with seven digits is worse: 104 today, and 8 in the past.

**Found by the session of O8 on 2026-12-29:** below an approval, today's cards show data of a case under review without saying so. The rewards card does it in 11 projects, the card 執行階段 in 3 (both counted twice), and the dates card 階段辦理過程 in 101 (counted by O8). Example: 福和472-1 has one approval of 2024, and
its rewards are those of `11412029`, which is under review. The page can separate them alone; the payload does not change. *Recommendation:* the approved cards show approved data only, and the rest goes into the block of the open application. The user decides.

**Design points.**

1. **Step 25 first.** None of its 60 cases is open. When the table followed the rule, no reader would see the joined cases or their notices there.
2. **One set of cards:** the dates, the figures of the plan, the rewards. An open case keeps its mark 申請中, and a pending application never reads as an approval (O-D9).
3. **Step 27 belongs here:** the list of links names the source of its status.
4. **The gate stays.** Without the file of the applications the page is the page of the approvals.
5. `viewer-applications` stands only in the open change `applications-in-the-viewer`. So the archive of this change comes after that one.
6. **A mock with one example of each of the five rows** goes to the user before the code. *Ready 2026-12-29:* `docs/temp.o8-step29-mock.html` in the worktree `urTPE-o8` (git-ignored); the design is section 11 of `applications-page-design.md` on the branch `applications-without-part-c`.

**The points of 2026-12-30** (the user on the finished page; none is built). The decisions are O-D20 to O-D23. The approach for each is a part of the open change `one-form-for-every-row`, except where a step is named.

| Point | Measured that day, on copies | Needs |
|---|---|---|
| The base of a case, and a mark at each difference (O-D20) | under review: 94 of 477 cases have a difference (目前辦理情形 85, 案名 8, 位置 3, 實施者 1). Approvals: 184 of 705 (案名 158, of which 39 only in small words; 實施者 27; 核定日期 12) | for 實施者 and 位置 of an open case, two fields that the answer `top` holds already (`urtpe/application_records.py`, after 26) |
| Up to six cards (O-D21) | 655 of 681 projects have data of 國土管理署 | step 32 |
| The zones of one plan as one circle, one row, one card with columns (O-D22) | 18 groups of applications (13 open): the same stage, kind of plan and name, and each case has a zone of its own. A case without a zone never joins (`10310281` of 敦化363-1). 47 gazette rows have two or more cases, 18 of them 現況; every case has its own zone. 階段辦理過程 is equal for all zones in 10 of the 18; a date differs in one (吉林508) | for the open zones, step 32 part A |
| The licence numbers in the graph (O-D23) | see "Step 8v" in Part I | step 8v |

The new fields of the payload are `rewards_by_case` (built), the tabs of step 32 and the licence of step 8v. *Later the same day the user chose two parts (O-D24):* part 1 has the first three points, with the cards and the zones that have data today, and brings `rewards_by_case`. Part 2 has the two new cards, planner and architect, and the licence numbers.

---

## Appendix — method

- **Viewer payload:** read `data/projects.json`; counted projects, nodes, `recno`,
  `anchor_recno`, `member_recnos`, `implementation`, `rewards`, `edges`, `links`. Named
  case ids: 2,022 before commit `6b97a83`, 2,028 after.
- **District rows and the Venn counts:** reproduce with the three scripts in
  `docs/portals/urotpe_district_pages.md` §7. They write under `data_test/district_probe/`.
- **Amendments and meeting labels:** `special-records.json` was written by hand from the
  header evidence. No script makes it.
- **Header evidence:** `district_header_summary.json` (594 candidates, 495 successful active
  rows, 4 failures). On 2026-11-20 three more read-only requests read `11510011`,
  `11510014` and `11510015`.
- **Membership dry run (O5):** ad hoc, not kept. One `Unit` per project from
  `expected_land_core_of_project_id`, the anchor node's parcels and the counts of all nodes;
  `membership_verdict(name, unit, "gate")` over the active rows, same district only.
- **Viewer graph fields:** `viewer/app.js` lines 147, 935 and 1359 and `viewer/index.html`.
- **O8 status mix:** counted `status` over the 3,655 distinct district rows on 2026-11-20
  (the rows of 2026-11-19; the re-run gave identical counts). The 12.8% is 468 of 3,651
  ids. The existing ledger was read from `urtpe-gazettes/corrections.jsonl` (14 entries).
- **O10 and O11 (2026-11-21):** read `docs/release-diff.html` (text), `scripts/release_diff_report.py:616-708`
  and `scripts/release_diff.py:69`. Counted `recovery`, `auto_fixes`, `review_flags` and
  `name_raw != case_name` over the 1,448 nodes of `viewer/projects.data.js`; counted projects
  made only of `recovery` nodes; read the 14 entries of `corrections.jsonl`. Ad hoc, not kept.
  No request, no ingest.
- **O11 part 1 (2026-12-24):** ingested the archived PDFs of 2026-11-25 and 2026-12-17 in a scratch tree, on copies of the archive and
  the ledger, with the code of `b8b35d0` and with the new code. Compared the outputs byte by byte. Of the 19 originals, 12 are the text of `raw.tsv` and 7 are a fresh
  parse of it. The four `recovery` nodes were compared with the cells of the PDF, because `raw.tsv` is written after the recovery. The 18 completed
  cells: read the PDF of 2026-11-25 with and without the corpus of the older gazettes, and compared both with the payload `8a547f9`. Ad hoc, not kept. The two
  runs on 2026-11-25 asked `gis.uro.taipei` for its four cut rows, as an ingest does.
- **O8, O12 and O13 (2026-12-24 and 2026-12-25):** a mock was built from copies of `viewer/app.js` and `viewer/app.css`, the payload `290d2aa`, the reading of 2026-12-24 07:33 and the link cache. All 1,762 rows were
  drawn in headless Chrome and with a Node layout check. The mock (`docs/temp.o8-gen2-mock.html`) and the answers of the 審議平台 (`docs/temp.o8-platform-answers.jsonl`) are git-ignored files in the worktree `urTPE-o8`. The
  scripts are not kept. Requests: 1,880 to `gis.uro.taipei` on 2026-12-25 from 01:16 to 01:52, and 27 more for tests and single cases. Read-only; no write to `data/`, `pending/` or a ledger.
- **Part I:** read the scripts and specs it names. It cites `scripts/refresh_awaiting_caches.py:39`,
  `urtpe/links.py:618` and `:2354`, `openspec/specs/gazette-cadence/spec.md` and
  `docs/pipeline/etl_process.md` §11. The 2026-11-19 refresh figures (101 and 94 projects,
  8 dates, 14 statuses, 6 cases) come from the session that ran it. Their run output is not
  kept, and this board did not re-measure them. The 101 selections, the 94 later candidates
  and the 96 still-awaiting cases are different populations and are not interchangeable.
  The scheduled-task description of `urtpe-poll` comes from the runbook. On 2026-11-22 this
  session read the XML of both tasks (`schtasks /query /xml`). It changed neither.
- **Part I automation options:** work was classified against the existing acquisition-only
  specification, the single-writer contract, the bounded repairs, path-limited publication
  and the byte-for-byte deploy check. No automatic commit, push or agent invocation was
  performed. One scheduling act happened: the user asked this session to register
  `urtpe-nightly-sweep` (2026-11-18). See U9.
- **U9 and U-D6 to U-D9 (2026-11-22):** read the XML of both tasks, `urtpe/lock.py`,
  `urtpe/cli.py` (lock at `:567`), `scripts/fetch_remaining_national_portal.py`,
  `scripts/publish_release_diff.py` (`main`, `regenerate`, `_strip_stamp`), the tail of
  `data/.link_cache/regen_log.txt`, `git log` for the report, the payload and this file, and
  `openspec list`. Ran `refresh_whole_corpus.py --dry-run`: 1 slice of 3 projects, because the
  checkpoint holds 682 finished ids against 676 payload projects. No request, no ingest.
  Not read: `check_tree()`, `index.jsonl`, any other module that might take the lock.
- **Part IV (2026-11-26):** ran `scripts/temp_unjoined_projects.py` (56 projects, 7
  stranded). Selected the 13 rows whose live cases include 施工中 or 已完工, read each
  `result.json` (`city_case_ids`, `case_schedules`, `search_rejected`) and `no_match_ledger.json`.
  Then made live read-only requests to twur: the section search (pages until empty, 1.5 s
  between requests), every result view page, and `view_page_matches` from
  `scripts/fetch_remaining_national_portal.py` on each page that shared a case id.
  Also searched four alternate title forms for the three Class C rows. Checked the 8 rows that
  left the table (all hold a view id), and found the 萬華段 → 萬大段 rename by case id in
  `data/projects.json`. Read `openspec/specs/fetch-remaining-portal/spec.md`,
  `urtpe/links.py:2185` and `sweep_runs.jsonl`. The probe script was a scratch file and is not
  kept. No write to `data/.link_cache/`, the ledger or `twur_overrides.json`. Not read: the
  other 43 unjoined projects' twur pages.
- **Part II:** the method of M1–M4 is the Batch F appendix
  (`docs/inspections/inspection-batchF.md`, "Appendix — method"). The scripts were ad hoc.

No pipeline run, ingest or deployment happened for this board. No file under `urtpe/` or
`viewer/` changed.

## Corrections made when this board was reorganized (2026-11-20)

| Earlier text | Correction |
|---|---|
| O1: the three Viewer-only ids sit "in the 松山 conflict cluster" | They are the 松山 cases' own ids, read live. See O2. |
| Order table: step labels did not match the section ids (O4 for the pending payload, O6 for the proof population, O7 for UI reuse) | The table names each item by its own section id. |
| O4: `viewer/app.js` line 146 | Line 147. |
| O5: nine amendments are "outside the Viewer" | Each of the nine names a unit the Viewer holds. Recomputed with `candidate_names`: five amendments are absent from the Viewer; four are held under another id (`10806012`, `11510011`, `11510015`, `11510009`). The 497 active rows become 493. |
| O7: seven units, "cover the four conflicts" | Nine units. They cover the amendments and one conflict. |
| Source line: 1,444 records, 675 projects, 2026-10-28 | 1,448 records, 676 projects, 2026-11-12. |
| Probe outputs "live in the session scratchpad" | Three scripts reproduce them. |
| Items O8 and O9 | New on 2026-11-20. Proposals from the design discussion. The status mix, the 12.8% and the ledger shape were measured; the page design and the lane layout were not. |
| Items O10 and O11 | New on 2026-11-21, at the user's request. The two chains and the patch counts were measured; the page design, the sidecar and the hover were not. The report's "652" note is a defect found while measuring O10. |
| Part I: `docs/etl_process.md`, `urtpe/links.py:617`, `SingleWriterLock("data")` | `docs/pipeline/etl_process.md`; `urtpe/links.py:618`; a lock over the `data` output tree, as `scripts/refresh_second_id_source.py:96` takes it. |
| Part I, "Current boundary": one scheduled task; "did not inspect or change the Windows task" (2026-11-20 text) | Two tasks. `urtpe-nightly-sweep` was added on 2026-11-18 and was missing from the board. Its XML was read on 2026-11-22. See U9. |
| Session talk of 2026-11-22: gazette 2026-11-12 "awaits ingestion" | It was ingested on 2026-11-18 (`a17a880`). The poll-log field `ingested: false` records the state at acquisition only. |
| Session talk of 2026-11-22: the 2026-11-19 sweep re-emit was "byte-identical"; the 2026-11-20 01:55 write was a "no-op" | Neither was measured. Commit `6b97a83` ("refresh pending case approvals and rebuild viewer", 2026-11-20 03:17) holds the 01:55 write. It was a real rebuild by another session. |
| Session talk of 2026-11-22: the whole-corpus refresh "finds no slices" | The dry run reports 1 slice of 3 projects. |
| `inspection-batchD.md:1128`: `urtpe-poll` runs "weekly on Sunday 06:30" | The task trigger was Monday 06:30 (`DaysOfWeek` 2) from 2026-11-01. Nobody measured Sunday. |
| `urtpe-poll`: Mondays 06:30 (`inspection.md` lines 32 and 196, `inspection-batchD.md:1222`, `optimization.md` Part I) | The user changed the trigger to Sundays 05:10 on 2026-11-22 (`DaysOfWeek` 1). Next run 2026-11-29. Only the live statements (`inspection.md:32`, Part I) were updated. The dated log lines keep the schedule that was true on their dates. |

## Provenance

Parts I and II were written by another session (transcript `1db9b1d5…`, 2026-11-20) and kept
uncommitted in this file. A `git checkout` run in this session discarded them. They were
rebuilt from the diff that this session had printed before the revert.

**Checked 2026-11-20.** The rebuilt text was compared line by line with the text of that
session's own `Edit` calls on the file, read from its transcript. Part I differs in 0
lines. Part II differs in 1 line, which is a trailing `## Order` heading that belongs to the
next section. The edits this session made on purpose are the new part titles, the `docs/`
path updates, `urtpe/links.py:617` corrected to `:618`, the labels `M1–M4`, the move of the
five automation decisions into one table, and the corrections table above.

That session also edited the top of the file and the appendix (edits 4113 to 4118). Those
edits are carried in the reorganized header, the Rules for this board and the appendix. The
appendix lines about the different refresh populations and the Windows task were first
dropped in the rewrite and are restored.

### O20 — one row with a wrong case number stops the daily reading

*Added 2026-12-29 (step 30). From the session of O9, on the pages of that afternoon. The user said yes on the same evening; change `wrong-case-number-row`.*

**What happened.** The city updated all 12 pages on 2026-12-29 (14:50 to 16:15). The first row of 北投區 prints `517-1` in place of a case number (擬訂…振興段四小段656地號等24筆…, 業申請幹事會審查). The same page still prints `11412054` for the same name (業已辦理公開展覽), so it is probably a second row for the newer state.
The reader refuses the whole reading (`pending_dataset._check_rows`; spec `pending-dataset`, scenario "A row of an unknown form"). The files stay as they were, and nothing is published. It repeats each night until the city corrects the row.

**Measured** without that row, against the reading of 2026-12-24: 3,670 to 3,675 rows, 5 new, 15 with a new state, 0 gone.

**The rule.** A row with six columns, the right 行政區 and land in its name, whose number is not 7 or 8 digits, is set aside: it gets no id, it is counted nowhere, and the reading, the record of the run and the status page name it. More than 3 such rows on one page still refuse the reading, and so does each other form (cut page, other columns, other district).
The search of the gazette night (`new_cases.parse_district_page`) passes over such a row already.

**Order.** Before step 25: the append of the 60 needs one good 03:00 night first.

### O21 — a case that the city moved to a new number

*Added 2026-12-30 (step 31), from two cases of the user: `11303011` with `11501002` (三玉478) and `11407037` with `11504019` (西湖171). Measured by the session of O9. Proposed; nothing is open or built.*

**The fault.** The city gives an open case a newer number at times. The district list (uro.gov.taipei) keeps the step under the old number and prints 無 for the new one. The 審議平台 (gis.uro.taipei) has the step under the new number, and 無 or nothing under the old one. The lane asks only about the newest number that the list calls open (`leads()`), so it asks the dead number, and the page shows the old step.

**Example.** `11407037`: the list says 業經幹事會複審完竣 and the platform says 無. `11504019`: the list says 無 and the platform says 業申請審議會審議. The 14 dates of both are the same. `11504019` came into the 168 list between the polls of 2026-12-09 and 2026-12-10.

**Measured 2026-12-30** on each open case whose name also stands under a newer number with 無 in the list, in the same district: 75 pairs, the first question of the platform for both numbers.

| The platform says | Pairs |
|---|---|
| The old number has a step; the new one has 無 or no answer | 67 |
| The new number has a step; the old one has 無 or no answer: the case has moved | 7 |
| The old number has a step; the new one says 其他 (`10406301`, `11412023`) | 1 |

| Moved: old → new | The list says (old number) | The platform says (new number) |
|---|---|---|
| `11407037` → `11504019` | 業經幹事會複審完竣 | 業申請審議會審議 |
| `11307001` → `11410012` | 業經審議會審議通過 | 申請報府核定中 |
| `10405281` → `11505015` | 申請報府核定中 | 業經本府核定 |
| `11303011` → `11501002` | 申請報府核定中 | 業經本府核定 |
| `11409034` → `11504022` | 業已提出申請審查 | the same |
| `11302061` → `11504009` | 業經幹事會審查 | the same |
| `11311281` → `11501027` | 業經幹事會複審完竣 | the same |

**Corrected on 2026-12-30 by the design** (session O8, the change `case-moved-to-a-new-number`; the design holds the rules and the proofs):

- With one rule for all pairs there are 76 open cases with 80 newer numbers (four cases have two), and the lane must ask about 78 numbers more, once in seven days. The 75 pairs above hold three old numbers that stand on a gazette row, and they lack four cases (`09905014`, `11205151`, `11406011`, `11408023`). The seven moved cases are the same.
- Dates prove nothing: `11509018` is 無 and has four dates that differ from the ones of the open case `11312091`. The rule compares the steps.
- Both approved new numbers (`11505015`, `11501002`) stand on a gazette row already.

**The proposal.**

1. The lane asks about each newer number of an open case: the same case name, 行政區 and place, and no step in the list. The old number stays among the asked ones.
2. A case has moved when the platform has nothing for the old number and a step or a decision for exactly one newer number. Then the page shows the step and the dates of that number, and names the old number with the word of the list.
3. In every other case nothing changes. A newer number alone proves nothing.
4. How such a case counts when the platform calls it approved and the gazette does not have it yet is a question for the user. The first text of this point ("it does not count as under review") was against O-D13.

**Not in it.** The identity ledger does not change: both numbers belong to the same unit in each pair, and the land rule places them. A pair whose name changed with the number stays unseen; one candidate is known (`10407112` with `11507001`).

**Order.** After step 26, because both change `leads()`, and after step 29: with the page of today the section says 審議平台的資料未讀取 as soon as the newer number leads.

### O22 — the tabs of the case page that no job reads, and every zone of a plan

*Added 2026-12-30 (step 32), from the user's word on the page of step 29: "do make sure every field from every tab of detail had been fetched". Read and measured by the session of O8, five cases with all their tabs. Proposed; nothing is open or built. The decision about the page is O-D21.*

**The case page of the 審議平台 (`r_progress_detail.aspx`) has ten tabs.** The site reads three of them and the header.

| Tab | Handler `Get_project168_…` | Fields | Read today | On our page (O-D21) |
|---|---|---:|---|---|
| 1 基本資料 | `First` | 16 | only what the header repeats | planner and architect below the case name; no telephone number and no address |
| 2 階段辦理過程 | `second` | 36 | 34; 近期召開審議會日期 and its 權變 form are missing | card |
| 3 執行階段 | `third` | 43 | all | card |
| 4 獎勵資料 | `fourth` | 41 | all | card |
| 5 土地使用及環境設計資料 | `fifth` | 34 | none | new card |
| 6 費用資料 | `sixth` | 12 | none | new card |
| 7 更新前後基地照片 | `seventhbefore`, `seventhafter` | – | none | no, so it is not read |
| 8 公告公文 | `eighth` | – | none | no, so it is not read |
| 9 168專案 | `Ninth`, `Ninth_bottom` | 25 | none | **decided 2026-12-30:** read it only for the 476 cases of the 168 list, and add its filled dates to 階段辦理過程. Empty for the five cases |
| 10 公開計畫書 | `ten` | – | none | no, so it is not read; the city warns that the files can hold personal data |

**The switch of the city.** `Get_project168_release` answers 1 or 0 for a case. With 0 the page hides the tabs 3 to 10. No job of ours reads it. On 2026-12-30 it was 1 for all 531 open cases whose figures we publish; the approvals were not asked. **The rule:** read it with the figures, and show nothing that the city hides.

**The zones.** `leads()` asks about the newest open case of a unit only. 13 plans under review have a case for each zone, and 17 of these cases have no figures. For 13 of the 17 nobody asked even the header, so they have no application date either.

**The approach (one OpenSpec change in two parts, tests first):**

- **Part A, the open cases.** The lane also asks `First`, `fifth`, `sixth`, the switch, and `Ninth` for a case of the 168 list, as follow-up questions after a changed header, and it asks every zone of a plan. The daily file gets the new fields. After step 26, which changes the same functions.
- **Part B, the approvals.** The refresh reads the same tabs for each 現況 case and for each case that is a column of 執行階段, and the payload gets them. `STAGE_FIELD_MAP` gets the two missing dates. Step 8 reads them again.
- **The first reading** is done by hand and not by the lane, because the lane starts no question after 300 seconds. About 6,500 requests: 2,600 for the open cases and 3,500 for the approvals, and some for the 168 list. The 531 requests of 2026-12-30 took 6 minutes, so about one and a half hours. It writes the link cache, so it needs the lock, a backup and the user's word on the day.

**To settle in the design:** the time of the lane (each case gets up to five questions more, no question starts after 300 seconds, and the first nights of step 26 already need about 260); the size (tabs 5 and 6 are about 1.3 KB for a case, so about 0.9 MB in the payload and 0.8 MB in the daily file, before the zeros are taken out); telephone numbers and addresses must not reach the cache, the answers file or Git; an answer of an older form of the page.

**All fields with their labels** are in `docs/temp.step29/tabs-and-licences-2026-12-30.md` of the worktree `urTPE-29` (git-ignored). The change must take the list into its design.

### O23 — the filters of the page, and a switch 「檢查模式」

*Added 2026-12-31 (step 33), from three questions of the user on the drop-downs of the page. Decided the same day: O-D35. The plan is on the branch `filters-and-check-mode`, no code yet.*

**The same four words mean two things.** Measured on 2026-12-31 with the code of the page, on the public data of that day:

| Choice | 事業種類: any approval of the project is of this kind | 計畫與執行: the one state of the project today |
|---|---:|---:|
| 事業計畫 | 390 | 82 |
| 權利變換 | 234 | 10 |
| 事業計畫、權利變換 | 371 | 37 |
| 事業概要 | 20 | 13 |

The other states of 計畫與執行 are 使照 344, 開工 172, 建照 22 and 已失效 1. 自行撤回 and 已駁回 select no project. `isDeadEnd` also knows 已撤銷 and 無, and the filter has no choice for them; no project has one of them.

**目前辦理情形 and 審議進度 read the same words of the city.** The first has eight groups that we made. The second has the 11 exact steps, and all of them stand inside 審議中 (625 applications). So 撤回 with any step gives an empty list each time.

**標記 asks the applications only.** The 審查標記 of an approved project stands in its table, and nobody can filter by it: 片段家族合併候選 23 projects, 使照兩源不一致 21, 案名與地號段小段不一致 14, 階段與平台案件狀態不一致 177 (for 154 the only one, mostly 變更(第二次) against 變更). Other candidates: 21 projects without a national link, 17 corrected values, 7 open cases that the platform calls closed, 69 open cases without figures.

**The first suggestions** (O-D35 decided 執行進度 for (a), the name 目前辦理情形 for (b), and a hidden address for (c)): (a) 計畫與執行 becomes 「目前階段」 with three groups, and each choice of each filter shows its number; (b) one filter 「辦理情形」 with the 11 steps below 審議中; (c) 「檢查模式」 is off by default, so a normal reader sees no extra marks, and faults of the nightly jobs stay on the local status page. (a) changes a decision of the user (D4d, 2026-11-05).

### O24 — a review of the policy dashboard

*Added 2026-12-31 (step 34), from the user's question. Proposed: a report, read only.*

The report answers: is each figure right; does the dashboard agree with the filter and the badge of the viewer; which data came after its design and is not used (`rewards_by_case`, `implementation_by_area`, `links.licences`, corrected dates); is each term clear in both languages; and shall it show the applications under review. A repair becomes a row of its own after the user's answers.

*Closed 2026-12-31.* The review is done and the user answered all its questions (O-D27 to O-D34). The repairs are the steps 8y, 35, 36 and 37.

### O25 — one stage for each unit, for both pages

*Added 2026-12-31 (step 35), from findings 3 and 4 of O24. Decided: O-D28. Nothing is built.*

The dashboard calculates its stage in `viewer/dashboard.js`, and the badge and the filter of the graph take the latest date of the project. Ten projects differ:

- 已完工 on the dashboard only: 長春764, 臨沂507, 大業314, 南港19-1, 大龍265, 玉泉40, 木柵623. The use permit of the building authority says so. It is right for five; 大龍265 and 木柵623 have another area that is still a building site.
- 建照 in the graph and 施工中 on the dashboard: 吉林508, 仁愛687. The dashboard is right.
- 龍泉169: step 8y.

Eight projects are 已核定未領建照 on the dashboard although `links.licences` holds a licence of 2026-06-23 to 2026-11-27 (敦化693: `115建字第0078號`). The licences were matched by parcels.

With 8y the four stages change from 142 / 20 / 168 / 351 to about 136 / 27 / 169 / 349. The badge and the filter 計畫與執行 of the graph change too, so the plan must agree with step 33 (suggestion a).

**開工日期 before 建照核發日期** *(added 2026-12-31, on the user's word; payload of that day)*. Of 681 projects 518 have both dates, and in five the merged start is the earlier one. A time from 建照 to 開工 that uses the merged dates is negative there.

| Project | Merged 開工 | Merged 建照 | Why |
|---|---|---|---|
| 木柵段三小段623 | 2022-08-26 | 2024-11-08 | two areas: 2022-02-17 → 2022-08-26 and 2024-11-08 → 2025-08-10 |
| 吉林段四小段508 | 2025-03-19 | 2025-10-15 | two areas: 2024-06-21 → 2025-03-19 and 2025-10-15 → 2026-08-19 |
| 萬慶段二小段6 | 2017-08-23 | 2017-09-25 | two areas: 2017-06-14 → 2017-08-23 and 2017-09-25 → 2017-11-01 |
| 仁愛段二小段687 | 2022-01-11 | 2022-05-17 | one case, `10411031`: the city's own dates |
| 敦化段二小段1 | 2006-09-22 | 2006-12-18 | one case, `09308061`: the city's own dates |

In the first three each case is in order, and the merge takes the start of one area and the licence of another. The plan must take both dates from one area. In the last two the licence files confirm the 建照 date (`111建字第0163號`, `095建字第0612號`), and nothing says why the start is earlier. Keep and mark such dates; never correct them.

### O26 — the dashboard says what its figures count

*Added 2026-12-31 (step 36), from O24. Decided: O-D27, O-D29 to O-D32. Nothing is built.*

1. 停滯 without building sites, and a list of the long sites (O-D27).
2. Three review times: to the first approval, to the last approval before the building permit, and the wait of the open applications so far. The last one comes from the daily file and has a date of its own. Of 625 open applications 603 have a date; 71 wait five years or longer (O-D29).
3. 原戶數 in place of 已搬遷或等待中的住戶 (O-D30).
4. No progress from an ended case. 萬大571: 2.5 years on the page, 14.4 without them (O-D31).
5. The words of the glossary of `viewer/about.html`. `dashboard.js` says 專案 33 times and 公報 three times, and never 核定單元. 專案歷史圖 is the name of a page and stays.
6. The findings without a question, for the plan to choose: 擬訂 counts approvals and not projects (763 for 681); a split unit without a record of the whole shows the figures of one area (吉林508, 南港528); one date for sources of different dates; the watchlist on a phone; one colour for 已完工 and 推進中; charts whose values need a pointer.

### O27 — the full spectrum, and the ranking of the 實施者

*Added 2026-12-31 (step 37), from the user's words of that day. Decided: O-D33 and O-D34. Nothing is built.*

**The controls.** Stage: Total / 已完工 / approved and not completed / under review / 已結案未核定單元. Measure: units or 基地面積. District. The gazette of 2026-12-23 and the reading of 2026-12-30 give 1,154 = 351 + 330 + 473 units, and 606 beside them.

**Rules for the plan.**

- A unit counts for its present 實施者 as the gazette or the city's list prints it, and never for `app_name`, which is often a private person.
- Each registered company counts by itself. 16 pairs (91 units) have almost the same name, and nothing proves that they are one company.
- The page says how many units have no 基地面積 (24 under review), and it needs a limit for impossible areas (百齡35-6: 3.41 ㎡ for 39 parcels). For 已結案未核定單元 the measure 基地面積 is not active.
- A row shows both measures, because one large site can bring a developer to the top by area.
- The two sources have different dates, and an error in the daily file must not reach the figures of the approvals.
- The order shows number or size, and not quality.

### O28 — the numbers of the building licence and of the use permit in the graph

*Added 2026-12-31 (step 38), from a question of the user on the 建照 and the 使照. Decided: O-D23 (the form) and O-D36 (this part now). On `main` since 2026-12-31 (`licence-numbers-in-the-graph`).*

Below 建照核發日期 the graph said 「案…·編號…」, and the 編號 changes with each gazette. It says the number of the licence now, for example 「112建字第0240號」 for 通化113, and the case stands in the tooltip.
On the finished page the user asked for the 使照 in the same place and style, and for no case and no 編號 below 開工日期.
Of the 537 projects with this date, 503 have one licence of the same day, 14 have one of another day (the day stands in brackets), and 20 have two to four licences.

**What stays for later:** eight projects have a licence and no date of the city (榮星347, 永昌446-1 and six more). The graph
does not draw them, because the badge and the filter would then say another stage; step 35 gives one stage for all.

### O29 — the sum of two zones stands below each zone

*Added 2027-01-01 (step 39). Folded into step 40 on the user's word (the same box); no code of its own.*

*Measured 2027-01-01: 11 boxes in 6 projects (玉成166, 懷生931, 木柵623, 萬隆463, 敦化363-1, 華中247) state the whole unit's 基地面積 under the name of one area. The box shows both figures — 「21,982（全區合計；A區 15,980）」 — with the two cases and their approval dates in the tooltip. Decided by the user: option B, gated on one project and one area name.*

On 玉成166 the box of the graph node of 2026-02-03 shows 基地面積 21982 for A區 and for B區. The city's record holds this number for each of the two cases. The number is the sum of the two zones. The card below says that the current case has no figures for each zone.

No fault of our code is known: the box shows the record of the case. A reader can take the number for the area of each zone. First measure how many projects show the same area under two zones. Then propose what the box says.

### O30 — the dates of each building and zone on the graph

*Added 2027-01-01 (step 40). On `main` and public since 2027-01-01 (`1cade7a`, `1fea8cb`): the payload holds `links.buildings` (545 projects, 569 records, 31 with a zone), the graph reads the rule dates and draws each building, and the open building keeps the 使照 row without a date. Decisions D8 to D9 of the design hold the user's answers of 2027-01-01. Open: the archive, after `several-use-permits`; the browser look of the three projects waits for the Chrome extension.*

The graph shows one 建照, one 開工 and one 使照 date for a unit. A unit can have several buildings or zones, and each has its own dates. The graph draws no 使照 line for 圓環103-2, 大龍265 and 木柵623, because no city case and no national page states that date. Their use permits state it.

**The rule for the unit dates (accepted by the user, 2027-01-01).**

| Unit date | Value |
| --- | --- |
| 建照 | the earliest building licence |
| 開工 | the earliest date of the use permits and of the city cases |
| 使照 | the latest use permit, only when each building has one (on `main` since `several-use-permits`, for the dashboard) |

A building is one licence. With several use permits, its 使照 date is the latest of them. Each building and zone keeps its own dates on the graph.

**The layouts that the user drew.** For one zone with several buildings, one line for each building (棟1 to 棟N) below each unit date, and 「使照尚未取得」 for a building without a use permit. For several zones, one column for each zone (A區, B區).

**What the data lacks.** The 開工 date of a use permit is read and not published. No field links a licence to a zone or a city case; the site area matched for the 5 zones of 大龍265 and 木柵623, and was not tested on other projects. The 建管處 files give no 開工 for a building without a use permit, and no building name.

**Measured.** 20 projects have two or more licences. The city's 建照 date is the latest of the licences in 12 of the 15 projects where they differ, and the earliest in 3. The city's 開工 date of a unit with one use permit is the day of the permit in 282 of 336 projects. The projects with several zones are not counted.

**Open for the plan:** the label and order of the buildings, and what shows when no zone matches.

### O31 — one newest status for a case in the graph, the table and the detail

*Added 2027-01-01 (step 41), from a question of the user on 2026-12-31. Proposed; no code.*

The page holds two copies of a case under review: one in the gazette payload and one in the daily file. The table and the detail take the status from the daily file. The graph takes the words beside a dashed circle from the payload when the payload holds the case, so they can be old. The page joins the two copies by case number and 行政區 and does not compare their times.

Measured 2026-12-31 on 548 dashed cases in both files: all application dates are equal; three names and one 事業種類 differ; in five cases the copies do not agree whether the case ended. One is out of date: `11508013` (雙連段三小段1). The payload reads 「無」, both city pages read 「業已提出申請審查」. The payload was built later than the reading of the daily file, so the build time does not say which status is newer.

**Proposed.**

1. Find why the payload still reads 「無」 for `11508013`.
2. The graph takes the status of a dashed circle from the daily file, and from the payload only when the daily file does not hold the case.
3. The facts of an approval (編號, 核定日期, 階段 and 案名 as printed) stay from the 核定表.
