# Optimization board — Part II: gen-1 membership

> Part of the optimization board. The state of every item is in the "Status register" of `optimization.md`.
> Moved here from `optimization.md` on 2026-12-29 without a change of the text, because that file was too large to read in one call.

## Part II — Gen-1 membership: measurements after decisions D11 and S3/S5 (M1–M12)

These measurements concern the gen-1 membership rules, not the district-page source.
They moved here from `docs/inspections/inspection-batchF.md` without content changes. Their D11,
S3/S5 and F8 decisions belong to the Batch F membership work. They are not gen-2
implementation decisions.

*Replaced on 2026-12-14: see the status register. D11 is archived; the next paragraph has the
implementation.*

**Decided 2026-11-15: D11 = A** (S1's own-parcel form adopts the count rule). The change
opens on the user's word (not yet opened). Also decided the same day: **S3/S5 —
measure first** (below); **F8 option C waits** for D11 and S3/S5; the three read-only
measurements below were ordered.

**D11 implemented 2026-11-24** (openspec `d11-search-guard-count-rule`, opened at the
user's word that day). The guard's own-parcel form now reads the gate's count rule;
a failing count reads `count_refused`. Measured before the code, offline:
of the 62 frozen pairs, 54 are the own-parcel form and 8 are the stem form (all 8
held-here cross-listings, which stay — F8-C still waits). The golden table's S1
column moved by exactly 65 pairs, all accept→refuse; S2/S3/S4/S5 untouched; the three
tier-1 hand-checked units keep all their cases accepted. `search_taipei_cases_api`
gained `own_counts` and `land_core`; both production callers pass them. No cache and
no payload moved: no fresh discovery has run since F3, and a refresh appends and never
removes (the held-here pair 臨沂412 `10205151` stays in its cache). The 62-pair fixture
stays frozen at 62; its test now also pins the post-D11 verdicts (54 refused, 8 stem
admitted).

### Measurements M1–M4 ordered with those decisions (2026-11-15, all read-only)

**M1. The other 46 held-by-no-project pairs (33 projects).** Every one of the 46 names
starts at a different parcel than its unit's and carries a different count; none is the
unit's own parcel with the unit's count. Pattern: a same-section neighbour (`正義段三小段-418等10`
vs `419等9`, 3 cases; `大安段一小段-421等16` vs `427等17`; `臨沂363等28` vs `403等25`), or a
far larger or smaller unit (`永昌段四小段-46-4等117` vs `48等133` and `48等160`, 3 cases;
`虎林38等138` vs `376等48`). A name's parcel can sit inside a unit that later grew, so a
predecessor is possible (the 華興8 shape), but nothing in a name tells which. The hand
sample **does not support admitting them as a group**; D2's "leave them out" stands.
Each one would need its view page (or a user's look) to judge.

**M2. Ids beyond a stem's held min and max (F4's lower bound).** The population is **not
small**: 8,975 ids over all 10 digits of each held stem (7,932 distinct, 674 projects), or
**1,937** (1,903 distinct, 665 projects) for only the id just below the lowest and just
above the highest digit. The "about 60 requests" in the question was wrong. A pilot of
**40 adjacent ids** (the first 40 by project name, **not a random sample**) found: 37 name
no case, 3 name a case in another district, **0 accepted**. The full adjacent probe is
about 32 minutes at one request a second; it was **not run**.

**M3. The 4 nameless orphans have one cause.** The orphan branch reads the case name from
`search_rejected`, then `candidate_names`, never `case_case_names` or the header. All 4
have a name in `case_case_names`: `11412011` (南港玉成段二小段-166, its own unit's B區),
`09210151` (文山萬隆段二小段-463, its own unit's A區, view-verified), and `10203261` /
`10203262` under **玉成段二小段-253-1**, which are the `166地號等12筆` cases (held and badged
by project 166; listed under 253-1 too, F8's "not established" pair, now established as the
stem-rule cross-listing). A name fallback would draw nodes for `11412011` and `09210151`
(2 new nodes) and give `10203261/2` under 253-1 the "未達相似度門檻" flag instead of a silent
empty orphan (2 new flags). Not applied.
*Corrected 2026-12-23 (step 5h): applied. The two own cases join the gazette row of their approval, not two new
nodes, because every reader of a name now sees the header's name, not only the orphan branch.*

**M4. S5 adopting the gate rule (the dry run you chose).** Over the 529 named,
not-view-verified orphans on the payload: S5 accepts 505, both refuse 12, and **S5 refuses
but the gate accepts 12**. Those 12 are exactly: the 7 F7-admitted cases, 華中247's
`09305080`, 吳興163-2's 3 cases (`09102222`, `10103231`, `11510019`) and 臨沂412's `10010221`.
So the effect would be 12 orphan flags cleared and **12 orphan nodes drawn** (24 flags
become 12); nothing else moves. Caveats: the dry run uses the cache's land core, not the
anchor record's built core; it covers S5 only, not S3 (the offer step); a node's
"ghost" status is a viewer judgement, since each name carries a stage and a track.

**M5. Does the city's 完整街廓 block data help the S3/S5 choice? (2026-11-30, read-only,
`docs/portals/urotpe_api.md` §10.)** The city publishes 534 完整街廓 units with their
parcels (`api/Case` `CaseMode`, `api/Ward`). Tested on the drifted M4 cases:

| Project (title parcel) | Case-name parcel | Block of title parcel | Block of case-name parcel | In the project's own parcels? |
|---|---|---|---|---|
| 華中段一小段 247 (`09305080`) | 201-2, 352 | 089113 | 201-2 none; 352 089113 | yes, both |
| 吳興段二小段 163-2 (3 cases) | 247 | 091601 | 091601 | yes |
| 臨沂段三小段 412 (`10010221`) | 414 | none | 091211, 100202 | yes |

- **The block never contradicts these cases, and cannot confirm them.** 089113, 091601 and
  091211 are 089/091 市府劃定 renewal areas over many street blocks, and a shared area does not
  show a shared unit (§10.3: 98 of 173 projects in such areas share theirs). For 臨沂 the title
  parcel has no block.
- **What resolves them is already in the payload.** Each case-name parcel is in the project's
  own gazette parcel list. S1, S2 and S4 accept on that test; S3 and S5 refuse only because
  they get no parcel list. So the S5 choice stays the gate rule (own parcel plus count), as M4
  measured. External block data does not decide it.
- **Where block data could help later.** (1) A missing parcel list: a 自行劃定 完整街廓 unit's
  list matches its project exactly for 23 of 47 projects, and fills a declared-count gap for 1
  (§10.6). (2) A refusal guard after S5 adopts the gate rule: a case parcel in a *different*
  block refutes a similar name. None of the 12 M4 cases is such a case. (3) The S3 offer step,
  where a unit-sized 自行劃定 unit names the owner of a drifted id (the 雅祥段一小段 599/614 pair
  share unit 102610 and are told apart by parcel). Its hit rate in S3 is not measured.

Effect on the board: none. M5 adds no decision and opens no change; S3/S5 stays open.

**M6. A renamed unit loses its former-parcel cases at the next §8 gate (2026-11-30, offline,
read-only).** Found on 萬隆段二小段-623. The city merged the unit's parcels and retitled it
"623地號1筆(原519地號等23筆)", so the project id moved from `519地號等23筆` to `623地號等1筆`
(`data/project_aliases.json`). Its three 519 cases (09611281, 10303241, 10303242) came in
through the national view page's 相關連結 while the land core was still 519. The cache now holds
`land_core` 623地號等1筆 and `own_parcels` `['623']`: the anchor's 地號 cell lists 623 only, and
the "原519" of the 案名 is not read. Run on the cache as it is now, `verify_view_verified_ids`
rejects all three (shape A, similarity 0.35). The next refresh (`urtpe/links.py:3014`) would move
them to `view_rejected` and drop them from `city_case_ids`. The offer step would find no owner,
because no cache holds the 519 core any more.

Which checkers read the unit's parcel list: S1 (the search guard, and the refresh's search list
`parcels_to_try`) and S2 (`_names_an_own_parcel_in_the_own_section`). S3 and S5 compare land cores
only, S4 reads the node's own parcels, S6 and S7 read dates and area words. So a fix to
`own_parcels` is an S1 + S2 change. It does not touch S3/S5.

| Measure, over 677 projects | Count |
|---|---:|
| Anchor text holds 原 at all (mostly a count, "(原N筆)") | 98 |
| Anchor names a 原 parcel | 11 (8 in the 案名, 3 in the 地號 cell only) |
| … a 原 parcel not already in `own_parcels` | 8 |
| Caches with view-verified ids, gate run again offline | 562 |
| **Caches the next refresh would cut** | **3 (5 ids)** |

| Project | Ids the next refresh would reject | Case name starts |
|---|---|---|
| 萬隆段二小段-623 | 09611281, 10303241, 10303242 | 519地號等56筆 / 等23筆 |
| 萬隆段二小段-461 | 09506160 | 468地號等58筆 |
| 華江段三小段-274 | 10104272 | 215-2地號等22筆 |

All three are units renamed after a parcel merger; the alias file marks their old ids orphaned.

| Candidate fix | Projects whose list grows | Parcels added | Latent rejections kept |
|---|---:|---:|---:|
| 1. Add the 原 parcels of the anchor 案名 | 8 | 9 | 5 of 5 |
| 2. Use the parcels of every member record | 58 | 459 | 5 of 5 |

Each added parcel is also one more city search in S1, so fix 1 does the same work with about 2%
of fix 2's extra parcels. A fix must keep the section with the parcel: 中正44's 原 parcel 224-1 is
in 臨沂段二小段, not in the unit's 中正段一小段.

Not measured: which new cases the wider S1 search would find with each fix, and whether any is a
neighbour's. `view_rejected` is empty on all three caches today, so no refresh has cut them yet.
Scripts: `measure_yuan_anchor.py`, `measure_latent_gate.py` (session scratchpad).

**Exposure: which runs would cut them (checked 2026-11-30).** Only `refresh_project`
(`urtpe/links.py:2511`) runs the gate. No scheduled task reaches these 3 caches today:

| Task | Reaches the gate for these 3? | Why |
|---|---|---|
| `urtpe-nightly-sweep` (00:30) | No | It never calls `refresh_project`. It selects only projects without a `twur` link (`fetch_remaining_national_portal.py:322`); all 3 have one (view/51, /153, /216). Its `--from-js --links` rebuild returns the cache as it is. |
| `urtpe-cycle` (04:00) | Not now | Its `refresh` step (`refresh_awaiting_caches.py`) runs only after a new gazette, and only on caches with a case awaiting approval. The dry run chose 90 candidates; none of the 3. |
| `urtpe-poll` | No | Disabled. |

The risk becomes real in two ways:

1. A hand run of a script that calls `refresh_project` on these caches:
   `refresh_whole_corpus.py`, `verify_view_verified_ids.py`, `refresh_rederive_pass.py`,
   `refresh_second_id_source.py`, `refresh_unplaced_by_cell_section.py`. Do not run one of
   these over the whole corpus before the fix, or check the 3 caches after it.
2. A new pending case on one of the 3 units (a new 變更 with an application date and no approval
   date). The cache then becomes a `refresh_awaiting_caches.py` candidate, and the next cycle
   after a new gazette cuts the ids.

**Is a different land core alone a risk? (checked 2026-11-30, offline).** All 722 view-verified
ids held in the caches, against their project's land core:

| Case land core against the project's | 原 in the names? | Ids | Passes the gate today because |
|---|---|---:|---|
| Same | — | 611 | same land core |
| Count differs only (185等21筆 against 185等23筆), ≥ 0.7 | no 原 | 55 | land core ≥ 0.7 |
| Section spelling only (河堤段五小段 against 河堤五小段), 0.95 | no 原 | 2 | land core ≥ 0.7 |
| First parcel differs, 0.45 | no 原 | 2 | own-parcel rule |
| First parcel differs, 0.45 | 原 names an area, not a parcel | 1 | own-parcel rule |
| Count differs only, ≥ 0.7 | 原 is a count, "(原N筆)" | 38 | land core ≥ 0.7 |
| Count differs only, ≥ 0.7 | 原 parcel | 3 | land core ≥ 0.7 |
| **Parcel and count differ, 0.35** | **原 parcel** | **5** | **nothing: the cases above** |
| No parcel in the name (4), or no city name held (1) | — | 5 | no evidence, so no rejection |

The three first-parcel cases are 華中247's `09305081` (A區) and `09407302` (B區), titled
"201-2、352地號等26筆", and 吳興163-2's `09102220`, titled "247地號等2筆(原吳興街二期整宅地區)".
Their title parcels are in the anchor's own 地號 cell, so the own-parcel rule
(`section8-gate-anchor-parcel-drift`) keeps them. A different land core is therefore not the risk.
The risk is a title parcel missing from `own_parcels`, and in our data that occurs only after a
renumbering or merger with "原…地號". The 5 ids above are the complete list of latent
rejections, and fix 1 covers all of them. Script: `measure_vv_landcore.py` (session scratchpad).

*Corrected 2026-12-23 (step 5l): fix 1 is applied (`former-parcels-are-own`). See the register for the difference
from this measurement.*

Effect on the board: none. M6 adds no decision and opens no change. A fix needs an openspec
change on the user's word, with a test first that shows the 5 rejections.

**M7. Agreement of S1, S2 and S3/S5 with each M6 fix (2026-11-30, offline, read-only).** Every
named case in the 677 caches, run through `membership_verdict` with the cache's land core and
counts. *Held* = in the project's `city_case_ids`; *rejected* = in its `search_rejected` and not
held. Fix 1 adds the 原 parcels of the anchor 案名 in the unit's own section (中正44's 原224-1 of
臨沂段二小段 is left out); fix 2 adds every member record's parcels. S3 and S5 share one policy.

| Group | Today | Fix 1 | Fix 2 |
|---|---:|---:|---:|
| Held (2,035): all three accept | 1,992 | 1,992 | 1,992 |
| Held: S1 + S2 accept, S3/S5 refuses | 22 | **28** | 29 |
| Held: S1 accepts only | 10 | 10 | 10 |
| Held: all three refuse | 11 | **5** | 4 |
| Rejected (1,059): all three refuse | 1,059 | 1,059 | 1,059 |

- Fix 1 moves 6 held cases to accept in S1 and S2: the 5 M6 ids and `09506161` (萬隆461's 468
  計畫 case). No rejected case starts to pass, so fix 1 adds no false accept.
  *Added 2026-12-25 (step 7h): this table reads only the names in a project's own cache. On all names of the city, fix 2 lets in
  four cases of a neighbour (福和10-1 for 福和165).*
- Fix 2 also moves `09608220` (犁和段一小段165, held by 犁和102). `urtpe/links.py:1502` names
  this case as a parcel that is *not* the unit's, but `data/project_aliases.json` maps
  `犁和165等20筆 → 犁和102等3筆`. Either the comment or the holding is wrong. Look at it before
  fix 2; fix 1 does not touch it. *Answered below: the holding is right.*
- S4 reads the node's own parcels, and S6 and S7 read no names, so neither fix changes them.
  S4 was not run here.

Disagreements left after fix 1:

| Group | Ids | Cases | Question it belongs to |
|---|---:|---|---|
| S1 + S2 accept, S3/S5 refuses | 28 | 華中247 ×7, 吳興163-2 ×6, renamed units ×6 (萬隆623 ×3, 萬隆461 ×2, 華江274), others ×9 (臨沂412 `10010221`, 潭美579-2, 光華508-6, 雙連197 ×2, 雙連407, 大安590, 金華455-3, 華興8) | S3/S5 |
| S1 accepts only (`stem` / `exact`) | 10 | 大龍265-7 ×6 (the over-attached link of `urotpe_api.md` §10.9), 玉成253-1, 興安628-1, 文林176 ×2 (`exact`, but the name is 振興段四小段176, another section) | F8-C (waits) |
| All refuse, still held | 5 | 臨沂412 `10205151` (D11 `count_refused`, held-here pair), 犁和102 ×2 (165), 玉成253-1 ×2 (166's A/B, M3) | cross-listings and history |

What this means for S3/S5:

- Fix 1 does not change S3/S5: both compare land cores only and never read `own_parcels`. It
  makes the gap more visible (22 → 28).
- If S5 adopts the gate rule (M4), S5 reads `own_parcels` and receives fix 1 with it. The 28
  become all-accept for S5, and the 1,059 rejected cases stay refused, because S2 refuses all of
  them.
- S3, the offer step, gives a rejected id to the one other cache whose land core matches. To use
  the gate rule it must run S2 against each candidate cache's `own_parcels`, and still refuse when
  two caches accept. How many offers that changes is not measured.
- Order: fix 1 first (small, no false accept, needed by both), then S5 on M4's evidence, then S3
  separately. Each step needs the user's word and its own openspec change.

**`09608220`: the holding is right, the comment is stale (checked 2026-11-30).** The case is
犁和102's own 擬訂 (recno 1351, "165地號等20筆", 2009). The city renamed the unit: its later case
names read "102地號(原165地號)等3筆(原20筆)" (`09608221`, `09608224`, `09608225`, `11507028`), and
the national page title reads "102地號等3筆(原165地號等20筆)". The ledger's `confirm_merge` entry
of 2026-11-13 (user-confirmed; commit `600442a`, with the three M6 units) says that 09608220 and
09608221 are consecutive filings of one unit.

| Date | Event | "09608220 is foreign" |
|---|---|---|
| 2026-11-03 | `reject-foreign-view-cases` rejects it from 犁和102 and offers it to 犁和165, then a separate project | true that day |
| 2026-11-13 | the ledger merges 犁和165 into 犁和102 | no longer true |
| 2026-11-15 | `section8-gate-anchor-parcel-drift` keeps it as the "same section, not an own parcel" example | stale |
| later | a11 sees it "rejected and held on purpose" and drops the invariant | seen, not resolved |

The stale claim is in four places: `urtpe/links.py:1502` (comment),
`openspec/specs/cache-freshness/spec.md:410` (scenario: "`165` is not one of the unit's own
parcels"), `tests/test_section8_anchor_parcel_drift.py:77` (docstring: "a neighbour's case"), and
the cache's `view_rejected["09608220"]` (shape A). The rule is not wrong: with `own_parcels`
`['102','159','161']`, a same-section name with another parcel is refused, and the frozen-input
test still checks that. Only the claim that the case is foreign is false.

So fix 2's one extra accept is correct, and the warning above is resolved. Fix 1 does not
accept it: the anchor (recno 528) is titled "102地號等3筆" with no 原. The sibling `09608222`
(165地號等17筆, 概要) is also the unit's; even fix 2 refuses it, because 17 is not in `own_counts`
`[3, 20]`. A correction needs a really foreign example in the four places and the `view_rejected`
record cleared; the spec text changes only through an openspec change.

Scripts: `measure_consistency.py`, `consistency_detail.py` (session scratchpad).

Effect on the board: none. M7 adds no decision and opens no change; S3/S5 stays open.

**M8. Do the city's 新舊地號 and 街廓/劃定 unit data help the S1–S7 decisions? (2026-11-30,
assessment from M5–M7 and `docs/portals/urotpe_api.md` §10.)** Mostly no. They are better used as
an independent audit than as a checker input.

*新舊地號 (old → new parcel numbers).* Every renumbering case found so far names its old parcel
in our own data: the 5 M6 ids in the anchor 案名 ("原…地號", fix 1), and `09608220` in a member
record (165, fix 2). An old→new table helps only where the city renumbered and printed no 原
anywhere; the M6 land-core check found no such case among the 722 view-verified ids. The
新舊地建號 page (`w2.land.gov.taipei`) is not reachable from this machine (TCP-blocked). No help
for S1–S7 now. Look again only if a future refusal shows a renumbering without 原.

*街廓 and 劃定 unit data.*

| Checker | Helps? | Why |
|---|---|---|
| S1 / S2 | No | Their open problem was missing own parcels; fix 1 solves it from our own data with no false accept (M7). |
| S3 / S5 | Not for the choice | All 28 disagreements go away if S5 adopts the gate rule with our own parcel lists (M4, M7). The unit listing (§10.9) only confirms 華中247 and 吳興163-2 afterwards. |
| S3 offer step | Possibly | When a rejected id matches two caches, a different unit or 完整街廓 block could rule one out (the 雅祥599/614 shape, M5). Not measured. |
| F8-C (S1 `stem` / `exact`) | Possibly | A different unit or block refutes a neighbour the stem rule admits. Of M7's 10 S1-only cases, the two 文林176 need no external data: their name is in another section (振興段). |
| S4 | No | It compares a node with its own record. |
| S6 / S7 | No | They read no names or parcels. A unit id would be a new kind of id evidence, close to N3, not a change to S6/S7. |

Limits that keep it a filter, not a rule: a shared unit or block proves nothing (71 of 207 units,
98 of 173 市府劃定 projects share theirs); only 250 of 677 projects reach a unit through the
suffix data, and the base ids were not swept; a rule would depend on a city service, live or as
a snapshot.

Recommendation: decide S1–S7 on our own data, in M7's order (fix 1, then S5 with the gate rule,
then S3). Use the city's unit and block data only (1) as an audit before each change lands —
every newly accepted case must lie in the same unit or block as its project, and a different one
flags a false accept — and (2) as a refute-only guard for S3 offers and F8-C, if those
measurements show a need.

**The audit, measured (2026-11-30).** Population: the 29 cases that fix 1 and S5-with-the-gate-
rule newly accept (the 28 of M7) plus fix 2's `09608220`. Control: the 1,059 rejected cases
(`search_rejected`, not held). Three tests, all read-only:

- **A. Parcel → 劃定 unit** (offline, `api/Ward`): the case's title parcels against every member
  record's parcels.
- **B. The city's case list per unit** (live, `Get_updcase_id.ashx` on 14 base ids, no errors,
  merged with the §10.8 suffix lists — the base call alone missed 15 cases that the city lists
  only under a suffix such as `R089113-01`).
