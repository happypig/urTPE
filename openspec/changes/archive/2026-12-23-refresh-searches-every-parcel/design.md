## Context

See `proposal.md` for the motivation. The actors are the operator, the daily cycle
(`urtpe-cycle`, 04:00) and the nightly sweep (00:30). The boundary that matters is the city
platform's parcel search (`Get_updcase_list.ashx`): one POST per section and parcel, no login,
no page limit, and stalls at times. The flow this change touches is stage 6 of the pipeline:
payload anchors → parcel search → `data/.link_cache/<project>/result.json` → rebuild.

Facts that constrain the approach (measured 2026-12-23, payload of the 2026-12-17 gazette):

| Fact | Value |
|---|---|
| Projects / with more than one parcel | 681 / 600 |
| Additional parcels over the corpus | about 10,500 |
| Projects the daily refresh selects / their additional parcels | 89 / 1,839 |
| Parcels per project: median, 90th percentile, maximum | 10, 40, 138 |
| Normal answer | 0.1–0.4 s |
| One failed request | about 127 s (4 attempts of 30 s, plus 7 s of back-off) |
| One request answered at the fourth attempt | 97 s or more, and it is not a failure |
| Requests in one search | 1; 2 or more when the answer is empty (stem form, other section forms) |
| Cycle `refresh` step limit | 1,800 s |
| The refresh of the 2026-12-23 cycle | 67 caches written in about 2.5 minutes |

Cases found by search number, over the 112 own cases that the parcels of 17 multi-zone
projects reach:

| Order | 1 search | 2 | 4 | 6 | All 112 |
|---|---:|---:|---:|---:|---:|
| Gazette order | 99 | 104 | 109 | 110 | at search 26 |
| Spread order (D2) | 99 | **111** | 111 | 111 | at search 13 |

The unit rule (D4) accepts all 13 cases that the first parcel does not return, so the table shows
what would be admitted and not only what is reachable. The one case that needs 13 searches is 木柵段三小段623's `11509003`, listed under parcel 664 only.
So a fixed limit without a record would never reach it.

## Goals / Non-Goals

**Goals:** reach every parcel over time with a bounded cost per run; admit no case of another
application; keep the cycle's exit code independent of the additional searches; make the three
callers share one implementation.

**Non-Goals:** scheduling the command; changing the rule of the first-parcel
search (D7 gives the standing refresh's guard the unit's other parcels, which that rule already asks for);
changing the order in which cases merge into the project's dates (see Risks); repairing
the `parcels` list of the 6 units whose cell names a second section; changing which projects the
daily refresh selects; resetting the whole-corpus checkpoint.

## Decisions

**D1. One helper, three callers.** `search_additional_parcels(disc, section, ask, *,
budget, project_id, extra_sections, held, search, known, ignore)` in `urtpe/links.py` asks the parcels
that `additional_parcels_to_ask` picked, applies the unit rule and returns `{found, answered,
unanswered, not_asked, refused, held_elsewhere}`. It joins nothing. `budget=None` means no additional search, so a caller that
passes none (`restore_twur_override_project.py`, an old test) behaves as with one parcel. `discover_project_links`, `refresh_project` and the command
each join what it returns in their own way, because the refresh re-reads every case after
the search and the command must not. The order (D2) and the decision (D4) are pure functions
with no I/O; `search` is the injected adapter. It uses the raw search form
(`search_taipei_cases_for_node`), since the guard's own rule is the one D4 replaces. The raw
form stops at the first section form with any answer, so the helper asks each section form itself and
continues until one returns a case the unit rule accepts: 萬大段一小段519-2's own case lies behind
five foreign cases of the 案名's form.
*Alternative:* let each script build a longer key and keep the loop in `refresh_project`.
Rejected: that is today's state, in which three scripts build three different keys.

**D2. Spread order.** First parcel, last parcel, then the middle of the widest gap (the leftmost
gap on a tie). Deterministic, so a test can name the sequence. *Alternatives:* gazette order
(needs 26 searches where this needs 13, and finds 5 of the 13 missed cases at the second
search where this finds 12); geometry from the 地籍圖 (a second service, for a gain the table
does not show).

**D3. Two additional parcels per project and run, plus a record.** Two costs at most 150 searches
for today's 89 candidates. The record makes later runs continue, so the limit sets the speed and not the
coverage. Once every parcel has an answer, the refresh asks the two with the oldest answer, because
a new case can be filed under any zone. *Alternative:* all parcels at once. Rejected: 1,839
searches in a step with 1,800 s, beside the per-case requests.

