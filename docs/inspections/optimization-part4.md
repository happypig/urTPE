# Optimization board — Part IV: gen-1 national-portal coverage

> Part of the optimization board. The state of every item is in the "Status register" of `optimization.md`.
> Moved here from `optimization.md` on 2026-12-29 without a change of the text, because that file was too large to read in one call.

## Part IV — Gen-1 national-portal coverage: construction-stage projects with no twur view id (N1–N5)

**Why this part exists.** A project whose city case reads 施工中 or 已完工 has an approved
plan, so the national portal (twur) should list it. 13 such projects had no twur view id in
the table of 2026-11-26. This part records why, and what would fix it. The measurement changed no code,
no cache and no payload. The ledger, `twur_overrides.json` and `.link_cache/` were not
written.

**Source.** `docs/inspections/unjoined-projects-2026-11-26.md`, a frozen copy of the table that
`scripts/temp_unjoined_projects.py` writes to the paste pad `docs/temp_unjoined_projects.md`
(regenerated 2026-11-26): 56 projects with a live city case and no view id, 7
stranded. 13 of the 56 hold a 施工中 or 已完工 case. One of the 13 (萬華段一小段-519-2) is a
stale cache directory: the project is now `萬大段一小段-519-2`, joined, view/294. That leaves
12.

### Measurement (2026-11-26, live reads of twur; the scratch script is not kept)

For each of the 12 I read every page of the twur section search (`city_id=2`), fetched every
result page, and compared the city case ids on the page with the ids in our cache. I then ran
the sweep's own matcher, `view_page_matches`, on each page that shared an id.

| Class | Projects | Result |
|---|---|---|
| **A. twur has it; the sweep missed it** | 南港段一小段 366, 384, 412-2, 527, 560 | The page is on **search page 2** (view/81, 82, 93, 69, 38). `search_portal` sends `page=1`. The strict matcher accepts all five. Each page shares one case id with our cache. |
| **B. twur has a page; the matcher rejects it** | 寶清段一小段 51-13 | view/239. The title has **no 等N筆** (`…51-13地號土地…`). `parse_name_id` returns empty, so the matcher rejects it whatever count it is given. Both city cases match ours. |
| | 南港段一小段 520-2 | view/62. Title 等16筆, our count 18. Shares `09407071`. |
| | 敦化段二小段 449-12 | view/809. Title 等25筆, our count 28. Shares `10209291`. |
| | 大龍段二小段 15 | view/23. Title 等7筆, our count 2. Shares `09303021`. |
| **C. Not found by title search** | 榮星段六小段 657, 犁和段二小段 261-4, 大安段三小段 243 | No search page shares a case id with our cache. Tried: the 小段, the 段, the parcel alone, a combined form, and 犁/型 for the one with the rare character. twur holds 犁和段 一小段 and 三小段, but no 二小段. |

**What the three mechanisms are.**

1. **Pagination (Class A).** The sweep reads `page=1` and probes at most 8 results
   (`DEFAULT_MAX_PROBE = 8`, `scripts/fetch_remaining_national_portal.py:85`). 南港段一小段
   has 18 results over two pages. The no-match ledger probed 8 ids on 2026-11-14 and recorded
   a miss.
