## Why

An application that a reader can see on the city's site is missing from its project here, and nothing says so.
The daily refresh asks the city only about projects that hold a case waiting for an approval. A round over 600
projects on 2026-12-23, made for another reason, found new applications (August to December 2026) in 11 projects
that the refresh had not selected.

The same measurement shows that neither of the city's two lists is enough alone:

| Source | Sees | Does not see |
|---|---|---|
| Parcel search | recent applications under their present number | `10405042`, which no parcel of its unit returns |
| District case pages (12 pages, 3,670 rows, 15 s) | 2,059 of our 2,064 held cases, and 59 cases that no project holds although their name fits one | five recent applications: the city gave them new numbers and the page still prints the old ones |

Of those 59 cases, read one by one on 2026-12-23, 13 are live or approved, 19 are withdrawn, rejected or lapsed,
21 have no status at the city, and 6 page rows are out of date.

The user decided on 2026-12-23: after each new gazette, both sources; a case joins only when its name fits
exactly one project and the city shows it as live; an unclear one goes to a list that a person reads.

## What Changes

- A new step of the PDF cycle, between the refresh and the rebuild, reads the district pages and then searches
  the first parcel of every project.
- A case that no fitting project holds joins when its own header names a unit that fits exactly one project, and
  the city shows it as approved, or as under review with an application later than the project's newest approval.
- An unclear case goes to a review list with a reason and the day it was first seen. A withdrawn, rejected,
  lapsed or revoked case is counted and never joins.
- The step has its own time limit. A city that stalls ends the step early with a recorded partial result, and the
  gazette is published as before. The next run starts with the projects that were asked longest ago.
- The cycle status page shows the newest run and the review list. Until now the cycle kept nothing of what a step
  printed, so a finding of a night run was lost.

Not in scope: a search outside the PDF cycle (U7/A6 stays parked), more parcels than the first in the night run,
and a decision on the listed cases.

**Provisional.** The counts are of 2026-12-23. The limits (45 minutes, 3 failures, 20 joins in one run) are a first
choice from the measured times. The first cycle with a new gazette shows whether they fit the task's two hours.
No similarity threshold changes: "fits" is the rule that the view-page gate uses.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taipei-case-discovery`: two new requirements (the two sources and the join rule; the limits and the record).
- `pdf-cycle-coordinator`: the fixed order has one more step.
- `cycle-status-page`: one new requirement (the newest run and the review list).

## Impact

- New `urtpe/new_cases.py` (rules, no I/O) and `scripts/find_new_cases.py`; `urtpe/cycle.py` and
  `scripts/run_cycle.py` (one step); `scripts/cycle_status.py` (one section); two adapters in `urtpe/links.py`
  can tell a block page from an empty answer.
- New file `data/.link_cache/new_cases.json` (not tracked).
- One first run by hand and one re-emission, in one sitting with the code.
- A night with a new gazette takes up to 45 minutes longer. No Windows task changes.