- **C. Footprint overlap** (layer 12, the light-blue `R<unit>-NN` project footprints, 999 features
  from one WFS request in EPSG:3826): the share of the case's footprint inside the union of its
  project's other footprints, by point-in-polygon on a sample grid.

The UDDPlanMap colours (`Layer_Redevelop.json`): light blue `#6495ED` = layer 12, one project
inside a 市府劃定 area; blue `#0000FF` = layer 20 公告自劃單元 and orange `#FF7F00` = layer 30
核准自劃單元, each about one project (test A covers them through `api/Ward`); cyan = layer 57
併送案 (`#00ADCD`) and 50 已失效/廢止 (`#00FFFF`).

| Test | Audit (29) | Control (rejected) |
|---|---|---|
| A: same unit | 29 (26 only a 市府劃定 area; 3 a 自行劃定 unit: 犁和102 096601, 華興8 096809, 臨沂412 100202) | 575 of 1,059 (54%) |
| A: different unit | **0** | 171 |
| B: listed with the project's other cases | 26 | not run |
| B: different unit | **0** | — |
| B: not listed (臨沂412 `10010221`; 犁和102 `09608220`, 華興8 `09708111`) | 3, the 3 with a shared 自行劃定 unit in A | — |
| C: footprint share ≥ 0.9 | **14** (all 1.0) | 20 of 253 with both footprints (8%) |
| C: 0.01–0.9 | 0 | 16 |
| C: outside (0) | **0** | **217 (86%)** |
| C: no footprint (case or project) | 15 | 806 |

