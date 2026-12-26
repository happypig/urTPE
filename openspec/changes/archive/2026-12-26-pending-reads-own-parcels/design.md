## Context

Actors: the task `urtpe-pending`, which reads the district pages each day; the maintainer, who decides the cases for a person and appends to the identity ledger. Events: an application is placed in a unit, goes to a person or is pending; an approval is drafted for a uid.

Pipeline: PDF -> positional parse -> `raw.tsv` -> cleanse -> `clean.tsv` -> similarity merge -> `merged.tsv` -> `projects.json` and the viewer payload. This change reads the emitted projects and the district pages. It writes nothing in the pipeline.

Measured on 2026-12-25, offline and on copies: 681 projects, each with `anchor_recno` and `member_recnos`, each approval with `section` and `first_parcel`. No node is without a place in `member_recnos`.

## Goals / Non-Goals

**Goals:** one list of a unit's parcels in every rule; the four cases of 福和10-1 are placed.

**Non-Goals:** no change of the policy `application` (full parcel numbers, a count that the unit declared, the section of the name); no change of the counts; no choice between two units that both own a parcel today.

## Decisions

**D1. `unit_of` calls the function of the other rules.** `links.own_parcels_of_node(anchor, project)` is the one definition that the discovery, the backfill and the search key use. *Alternative:* a rule that prefers a match of the land core over a match by a parcel. O5 measured it on 2026-12-24 and refused it: it puts 編號 983 and 423 on 萬隆519, while 萬隆623 holds them.

**D2. The counts stay the counts of all approvals.** The count rule was decided on 2026-11-15 for every approval ("a count the unit held at ANY approval"), and the other rules read it so.

**D3. A project without its anchor is an error.** Every emitted project names its latest approval in `anchor_recno`. A fallback would give a shorter list in silence, and an application would become pending without a sign.

**D4. The scenarios keep their names and get another pair.** 萬隆519 and 萬隆623 both own 519 under the new list too, because the latest name of 萬隆623 states it as its former parcel. So the rule "two owners go to a person" keeps an example from the real data of today. **It is an example of one payload.** The two are one unit, and the ledger entry of 2026-12-23 joins them at the next ingest of a gazette. After it, no pair of projects owns the same full parcel, and the cases for a person fall by two more (`10303241`, `10303242`; tried with a joined copy in memory: 12). The scenarios name the payload of 2026-12-17 for this reason, and the tests read a frozen fixture. *Alternative:* two invented units. The specs of this project use real cases, and the rule must hold for a pair that a later gazette parts.

## Risks / Trade-offs

- [A city case names an additional parcel that its unit had only in an earlier approval] → it becomes pending, not placed. In the 3,667 applications of 2026-12-24 there is none. A person can still name it in the identity ledger.
- [The daily run keeps the old dataset after the merge] → a person runs `build` once. The task list holds this step.
