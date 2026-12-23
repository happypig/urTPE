## Context

`attach_links_to_projects` builds the two cards while it emits `projects.json` and the viewer payload from the
per-project caches. `select_best_payload` ranks the payloads by their number of fields, and
`pick_implementation_payload` collects the construction dates from the 擬訂 plan cases. Both already take a set of
excluded cases, which holds the 無 cases (D13).

**Actors and events.** *The refresh and the discovery* write a case's status (`case_schedules`) and its two
payloads. *The emission* reads them, also from the links inside a payload (`--from-js`). Nothing here asks the city.

**Boundary.** The order is a pure function of the payloads and the statuses. The emission calls it once per card.

## Decisions

**D1. One set of excluded cases per card.** `cases_not_for_card(payloads, schedules)` returns the 無 cases, and also
the unapproved cases when at least one other case has a payload. Both pickers keep their signature.
*Alternative:* a rank (approved, no status, unapproved) inside `select_best_payload`. Rejected: the date collection
needs the same rule, and two rank functions can drift apart.

**D2. Per card, not per project.** An approved case can have rewards and no execution data. Then the application
still supplies the 執行情形 card, because no other case has figures for it.

**D3. Any figure counts.** A payload with one field is an answer. *Alternative:* a minimum number of fields.
Rejected: it is a threshold nobody measured, and it brings back the unapproved figures in the projects where the
approved case says least.

**D4. "No status" stays with the approved cases.** 478 cases have none; many are older approved cases whose status
the city's search did not return. A rule that puts them last would hide approved figures.

## Risks / Trade-offs

- [A short card] → five projects show 基地面積 only. The flags still name the values of the application.
- [A status is out of date] → the refresh reads the status of every case that awaits an approval; when the city
  approves the application, its status changes and the card follows at the next emission.

## Migration Plan

Code and one rebuild in one commit. Rollback: `git revert`.