- No audit case is in a different unit or outside its project's footprint. The drift cases with
  a footprint (華中247, 吳興163-2, 萬隆623/461, 華江274, 金華455-3) all lie fully inside.
- The footprint is the sharp test: a shared 市府 area passes 54% of foreign cases, a shared
  footprint 8%. Its limit is coverage: 15 audit cases have no footprint, mostly 概要 filings
  (華中 `09305080`, 吳興 `09102222`) or cases outside a layer-12 area (臨沂412, 雙連197, 犁和102,
  華興8). The city draws footprints mainly for 計畫 and 權變 cases.
- The 20 foreign cases at ≥ 0.9 share one shape: one footprint holds several separate filings
  (正義段四小段115 with 131/132/133; 永昌142-1 with 河堤段四小段664, `R109208-04`), as
  `R089305-10` in `urotpe_api.md` §10.9. A full overlap is support, not proof.

So the audit has three tiers: **footprint outside the project's → stop**; same footprint →
support; same 市府 area only → no evidence. The footprints could also serve as a refute-only
guard for the S3 offer step and F8-C (a case outside a candidate's footprint rules it out); that
use is not measured. *Measured in M9: no use for S3; review evidence only for F8-C. "Stop" above
means stop and review: M9 found a true owner drawn outside its own footprint.* Scripts:
`audit_units.py`, `audit_footprints.py`; data `audit_unit_listing.json`, `footprints.json`
(session scratchpad).

Effect on the board: none. M8 adds no decision and opens no change; S3/S5 stays open.

**M9. The footprint guard on the S3 offer step and F8-C (2026-11-30, offline, read-only).** Guard
rule tested: rule out a candidate project when the case's layer-12 footprint lies fully outside
the union of that project's footprints; no footprint on either side = no evidence.

*S3 offer step.* Simulated with `membership_verdict(…, "offer")` against every other cache's land
core, with and without the guard. "Known owner" = another project holds the id.

*Corrected on 2026-12-13 (see M10). The figures below stay as measured. Two limits apply to them.
(1) "0 to two or more" holds when the candidate pool is the caches of payload projects. The real
offer step reads every cache directory (730 on 2026-12-13, 53 of them not payload projects), and
with that pool today's rule sends 3 ids to a dead cache and makes 7 ids ambiguous (over the
stress population and the real input together). (2)
`view_rejected` held 7 ids on 2026-11-30 and holds 11 on 2026-12-13.*

