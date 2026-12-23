## Context

See `proposal.md` for the motivation. The actors are the reader of the viewer, the operator, the daily
cycle (04:00) and the nightly sweep (00:30). The step this touches is the last one of the pipeline:

PDF → positional parse → `raw.tsv` → cleanse → `clean.tsv` → similarity merge → `merged.tsv` →
**city cases per project (`.link_cache`) → merged project dates → `projects.json` + viewer**

A project's cache holds `case_milestones` (`{case id: {label: date}}`), and two values computed from it:
the merged dates and `milestones_source` (`{label: case id}`). Constraints:

- `merge_stage_milestones` has four callers: first discovery, the view-page absorb, the refresh and
  `scripts/search_unit_parcels.py`. They add one case at a time in list order.
- The emission copies the stored merge. It reads it in three places: the project card, a node whose own
  case has no dates, and the orphan nodes (which labels an orphan is credited with).
- 開工日期 and 使照核發日期 are not in `case_milestones`. The emission adds them after the merge, from the
  擬訂 case's implementation payload (C8a). This change does not touch them.
- `result.json`'s file time means "when the city was last read" (`cache-freshness`).
- `--from-js` without `--links` has no cache. Its case list is sorted, so the list order is lost there.
- A fresh in-memory emission equals the committed payload today, so the re-emission shows this change only.

All figures were measured offline on 2026-12-23, on the payload of the 2026-12-17 gazette (681 projects)
and its caches. The scripts are not kept.

## Goals / Non-Goals

**Goals:** a merged date is never earlier than one the project's own cases hold; adding a case never moves
a date back; the result does not depend on the order in which cases were found; no cache is rewritten.

**Non-Goals:** the per-case dates; the node dates of a node that has a case; the 開工 and 使照 rule; the
two open questions below; the additional searches of the daily refresh (step 5f).

## Decisions

**D1. For each label, the latest date wins.** Four rules were compared. "Gazette" counts the projects whose
card shows the gazette's latest approval date; 14 projects have no approval date on the card.

| Rule | Gazette: equal / older / newer | Dates earlier than one an own case holds | Dates it would move back |
|---|---|---|---|
| Today: last in the list | 616 / 38 / 13 | 560 in 111 projects | — |
| **Latest date per label** | **649 / 5 / 13** | **0** | **0** |
| Whole cases, ordered by their latest date | 638 / 16 / 13 | 572 in 93 | 475 |
| Whole cases, ordered by their latest approval | 649 / 5 / 13 | 550 in 107 | 451 |

*Alternative: the newest approved case last.* It equals the chosen rule on the gazette test. It is rejected for two reasons. It hides a running amendment: a case with no approval yet
sorts first, so 吉林508 would show 召開幹事會日期 2022/11/15 and not `11508023`'s 2026/10/02, against a live
scenario of `cache-freshness`. And an added case could still move a date back.

A card with 申請計畫日期 after 核定日期 is not an error. It says that an amendment is running (68 projects
today, 77 with this rule). 核定日期 after 建照核發日期 is normal too: a plan is amended after the permit.

The comparison is on the date, not on the text. A value that is not a date never replaces one that is
(there is none in the caches today).

**D2. Only the current dates of the project's own cases count.** The input is `case_milestones` for the ids
in the project's case list. The stored merge is never an input: 光華282's 審議通過日期 was re-dated by the city,
and a comparison with the stored value would keep a date the city has withdrawn. Rejected ids can remain in
`case_milestones` and do not count (10 dates today).

**D3. The emission computes the merge; the caches stay as they are.** With a change in
`merge_stage_milestones` only, 128 caches would keep the old result until a refresh reads them, and most are
in projects that no refresh selects. *Alternative:* rewrite them once. Rejected: it sets the file time of
128 caches to a day on which nobody asked the city. The emission computes the pair (dates, credit) once per
project, and all three readers use it. `merge_stage_milestones` gets the same rule, so a cache agrees with
the emission again after its next refresh. The emission needs no order, no network and no cache write.

This also repairs drift: 9 caches hold a merge that does not match their own cases (76 dates), and 50 dates
that a case holds are on no card (萬隆623 has 26 of them).

**D4. The credit stays with the first holder.** Among the cases that hold the winning date, the first in list
order gets the credit (decision D4a of 2026-11-05, 榮星53's shared 建照). List order and id order differ for
245 credits in 58 projects, and a payload has only the sorted list. So when the emission step gets a
project's links in the payload form, the recorded credit stays when that case holds the winning date. No run
of today does this: `--from-js` with `--links` reads the caches, and without `--links` it emits no links at all
(and says so, `[EMISSION]`). The function accepts the form, and its tests use it.

**D5. A label that no case holds keeps its emitted value.** In the payload form, the construction dates (開工,
使照, 成果報備) exist only in the emitted dates, and a legacy project can have no per-case dates at all. The emission replaces
only the labels that a case holds. With a cache no label is in this position today, and the refresh still
drops a withdrawn label, as `cache-freshness` requires.

**D6. A project with two zones shows the latest date of all its zones.** One label holds one date. Of the
projects whose case titles name zones, 11 change. `milestones_source` names the case, so the zone is
recorded in the payload; the card does not print it.

**D7. One sitting for the code and the payload.** The sweep rebuilds the whole payload, and its guard
permits only the national fields to differ. A commit of the code without the payload would make each
productive sweep night refuse to publish and leave a changed payload, which stops the next cycle.

## Risks / Trade-offs

- [木柵623 gets a 建照 (2024/11/08, one zone) after its 開工 (2022/08/26, another zone), and its list chip
  changes from 開工 to 建照] → the only new case; 7 projects have such a chain today. Named in the re-emit
  report. See the second open question.
- [玉成253-1's 編號 522 (approved 2022-01-04) has no case of its own, and would show 12 dates after its own
  approval, against 6 today] → the node shows merged dates either way, and the 6.3-year review time that the
  dashboard loses came from project 玉成166's cases. 8 nodes use this fallback; it is a non-goal.
- [A mistyped future date stays on the card, because nothing later replaces it] → it stays only as long as
  the city serves it (D2). Today 16 dates are after 2026-12-23, the latest 2027-03-18, and
  all 16 are scheduled meetings and hearings.
- [Another reader depends on the old values] → the re-emit task compares every field, and permits only the
  four of the proposal. No review flag and no set of orphan nodes changes in the in-memory emission.
- [An orphan case that loses its last credit loses the reason to be shown, when it has no name of its own]
  → the twin rule then shows it with the dates it shares (玉成166's `11412011`: 1 credited date before, 3 shared
  dates now). An orphan that neither rule accepts is not shown, as before; today there is none.
- [The other change in flight edits the same file] → `refresh-searches-every-parcel` is committed, and its
  open tasks are a live round, not code.

**Rollback:** revert the commit. It holds the code and the payload, and no cache was changed.

## Open Questions

**Answered 2026-12-23: the user took both defaults.** Neither changes what this change builds, and each can
be its own change later.

1. **Must a closed case count?** A withdrawn, lapsed, rejected or 無 case can hold the latest date: 53 dates in
   28 projects would show an older date of a live case instead (40 of the 53 come from 自行撤回).
   *Default: every own case counts.* The event did happen, today's rule does the same, and a status can
   change at each refresh.
2. **Must 建照 come from the case that gives 開工 and 使照?** It would change 7 projects and repair 3 chains that
   are out of order (大龍265-7, 萬慶6, 木柵623). *Default: no.* It would move those dates back, which is the rule
   this change removes.
