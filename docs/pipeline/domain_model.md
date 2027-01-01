# Domain Model

Current-payload measurements in `docs/domain-model.html` carry `data-doc-field`
markers. Run `python scripts/sync_domain_model.py` after an ingest or rebuild.
Use `--check` for a read-only stale-field check. Historical measurements remain
in their dated prose and are not regenerated. Do not hand-edit marked regions.

This document describes what is on `main`. It names no number that a nightly job
moves (applications, units, uids, answers): the status page and the run records
hold those. The page has the same parts in two languages; its §7 to §12 are the
parts after "TaipeiCase" here.

```mermaid
classDiagram
    direction LR

    class RawRecord {
        int recno
        str date
        str district
        str name
        str land
        str implementer
        str planner
        str parse_error
        str gazette_id
        str source_fault "the reader's mark on a cut row; in memory only"
        dict recovery "where a recovered row comes from"
        list patches "Patch, see below; never emitted"
    }

    class CleanRecord {
        int recno
        str date "as printed"
        str iso_date
        tuple ymd
        str district
        str district_land
        str name
        str name_raw
        str land
        str section
        str first_parcel
        list parcels
        dict aliases
        int land_count
        int orig_count
        str named_anchor
        str area_section
        str stage
        int stage_index
        str track
        str implementer
        str planner
        list auto_fixes
        list review_flags
        str gazette_id
        dict links
        dict implementation
        dict implementation_by_case "a node with two or more cases"
        dict rewards_by_case "the current approval only"
        str stage_事業計畫
        str stage_權利變換
        str section_land "the section that the 地號 cell names"
        dict recovery
        bool national_badges
        list patches "Patch; empty after --from-js"
        set parcel_set()
    }

    class Project {
        str project_id
        int anchor_recno
        list members
        list borderline
    }

    class DiscoveryResult {
        str project_id
        str land_core
        str twur_view_id
        str twur_url
        list city_case_ids
        dict national_milestones
        dict taipei_milestones
        dict case_milestones
        dict milestones_source
        dict implementation
        dict rewards
        dict search_rejected
        dict candidate_names
        dict case_schedules
        list view_verified_case_ids
        dict case_headers "the step in the header of each case"
        dict case_case_names "the name in the header of each case"
        dict superseded_by "old number to new number"
        dict view_rejected "ids of the national page that the name refused"
        dict adopted_from_view "id to the project that held it before"
        str twur_name "案名 of the national page"
        list own_parcels
        list own_counts
        dict sibling_probed
        dict foreign_cases "cases that left, with their owner"
        str status
        str error
    }

    class GraphDocument {
        int schema_version
        str generated_at
        str source
        str published_date
        dict counts
        list projects
    }

    class ProjectGraph {
        str project_id
        int anchor_recno
        str district
        str section
        str implementer
        str name
        list member_recnos
        list nodes
        list edges
        dict links
        str published_date
        dict implementation
        dict rewards
        list implementation_by_area
        dict base_area
    }

    class ProjectLinks {
        str twur "address of the national page"
        str twur_name
        list taipei "case numbers of the unit"
        dict milestones_national
        dict milestones_taipei "merged dates"
        dict milestones_source "label to the case that holds the date"
        dict case_milestones "case to its own dates"
        dict case_schedules
        dict candidate_names
        list view_verified_case_ids
        list orphan_nodes "virtual cases, made at emission"
        dict permit "the use permit, see below"
        list licences "only when one is found, see below"
        dict search_rejected
        dict superseded_by
        dict view_rejected
        dict adopted_from_view
        dict foreign_cases
    }

    class Node {
        int recno
        str date
        str stage
        int stage_index
        str track
        str area
        bool is_current
        str case_name
        str name_raw
        str land
        str section
        str first_parcel
        list parcels
        dict aliases
        int land_count
        int orig_count
        str named_anchor
        str area_section
        str implementer
        str planner
        dict implementation_by_case "only with two or more cases"
        dict rewards_by_case "the current approval only"
        bool national_badges "only when true"
        dict recovery "only on a recovered row"
        list review_flags
        list auto_fixes
        str district
        str district_land
        str stage_事業計畫
        str stage_權利變換
        dict links
        dict implementation
    }

    class Edge {
        int from
        int to
        str kind
    }

    %% ---- portal payload shapes (labels are the values) ----
    class TaipeiMilestones {
        dict label ~ date   %% STAGE_FIELD_MAP from second.ashx
    }
    class TaipeiImplementation {
        dict field ~ value  %% third.ashx
    }
    class TaipeiRewards {
        dict field ~ value  %% fourth.ashx
    }
    class NationalMilestones {
        dict label ~ date   %% 推動歷程 from view/<id>
    }

    %% Field descriptions RENDER, so derivation is stated here rather than in a comment.
    class TaipeiCase {
        str case_id "案號 — names one case on the case platform only"
        str case_name "free text, self-describing"
        str project_id "owning unit"
        list record_recnos "records citing it; empty ⇒ virtual"
        str node_date "ISO; \"\" if none"
        str stage "parsed ← case_name"
        str track "parsed ← case_name"
        str area "區段, parsed ← case_name"
        str declared_parcel "首宗地號, parsed ← case_name"
        int declared_count "筆數, parsed ← case_name; None if omitted"
        str schedule "審查中 · 已核准 · 已核定 · 施工中 · 已完工 · 完成成果備查 · 自行撤回 · 已駁回 · 已失效 · 已撤銷 · 無"
        dict milestones "34 fields — owned HERE, not on the record"
        dict milestones_source "which case a merged milestone came from"
        str provenance "how the case was found"
        bool orphan "true ⇒ no record cites it"
    }
    note for TaipeiCase "The JOIN has landed (case-record-join spec, urtpe/case_join.py).<br/>The unified per-case object is still proposed.<br/>A virtual case is one self-contained object;<br/>a real case is four dictionaries plus a duplicate.<br/>case_id has two source spellings - normalise only to join.<br/>An application of the district pages is a class of its own, see below."

    %% ---- sources ----
    class PDFGazette
    class TaipeiPortal
    class NationalPortal

    PDFGazette "1" --> "*" RawRecord : one for each row
    RawRecord "1" ..> "0..1" CleanRecord : cleanse/normalize (a row that stays cut has none)
    CleanRecord "*" --> Project : members
    Project ..> GraphDocument : build_graph_document

    NationalPortal --> DiscoveryResult : twur_view_id/url + national_milestones
    TaipeiPortal --> DiscoveryResult : city_case_ids + milestones + implementation + rewards

    Project --> DiscoveryResult : discover_project_links (searched by land core, kept under project_id)
    DiscoveryResult --> NationalMilestones
    DiscoveryResult --> TaipeiMilestones
    DiscoveryResult --> TaipeiImplementation
    DiscoveryResult --> TaipeiRewards

    GraphDocument "*" --> ProjectGraph : projects
    ProjectGraph "1" --> "*" Node : nodes
    ProjectGraph "1" --> "*" Edge : edges

    %% ---- what a node copies from its own case ----
    Node ..> TaipeiImplementation : implementation snapshot
    Node ..> TaipeiMilestones : copy of the dates of its case

    ProjectGraph "1" --> "1" ProjectLinks : links
    DiscoveryResult ..> ProjectLinks : attached at emission

    %% ---- the case layer: the JOIN has landed (case-record-join spec +
    %% urtpe/case_join.py, Wave 5 2026-11-01); the unified per-case object
    %% below is still proposed --------------------------------------------
    %% Many-to-many by design (D2): recovery.cases may select a subset of the
    %% discovery candidates. Precedence (recovery wins) and the read-side id
    %% normalisation live in the case-record-join spec — stored spellings are
    %% verbatim; normalise only to join.
    CleanRecord "*" --> "0..*" TaipeiCase : joined via case_join
    %% Invariant 3: milestones live on the case; a node may reference them.
    Node ..> TaipeiCase : renders (solid · dashed orphan · recovered)
    TaipeiCase --> TaipeiMilestones : owns

    %% ---- read model: derived in the browser by viewer/dashboard.js, never
    %% emitted (policy-dashboard spec). DashboardRow is one row of flatten();
    %% ReviewYear is one row of reviewOf(), per interval -------------------
    class DashboardRow {
        str project_id
        str status
        float idle_years
        float review_years
        float review2_years
    }
    class ReviewYear {
        int year
        int projects
        float min
        float q1
        float median
        float q3
        float max
    }
    ProjectGraph ..> DashboardRow : flatten (browser, one row per project)
    DashboardRow "*" --> "1" ReviewYear : reviewOf (by year of first approval, per interval)
```