| Population | Ids | Offer today | With the guard | Known owner |
|---|---:|---|---|---|
| `view_rejected` (the real S3 input) | 7 | 6 to one project, 1 to none | no change | all 6 offers go to the owner |
| `search_rejected` (wider stress test) | 1,059 | 452 to one, 606 to none, **0 to two or more** | 1 offer lost | 446 go to the owner, **0 to a non-owner** |

- Nothing to fix: no id matches two candidates and no offer goes to a wrong project.
- One false refute, `10211142` of 市府段二小段-613. Its 擬訂 `10211141` is drawn in `R089318-03`;
  its 變更 `10211142`, same title 613地號等33筆, is drawn in `R109309-01`, about 100 m away. The
  city can draw a later filing of one project in another unit, so "outside" is not safe as an
  automatic refusal.
  *Corrected on 2026-12-16 (see M11): the 地籍圖 shows that `R109309-01` covers parcels 309–314,
  the land of `11410053`, and none of the 613 parcels. The city's case list links `10211142` to
  the wrong polygon; the project did not move. The conclusion stays: "outside" is not safe as an
  automatic refusal.*

*F8-C.* Ids held by two projects, or held where only S1 (`stem` / `exact`) accepts. The holder's
footprint comes from the cases on its own gazette nodes only (a first run that used all its
`city_case_ids` was circular: 265-7's footprint then contained the very ids under test).

| Holder | Ids | Outside | Inside | No footprint |
|---|---:|---:|---:|---:|
| Holds the id only at project level, not on its own nodes (suspect) | 13 | **4** (大龍265-7's 1090827x) | 1 (興安628-1 `09810242`, 0.95) | 8 (265-7's 1141101x, 玉成253-1 ×3, 253地號等9筆, 文林176 ×2) |
| Holds the id on its own node (true holder) | 8 | **0** | 4 (大龍265, 0.94–1.00) | 4 |

- The guard never rules out a true holder here, and flags 4 of the 13 suspect holdings, all the
  265-7 over-attachment. For 興安628-1 it supports keeping the case (a 628 → 628-1 predecessor
  the stem rule admits).
- A free payload signal does better: "held at project level only, not on any own node" marks the
  suspect side of every cross-listing above, with no city data. The footprint can confirm some of
  them but cannot reach 玉成 and 文林 (no footprint).

Conclusion: do not add the footprint guard to S3. For F8-C, base the rule on "project level only,
not on an own node", and use the footprint as review evidence, never as automatic removal (the
`10211142` shape). Script: `guard_offer_f8.py` (session scratchpad).

