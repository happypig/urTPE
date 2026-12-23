## Context

See `proposal.md` for the motivation. The change belongs to the second flow (district page → rows → applications → units) and does not touch
PDF → `raw.tsv` → cleanse → merge → `projects.json`. The actors are the city, which typed the labels, and the later pending lane (O6), which
counts projects.

**The measurement (2026-12-23, 3,670 rows).** 12 rows have a case name with no land core. Three are the labels. The other nine are real
cases: 南機場十三號整建住宅, two of 崇仁新村, 公館地區, 詔安段, 臺北車站特訂區東北側, 木新路三段95巷, and two whose name has a form
that the parser does not read (`166-2(原168-3)地號`, `142-1(原157-1)地號`). No other name holds 審議會, 會議 or 幹事.

## Goals / Non-Goals

**Goals:** the three rows out of every count of projects, and visible as what they are.

**Non-Goals:** no repair of the land-core parser for the two `(原…)` names. It serves the merge evidence and the gate, and a change
there needs its own measurement.

## Decisions

**D1. The rule reads the whole name: `第` or nothing, a number, `次審議會`.** *Alternative:* "no land core". Rejected by the measurement: it would hide nine
real cases, four of which the gazette approved. *Alternative:* the three ids. Rejected: the next label would count as a project.
A case name that only contains the word is a case.

**D2. A name with no land core is a group of its own, not an exclusion.** It is a pending application, so it counts as one. Which
unit it is, only a person can say, and the group is the list for that person. A label in a form that nobody has seen lands here too, where it is visible.

**D3. The label is a property of the name, and the rule sits beside the key in `urtpe/identity.py`.** The ledger needs it: an entry for a label would
make a unit out of a meeting. The refusal has no exception. If the city gives the row a case name, that is a new application by O2, and
it can be assigned.

## Risks / Trade-offs

- [The city prints another form, for example with 會議] → it stays out of the ledger draft and shows in the group for a person; add the form then.

## Migration Plan

Nothing to migrate. Rollback: `git revert`.