2. **A title with no count (Class B, one project).** The matcher already says an absent count
   skips the count check (spec `fetch-remaining-portal`, "Absent count skips the count
   check"). The parser fails earlier, before the count is read.
3. **Count drift (Class B, three projects).** The existing open lever, "§12 count
   normalization" (`docs/portals/facts_2_portals.md`).

**What is not proven.**

- **Class B are candidates, not confirmed matches.** A shared case id can come from a sibling
  project: view pages carry cases of their neighbours, and §39 (`reject-foreign-view-cases`)
  exists for that. The 大龍段二小段 gap (7 against 2) is large and may be a merged or earlier
  unit. Each of the three count-drift rows needs a parcel-level comparison.
- **Class C is "not found by title search", not "twur does not have it".** The portal list
  is WAF-capped, so a zero is weak evidence. The ledger's `twur_class` for the three is
  `mixed/other` (榮星), `has-approved` (犁和) and `mixed/other` (大安段). `has-approved` means
  a city case reads 業經核定, which the spec calls recoverable: the portal page should exist.
  The ledger holds no "recoverable" word of its own for these rows. No other source was tried.
- **Class A is solid.** The strict matcher passes and a case id is shared. I did not compare
  parcel lists.
- **Not measured:** the other 43 unjoined projects without a construction-stage case. Class A
  and B may explain some of them too. A 南港段一小段 search returns 18 results, and the
  table lists 9 projects of that section.

*Replaced on 2026-12-14: see the status register. The sweep did not fail the same way: after N1
and N2 it linked all five Class A rows and 寶清51-13 (see "N5 first measurement").*

**The sweep will fail the same way again.** The ledger entries of 2026-11-14 expire after 14
days (spec `fetch-remaining-portal`, "Re-probe TTL"), about 2026-11-28. A real crawl then
runs, reads page 1, and records the same misses. `sweep_runs.jsonl` shows 49 candidates
skipped on every night since 2026-11-22 and 1 processed on 2026-11-26 (updated 0). Those 49
are the ones that wait for the TTL.

**This is a delay, not a loss, and no step here beats the date.** A recorded miss costs one
re-probe 14 days later. It does not remove a link or change the payload. N1 and N2 need an
OpenSpec change with test-first, so they cannot land by 2026-11-28. N4 does not stop the sweep:
the sweep script has no reference to overrides (search, 2026-11-26), so it still probes and
records misses for an overridden project. The only lever before the date is U-D6 (pause the
sweep), and this part does not recommend it. The priority stays P2 for that reason.

### N1 — the sweep reads every result page

**The gap.** `search_portal` (`scripts/fetch_remaining_national_portal.py:350`) requests
`page=1` and stops. Class A is five projects. The spec requires the probe limit to default to
8 and says nothing about the page count.

**Proposed form.** Read pages 1, 2, … until one holds no new view id, and probe the results
whose list title names the section and whole parcel first. **The screen is required, not an
optional saving.** A list page holds 10 results; 南港 has 18, so the five Class A pages are
results 11 to 18, and the probe limit of 8 fetches only the first 8. Measured 2026-11-26:
reading both pages without a screen reaches 0 of the 5; reading both and screening the list
titles reaches 5 of 5, one hit each. The list anchor carries the title in `title='…'`, in
single quotes. Some titles are cut short (view/58, view/38), so a list title only orders the
probes and never decides a match. The probes themselves have no delay in the sweep (it waits
60 to 180 s between projects); an earlier version of this text said "the same 1.5 s delay as
the probes use", which was wrong. The change waits 1.5 s between list pages only.

**Form: OpenSpec change.** It modifies the requirement "Configurable view-probe breadth":
the delta must carry all three of its scenarios and the requirement body, because the
archive guard does not protect the prose (see the openspec notes in `AGENTS.md`). Test-first:
a fake search with two pages, a match on page 2, and a ledger check that an exhausted search
records the right `view_ids_checked`.

**Time bound.** More pages mean more requests per candidate. The sweep already stops at its
`--deadline` (`is_past_deadline`, `fetch_remaining_national_portal.py:690` and `:743`), and it
writes each negative at once (design D3). So extra page reads cannot run into the 04:00 cycle.
They can only cut the number of candidates processed per night. Add one test: a deadline that
passes between two pages stops the crawl and records only the finished candidates.

**Check before and after.** Re-run the Class A rows with `--dry-run`. All five should reach
their view id. The no-match ledger must drop those five entries. Run this check **before** the
N4 entries for those five rows exist. After an override, the check no longer shows what N1 did.

### N2 — a title with no 等N筆 can still match

**The gap.** `view_page_matches` parses the title with `parse_name_id`, which needs the
`地號等N筆` form. A single-parcel title (`…51-13地號土地…`) parses to empty and the page is
rejected.

**Proposed form.** When the parse is empty, fall back to a whole-parcel title test: the section
directly followed by the parcel and then `地號`, and no count after it. Accept it only then, and
only when the page text outside the title also names the parcel. This is narrower than dropping
the parse. It touches one function. The same title test orders the probes in N1, so the two
items share one helper.

**Found while building it.** The existing body check runs on the whole page, so the page's own
`<title>` satisfies it. For a countless title the condition "the body also names the parcel"
(N-D2) was empty. The change adds a real one: the parcel must appear outside `<title>` and the
meta tags. view/239 names `51-13地號` 7 times there. The evidence is weak, because the page
heading repeats the case name.

**Risk.** A looser parse can admit a sibling. 寶清段一小段 has 51-3, 51-13 and 51-17 as
separate units (view/170, 239, 204). The fallback must compare the full normalized parcel,
not a prefix. Add those three as a golden table.

**Form: OpenSpec change** (modifies "Strict view-page identity match"; carry its scenarios).
Test-first.

### N1 and N2 result (2026-11-26)

**State.** OpenSpec change `twur-sweep-coverage` (proposal, spec delta over three requirements of
`fetch-remaining-portal`, design, tasks), implemented in `scripts/fetch_remaining_national_portal.py`.
Committed as `f13b998` and archived on 2026-11-29 (`2026-11-29-twur-sweep-coverage`; its three
MODIFIED requirements are synced into `openspec/specs/fetch-remaining-portal/spec.md`: 13 scenarios
added, none removed). The nightly task runs the script from the working tree.

**Tests.** 57 new cases in `tests/test_sweep_coverage.py`, written first. On the old code 42 failed,
each for the stated reason (a missing helper, no paging, no ordering, no countless rule). 15 passed:
guards that already held, such as the sibling rejections. The four older sweep test files are
unchanged and pass. The full suite: 1,871 collected, no failure, 1 skip and 4 xfails (the named ones in
`AGENTS.md`).

**Live check** (read-only, the default probe limit of 8, candidate tuples taken from the payload;
nothing was written):

| Candidate | Result | Probed | Requests |
|---|---|---:|---:|
| 南港段一小段 366, 384, 412-2, 527, 560 | view/81, 82, 93, 69, 38 (all five) | 1 each | 3 each |
| 寶清段一小段 51-13 (no count in the title) | view/239 | 1 | 2 |
| 寶清段一小段 51-3 and 51-17 (siblings) | view/170 and view/204, each only its own | 1 each | 2 each |
| 南港段一小段 520-2 (control: title 等16筆, our count 18) | miss, as before | 8 | 10 |

This is the check that N1 asked for before any N4 entry exists. It ran on 2026-11-26, so the five
Class A rows may now get overrides (N4) without confusing the measurement.

*Replaced on 2026-12-14: see the status register. The sweep linked the six projects, and N5's
first measurement ran on 2026-12-13.*

**What the check did not show.** These projects are still unlinked in the cache. Each is in the
no-match ledger from 2026-11-14, and the sweep skips a ledger entry until its 14-day TTL ends
(about 2026-11-28). The sweep will link them at the first run after that, if the new code is in
the working tree. Clearing the ledger entries earlier is a separate decision and was not done.
N5's first measurement (7d) must wait for that run. The control row shows that the count-drift
rows are not fixed: that is N3 and N4.

### N3 — a shared city case id as identity evidence

**The gap.** Three Class B rows fail only on the count. Each page shares a city case id with
our cache. The matcher ignores case ids.

**Proposed form.** Treat a shared case id as corroboration for a count mismatch, never as the
only evidence: the section and the first parcel must still agree. A page then becomes a
candidate with a flag, and a person confirms it through N4.

**Why wait.** A shared case id is weak evidence. Three things bound it:

1. **§39 (`reject-foreign-view-cases`).** View pages carry cases of their neighbours, so a
   shared id can come from a sibling. N3 must not weaken that rule.
2. **§12 count normalization** (`docs/portals/facts_2_portals.md`). It is the open lever for
   count drift, and N3 would be a second answer to the same problem. Decide which one stays.
3. **The N5 numbers.** After N1, N2 and N4 the three count-drift rows may be settled by hand.
   Then N3 has nothing to fix today.

**Not shown:** that N3 is a *membership* rule in the Part II sense. D11 is implemented
(2026-11-24) and M4 is measured, so neither blocks N3 now. The open Part II gate is the S3/S5
choice. `view_page_matches` matches a twur page to a project by title and body. Nothing in
this board puts it among the seven checkers S1 to S7. If the S3/S5 exploration says it is one,
N3 also waits for that choice. Until then, the dependency in the order table is conditional.

N3 needs a golden table over the three rows. 大龍段二小段 `等7筆` against `等2筆` is the case
that decides whether the rule is safe.

**Form: OpenSpec change**, after N5. Recommendation: **do not start it first.** N1 and N2 are
narrower and fix six of the 12.

### N4 — record the hand-checked links as overrides

**The mechanism.** `data/twur_overrides.json` is tracked configuration. Discovery reads it
last in the chain (`urtpe/links.py:2185`), and it survives a `--fresh` run. An entry needs a
view id and its evidence fields; a record without evidence is dropped and reported.

**Proposed form.** After a parcel-level check of each link, add an entry for it. The five
Class A rows need the least: the strict matcher already accepted them. The four count-drift
and no-count rows need a person to compare parcels first. This is data entry. It changes no
code, and it fixes **nine** of the 12 now, before N1 to N3 land: 5 Class A rows and 4 Class B
rows. The three Class C rows have no known view page, so there is no link to record.

**Limit.** An override is correct for today's dataset and does not fix the search. The next
unseen project with the same shape misses again. N1 and N2 fix the cause; N4 fixes the
instances. Do both.

**Three traps.**

1. **The key is `project_id`, and it churns.** An entry is keyed on `project_id`
   (`urtpe/links.py:773` and `:2272`). About 11% of multi-record families have moved their id
   (`AGENTS.md`). The 萬華段 to 萬大段 rename in this part's own data is the shape. An entry
   whose id no longer exists is an orphan. `unattached_overrides` reports orphans
   (`urtpe/links.py:2220`, called at `:4904`). Write the entries right after an ingest, not
   before one, and check the report after every ingest.
2. **The sweep ignores overrides.** It keeps probing and recording misses for an overridden
   project (see "This is a delay, not a loss"). An override changes the Viewer link at the
   next rebuild. It does not clear the ledger entry.
3. **The unjoined table may still list the project.** `scripts/temp_unjoined_projects.py`
   reads the raw `twur_view_id` of each `result.json` (line 71). The override fills the
   discovery result and the cache read, not necessarily that file. **Not tested:** what the
   table shows after an override. N5 must count overridden projects in their own column and
   must not read "still listed" as "still broken".

**Order.** Run the N1 dry-run check on the five Class A rows first (see N1), then enter those
five. The four Class B rows can be entered at any time after their parcel check.

**Form: data entry in a tracked file**, one commit, no OpenSpec change. State: see the status
register. It needs the user's word, because it writes configuration that decides which view page the Viewer
links.

### N5 — re-measure after each step

N5 is a read-only measurement, not an item that changes anything. It runs twice:

1. **First (step 7d), after N1, N2 and N4.** Its result feeds N-D3. N5 does not wait for N3,
   because N-D3 asks whether N3 is needed. An earlier version of this board made N3, N-D3 and
   N5 wait for each other in a circle. This is the fix.
2. **Second, after N3 if it is built**, and again after the TTL window (about 2026-11-28).

Name the date and the source each time. The numbers to watch:

| Number | 2026-11-26 | After N1 + N2 | After N3 or N4 |
|---|---:|---|---|
| Construction-stage projects with no view id | 12 | at most **6** (3 count-drift Class B, 3 Class C) | at most 3 (Class C) |
| Of those, overridden by N4 | 0 | counted in their own column | counted in their own column |
| Unjoined projects with a live city case | 56 | lower; the other 43 are unmeasured | lower |
| Ledger entries with `twur_class: has-approved` that a page match would clear | not counted | counted | counted |

N1 plus N2 fix 5 + 1 = 6 of the 12. N3 or N4 can settle the three count-drift rows. Nothing in
this part settles the three Class C rows.

The comparison script was a scratch file. Keep it as `scripts/probe_unjoined_overlap.py`
when N5 starts, so the numbers can be reproduced. That script is a probe, so it follows the
`probe_*.py` convention in `scripts/` and stays read-only.

### N5 first measurement (2026-12-13, the whole population)

Source: `scripts/temp_unjoined_projects.py`, run on 2026-12-13 against the payload at `0642958`
and the caches. Its output went to the session scratchpad, not to the paste pad
`docs/temp_unjoined_projects.md`. No request, no write to the repository. The sweep of 2026-12-14
processed 24 candidates and linked none, so these numbers still hold on 2026-12-14.

| Number | 2026-11-26 | 2026-12-13 |
|---|---:|---:|
| Unjoined projects with a live city case | 56 (7 stranded) | 31 (7 stranded) |
| Of those, construction-stage | 13 (1 stranded) | 7 (1 stranded) |
| Construction-stage, not stranded | 12 | **6** |
| Of those, overridden by N4 | 0 | 0 |

- The 6 are the three count-drift Class B rows (南港段一小段 520-2, view/62; 敦化段二小段 449-12,
  view/809; 大龍段二小段 15, view/23) and the three Class C rows. No new project entered the group.
- The six Class A and no-count rows hold view ids 81, 82, 93, 69, 38 and 239. N1 and N2 did what
  the table above predicted ("at most 6").
- The four records in `data/twur_overrides.json` date from October and are not Part IV rows, so
  N4 is not started.
- **N3 and N4 now cover the same three rows.** So N-D3 and N-D4 are now one choice. Two clues for
  the hand check:
  - 敦化449-12: the district row prints "449-12地號28筆(原25筆)" (Part III, O2). view/809 reads
    等25筆, so the page title carries the unit's earlier count.
  - 大龍15: a cache `大同區-大龍段二小段-15地號等7筆` exists and is not a payload project. It and the
    payload cache both hold `09303020` (M10, "The candidate pool"). Read the 7筆 cache before you
    link view/23.
- Recommendation (not a decision): hand-check the three rows, and enter N4 overrides only for
  those that pass. Do not build N3 now; it would fix only these three rows.
- This is the first of N5's runs. It ran after N1 and N2 only, because N4 is not done. Its second
  run comes after N4.

### N5 second measurement (2026-12-23, after N4)

Source: `scripts/temp_unjoined_projects.py` with its output in the session scratchpad, on the payload with the three
N4 entries. No request, no write to the repository.

| Number | 2026-11-26 | 2026-12-13 | 2026-12-23 |
|---|---:|---:|---:|
| Unjoined projects with a live city case | 56 (7 stranded) | 31 (7 stranded) | 31 (7 stranded) |
| Of those, construction-stage | 13 (1 stranded) | 7 (1 stranded) | 4 (1 stranded) |
| Construction-stage, not stranded | 12 | 6 | **3** |
| Settled by N4 (counted in their own column) | 0 | 0 | 3 |
| No-match ledger entries `has-approved` | not counted | not counted | 7 |

- The 3 are the Class C rows: 榮星657, 犁和261-4, 大安243. No page is known for them, so there is nothing to record.
- 34 projects were unjoined just before N4. Three of them are new projects that entered the payload after 2026-12-13 (成功三3, 河堤六278, 玉成一374); N4 took three out.
- N4 also cleared the three no-match entries, so the sweep does not ask for these pages again.

### Decisions N-D1 to N-D4

They sit in the "Decisions to make" table at the top. Their state is in the status register.