Effect on the board: none. M9 adds no decision and opens no change; F8-C still waits, S3/S5 stays
open.

*Added 2026-12-17: the F8-C signal counted over today's payload (offline, read-only).* Source:
`data/projects.json` at the working tree of 2026-12-17 (680 projects, 1,455 records; M10 used 677
and 1,453). "Held" follows `urotpe_api.md` §10.9: `links.taipei`, a node's `links.taipei`, or
`links.orphan_nodes[].case_id`. Script: `f8c_count.py` (session scratchpad, not kept).

| Population | Holdings | Single holder | Held by 2+ projects |
|---|---:|---:|---:|
| Held with no gazette-node link (project level and orphan nodes) | 549 | 536 | 13 |
| Held at project level only (orphan nodes excluded) | 29 | 22 | 7 |

- 12 ids are held by 2+ projects. In 11 of them one holder links the id on a node and the other
  does not (the suspect shape above). In 1 no holder links it on a node.
- The five drifted M4 orphans (華中247 `09305080`; 吳興163-2 `09102222`, `10103231`, `11510019`;
  臨沂412 `10010221`) each have one holder, at project level only, with no orphan node. None is in
  a cross-listed population.
- So the signal "project level only, not on an own node" is safe for F8-C only with a second-holder
  test. Without it the rule reaches 22 single-holder true owners, the five drifted orphans among
  them, and 536 if an orphan-node holding counts as "no own node" (S5 adopts those on purpose).
- Rule wording for the Decisions table: *remove an id from a holder only when another project also
  holds it and the holder has no own node for it.* The board text says "cross-listed case" already;
  the rule text should say this explicitly.
- Not checked: whether M9's own count treated an orphan-node holding as an own node (it decides
  22 against 536 for the broad reading). This counts who a rule would reach, not what it would
  remove.

**M10. The S3 and S5 options, measured on today's payload (2026-12-13, offline, read-only).**
Source: the payload of the 2026-11-25 gazette (`data/projects.json` at `0642958`: 1,453 records,
677 projects) and the 730 directories of `data/.link_cache/`. 53 of these are not payload
projects. Scripts: `measure_s3s5.py`, `s5_rules.py`, `measure_s3_strict.py`, `measure_s2_strict.py`
and `measure_followup.py` (session scratchpad, not kept). No request, no cache write. M10 answers
M7's open question for S3 ("how many offers that changes is not measured") and corrects M9 (see
the note in M9).

Terms. *Today's rule*: the `offer` and `orphan_name` policies, the land core against one core at
0.7. *Gate rule*: `membership_verdict(…, "gate")` with a full `Unit` (land core, own parcels, own
counts), as S2 uses it. *Exact parcel only*: the gate rule without the stem branch of
`_parcel_rule`; the case name must name an own parcel by its exact token.

*What each site decides.*

| | S5, the orphan name branch | S3, the offer step (`offer_rejected_ids`) |
|---|---|---|
| Input | a held case with a name that no gazette node anchors and that is not view-verified | a view-rejected id that looks for its owner |
| Accept | draws an orphan node in the Viewer | appends the id to another cache's `city_case_ids` and fetches its milestones |
| Refuse | puts the flag 孤兒案件未達相似度門檻 on the anchor record | no move |
| Writes the cache? | no | yes, append-only |
| Cost of a wrong accept | a foreign node on the graph until the next emission | a foreign case in a cache until a person removes it |
| Call site today | `membership_verdict(name, Unit(core), "orphan_name")`: no parcels, no counts | `membership_verdict(name, Unit(core), "offer")` over every cache directory with a land core |

So S3 and S5 are two decisions, and their answers can differ.

*S5.*

| Orphan ids | Count |
|---|---:|
| all | 541 |
| view-verified (S5 is not asked) | 9 |
| no name (S5 is not asked) | 3 |
| **named: S5 decides** | **529** |
| accepted by every rule | 505 |
| refused today, accepted by the gate rule | **12** |
| refused by every rule | 12 |
| accepted today, refused by the gate rule | 0 |
| more accepts with M6 fix 1 | 0 |

