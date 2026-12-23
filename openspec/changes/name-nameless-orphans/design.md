## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → `clean.tsv` → `merged.tsv` →
`projects.json` and the viewer payload. This change touches the last step only.

**Actors and events.**

- *First discovery* and *the refresh* search the city by parcel. A case that a search returns gets its name
  in `candidate_names` (accepted) or `search_rejected` (refused).
- *The refresh* also reads each held case's own header, and writes the header's `CASE_NAME` to
  `case_case_names`.
- *The emission* (`attach_links_to_projects`, `urtpe/links.py`) reads the cache and builds a project's links.
- *The viewer* builds a node from an orphan entry only when it has a name, a stage and a track, and labels a
  case in 相關連結 with `links.candidate_names`.

**Four readers of a name at emission, all of `candidate_names`:**

| Reader | What it does with the name |
|---|---|
| `resolve_node_cases` | places a case on the gazette node whose 案名 it matches, and its sibling zones with it |
| `pick_implementation_payload` | finds the 擬訂 plan case that supplies 開工 and 使照 |
| the stage check of a node | flags a stage that differs from the gazette's |
| the orphan branch | similarity gate, label, stage and track (it reads `search_rejected` first) |

**Boundary.** A pure in-memory decision over data that the cache already holds. No request, no cache write.

**Measured 2026-12-23** (all caches, in-memory emission with the network refused): 7 cases of the corpus have a
name in the header store only, 4 orphans and 3 on a node. The simulated emission changes 5 projects.

## Goals / Non-Goals

**Goals:**

- Every emission step sees one and the same name for a case.
- A case that has a name from the parcel search keeps its name, its place and its emitted entries.

**Non-Goals:**

- The rule that decides a named orphan (S5), and the removal of a foreign case from a project's list (F8-C).
- Any change of the refresh or of a cache file.
- The rule that a node with several cases shows the dates of the first one (see Risks).

## Decisions

**D1. The header name fills a gap, it never replaces a name.** It is used only when neither `search_rejected`
nor `candidate_names` has a non-blank name. *Alternative:* the header first, as the city's own record.
Rejected: it puts 567 working orphan names at risk for no gain. Only one of them differs from its header
(關渡303 `11503009`), by trailing spaces.

**D2. The name is given to all four readers, not only to the orphan branch.** *Alternative:* the fallback in the
orphan branch alone, as M3 describes it. Rejected: the node step would still not know the name, so `11412011`
and `09210151` would be drawn as separate nodes beside 編號 90 and 編號 1435, on the date of those
approvals. The graph would show one approval twice.

**D3. A copy at emission, not a write to the cache.** The emission fills the gaps in a copy of the project's
names before the first reader runs. In the cache, `candidate_names` keeps its meaning "a parcel search returned
this case", which the gates of the refresh rely on. `resolve_node_cases` can add names to the object that it
gets, so the copy must not be the object that a later step saves.

**D4. The emitted `links.candidate_names` carries the filled names.** The viewer reads its labels there, so the
seven cases get their label in 相關連結. A later `--from-js` run reads the same names, so the round trip is
stable.

**D5. A name decides an orphan; credited dates do not override it.** The credited-dates rule is a substitute for
a name ("when no case_name exists"). *Alternative:* use the name as a label only and keep the credited-dates
decision. Rejected: it would draw 玉成166's two cases as nodes of 玉成253-1.

**D6. The refused cases get the flag that exists.** `孤兒案件未達相似度門檻` with the id, the score and the name. The
review report and the dashboard need no change.

## Risks / Trade-offs

- [編號 90 shows one date less on its own timeline] → a node shows the dates of the first case in its list. That
  becomes `11412011`, whose record has 權變核定日期 2026/02/03 and no 核定日期. The node's date, the project
  card and the A區 case's own record keep 核定日期. 3 of the 44 nodes with several cases have this effect
  today. A better rule for such nodes is a separate question, so the re-emit task reports it and does not hide it.
- [A header name is wrong or belongs to another unit] → each reader tests it as it tests any other name. A
  refused orphan is flagged, not silent.
- [Two foreign cases of 玉成253-1 now count as named 擬訂 plan cases] → they supply 253-1's construction data
  today through the fallback, and no value changes. F8-C is the correction.
- [The list chip of 萬隆463 can change] → it gets a 開工日期. The re-emit task lists it.
- [The code lands without the payload] → the sweep's guard refuses to publish. The tasks put code, rebuild and
  commit in one sitting, before 00:30.
- [The caches change between this proposal and the re-emission] → the re-emit task counts the cases with a
  header name only again, before it compares.

## Migration Plan

1. Tests, then code, then one rebuild from the stored caches, in one sitting by day.
2. Compare field by field with the committed payload. Permitted: the changes that the proposal lists, in the
   five projects that it names, and the new entries of `links.candidate_names`.
3. Commit code and payload together, on the user's word.

Rollback: `git revert` of that commit. No cache changes, so nothing else has to go back.
