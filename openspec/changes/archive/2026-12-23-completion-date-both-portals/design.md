## Context

Actors: the planner who reads the dashboard; the city platform, the national portal and the building authority, which each
state a 使照 day. Event: the page derives a project's completion date in the browser from the emitted payload
(PDF -> ... -> projects.json -> viewer). The boundary is `viewer/dashboard.js`; the pipeline does not change.

Measured on the 681 projects of the 2026-12-17 gazette: both portals state a day for 299 projects. Five of those agree with each other
and carry a permit of another day. No project's stage depends on the rule, because the portals' day already completes it.

## Goals / Non-Goals

**Goals:** the completion date of the five projects is the day both portals state.

**Non-Goals:** to decide between portals that disagree; to correct the permit match (step 5p).

## Decisions

- **D1. Agreement excludes the permit; it does not rank the sources.** Two records of the project itself agree. The permit is
  tied to the project only through its parcels. Alternative: always prefer the portals. Rejected: with one portal, or with two that
  disagree, the permit is the better witness (吉林811, 虎林310).
- **D2. The rule sits in the list of completion dates.** Stage, total time and last activity all read that list, so one place decides.
- **D3. Parsed days are compared.** The raw texts differ in form (`2016/01/26`, `105.01.26`). A malformed national date
  (橋北574-1's `291.08.02`) parses to none and never agrees.

## Risks / Trade-offs

- [Both portals copy one wrong day] -> the permit is still on the project page, and the review flags are unchanged.