- These are M4's 12 cases again, on today's payload. The refusal flags go from 24 to 12.
- All 12 name an own parcel by the exact token. None needs the stem branch, so the gate rule
  and the exact-parcel rule give the same result here.
- M8's audit lists 10 of the 12 with their project's other cases. Two (`10010221` 臨沂412,
  `09708111` 華興8) share only a 自行劃定 unit. They are the weakest two.
- M7's group of 28 is a count over the policy. The S5 site sees 12 of them, because it decides
  only named ids that no node anchors and that are not view-verified. So M6 fix 1 does not have
  to come first.

What the Viewer would draw (the ghost-node question that F1 left open):

| Case | Project | Filing | Schedule |
|---|---|---|---|
| `09305080` | 華中247 | 擬訂 事業概要 | 已失效 |
| `09102222` | 吳興163-2 | 擬訂 事業概要 | 已核准 |
| `10103231` | 吳興163-2 | 變更(第二次) 事業計畫、權利變換 | 自行撤回 |
| `11510019` | 吳興163-2 | 變更(第三次) 事業計畫、權利變換 | 審查中 |
| `10010221` | 臨沂412 | 擬訂 事業概要 | 已核准 |
| `09506191` | 潭美579-2 | 擬訂 事業概要 | — |
| `09808102` | 光華508-6 | 擬訂 事業計畫 | 自行撤回 |
| `09410261`, `09611191` | 雙連197 | 擬訂 事業概要 (two filings) | — |
| `09803212` | 雙連407 | 擬訂 事業概要 | — |
| `09705021` | 大安590 | 擬訂 事業概要 | — |
| `09708111` | 華興8 | 擬訂 事業計畫 | 自行撤回 |

8 are 事業概要 filings, 3 are withdrawn, 1 is under review and 1 has expired. None is a new
approval. The Viewer already draws 505 orphan nodes through this branch.

*S3, the real input.* `view_rejected` holds 11 ids. Under all three rules each goes to a cache
that already holds it, so no S3 rule changes a cache today. One of the 11, `09608220`, goes to
`信義區-犁和段一小段-165地號等20筆`, the old cache of a unit that the ledger merged into 犁和102 on
2026-11-13. It is not a payload project (see "The candidate pool" below).

*S3, a stress population.* The `search_rejected` ids that the source cache does not hold (M9's
method, with payload caches as sources and as candidates). Distinct ids, with (source, id) rows
in brackets:

| Result | Today's rule | Gate rule | Exact parcel only |
|---|---:|---:|---:|
| no owner found | 298 (606) | 292 (595) | 292 (595) |
| one owner, which holds the id | 231 (447) | 231 (432) | 235 (456) |
| one owner, no cache holds the id | 4 (6) | 6 (8) | 6 (8) |
| two or more owners (no offer) | 0 | **4 (24)** | 0 |
| one owner, a wrong one | 0 | 0 | 0 |
| total | 533 (1,059) | 533 (1,059) | 533 (1,059) |

- **The gate rule makes 4 ids ambiguous.** They are the four 南港段一小段 531地號等2筆 cases
  (`09606050`, `10301282`, `10907301`, `10907302`). Unit 531-4 also accepts them, because the
  stem branch of `_parcel_rule` lets own parcel 531-4 admit the name "531地". The count is 2 on
  both sides. Today's rule sends these ids to the right owner (531).
- Without the stem branch the ambiguity goes. On S2 that variant changes 0 of the 2,035 held
  named cases (1,332 held, 703 view-verified).
- Both new rules give 6 more ids an offer: `09410261`, `09611191`, `09705021` and `09803212` go
  to the unit that holds them. `10211301` (168-3地號等35筆) goes to 166-2, whose held case reads
  "166-2(原168-3)地號等34筆(原35筆)" and has the next id. `09112270` (508地號等11筆, 概要) goes to
  金華455-3, whose held cases read "(原508地號等11筆)". From our own data both read as the unit's
  own filings; they were not read live.

*The candidate pool, a separate S3 defect.* `offer_rejected_ids` reads every cache directory
with a land core, and 53 of the 730 are not payload projects. Measured over the stress population
and the real input together:

| Result with the real pool (730) | Ids | With a pool of payload projects only |
|---|---:|---|
| one offer, to a dead cache that holds the id | 3: `11301311` (正義段四小段-243地號等24筆), `11008201` (仁愛段一小段-85地號等5筆), `09608220` (犁和段一小段-165地號等20筆) | no offer |
| two or more, only because a dead cache also matches | 5: `10703311`, `10703312`, `10703313` (玉成段三小段-545), `09303020` (大龍段二小段-15), `11306071` (橋北段一小段-463-7) | one offer, to a payload cache that already holds the id |
| two or more, only because a dead cache also matches | 2: `09206051`, `10303242` | no offer |

- The harm: the source records an adoption (`adopted_by`) by a project that the payload does not
  have, and a future append goes to a cache that no project reads.
- With a payload-only pool, no id gets a new append: the 5 single offers go to a cache that
  already holds the id.
- This is not a fix only. The requirement "A rejected view-verified id is offered to its own
  project" (`openspec/specs/cache-freshness/spec.md:461`) defines ambiguity over "other caches".
  A pool change is a MODIFIED requirement that carries its 4 scenarios and its body.

*Options for S5.*

| | S5-1 Keep | S5-2 Gate rule | S5-3 Exact parcel only |
|---|---|---|---|
| Effect today | none | +12 orphan nodes; flags 24 → 12 | the same as S5-2 |
| One rule with S2? | no | **yes** | no, unless S2 also changes |
| Risk | none | a future name that matches only through the stem branch can be drawn (display only) | none known |
| Cons | 12 filings of the right unit stay flags; 2 xfails stay; F1 stays open for S5 | inherits the stem branch | a new predicate; a third rule, or a change to S2 |

*Options for S3.*

| | S3-1 Keep | S3-2 Gate rule | S3-3 Exact parcel only |
|---|---|---|---|
| Effect on the real input | none | none | none |
| Stress population | — | +6 ids offered; **4 ids lose a correct offer** | +6 ids offered; 0 lost |
| Wrong owner | 0 | 0 | 0 |
| Pros | no risk; cache writes stay narrow | one rule with S2 | finds the owner of a drifted id |
| Cons | a drifted id (the 華中247 shape) finds no owner; 2 xfails stay | loses correct offers | a new predicate; it needs the parcels and counts of each candidate cache |

The pool change is independent of all three options.

*Rules for any option that moves a site.*