## Notes

- **PDF** is the family skeleton and the heartbeat: one `RawRecord` for each gazette row, and one `CleanRecord` for each node. A row whose 地號 cell the publisher cut, and that neither another gazette nor the city's API completes, stays in `raw.tsv` with its fault and becomes no node. So the graph holds every approval that could be read, and the report names the others.
- **`recno` (編號) is a position in one PDF and no identity.** The list is newest-first, and the city adds, edits and re-dates rows. Across gazettes an approval is named by the land core of its 案名 and its date.
- **Join identity** is the land core `{district}{section}{first_parcel}地號等{count}筆` (`build_land_core_key`), shared by merge and both portals. `project_id` is the slug of the latest approval's land core, so it moves when a gazette adds an approval. The identity that stays is `project_uid`, see below.
- **Taipei** (都市更新審議服務平台) is pre-approval depth: per-`case_id` timelines (`case_milestones`), merged into `taipei_milestones` (for each label, the latest date that one of the project's own cases holds, whatever the order of the cases) with the holding case in `milestones_source`, plus `implementation` (`third.ashx`) and `rewards` (`fourth.ashx`). 開工日期 and 使照核發日期 have another rule: they come from the 擬訂 plan case (`pick_implementation_payload`). When no plan case holds one, the record with the most data gives it, and the project gets a flag.
- **National** (內政部國土管理署都市更新入口網) is post-approval breadth: one `view/<id>` per project (revision rollup), `national_milestones` (推動歷程 incl. 使用核發).
- **Three sources state when a building was finished**: 使照核發日期 of the city, 使用核發日期 of the national page, and the use permit of the building authority. The third one is a witness and repairs nothing, see below.
- **Node anchoring** has two steps. `_match_case_by_date` takes the one case whose 核定日期, 權變核定日期 or 概要核准日期 is the node's date, first on the exact day, then ±1 day. When no case or more than one fits, `resolve_node_cases` looks for the case by its 案名, by the dates of its header, by the numbers beside a known case, and by a search of all parcels. The last two ask the city, so only a job that may ask it uses them; an emission never does. No step takes a case by its position in the list. A node that still has no case keeps a review flag.
- **Per-record `implementation` snapshots** ride onto nodes. A node with two or more cases has `implementation_by_case` too. The node of the current approval can have `rewards_by_case`, when the city gave rewards for one of these cases: the rewards of each of its own cases, and of the newest case of each area when the areas are cases of their own. `rewards` of the project is one set over all cases, and it can come from a case that nobody approved.
- **A unit whose areas are cases of their own** (`split-unit-figures`, 2026-12-25): `implementation` is the record whose 基地面積 is the sum of two or more areas, where the city has one; `implementation_by_area` holds the newest record of each area, and `base_area` the figure of the project list with what it belongs to. Both are optional: only a project with two or more areas has them.
- **What the state of a case explains**: `case_schedules` holds the word of the city for each case. A project whose cases were all rejected or withdrawn has no national page. A finished case reads 已完工 or 完成成果備查.
- **A case that the project's own national page names** (`view_verified_case_ids`) is verified by the portal and passes the similarity gate, unless the city's own name for it refuses it (`view_rejected`).
- **A case leaves a project only with a record**: `foreign_cases` names it and its owner, so the next parcel search does not add it again.
- **The dashboard is a read model, not payload state**: `viewer/dashboard.js` flattens each `ProjectGraph` to one `DashboardRow` in the browser and emits nothing. Its two review intervals are `review_years` (application → first approval) and `review2_years` (application → the approval before the building permit), both read from the first approval node's own city case. `reviewOf` groups them by the first approval's year into `ReviewYear` rows — shortest, 25th percentile, median, 75th percentile, longest, project count — which the review chart draws as its 中位數 view (the two medians) or its 完整 view (`#review=full`: `review2_years` as a fan, `review_years` as one box per year). Percentiles interpolate linearly between the two nearest ranks, to one decimal; the rules are the `policy-dashboard` spec's.
- Sources: `viewer/dashboard.js`, `urtpe/models.py`, `urtpe/graph.py`, `urtpe/links.py`, `urtpe/archive.py`, `urtpe/ledger.py`, `urtpe/poller.py`, `urtpe/changeset.py`, `urtpe/identity.py`, `urtpe/identity_store.py`, `urtpe/applications.py`, `urtpe/pending.py`, `urtpe/pending_dataset.py`, `urtpe/pending_daily.py`, `urtpe/platform_answers.py`, `urtpe/application_records.py`, `urtpe/patched_values.py`, `urtpe/permit_sources.py`, `openspec/specs/official-link-discovery/spec.md`.

## Gazette cadence — archive, ledger, poller

The model above describes one gazette. The gazettes and the ledgers that people write live
outside the repo, under `D:\project\urtpe-gazettes\` (override: `URTPE_ARCHIVE_ROOT` /
`URTPE_LEDGER`), so a bad run cannot destroy the only copy of a publication. Some state that
survives between gazettes is inside the repo folder: `data/.link_cache/`, `pending/` and
`data/project_aliases.json` ("State files" below names each file).

```mermaid
classDiagram
    direction TB

    %% Context classes: declared in the diagram above, drawn empty here on purpose.
    class PDFGazette
    class CleanRecord

    class GazetteArchive {
        str root "DEFAULT_ARCHIVE_ROOT, overridable"
        list entries "index.jsonl — append-only"
    }

    class IndexEntry {
        str gazette_id "publication identity"
        str published_date "from the 統計至 line"
        str ingested_at "when this read ran"
        int record_count
        int project_count
        str reader_version "table-lines-v3; v1 is legacy"
        str filename
        str calendar "roc · gregorian"
        str source_path
        str sha256 "content identity — the only newness test"
        str event "first_ingest · reread · re-store · restored · ordering · publisher-url"
        str acquisition "fetched · restored from quarantine · empty when not recorded"
        str publisher_stamp "provenance only, never newness"
        str publisher_url "the address of this document, not of the newest one"
        int date_order_violations "-1 = not measured"
        int dated_records "-1 = not measured"
        str supersedes "digest that a re-store replaced"
        str restored_from "quarantine path"
        bool is_verified() "a digest is recorded and the reader is known; reads no file"
    }

    class Correction {
        str match_land_core "land core of the 案名; a cell text before 2026-12-30"
        str match_iso_date "and on which approval"
        str field "CORRECTABLE_FIELDS only"
        object to
        str why
        str by
        str at
        str gazette_id
        str supersedes "earlier correction this replaces"
        bool accept_removal "lets reconciliation pass a real deletion"
        bool confirm_merge "two approvals are one unit; sets no field"
        str with_land_core "the second approval of a confirm_merge"
        str with_iso_date
    }

    class CorrectionLedger {
        str path "corrections.jsonl"
        list entries "append-only; an ambiguous match is refused; an unreadable line stops every reader"
    }

    class PollState {
        str page_sha256
        int page_bytes
        str last_checked
        str last_gazette_id
        dict known_hashes
    }

    class PollOutcome {
        str status "new_gazette · reuploaded · unchanged · failed"
        str gazette_id
        str publisher_stamp
        str sha256
        str detail
        bool ingested "always false — acquisition never ingests"
        str pending_gazette_id "what an explicit ingest would take"
        bool dry_run
        str publisher_url
        int tries
        list failed_tries "why each failed try failed"
    }

    class ChangeSet {
        str previous_id
        str current_id
        bool comparable "false ⇒ nothing was measured"
        str note
        dict authoritative "new_approvals · net_change · previous_total · current_total"
        dict unresolvable "redated · edited · vanished · withdrawn_recent — counts only"
        int recovered "rows that this reader completed"
        str calendar_previous
        str calendar_current
        bool total_rekey "every project_id changed — the 2026-08-24 shape"
        int moved_project_ids
        list blocking
        list gained_project_ids
        str event "first_ingest · reread"
        str recorded_at
        list events "each later read of the same gazette"
    }

    PDFGazette --> GazetteArchive : retained copy
    GazetteArchive "1" --> "*" IndexEntry : index.jsonl
    CorrectionLedger "1" --> "*" Correction : corrections.jsonl
    Correction ..> CleanRecord : applied after cleanse, before merge
    PollOutcome ..> PollState : written on success
    PollState ..> IndexEntry : last_gazette_id
    IndexEntry ..> ChangeSet : the pair compared
```

`PollState` and `ChangeSet` are names of this document. The code has `_State` in
`urtpe/poller.py`, and `change_set_payload()` with `ChangeSetStore` in `urtpe/changeset.py`.

| File | Object | Why it exists |
| --- | --- | --- |
| `index.jsonl` | `IndexEntry` | one append-only line per ingest **or re-read**; `event` keeps them apart, so twelve entries describing three publications can no longer read as twelve publications |
| `<gazette_id>.pdf` | `GazetteArchive` | the retained copy a run rebuilds from |
| `corrections.jsonl` | `Correction` / `CorrectionLedger` | manual fixes keyed on the land core of the 案名 + the printed approval date, never on 編號 |
| `poll_state.json` | `PollState` | last page fingerprint and known digests |
| `poll_log.jsonl` | `PollOutcome` | append-only poll results, each with the time of the check |
| `change_sets/<gazette_id>.json` | `ChangeSet` | the reconciliation conclusion, kept after the terminal that printed it |

Three properties the classes encode, each with an incident behind it:

- **Newness is a hash, never a timestamp.** `IndexEntry.sha256` and `PollState.known_hashes`
  are the only tests. `publisher_stamp` is provenance: the city re-uploads a byte-identical
  PDF under a later stamp, so `Last-Modified` would report a new gazette every week for one
  already held. `IndexEntry.is_verified()` is deliberately stricter than "has a digest" — a
  legacy `reader_version` means the counts came from a reader that cannot be trusted to
  reproduce them. It reads the entry and no file. `GazetteArchive.verify()` is the check of the
  files: it computes each digest again and names a member that is missing, not in the index or changed.
- **Acquisition never ingests.** `PollOutcome.ingested` is always `false`; the poller
  reports `pending_gazette_id` and stops. The single-writer lock serialises writers without
  deciding which writer is correct, so wiring polling into ingestion would turn a
  concurrency guard into an ordering assumption.
- **A change set is keyed by publication, not by run.** The first ingest owns the top level of
  the file. A later read of the same gazette is added under `events` and does not change it, so
  one publication has one conclusion. `authoritative`
  (`new_approvals`, `net_change`, totals) is kept apart from `unresolvable` (`redated`,
  `edited`, `vanished`, `withdrawn_recent`) because this data cannot tell a deletion from an
  edit or a re-dating — filing them together would assert more than the comparison supports.
  `total_rekey` is the 2026-08-24 shape: when every `project_id` changes, the before/after
  intersection is empty and a naive diff reports success while every cache is orphaned.

## TaipeiCase (a proposal, not built)

The gazette and the portals do not agree on what a thing is. The gazette counts
**核定案件** — one approval. The case platform counts **案** — one case with one number. A
case has no class of its own in the code: a virtual case is one object, and a real case is
spread over the dictionaries of its project. The join is built (`case-record-join` spec,
`urtpe/case_join.py`); the one object for each case is still a proposal.

An *application* of the district pages is another view of the same thing, and it has a
class: `Application` (see "Applications and pending units").

- A **virtual** case (no matching record) is a self-contained object of ten fields in
  `orphan_nodes`: `case_id`, `case_name`, `orphan`, `provenance`, `stage`, `track`,
  `node_date`, `schedule`, `milestones_taipei`, `milestones_taipei_case`. It is made when
  the graph is built and stands in the `links` of the project, not in `DiscoveryResult`.
- A **real** case is scattered: `case_milestones[case_id]`, `case_schedules[case_id]` and
  `candidate_names[case_id]` on the project, `links.taipei` on the node. The node also
  carries a copy of the dates of its own case.
- So drawing a virtual case is reading one object, and drawing a real case is joining four.
  That asymmetry is why the viewer handles them differently.
- `orphan_nodes` is a flat list keyed by nothing. A case that is listed twice, or that is
  virtual and real at once, would not show by itself. The page measures both on each payload.

**Three invariants:**

1. **The joined case set is the only relation between a case and the gazette.** It is
   many-to-many by design: `recovery.cases` may select a subset of the discovery
   candidates in `links.taipei`, and the spec fixes that the recovery binding wins, with
   `ambiguous-zone` carried as provenance. Ids are stored verbatim in their source spelling
   and normalised only to join.
2. **`case_name` is parsed, never compared.** It self-declares 段, 首宗地號, 筆數, 階段
   and track. Comparing the name for equality — or ignoring the parts that differ —
   collapses the groups of cases that share 段 and 首宗地號.
3. **Milestones belong to the case, never to the record.** The dates on a node are a copy
   of the dates of its own case, and the case stays the source.

**Two rules, and what the code does today:**

- *Anchor resolution.* When several records carry a case, a milestone belongs to **the
  latest record approved on or before the milestone's date**. This rule is not in the code.
  It is needed only when a case stands on more than one record. The page counts the
  ambiguous markers on each payload (§5): a count above 0 is the sign to build the rule.
- *Discriminator.* Cases that share 段 and 首宗地號 are separated by the count and the stage
  that they declare. Two cases of one unit with the **same approval date** (-A區 and -B區)
  are attached together, and the node has `implementation_by_case`. The flag
  `ambiguous-zone` belongs to a recovered row only (`truncated-row-recovery` spec).
  When the evidence cannot decide, the case is not attached, and the node keeps a review
  flag: a wrong attachment is worse than an admitted gap.

**A virtual case without a date has a place.** The `virtual-milestone-nodes` spec decides
it: the case stands with the other cases of its stage, after the dated ones, and has the
mark (未核定). A stage with no dated case is a group of its own.

### History: the measurements of 2026-11-01 and 2026-11-13

This part is a dated record. Its figures describe old payloads and not the present one.

**What it cost on 2026-11-01, measured on the post-restore payload
(published_date 2026-10-15, 1,442 records / 694 projects, 1,412 case→record
bindings counted as `links.taipei` pairs — both emitted artifacts agree; a
Wave-7 note had recorded 1,430 under an unstated method, corrected here —
4 recovered nodes, the recovery-four 188/1005/1131/1206; 編號 188's recovery
carries the R-form id `R089213-02`, see the id-space note below):**

> **Amended 2026-11-01 (post-restore).** Three facts the 2026-10-24 version
> predates: (1) recovered rows are payload state — `node.recovery` with
> `cases`/`api_cases`/`flags`; (2) `recovery.cases` spans two id spellings
> (R-form vs numeric, `docs/portals/urotpe_api.md` §4) — joins go through
> `urtpe.case_join.normalise_case_id` (`case-record-join` spec); (3) the
> case-record join is many-to-many by design (D2 of
> `case-record-join-discriminator`): `recovery.cases` may select a subset of
> `links.taipei`, and the precedence rule lives in that spec, not here.
>
> **Synced 2026-11-01 (TAB-2 review).** The join half of this proposal has
> landed (Wave 5): `normalise_case_id` + `join_case_ids` exist, and the spec
> fixes recovery-wins precedence with `ambiguous-zone` carried as provenance.
> Still proposed: the unified per-case object itself. Measured corrections:
> bindings 1,412 (not 1,430); 344 cases cover >1 record; 342 ambiguous markers
> (320 resolvable / 22 not); 973 virtual entries / 953 distinct; total 1,926.
>
> **Re-measured 2026-11-13 (2026-10-28 payload, 1,444 records / 675 projects;
> `scripts/probe_tab2_numbers.py` and `scripts/probe_tab1_numbers.js`).**
> Between the two passes the per-node case bindings were re-derived
> (`docs/portals/portal_operations_log.md` §30, 2026-11-02) and ledger merges took the
> corpus from 694 to 675 units. The header above and the bullets below keep
> the 2026-11-01 figures; on today's payload they read:
> 1,476 bindings on 1,476 cases, so **no case covers more than one record**
> (was 344), and 30 records name more than one case (was 0); 0 ambiguously
> anchored markers (was 342) and 4 whose source case is on no record (was
> 225); 516 virtual entries, 516 distinct (was 973 / 953), 282 undated (was
> 194); 2 case ids both virtual and real (was 9), total 1,990 or 1,988; 5
> recovered nodes (recno 190, 1133, 3, 1208, 1007), of which 190 and 1133
> disagree between `recovery.cases` and `links.taipei` while 1007 — the 1005
> of the earlier pass — now agrees. **Not re-measured:** the (段, 首宗地號)
> group figures (493 / 365 / 128), for which no probe survives, and the
> date-inverted row pairs, whose probe replica predates the 2026-11-02
> row-order fix. The multi-record argument for the unified class has no
> instance on today's payload; the four-dictionary scatter of a real case and
> the unkeyed virtual list are as described.

- A **virtual** case (no matching record) is a self-contained 11-field object in `orphan_nodes`.
- A **real** case is scattered across four dictionaries — `case_milestones[case_id]` on the
  project, `case_schedules[case_id]` beside it, `links.taipei` on the node — and the node
  additionally carries a *flattened duplicate* of the milestones.
- So drawing a virtual case is reading one object, and drawing a real case is joining four.
  That asymmetry is why the viewer handles them differently, and why 342 progress markers
  are anchored ambiguously (their case sits on more than one of the 344 multi-record cases'
  records) while a further 225 name a source case that is on no record at all.
- Two integrity problems this shape would expose, both currently invisible because
  `orphan_nodes` is a flat list keyed by nothing: **20** virtual cases are listed more than
  once (973 entries, 953 distinct case ids), and **9** case ids appear *both* as virtual and
  as real — so the total is 1,926 or 1,917 depending on which wins.
- The relation: 344 cases covered more than one record (up to 4), and **0** records named more
  than one case in `links.taipei`. Recno 1005 showed why the relation is many-to-many by
  design: its recovery selected `09610235`/`09610236` against a `links.taipei` of `09610231`.
- The names: 493 groups of cases shared 段 and 首宗地號; 365 differed on count or stage, and
  128 were identical on both. 29 of 1,981 names gave no parcel at all.
- The anchor rule: 320 of 342 ambiguous markers would resolve by it; 22 had no prior approval.
- The copy on the node was then not always the copy of its own case, so a milestone could be
  dated two years before the record it was drawn against.
- 194 of 953 distinct virtual cases carried no date at all.

## The identity that stays: `project_uid`

`project_id` moves, 編號 is a position, and `case_id` names a case and no unit. So a
renewal unit gets a `project_uid`: `u-` and ten random hexadecimal digits. It is made once
and says nothing about the unit. A unit has one only when an entry of the ledger gives it: a
new project or a unit under review has none before that. It lives in one place, the append-only
`urtpe-gazettes/identities.jsonl` (`URTPE_IDENTITY_LEDGER`). No field of the payload holds
it; the daily public file publishes it.

```mermaid
classDiagram
    direction LR

    class IdentityEntry {
        str action "assign · merge · split · withdraw"
        str project_uid "the unit that holds the members afterwards"
        list members
        bool new_unit "this entry makes the uid"
        str from_uid "the unit that a merge retires or a split takes from"
        str evidence
        str why
        str by
        str gazette_date
        str supersedes "the entry that this one replaces"
        str at
        str entry_id
    }

    class ApprovalMember {
        str land_core "of the 案名; cell·text when the name has none"
        str iso_date
    }

    class ApplicationMember {
        str case_id
        str district "the 行政區 of the page"
        str case_name "evidence, not a part of the key"
    }

    class State {
        dict assigned "member to uid"
        dict evidence "member to the evidence of its entry"
        dict names "application to its case name"
        dict merged "retired uid to its successor"
        set units
    }

    class Report {
        dict settled "one uid on every approval"
        dict partial "one uid, some approvals without"
        list without "no uid"
        dict conflicts "two uids in one project"
        dict spread "one uid on two projects"
        list lost "approvals that no gazette row has any more"
    }

    IdentityEntry "1" --> "*" ApprovalMember : members
    IdentityEntry "1" --> "*" ApplicationMember : members
    IdentityEntry "*" --> "1" State : replay, oldest first
    State ..> Report : compare with the projects of the payload
```

- **An entry is appended only on a person's word, never by a scheduled job.**
  `scripts/identity_ledger.py status` and `draft` read; `append` writes.
- **An approval is named by the land core of its 案名 and its date**, as in the correction
  ledger, and not by its 地號 cell: the city printed ten cut cells in full later, and the
  land cores did not change. Two approvals of one unit on one day share a key.
- **Nothing chooses between two uids.** Two uids in one project, or one uid on two projects,
  is a finding for a person. Such a project is published without a uid.
- **A line that cannot be read stops the reader.** A skipped line would make a known unit
  look new.
- **A uid can stand on no project** (`identity.waiting`). It then names a unit that no gazette
  has approved yet, or one whose approvals the gazette dropped.
- **When a gazette approves such a unit, a draft proposes the same uid**, but only when one
  uid fits the project, it fits no other project, a case name of it states the same land core,
  and none of its approvals is lost. Otherwise a person decides. The approvals have the uid
  only after the append. Until then the public file can already name it for the project.
- **The evidence of a joined case says how much of its land was confirmed**, when the case
  declares another parcel count: `parcels_most`, `parcels_part` or `parcel_named`. The page
  says it beside the case.

## Applications and pending units

The gazette names approvals only. The 12 district pages of 都市更新處 name every
application, also the open and the ended ones. A nightly job reads them, places each
application, and asks the case platform about the open ones. All of it stands in `pending/`,
beside the approved graph and never inside it: a row without a 編號 in that graph would
corrupt it without an error.

```mermaid
classDiagram
    direction LR

    class DistrictRow {
        str district
        str case_id
        str case_name
        str place
        str implementer
        str status "目前辦理情形, as printed"
    }

    class Application {
        str application_id "a- and a digest of number and 行政區"
        str case_id
        str district
        str case_name
        tuple rows
        tuple conflict "names under this number in another 行政區"
        tuple held_as "other numbers under which a project has this name"
        bool under_review()
        bool ended()
        bool meeting_label()
    }

    class Placement {
        str action "unit · person · pending"
        str reason
        str project_id "only for unit"
        tuple fits "projects"
        tuple known_as "other numbers of this name in the project"
        str applicant "same · different · unknown; a note, never a reason"
    }

    class PendingUnit {
        tuple members "in the order of the case numbers"
        str uid "only when the identity ledger holds one"
        tuple fits "uids that it can be, two or more"
        str land_core()
        tuple applicant_changes()
        bool two_applicants()
    }

    class Reading {
        int schema_version
        str source
        str observed_at
        list columns
        dict row_counts
        dict pages "rows of the 12 district pages"
        dict set_aside "rows with a wrong case number; optional"
    }

    class PendingDataset {
        int schema_version
        str observed_at
        dict source "digests of the reading, the payload and the identity ledger"
        str note
        dict counts
        list applications
        list pending_units
        list possible_same_unit "for a person; joins nothing"
        list not_printed_any_more
    }

    class PlatformAnswer {
        str id "case number"
        str what "top · second · third · fourth"
        str at
        object row "as the city gave it; empty when it knows nothing"
        list more "further rows that differ"
    }

    class ApplicationRecord {
        str id "application_id"
        str case_id
        str case_name
        str district
        str place
        str applicant
        str applied "the date of the plan kind in the case name"
        str status
        str step
        str stage
        str track
        str group "review · approved · execution · withdrawn · rejected · expired · revoked · none"
        dict header "the present step on the case platform"
        str project_id "optional"
        dict detail "dates, plan and rewards; optional"
        dict joined "a person joined it, and how much land was confirmed; optional"
        any others "printed_as, conflict, maybe, known_as, why, fits, held_by, platform_ and gazette_ fields; optional"
    }

    class PublicFile {
        int schema_version
        str observed_at
        dict payload "the commit that it was made with"
        dict counts
        list steps
        dict project_uids "project_id to uid"
        dict retired_uids "old uid to the present one; optional"
        list units
        list applications
    }

    class Stamp {
        int schema_version
        str confirmed_at "the last good day"
        str observed_at "the reading in the file"
        str data_sha256
    }

    Reading "1" --> "*" DistrictRow : pages
    DistrictRow "1..*" --> "1" Application : same number and 行政區
    Application "1" --> "0..1" Placement : place (a meeting label has none)
    Placement ..> PendingUnit : pending
    PendingUnit "1" --> "1..*" Application : members
    PendingDataset "1" --> "*" Application : applications
    PendingDataset "1" --> "*" PendingUnit : pending_units
    PendingDataset ..> ApplicationRecord : records()
    PlatformAnswer ..> ApplicationRecord : the newer reading counts
    PublicFile "1" --> "*" ApplicationRecord : applications
    Stamp ..> PublicFile : names it by its digest
```

**What an application is**

- **The key is the case number and the 行政區 of the page that prints the row.** The number
  alone is no key: the city prints some numbers for two cases each. The name is no key: many
  names stand under two or more numbers, and the city corrects names.
- **A conflict is flagged on both sides and never repaired.** Two case names under one key
  are one application that waits for a person.
- **A row whose whole name is a council meeting** (`516次審議會`) is a label. It is read as
  an `Application` object, but it is counted apart and never placed or listed.
- **A case row whose number alone is wrong is set aside**, at most three on one page. Nobody
  guesses its number. Otherwise a reading is used whole or not at all.

**Where an application stands**

- **The land decides**, through the policy `application` of `membership_verdict`: the land
  core, or a full parcel number of the unit with a count that the unit declared. The case
  number and the applicant never decide. An entry of the identity ledger comes before the
  rule when its uid stands on a project, because it is a person's decision. A uid on no project
  leaves the place to the rule. When the pages print other land under the number of the entry,
  a person decides.
- `unit` = it stands in one project. `person` = the rule cannot decide. For example: it fits
  two projects; it fits one, but its number is printed for two cases; two case names stand
  under its key; only the number before the hyphen fits; a project holds the case under a name
  that does not fit; its name has no land core. `pending` = it fits no project.
- **Applications that fit no project form pending units** in three steps: by the uid of their
  own entry; by a waiting uid whose case names state the same land; and otherwise by land core.
  Land that fits two uids gets none, and a person decides. A pending unit is
  not always under review: its applications can all have ended. It has a durable identity
  only when the identity ledger holds a uid for it; its position in the list is none.
- **Two readings are compared by `application_id`.** A renamed case is one changed
  application. A corrected number is one gone and one new, and each names the other. More
  than five applications gone from one page is a refusal.

**What the case platform adds**

- The district pages have no application date and are often behind the platform. So the job
  asks the platform about the newest open case of each pending unit, about the newest open
  case of each project that no gazette row holds, and about each open case that waits for a
  person. A case is open when the list or the platform says so. Each case has its turn in
  seven days; a new or a changed one comes earlier.
- There are four questions for a case: its header (`top`), its dates (`second`), its plan
  (`third`) and its rewards (`fourth`).
- **The platform knows one case for each number, so here, and only here, the number alone
  is the key.** `same_case()` decides whether the answer belongs to the printed application.
- The store `pending/platform_answers.jsonl` is state and no cache. The link cache can hold
  the same case; the newer reading counts, part by part.

**The daily public file** (`viewer/applications.data.js`, with `viewer/applications.stamp.js`)

- `application_records.records()` is the one place that makes a published record. The
  application date is the one of the plan kind in the case name: 申請計畫日期, 申請權變日期
  or 申請概要日期.
- A record does not say which circle of the graph it is. The page finds it by case number
  and 行政區.
- `units` holds the rows of the list without a project. These are the pending units, and
  each case that waits for a person as a row of its own. So `units` is not the same list as
  `pending_units` of the dataset.
- `project_uids` names the uid of each project. The list can be older than the payload, so a
  uid counts only for a project of the payload.
- The page loads the stamp first, and then the data file with the digest that the stamp
  names. Without the two files the viewer shows the approvals alone.

**The rows of the list on the page** are of three kinds: `approval` (a project of the
gazette), `review` (a unit with an application under review) and `ended` (every other unit).
A solid circle in a graph is a gazette row and nothing else; an application is dashed.
`#project=<project_id>&uid=<uid>` opens a project: the uid decides, and the `project_id` is
the fallback. `#uid=<uid>` and `#application=<application_id>` open one alone.

## The evidence beside a value: original values, use permits and building licences

```mermaid
classDiagram
    direction LR

    class Patch {
        str field "as the node names it"
        object original "what the PDF gave"
        object before "what this patch replaced"
        object new
        str reason
        str source "completion · recovery · auto_fix · ledger"
        str date "empty: the ingest that applied it"
    }

    class PatchedValue {
        str land_core
        str iso_date
        str case_name
        int key_records "approvals that share the key"
        str field
        object original
        bool original_recorded
        object new
        str reason
        str source
        str date
    }

    class PublishedPatch {
        str case_name
        str date "the approval date"
        str field
        str source
        object original
        bool original_recorded
        object new
    }

    class PermitRecord {
        str permit_no
        str date
        str orig_permit "the 建字 permit that this one closed"
        list parcels "行政區, 段, 地號"
        bool is_jianzi
        str construction_start "開工日期"
    }

    class PermitWitness {
        str permit_no "the lead, when one of the records is"
        str date
        list permits "records: no, date, by (licence · parcels), licence"
    }

    class LicenceRecord {
        str licence_no
        str date
        str kind "建造類別"
        list parcels
    }

    class ProjectLicence {
        str no
        str date
        str by "permit · parcels"
        list replaces "only when it replaces an older one"
    }

    Patch "*" --> "0..*" PatchedValue : build, one PDF ingest
    PatchedValue ..> PublishedPatch : for_page, without the reason
    PermitRecord "*" --> "0..1" PermitWitness : links.permit of a project
    LicenceRecord "*" --> "0..*" ProjectLicence : links.licences of a project
```

**Original values** (`urtpe/patched_values.py`)

- Four steps change a value between the PDF and the payload: a cut 地號 cell that another
  gazette completes, the recovery through the city's API, a cleansing rule, and a field
  correction of the ledger. Each puts a `Patch` on the record.
- `data/patched_values.json` holds them for one ingest. Only a PDF ingest writes it, because
  `--from-js` reads no PDF. No file means "not recorded", and never "nothing was patched".
- The key is the land core of the 案名 and the approval date **as the payload shows them**.
  The correction ledger uses the date as the PDF prints it.
- `original_recorded` false says that a fix was noted without its old value.
- `viewer/patched_values.data.js` is the published part, without the reasons. The page
  draws its 修正 marks from it.

**The use permit** (`urtpe/permit_sources.py`, `links._attach_permit_witnesses`)

- The building authority (臺北市建築管理工程處) publishes two files of 使用執照摘要. They
  stand in `urtpe-gazettes/permits/`, and only `scripts/renew_permit_files.py` replaces
  them. A new pair that loses a held permit or a filled field is refused.
- Only a permit that closed a 建字 licence counts. The permit of a project is the one that
  covers most of its parcels, and it is chosen only after the links of all projects exist. It
  goes to the neighbour when another project holds more of its parcels **and** its
  building licence is of a later year than both construction dates of the city.
- When several permits fit equally, the only one with the city's 開工日期 is taken as the witness of the parcels.
- **Each own permit shows** (`links._attach_own_permits`, board step 8z part 2): the permits that a
  licence of the project names, beside the parcel-matched candidates, are its own. `links.permit.permits`
  holds a record per own permit — number, day, and `by` (`licence`: its building licence is the project's
  by its own parcels; `parcels`: only the parcel match supports it) — in the order of their days, and `ambiguous` is gone. One of them is the lead on `permit_no`: the permit of the
  city's 使照 day when exactly one matches, else of its 開工 day, else the witness of the parcels.
  The lead never witnesses the disagreement flag — the flag reads every own permit, one flag per
  confirming permit — so a lead named by the city's own day can never hide a disagreement.
- The 使照 date of a portal never chooses the witness of the flag, because the permit is its
  witness. It names at most the lead. A difference is a review flag, and nothing is repaired.
- Section names go through `permit_sources.section_name()` before a comparison, because the
  files write some of them in another way.

**The building licences** (`urtpe/building_licences.py`, `links._attach_licences`)

- The same authority publishes two files of 建造執照摘要. They stand in
  `urtpe-gazettes/licences/`, and only `scripts/renew_permit_files.py --files licences`
  replaces them. `links.licences` names the building licences that the two ways below find in
  the files, in the order of their days. It is absent when they find none. It says which
  licence was issued, and not that the building stands.
- A project gets a licence in one of two ways. `permit`: a use permit of the project names it.
  `parcels`: it is a licence for a new building (新建), it is not older than the first
  approval, and the project holds at least half of its parcels.
- The 建照核發日期 of a portal never takes part. A licence that is found by that date could
  never disagree with it.
- A licence with the same parcels and a later day replaces an older one that no use permit
  names. The older one stands in `replaces` of the later one and not in the list.
- The files have no field for a cancelled licence. So a licence that lapsed without a
  successor still stands in the list.
- Without one of the files, or without the use permits, a rebuild keeps the licences that the
  payload holds. A run that reads a PDF then has none.

## One function decides membership

"Does this case belong to this unit?" is asked in many places. `links.membership_verdict`
answers it for each of them, with a named policy. It returns a `Verdict` (`accept`,
`reason`), and what it knows about the unit is a `Unit` (`land_core`, `own_parcels`,
`own_counts`, `anchor_name`, `sections`).

| Policy | Asked by | Accepts |
| --- | --- | --- |
| `search_guard` | the parcel search of the city | the searched parcel, one of the unit's own parcels with a declared count, or an area word of a name without a parcel; never a name in another section |
| `gate` | the national page, the place of a virtual case, and the search for new cases | the land core, or an own parcel with a declared count |
| `offer` | the offer of a refused case to another project | the land core, equal or similar; no parcel list |
| `application` | the placement of an application, and the drafts of the identity ledger | the land core, or a **full** own parcel number: 232-4 is not 232 here |
| `node_tier3` | the case of one node | equal stage and kind, and a land core at 0.85 |

The policies differ on purpose. A change of one is a decision of its own.

## State files

`etl_process.md` describes the logs of the jobs. This table names the files that hold a part
of the model. "Lost" says what is gone when the file is gone.

| File | Written by | Holds | Lost |
| --- | --- | --- | --- |
| `urtpe-gazettes/identities.jsonl` | a person | the identity ledger | the identity of every unit |
| `urtpe-gazettes/corrections.jsonl` | a person | the correction ledger | every manual correction |
| `urtpe/ledger_land_cores.json` (tracked) | nobody any more | the land cores of the 15 oldest corrections | these corrections find no approval |
| `urtpe-gazettes/permits/` | `renew_permit_files.py` | the two files of use permits | they can be loaded again, but perhaps with fewer permits: the current file starts again with a new year |
| `urtpe-gazettes/licences/` | `renew_permit_files.py --files licences` | the two files of building licences | they can be loaded again, but perhaps with fewer licences: the current file starts again with a new year, and the file of the past years follows weeks later. Until then a PDF ingest emits no licence, and a rebuild keeps the emitted ones |
| `data/.link_cache/<project>/result.json` | the link step and the refreshes | `DiscoveryResult` | cases that no search finds again |
| `data/.link_cache/<project>/last_answered.json` | each job that asks a portal for a project | when each source last answered | the proof of the last answer |
| `data/.link_cache/<project>/parcel_search.json` | the parcel search | which parcels the city answered | searches, never a case |
| `data/.link_cache/portal_index.json` | the index of the national portal | its newest entries only | older entries, which only the project folders hold |
| `data/project_aliases.json` (tracked) | `build_project_aliases.py` | former `project_id` to the present one | the way from an old folder to its project |
| `data/departure_causes.json` (tracked) | `build_departure_causes.py` | why a family left the gazette; add-only | the causes, as the city stated them then |
| `data/ledger_outcome.json` | a PDF ingest | which corrections were applied | the warning about one that was not |
| `data/patched_values.json` | a PDF ingest | the original values | the originals, until the next PDF ingest |
| `viewer/patched_values.data.js` (tracked) | a PDF ingest | the published part of them | as above |
| `pending/readings/*.json` | the daily job | the readings of the district pages | the history of the applications |
| `pending/projects.pending.json` | the daily job | the pending dataset | nothing; it is built again |
| `pending/changes.jsonl` | the daily job | what changed between two readings | the days of the changes |
| `pending/platform_answers.jsonl` | the daily job | the answers of the case platform | every question must be asked again |
| `viewer/applications.data.js`, `viewer/applications.stamp.js` (tracked) | `publish_applications.py` | the daily public file | nothing; the next good day makes it |