*Decided 2026-12-23 (the user's word):* the targeted refresh's default is **0**, so the unattended
cycle asks for the first parcel only, as before this change. The reason is the first risk below. First
discovery and the hand-started whole-corpus refresh keep 2: a new project shows no earlier date that could
go back, and a person reads the whole-corpus result. *Updated 2026-12-23:* `keep-latest-case-date` corrects the
merge, so that reason is gone. The live round of the same day gave the figures for the decision: all 22 joined
cases were right, but the daily refresh had selected only 1 of the 8 projects with a missed case, and three of the cases
moved a pinned count, which would have stopped the cycle at its `tests` step. One run by hand with 2 after the
round asked 162 new parcels in 82 projects and found no case (306 s). A second round over the other 468 projects
found no missed case either (469 searches). The default stays 0 until the user
raises it (board step 5f).

**D4. The unit rule decides a case found only under an additional parcel.** The search guard admits
the searched parcel and its stem without a count. That is tolerable for one parcel and wrong
for 138. Replayed over the recorded answers of the 17 projects: guard 3 foreign ids, unit rule 0,
and the unit rule accepts 13 of the 13 held cases that the first parcel does not return, the three
missing ones included. A case that the first-parcel search also returned keeps today's verdict.
The rule reads the land core that the project id spells, as the refresh does: a 地號 cell that prints no
district gives first discovery a core that no case name can match.
`refresh_unplaced_by_cell_section.py` changes with it: its additional parcels pass the unit rule
too, and all 11 cases it exists to find pass (checked offline 2026-12-23).
*Trade-off:* a real case whose name declares a count the unit never declared is refused. It is
named in the report and kept in the record (D5). It does not go into `search_rejected`: the emission
copies that list to the payload, and the fragment check and the orphan step read it, so the
neighbours' names of every additional parcel would raise review flags.

**D5. The record is its own file**, `parcel_search.json` in the project's cache directory:
`{"answered": {"<section> <parcel>": "YYYY-MM-DD"}, "refused": {"<case id>": {"name", "parcel"}}}`.
*Alternative:* a field in `result.json`, as `sibling_probed` is. Rejected: `cache_is_stale_for` and the status page read that file's
last-write time as "when the cases were last read". A command that writes 600 records would
report 600 stale caches as fresh. The file is resolved with `resolve_cache_dir`, so it follows an
aliased project; a lost record costs searches only.
`_search_taipei_raw` reads a body that is not JSON as an empty list. That was harmless while nothing
remembered the answer; with a record, one block page would mark a parcel as answered for good. The
additional search therefore asks for a strict form that raises on such a body. An empty body stays an
empty answer: that is how the platform says "no case" (status 200, measured 2026-12-23). The caller
saves the record after the cache: if a later request fails the project, the found case is not saved,
and a noted answer would hide it until every other parcel had been asked again. The first-parcel
search keeps its present reading, because raising there would add a new way to stop the cycle.

**D6. One budget per run, with a failure limit and a time limit.** A
`ParcelSearchBudget(per_project, max_searches, max_failures=3, max_seconds)` object is created by the
caller and passed down. The failure limit alone does not bound the time: 150 searches that each answer
at the fourth attempt are 150 successes and take four hours. So the budget also adds up the time
spent in additional searches and closes at `max_seconds`. It is checked before each search and each
section form, so a run can pass it by the one form in progress (normally at most 2 requests, about
4 minutes).

| Caller | Who creates the budget | Per project | Time limit |
|---|---|---|---|
| Daily refresh | `refresh_awaiting_caches._refresh`, one per run | 2 | 300 s of a 1,800 s step |
| Whole-corpus refresh | `refresh_whole_corpus.main`, one per slice | 2 | 300 s |
| First discovery | `LinksDiscovery.run`, one per run | 2 | 120 s, because the `ingest` step has 900 s |
| The new command | `search_unit_parcels.main`, one per run | none (rounds, D10) | `--max-minutes`, default 30 |
| `refresh_unplaced_by_cell_section.py` | its `main` | none: it asks every parcel, as today | 1,800 s |

Failures are counted in total and not in a row, because a platform that fails every other request
would otherwise never trip the limit. The refresh's `failures` counter, which sets exit 1, does not
include them.
The reads of a found case (milestones, header, implementation, rewards) follow the search and stall
with it, so they get the same treatment: a failed one takes the case back out of the cache, counts as
a failure here, and leaves its parcel unanswered. A header that names no case counts as failed too,
because the adapter reads a block page as an empty row (3 of 2,035 held cases have no header name, all
three are 無).
*Alternative:* a shorter time limit for these searches. Rejected for now: the stalls seen on
2026-12-23 did not end within 45 s either, so it would save time and not find more.

**D7. `load_search_keys` returns five fields**: section, first parcel, 案名, parcels, cell section —
the form `refresh_project` already documents. `anchor_search_key` builds it for every driver. The
first-parcel guard now knows the unit's other parcels in the standing refresh too, as the
`taipei-case-discovery` spec says and first discovery already does. The existing `own_parcels` overwrite from the key
stays correct: both come from the anchor record, first parcel first, and the emission writes the same
list (equal in all 681 caches, checked 2026-12-23).

**D8. `held_elsewhere` is a map from case id to the payload projects that hold it.** The caller
that creates the budget (D6) builds it once from the caches and updates it when a case joins, so two
projects of one run cannot take the same case. Stranded and twin directories do not count as holders. 12 ids are held by two
projects today; this change neither adds to them nor removes them.

**D9. The command does not call `refresh_project`.** That function runs the §8 gate, and a
whole-corpus run of the gate would cut 5 held ids of 萬隆623, 萬隆461 and 華江274 (M6 of the
optimization board). The command searches and appends only, so it does not depend on M6 fix 1.
It joins with `_join_unit_case`, adds the implementation and rewards payloads that the
id-stem walk leaves out, and derives the merged milestones again, because the emission reads those.
It exits 1 when failures ended the run, and 0 when a limit did.

**D10. Rounds over projects, not projects one by one.** One round is one new parcel for each
project: at most 600 searches, 10 to 15 minutes at one per second. The table says that the
second search finds most of what is missing. A run that stops early has then done the useful part.

## Risks / Trade-offs

- [**A found case makes the project's dates go back.** The merged milestones take the last case in list
  order when two differ, and a found case is appended last even when it is older. Measured offline
  2026-12-23: 6 of the 13 held cases that the first parcel does not return would do so (雙園505's
  `09610232` moves 申請權變日期 from 2017 to 2014), and so would 1,032 of 1,370 held cases moved to the end]
  → solved by `keep-latest-case-date` (2026-12-23): the latest date of the project's own cases wins, whatever
  the order, so an older find moves no date. The measurement above is of the rule before that change.
- [The live round finds many cases, and the cards of many projects change zone] → the command lists
  every joined case; the re-emit task compares the payload project by project before the commit.
- [A joined case is not the unit's] → the unit rule, `held_elsewhere`, a dated backup, and a hand
  check of every joined name when there are 30 or fewer, or of 30 of them otherwise.
- [The daily refresh joins a case, and the 04:00 cycle commits and pushes it with no person
  looking] → this is already so for a case found under the first parcel, and the unit rule is the
  stricter of the two. The refresh's log names every case and the parcel that returned it. With the
  default of 0 (D3) it cannot happen until the user raises the number.
- [A joined case moves a value that a test pins, and the cycle's `tests` step stops the cycle] → the
  three cases of `9500507` moved none. Task 5.4 re-pins after the first round, which is where most
  cases should appear.
- [Changed caches are left without a rebuild] → the sweep's next rebuild would carry them, and its
  explained-diff guard would refuse to publish every night until a person acts. The command prints
  the rebuild command, and task 5 is one sitting: search, rebuild, check, commit.
- [The command holds the lock for up to 30 minutes] → run it by day. The sweep starts at 00:30 and the
  cycle at 04:00; both refuse with exit 5 when the lock is held.
- [The sample is biased] → 17 units with zone labels are where a gap is likely. The yield of
  the live round is the first measurement of the other 583, and it is reported as such.
- [A section form that returns nothing costs extra requests] → `_search_taipei_raw` tries the
  stem form only on an empty answer, and the helper tries another section form only when the 案名 and
  the cell disagree. The time limit counts all of them.

## Migration Plan

1. Land tests and code. The first cycle after a gazette then asks at most 150 more searches.
2. Dry-run the command, then run one round by day with `--apply --max-searches 600`.
3. Rebuild, compare, run the checks, commit, push.
4. Report the yield. The user decides on more rounds.

Rollback: restore the changed `result.json` files from the dated backup and re-emit. Older code
ignores `parcel_search.json`.

## Open Questions

- Should the command run on a schedule? It needs a window outside 00:30–05:00 and its own change.
  The yield of the first round is the evidence for that decision.