1. Wire the call site. Both sites pass `Unit(core)` only, so a changed policy with an unchanged
   site changes nothing in production. The tier-1 test passes a full `Unit`, so it turns green
   anyway: a false green. Add a site-level test, for example that the emission draws 華中247's
   `09305080` node.
2. Get the parcels and the counts at the site. S5: `own_parcels_of(anchor_record)` and
   `own_counts_of(project)`. S3: each candidate cache's `own_parcels` and `own_counts`.
3. Do not remove the stem branch inside `_parcel_rule` or `_case_name_carries_parcel`. S1 shares
   them, and F8-C still waits. An exact-parcel rule needs its own predicate.
4. Remove the strict xfail marks first (2 for S5, 2 for S3), before the code change. Otherwise
   they turn to XPASS and fail the suite. Change the xfail count in `AGENTS.md`.
5. Take the change to the golden table from the frozen fixture, not from today's payload, as
   D11 did ("the S1 column moved by exactly 65 pairs").
6. Commit the code, rebuild the payload and publish it in one sitting, before 00:30. Otherwise the
   next productive sweep rebuilds the orphan nodes, the A11 explained-diff guard refuses and stays
   closed, and the next gazette stops at `dirty_tree`.

*Recommendation (not a decision).*

1. **S5: S5-2.** It shares one rule with S2 and draws 12 filings of the right unit. The audit
   found none in another unit, and none needs the stem branch. Choose S5-1 if you want no
   non-gazette nodes beyond the 505 that the Viewer draws now.
2. **S3: S3-1.** Record its two xfails as a decided exception. Today S3 gains nothing, and the
   gate rule loses 4 correct offers. Reopen S3 when a real view-rejected id finds no owner. Then
   move S2, S3 and S5 together to the exact-parcel rule (it moves 0 S2 cases today).
3. **The candidate pool: an OpenSpec change, low priority.** It creates no new membership today
   and closes the dead-cache path.
4. **F8-C:** after these, base it on M9's signal (a case held at project level only, not on an
   own node).

Effect on the board: M10 adds no decision and opens no change. It adds one open item, the S3
offer pool, to the status register.

**M11. Does the city link each case to the right footprint? A small check on the cases of M8 and
M9 (2026-12-16, read-only).** M8 Test C and M9 put a case on the map in two steps: the city's case
list (`Get_updcase_id.ashx`) names the layer-12 polygon of the case, and the check treats that
polygon as the case's land. `10211142` showed that the first step can be wrong. M11 measures how
often, on the cases that M8 and M9 used.

Method. Inputs fetched again, all read-only: the 1,011 layer-12 polygons of
`Taipei:uro-redevelop-ALL-5` (946 ids), the case list of every one of the 946 ids (one call per
second, 0 errors), and the 地籍圖 `Taipei:LAND-ALL-TWD97` of the 7 sections involved. Population:
the M8 Test C rule and the M9 F8-C rule, run again on today's caches, plus M9's S3 refute: 54
(project, case) pairs (M8 28, M9 F8-C 25, M9 S3 1). M8 had 29 pairs on 2026-11-30; the caches
changed after that. For each pair: take the parcels that the case title names, and test whether
they lie inside each polygon that the city lists for the case (the mean of the parcel's outer-ring
vertices inside the polygon). Scripts: `m10_fetch.py`, `m10_check.py`, `m10_diag.py` (session
scratchpad, not kept).

| Result (per case–polygon pair) | Pairs |
|---|---:|
| The city lists the case under no polygon (cannot test; no footprint in M8 and M9 either) | 25 |
| The polygon covers the title parcels | 16 |
| Split zones: the title names two parcels, each zone polygon covers one (華中247, `R089113-02..06`; `-01` covers both) | 4 |
| Renumbered: the title parcel no longer exists or moved, but its sub-parcels or its new number lie in the polygon | 8 |
| **Wrong polygon** | **1** |

The 8 renumbered pairs, read by hand:
- 萬隆 (6 pairs, `R089801-01/-02/-10`): parcels 468 and 519 are gone from the 地籍圖. Their
  sub-parcels (468-1, 468-2, 519-2, 519-3) lie inside, and so do 461 and 623, the new land cores.
- 華江274 (`10104272`, `R089104-06`): the polygon covers only parcel 274, the new number of the
  old 215-2 (M6).
- 興安628-1 (`09810242`, `R089810-01`): the polygon covers 628-2, 637, 637-1~3 and three more,
  not parcel 628. The case is the only one on that polygon's list. The likely reason: 628 was split
  after the filing, and the city drew the polygon on the new parcels.

The 1 wrong pair is `10211142` under `R109309-01`. The case title is 市府段二小段613地號等33筆.
Parcel 613 lies only in `R089318-03`, the polygon of the 擬訂 `10211141`. `R109309-01` covers
parcels 309–314, the land of the other case on its list (`11410053`, 310地號等36筆). So the city's
list links the 613 變更 to the wrong polygon; the project did not move. This is an inference from
the 地籍圖 and the titles; the city does not state it.

Conclusions.
1. Of the 29 testable pairs, the city links 28 correctly. The one wrong link is the known
   `10211142`. The footprints that M8 Test C and the M9 F8-C rows used are correct, so their
   figures stand.
2. M9's reading of `10211142` is corrected (see the note in M9).
3. Rule for a reviewer who uses a footprint: test the case-title parcels against the 地籍圖 first.
   When the title parcel is gone, test its sub-parcels or its new number. A plain
   "parcel inside polygon" test flags 8 correct pairs here.
4. Limits: this is the sample of M8 and M9, not the city's error rate over all case lists (the full
   sweep). The 地籍圖 is today's; the renumbering is read from sub-parcels and new numbers, not from
   an official old-to-new record (`w2.land.gov.taipei` is still blocked from this machine).

Effect on the board: none. M11 adds no decision and opens no change.

**M12. S3, S5 and F8-C after the parcel searches (2026-12-23, offline, read-only).** Source: the
payload of 2026-12-23 after the live round of step 5f (681 projects, 1,457 records) and the caches
behind it. Scripts: `s5.py`, `s5b.py` (session scratchpad, not kept).

*S5.* The refusal flags are 27 (24 before the round). The three new ones are cases that the round
joined under an old first parcel: `10211301` (振興166-2), `09908061` (雙連689) and `09112270`
(金華455-3). The gate rule accepts all three by an own parcel, so S5-2 now draws **15** cases (M10: 12)
and still refuses 12. No id of the 15 is held by a second project.

*S3.* M10 found one gain of the new rules that is more than a repeat: an offer for two ids that no
cache held, `10211301` and `09112270`. The parcel search has now joined both to their projects. The
cost that M10 measured (the gate rule makes 4 correct offers ambiguous) was not measured again. The
argument for S3-1 is stronger.

