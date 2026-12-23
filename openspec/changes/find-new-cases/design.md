## Context

See `proposal.md` for the motivation. The flow is PDF → `raw.tsv` → `clean.tsv` → `merged.tsv` →
`projects.json` and the viewer payload. This change adds cases to the per-project caches between the ingest of a
gazette and the rebuild that emits them.

**Actors and events.** *The PDF cycle* starts at 04:00 and runs its steps only when a new gazette is archived. *The
refresh* reads the cases that wait for an approval. *The new step* looks for cases that no project holds. *The
rebuild* emits the caches and asks nothing. *A person* reads the status page.

**What the city's answers mean** (measured 2026-12-23):

- The page is behind the case server. `11509011` on the page is 敦化449-12; the case server gives that number to
  大同393, and 敦化449-12 is `11510011` there. An old number can also answer with an empty list.
- The page's status 無 can be an approved case (`11505037`, approved 2026-12-15). The header's 無 says nothing: it is
  on approved cases, on applications under review and on dead ones.
- A page can hold a row of another district.

**Boundary.** `urtpe/new_cases.py` is pure: page text, case names, headers and dates in; rows, fits and decisions
out. `scripts/find_new_cases.py` does all requests and files.

## Decisions

**D1. One new step, not a longer refresh.** The refresh runs with its own limits and its failures stop the cycle. A
search for new cases must not stop a gazette. *Alternative:* `refresh_project` for all 681 projects. Rejected: it
reads every held case again, about four hours.

**D2. The case's own header decides, never the page row.** The name, the status and the dates are read for each
candidate. A row whose header is empty or names no unit of ours is out of date and is only counted.

**D3. "Exactly one" is computed over all projects before a join.** The admission of a named case asks whether the
name fits *this* project. That is not enough for a run with no person: 萬隆519 is two projects today.

**D4. A holder that the name does not fit does not block a join.** The refresh's stem form can let a neighbour's
case in before its own project has it (大龍265-7). The case joins its own project, and the rule of
`remove-foreign-cases` runs once more at the end and takes it from the wrong holder.

**D5. Live means approved, or under review and newer.** An application under review with an application date before
the project's newest gazette row is unclear: nothing says whether that approval replaced it. A header without a
status is unclear too, also with an approval date, because the user named such a case (`11310201`) as one to list.

**D6. Decide first, write last.** All requests that decide run before the first write. More than 20 joins in one run
mean a fault of the rule or of a parcel list; none is written and all are listed.

**D7. A page set is used whole or not at all.** All 12 districts must give rows, and each must list nine of ten
cases that we hold there (the lowest measured is 156 of 159). No baseline file is needed: the caches are the
baseline. When the pages fail, the parcel search still runs.

**D8. The record.** `new_cases.json` holds the last 60 runs, the review list, and the day each project was last asked.
That day is not in `parcel_search.json`, because the parcel command counts its rounds from that file. Entries of the
review list are read again on each run, so the list never shows a case that joined or closed meanwhile.

**D9. A block page is a failure, not an answer.** Both read as `{}` today. The two adapters get a strict form that
raises. Three failures end the run.

**D10. A joined case does not change the cache's file time.** That time means "when the cases were last read".

**D11. Exit codes.** 0 for each result the city can cause, also a partial one; 5 for a held lock, which the cycle
retries by itself. A fault of the program is non-zero and stops the cycle like any other step.

## Risks / Trade-offs

- [A wrong join] → the run copies each cache it changes into a dated backup first, the record names case and
  project, and the emission's own checks and the test suite run after it.
- [The cycle passes the task's two hours] → measured 25 minutes without the step, and at most 45 more with it. The
  step's own limit in the cycle is 60 minutes.
- [A joined case takes a node from another case] → the hand run compares each node's case before and after.
- [The city changes its page] → D7 refuses the page set, the record says why, and the parcel search goes on.

## Migration Plan

1. Tests, then code.
2. One hand run: first without `--apply`, then with it; one rebuild; compare with the committed payload.
3. Watch the first cycle that ingests a gazette; the change stays open until then.

Rollback: `git revert` of the commit, and the backup directory over the changed caches.