*F8-C.* 12 ids are held by two projects. The rule on this board ("another project also holds the id,
and the holder has no own node for it") reaches 13 holdings. In 4 of them the case belongs there:

| Holding | Name fits the holder (gate rule) | On the holder's national page | The board's rule | With the two tests |
|---|---|---|---|---|
| 大龍265-7: `10908271`–`10908274`, `11411016`, `11411017` | no | no | remove | remove |
| 玉成253-1: `10203261`, `10203262`, `10405043` | no | no | remove | remove |
| 玉成253地號等9筆: `10405043` | yes | no | **remove (wrong)** | keep |
| 萬隆519: `10303241`, `10303242` | yes | yes | **remove (wrong)** | keep |
| 萬隆623: `09611281` | no | yes | **remove (wrong)** | keep |

- `10405043` is on no node of either holder, so the board's rule removes it from both projects.
- The two tests are: the case name does not fit the holder under the gate rule, and the holder's
  national page does not name the case. With them the rule removes 9 holdings and keeps the 4.
- The wrong holdings do visible harm: they set 25 of the 31 project dates of 大龍265-7, and
  `10203261` and `10203262` set 10 of the 21 dates of 玉成253-1. `10405043` sets the other 11, so no date of that card is its own. `keep-latest-case-date` does not
  correct this, because the later date of a foreign case still wins.
- F8-C does not need the S3/S5 choice: no S5 case is held twice, and S3-1 changes nothing.
- A parcel search is not evidence of membership here. The parcels of 265-7 return the neighbour's six
  cases (`urotpe_api.md` §10.11), and those of 玉成166 do not return two of its own (§10.13). A search of
  parcel 265 does not help either (read live 2026-12-23): it returns the six and also `09603210`, the 概要
  of 265-7 itself. The name does separate them: under the gate rule each of the 11 cases on 265-7's list
  fits one of the two projects and not the other (5 fit 265-7, 6 fit 265).
- **A removal alone does not last.** The guard of the first-parcel search accepts the six by its stem form
  (searched parcel 265-7, name 265) and does not compare the count there. The same guarded search, run live on
  2026-12-23, keeps all six, and the refresh adds every kept case that the list does not hold. So F8-C must
  also stop such a case at the search, or record it as refused.
- The harm on 265-7's card in full: 核定日期 reads 2026/11/10 (own cases: 2012/04/26), 建照核發日期 reads
  2022/01/04 (own: 2008/10/22), and the implementation and rewards cards both read the neighbour's
  `10908271`.

*Recommendation (not a decision).* S5: S5-2. S3: S3-1. F8-C: end the wait, and open its own change with
the two tests above and a rule that keeps a removed case out at the next search. Do F8-C before S5: it corrects
dates and figures that a reader sees now.

Effect on the board: M12 adds no decision and opens no change. It updates the rows S3, S5 and F8-C of
the status register, and F8-C is a step of its own since the review of 2026-12-23 (step 5j).
*Corrected 2026-12-23 (step 5j): applied. The removal is recorded on the project, so the search guard keeps its
stem form and a later search does not add the nine again.*

### Step 8y — data of a rejected case stays in the cache

*Added 2026-12-31, from finding 2 of the dashboard review (step 34). Built on the branch `rejected-case-leaves-every-layer` on the user's word of that evening; the merge and the repair of the live data wait for a word of their own.*

**The fault.** A page of the national portal can name a case number of another project. The ownership check
(`reject-foreign-view-cases`, `ba2700b`, 2026-11-03) rejects such a case and takes it from `city_case_ids`. It does not
take `implementation`, `rewards`, `case_schedules`, `case_headers` and `case_case_names`. The dates go only since
`7028bc2` (2026-11-04), so the three cases that were rejected before it kept them.

Measured on the 681 caches of 2026-12-31, read only:

| Project | Rejected case | Its owner | Dates stay | What a reader sees |
|---|---|---|---|---|
| 大安段一小段557 | `09511211` | 吉林603 | yes | 開工 2024-04-16 and the figures of the other project (1,689.69 ㎡, 19 households); own record `09901161`: 1,794 ㎡, 48, no start. The dashboard says 施工中 in place of 已核定未領建照 |
| 龍泉段一小段169 | `09807161` | 康寧262 | yes | the dashboard says 已領建照未開工 in place of 已核定未領建照; the graph is right |
| 犁和段三小段89 | `10001252` | 寶清353-2, B區 | no | the figures of the other project (535 ㎡, no households); own record `10310091`: 1,035 ㎡, 13 |
| 中山段一小段254 | `10202065` | 辛亥163 | yes | stage and main figures are right |
| 河堤段四小段263-19 | `10106081` | 圓環103-2 | no | stage and main figures are right |
| 雙連段二小段208 | `09905162` | 通化121 | no | main figures are right |

**Why it does not go away.** `remove_foreign_cases()` starts from `city_case_ids`, and the check already took the case
from that list. The refresh of 犁和89 on 2026-12-30 left the data too.

**Why the two pages differ.** The graph shows the merged dates of the project's own cases. The dashboard reads the dates
of every case in `links.case_milestones` (`viewer/dashboard.js:232`) and does not ask whether the project holds the case.
One stage, calculated in the pipeline for both pages, belongs to the plan of the dashboard and not to this step.

**Proved 2026-12-31.** `scripts/refresh_rederive_pass.py` of 2026-11-06 wrote the figures of all six through `refresh_project()` (`2d9cccf`); `data/refresh_rederive_pass.log` names each case.
There are two ways. The refresh asked about a rejected case that had kept its dates (大安557, 龍泉169, 中山254). Or it read the figures first and its own check rejected the case later in the same run (the other three).

**The rehearsal** *(copies, payload of 2026-12-31 07:10)*. The new code alone changes no payload. After the repair exactly the six projects differ, and the four stages go from 142 / 20 / 168 / 351 to 144 / 19 / 167 / 351.
The nightly job would refuse the repair of three of them ("the case … is gone"), so a person does it. The steps and the way back stand in the tasks of the change.

**The step.**

1. Prove which command wrote the figures.
2. The check takes a rejected case out of every layer (`_drop_case()` does this for a foreign case), and keeps the name that a later check needs to lift a rejection.
3. `remove_foreign_cases()` finds data of a case that the project does not hold.
4. A check names each value of the payload whose case is not one of the project. It warns, on the status page too, and never stops a gazette.
5. Repair the six caches, first on a copy, then rebuild and publish in one sitting.
