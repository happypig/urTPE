## Context

Actors: the city platform `gis.uro.taipei`; the Windows Task Scheduler; three jobs that exist (`urtpe-cycle` daily 00:30, `urtpe-pending` daily 03:00, `urtpe-nightly-sweep` Wednesday 03:30); the reader of the viewer; the maintainer who reads the status page and acts on a refusal.

Events: the city changes a date, a status or a permit; a night arrives; the city is slow; the computer was off; another session leaves a change that is not published.

Pipeline: PDF -> positional parse -> `raw.tsv` -> cleanse -> `clean.tsv` -> similarity merge -> `merged.tsv` -> `projects.json` and the viewer payload. This job works beside it, as the sweep does: it writes `data/.link_cache/`, and a rebuild (`urtpe.cli --from-js`) derives the payload from the cache. It never touches the PDF layers.

**Measured on 2026-12-25, offline, on copies** (scratch scripts, not kept):

| Fact | Value |
|---|---|
| Fields that the full refresh of 8c changed (`290d2aa` against `bb1a789`, 115 projects) | `implementation`, `rewards`, eight `links` fields, four node fields. No project order, no node list, no top-level field |
| Case lists that 8c changed; cases that newly read 無; dates that the city withdrew | 0; 0; 1 |
| A rebuild on an unchanged cache | both payload files byte for byte equal to the committed ones; 12.7 s; no connection; no cache file changed |
| A copy of the link cache | 3,373 files, 88 MB; between 5 s and 96 s in three tries (76 s and 96 s for files that had not been read shortly before) |
| Requests for one project without a search for new cases | 8.1 on average, 37 at most; 5,507 for all 681 |
| `refresh_project` without a search key, 57 projects, doubles for the city | dates, headers, permits; no parcel search, no 168 list; no case list changed |
| Time of one project in the pass of 8c (with search and national page) | median 15 s, 99th percentile 45 s, longest 278 s; 1.37 s for one request |

## Goals / Non-Goals

**Goals:** each project is asked at least once in 28 days; changed projects come first; a change reaches the reader the same night; no fault of this job stops a gazette or a sweep; every ending is visible.

**Non-Goals:** new cases; a scheduled run of the whole corpus (U-D9); the generated pages; a queue or a service; a judgement on values.

## Decisions

### D1. The job asks about known cases only

It calls `refresh_project` without a search key. That path exists: the refresh then runs no parcel search, reads no 168 list, and still reads dates, headers and permits of each held case.

- U14 says that new cases stay under the rules of `find_new_cases.py`. That script joins a case only when its header fits exactly one project, and it asks for all 681 projects on each gazette night. `refresh_project` appends what the first parcel returns, and `remove_foreign_cases` then repairs it, also in projects that nobody asked.
- The full refresh, two days after the search for new cases, added no case to any project. So the search would cost a third of the requests and bring nothing.
- *Price:* when the city moves a case to a new number, the job sees only that the old one is empty (無). It does not publish that (D5), and the search of the next gazette night finds the new number.

### D2. Which projects, and how many

**"Last asked"** is the oldest time among the sources `dates`, `headers` and `permits` that apply to the project (`urtpe/answers.py`). The source `search` does not count: the search for new cases stamps all 681 on one night.

1. **Changed projects.** An entry of `pending/changes.jsonl` counts when its `to_observed_at` is later than the project's last answer. So the job needs no cursor, and a project that the gazette night asked in between drops out by itself. The entry names a case number and a 行政區; the project is each holder of that number in the payload, in that district. An entry that no project holds is a new case and is left to the search. At most 30 a night, the oldest change first; the rest stays due for the next night.
2. **The projects asked longest ago.** The number is the smallest that keeps every project inside 28 days: for the k-th oldest project, k divided by the refresh nights that are left until its 28 days end, and of these quotients the largest, rounded up.

29 places on 24 nights are 696 for 681 projects, so a fixed number would break the promise after one lost night. The rule gives, in a simulation from 2026-12-25 on:

| Case | Projects a night |
|---|---|
| normal | 29; the oldest answer is 27 days old |
| a start on 2027-01-11 | 69 for 10 nights, then 29 |
| a start on 2027-01-25 | 110 (the time limit) for 6 nights, then 29 |
| a gazette every two weeks, whose refresh asks about 100 projects | 28 or 29 |
| five nights lost in a row | 110 and 49, then 29; the oldest answer was 32 days old |

**The start is not "about 29".** All 681 projects were asked on the same day (8c), so they fall due together. *Alternative:* 29 from the first night; then the first round ends up to 45 days after 8c. The rule keeps the promise, inside the 30 minutes.

**A project that does not answer** gets no time, so it would stand first every night. After three nights in a row without a complete answer it goes behind the others, and the page names it.

*Rejected:* the case id as the only key of a change (four printed numbers name two cases each), and reading `pending/projects.pending.json` to place a new application: that is the work of the search for new cases.

**When `changes.jsonl` is missing or damaged,** group 1 is empty or holds the lines that can be read, the record says so, and group 2 is as before (O-D4: the lanes fail independently). It is the first state: on 2026-12-25 the file did not exist, because no page had changed.

### D3. One night

```
 turn ─► tree and code clean? no unpushed work of others? ─► does the city answer?
      ─► LOCK data/ ─► copy the cache ─► rebuild the copy: equal to the committed payload?
      ─► write the list, back up, ask, note ─► rebuild the copy ─► the rule (D4) ─► hold back (D5) ─► FREE data/
      ─► rebuild the tree ─► viewer check ─► publish ─► clear the list ─► record
```

The job holds the lock of `data/` for every write to the cache, so also while it holds a project back. The copy is an output tree of its own, and its rebuild takes the lock there. The lock of `data/` is free only for the rebuild of the tree, which takes it itself.

A night whose copy still equals the committed payload ends after the first rebuild that follows the questions, as `unchanged`: no commit. The payload in the tree is uncommitted for about 40 seconds only (estimated 20; measured on 2026-12-29 on a loaded computer: rebuild 22 s, check of the viewer 3 s, publisher 15 s). `urtpe.cli` stays the one writer of the payload; the job copies no payload file into the tree. The rebuild of the copy reads the live archive root and writes nothing there. The copy lies in `data/.nightly_copy/` (git-ignored), on the drive of the repository, and goes at the end of the run. The viewer check is `node scripts/viewer_smoke.js` (5 s). The full test suite does not run: it takes 4 to 7 minutes and much memory, and the cycle runs it before each gazette. A failed viewer check is a refusal (D6).

*Alternative:* rebuild in the tree at once, as the sweep does. Then every refusal leaves the payload uncommitted, and the next gazette stops with exit 6 (U10). The sweep runs once a week, this job six times.

### D4. The publication mode `--asked FILE`

`FILE` is the list of D7: project id -> scopes. For both payload files, with `HEAD` as the last published state:

1. No owned path other than the two payload files differs. The project ids and their order are the same, and **every** top-level field is the same (a rebuild keeps `generated_at`; the counts cannot change).
2. Each project that differs is in the list.
3. It differs only in fields that its scopes allow:

| Scope | Project | `links` | Node |
|---|---|---|---|
| `city` | `implementation`, `implementation_by_area`, `base_area`, `rewards` | `taipei`, `case_milestones`, `case_schedules`, `milestones_taipei`, `milestones_source`, `orphan_nodes`, `superseded_by`, `permit`, `licences`, `view_verified_case_ids`, `view_rejected`, `candidate_names` | `links`, `implementation`, `implementation_by_case`, `rewards_by_case`, `national_badges`, `review_flags` |
| `page` adds | — | `milestones_national`, `twur_name` | — |

`links.candidate_names` came in with the code (2026-12-29). It holds the 案名 of a case that no approval of the gazette names, and for a few cases that name comes from the header of the city. A header that names the case in another way would hold its project back for no reason.

`rewards_by_case` (step 29) and `links.licences` (step 8v) came in with `main` of 2026-12-31. The first one holds the rewards of the city for the current approval. The second one follows `links.permit`, because a use permit names its licence, and the city's dates choose the permit. A newer licence file changes projects that nobody asked, and the rule refuses these: only the cycle renews the files.

4. Its nodes are the same, in the same order. What the PDF gave (dates, names, parcels, edges) is in no scope, so it cannot differ.
5. **It loses nothing:** each case of the old `links.taipei` and `links.case_milestones` is still there, `links.twur` is the same, and no case newly reads 無.

The kept refusals of the publisher stay: uncommitted code, an unreadable record count, the path-limited commit, no prompt, 120 s, the question to the remote. Added: **the mode refuses when `main` holds an unpushed commit that touches another path.** `git push` sends everything that is ahead of `origin/main`, and a job that publishes six nights a week would push a merge that nobody has released. The message is `chore: nightly city refresh (N projects changed, M asked)`.

**Tried as a prototype on real pairs of payloads, both files each:**

| Pair | What it is | `--asked`, all projects named | `--sweep-triggered` |
|---|---|---|---|
| `bb1a789` | the full refresh of 8c, 115 projects | passes with `city` and `page` | 413 violations |
| `649b3a4` | 8i, 342 projects with other statuses | passes | — |
| `00a239b` | 8j, 19 split units with two new fields | passes; the first draft refused all 19 | — |
| `bb1a789`, scope `city` only | | refuses 17 projects, all for `links.milestones_national` | |
| `bb1a789`, one changed project not in the list | | refuses, and names it (tried for 6) | |
| `bb1a789`, an empty list | | 115 violations | |
| `a7fa683` | the refresh of 犁和102 | passes | 3 violations |
| `76c8509`, `40c555b` | cases that a person took out | refuses: lost cases | 11 and 10 violations |
| `959d0fe` | a change of the reader | refuses: node parcels | 11 violations |
| `6a67faf` | a sweep, 23 new links | refuses: `links.twur` | passes |

So the two modes do not overlap. **The guard of the sweep stays closed** because nothing in it changes: `--sweep-triggered` reads no list, its two field lists stay, and giving both options is a usage error (exit 2). **The same mode serves 8d**, because a page that was read again needs only the scope `page`, and the 16 national changes of 8c pass with it.

*Alternative:* add the fields to `SWEEP_LINK_KEYS`. Then a sweep would publish any change of those fields in any project, asked or not.

**What the rule cannot see.** (a) A wrong value from the city in an allowed field of an asked project. No mode judges values. The record names each project whose card now takes its statistics from another case, because 8c found seven of these. (b) A change of the code that moves only allowed fields of an asked project (`290d2aa`, a change of the permit match, passes when every project is named). The check before the first request catches it (D6).

### D5. One project cannot hold up the others

8c needed a hand: the gate dropped `09611281` from 萬隆623, and it was put back from the backup. On a night with no person, such a project must not block 28 others.

The job applies the rule of D4 to the rebuilt copy, before the publisher does. An asked project that breaks it is **held back**: its cache files return to the state of before the night, except `last_answered.json`, and the copy is rebuilt once more. The record and the page name the project and the reason until a later run asks it without a violation or a person settles it. Its time stays, because the city did answer and a person knows of it. Otherwise the project would stand first every night. This holds only on a night that is not refused (D6).

More than 5 held back in one night is a fault of a rule or of the city, not a finding: the run is refused (D6). A stop at the first one would be wrong too: the city can empty one case because it moved it to a new number.

### D6. The check before the first request, and what a refusal leaves

**Before:** the job rebuilds the copy with no new data. If the result differs from the committed payload in a project that is not in the list, somebody's change is not published: a code change, a refresh by hand, a new permit file. A lost permit file counts too: the rebuild reads the building permits in the `permits/` folder of the archive root, and without them 334 projects lose `links.permit` (tried on a copy). The rule of D4 would accept that loss for the asked ones, so this check must come first. The job asks nobody, writes nothing, names the projects and ends as `foreign_change`. So the next night after such a mistake costs no request and leaves a clean tree. The next run after the publication goes on by itself.

Two cheaper questions come before it, and before the city is asked anything:

- **Unpushed work of others** (the last refusal of D4) ends the run as `unpushed_work`. If only the publisher asked, a merge that waits for a word would cost a night of requests, and their result would be thrown away. The publisher asks again, because a commit can arrive during the run.
- **An uncommitted emitted file** ends the run as `dirty_tree`, with one exception: the rest of this job's own broken night. When only the two payload files differ from `HEAD`, the list of D7 is not empty, and the difference passes the rule of D4 for the listed projects, the run goes on and publishes it. Without the exception a computer that goes off between the rebuild and the commit would stop every later night, and the next gazette too. A payload file that cannot be read passes no rule, so it is `dirty_tree`.

**After:** when the publisher or the viewer check refuses, or more than 5 projects are held back, the job takes the lock of `data/` again, puts back the cache files of all asked projects, **`last_answered.json` too**, frees the lock and rebuilds the tree. The payload is then equal to `HEAD` again (measured above), so the next gazette does not stop. The night is lost, the record says `refused`, and exit is 1. The times go back because the answers are thrown away: a project that kept tonight's time would not be asked again for up to 28 days, and a changed project would lose its place in group 1 (D2). A failed rebuild takes the same way and ends as `rebuild_failed`. When the lock is not free within two minutes, the list and the backup stay, and the next run goes on from them (D7). When the rebuilt payload does not equal `HEAD`, the job says so and leaves the rest to a person: it runs no `git checkout`.

**A failed push** is no refusal. The commit exists, the caches stay, exit is 1, and the next run pushes it, also when it has nothing new.

*Not chosen:* a stop until a person resumes, as the cycle does for a hash. A refused hash would fail again; the check before the first request already covers the lasting causes here.

### D7. The list of asked projects survives a stop

`data/.link_cache/asked_projects.json`: project id -> scopes and time. The job adds a project **before** its first cache write, and empties the list only when the commit exists or when a rebuild shows no difference. Windows can end the job, and the computer can go off. Without the list, every later night would find a change that nobody asked for, and refuse. With it, the next run publishes the rest of the broken night together with its own, also when the payload in the tree was already rebuilt (the exception of D6).

The backup of D5 is in `data/.nightly_backup/`, one folder for each run, and goes when the list is emptied. It is not in `.link_cache/`, because `links.py` and `cycle_status.py` read every folder there as a project. It never overwrites the copy of an earlier broken night: that one is the older, published state.

### D8. Its place beside the other jobs

| | Cycle | Pending lane | Sweep | This job |
|---|---|---|---|---|
| Start | daily 00:30, 2 h | daily 03:00, 10 min | Wednesday 03:30, 4 h | 03:30, not on Wednesday |
| Lock of the archive root | holds | — | looks | looks |
| Lock of `data/` | each step | — | crawl | from the copy to the hold-back; again for a restore; the child rebuild takes its own |
| **New: `data/.portal-job.lock`** | — | — | **whole run** | **whole run** |

On time, no two jobs overlap. After a late start Windows starts the missed ones together:

- **The cycle goes first.** The job uses `take_turn` with `--wait-minutes 90`, as the sweep does: it looks at the lock of the cycle and never takes it.
- **The sweep and the job exclude each other for their whole run.** The lock of `data/` alone is not enough. It is free from the hold-back to the commit; a sweep that enters there would rebuild the changes of this job, and its guard would refuse them. Both take the new lock first and the lock of `data/` second, so they cannot block each other for ever.
- **The pending lane** does not wait and is not waited for. A line that it is just writing is skipped, and the next night reads it.
- **The publication of the pending lane** (change `applications-publication`, step 14b; `daily --publish` in the task since 2026-12-27) pushes the same `main` at about 03:03, and by its own limit never later than 510 seconds after its start. So on a normal night it has ended before 03:30. Each of the two publishers refuses while an unpushed commit of the other is ahead, and each looks before its own commit. So only one of them can be ahead, and its next run sends that commit. A failed push of the lane costs this job one night (`unpushed_work`), and no person is needed.
- **A cycle that starts during a run** of this job finds `data/` held and keeps its gazette for the next night, as with the sweep. `--deadline 00:15` keeps the questions away from 00:30.

**The 30 minutes** run from the lock to the record. No new project is asked after 25 minutes; the project in hand is finished. The two rebuilds of the copy, the rebuild of the tree, the check and the push need about one and a half minutes (measured on 2026-12-29 on a copy, with another program at work: 86 s; a quiet night without the questions 45 s). The copy of the cache comes before the questions and inside the 25 minutes; it can take a minute and a half. A normal night takes 7 to 9 minutes: 233 requests in 5.3 minutes (99th percentile 6.7). A night of 69 projects takes about 14. In 25 minutes the job reaches about 110 projects. The waiting time is not part of it. The Windows limit is 2 h 30: 1 + 90 + 30 minutes and a reserve.

### D9. A night on which the city is slow

- **No answer at the start:** the job asks the question that the cycle asks before an ingest (one known case: search, header, dates). No answer ends the run as `city_unavailable`, exit 7, before anything is copied or written.
- **Slow answers:** the 25 minutes end the questions. At 5 s for one request, 29 projects still fit (20 minutes); at 10 s, about 18. The ones left out stay the oldest, and the rule of D2 raises the number of the next nights. No state is needed.
- **Failures:** a project with a failed request keeps its cache and gets no time. After three projects in a row without a complete answer the job asks no more. One stalled request can take 127 s, so that is about 6 minutes at worst.
- **Nobody answers after the known case:** the run ends as `city_unavailable` too, not as `unchanged` (added 2026-12-31). The limit is the same three projects, so one project that never answers makes no bad night. An offline night showed it: 3 asked, 0 answered, exit 0. That would count as good, and the warning of 60 hours would stay away until an answer is 28 days old.
- **Empty answers:** the platform can answer with an empty reply for every case. Then cases read 無, D5 holds these projects back, and more than 5 refuse the night. Nothing of it reaches the payload.
- In all these nights, what was answered completely is published.

### D10. Step 8d: 60 linked pages each Wednesday, in a change of its own

**Decided 2026-12-25: a change of its own, after this one.** This change closes when its first nights are observed; 8d can be observed only on Wednesdays, over four weeks (its "Done when"). It has another priority (P3 beside P2), another portal and another risk (the WAF of `twur.nlma.gov.tw`). It would hold the archive of step 8 open for a month and add nothing to it: the mode of D4 and the scope `page` are built and tested here, with the 16 real pages of 8c.

**How it fits.** 8d is this job with another source: `refresh_nightly.py --source page`, started as the second action of the Wednesday task, after the sweep. The sweep then stays as it is, one crawl and one publication in its own mode, and the pages follow with a list and `--asked`. A single publication could not work: a night with a new link and a changed page passes neither mode. `refresh_project` reads the live page with `fresh_page=True` and asks the city about the same project too, so its scopes are `city` and `page`.

**How many: 60 of 656.** The numbers of 8c:

- 16 of 656 pages had changed in about 52 days: 2.4%, or two changed pages a week in the whole corpus.
- 14 of the 16 belong to the 65 projects that had also changed at the city (22%). Only 2 belong to the 591 others (0.3%). So the order matters more than the number.
- The national portal is late: on 2026-12-25 its newest approval date was 2026-11-25, and it held none of the city's 7 approvals since then. A page that is read directly after a city change shows nothing.

So the order is: first the pages of projects whose city data changed at least 28 days ago and whose page was not read since, then the pages read longest ago. The run record of this job gives the first group: 65 projects in 7 weeks are about 9 a week.

| Pages each Wednesday | Time at 16.7 s | A full round of the others |
|---:|---:|---:|
| 30 (U14) | 8 min | 31 weeks |
| **60** | **17 min** | **13 weeks** |
| 90 | 25 min | 8 weeks |

60 is the largest number that stays well inside 25 minutes. 8c read 656 pages in 4 hours, one in about 17 s, with three connection errors and no block, so 60 at that pace are safe. The pause of 60 to 180 seconds of the sweep is for its title searches and stays there. The 60 projects also count as asked at the city, so the other nights need fewer.

**The time limit of the Wednesday task** is 4 h today. 90 minutes of waiting, 120 of crawling and 25 for the pages are 3 h 55, before any rebuild. 8d must raise the limit or shorten the crawl.

### D11. The effect of 8i and 8j

**8i, finished cases. It changes what the refresh reads and which status it writes.**

- A case that reads 已完工 or 完成成果備查 skips its permit data. That saves 206 requests in a round: 5,507 become 5,301, and a night needs 225 in place of 233. The number of projects a night does not change.
- The oldest answer of a project no longer counts `permits` when all its cases are finished (`answers.applies`). Nothing to build here.
- A 使照 that the city adds after it calls a case complete does not arrive through this job either (1 of 130 in 8c). That is the decision of 8i, not of this change.
- The status is derived when a project is asked and not at a rebuild. If this job ran before the data step of 8i, it would publish the new words for 29 projects a night, for four weeks. So 8i must be merged **and** its offline pass published first.

**8j, split units (`split-unit-figures`). It changes the rebuild: which case supplies the figures of the card, and two new fields.**

- It went live on 2026-12-25 in one sitting (payload `00a239b`, 19 projects, 7 of them with other figures on the card). A merged 8j without its rebuild would have changed 19 projects that nobody asked, and the check of D6 would have stopped each night as `foreign_change`. That is the wanted effect, and it costs no request.
- Afterwards a new permit value can still move the card of an asked project to another case. The mode allows it, because `implementation` is in the scope `city`. With the rule of 8j the record of the whole unit goes before one of its areas, which was the harm in 雙園505. The record names each card that moved.
- 8j gave a project the fields `implementation_by_area` and `base_area`. A rebuild derives both from the permit data of its cases, so an answer of the city can change them, and the scope `city` holds them. The first draft of this rule was older than 8j and did not: it would have held back a split unit at each permit change. So a new field costs a held-back project until a person sorts it, and never a wrong publication. Task 1.5 finds the next one before a night does.
- The fields of 8i were in the scope already.

**From then on every change of the code that changes a rebuild has one day, not one week.** The merge, the data step, the rebuild and the publication happen in one sitting, and not between 03:00 and 06:00, because the job can wait for 90 minutes first. The runbook says so. A mistake costs a night and a line on the page, never a gazette.

**Two later steps must know this job.** 14b may put applications into the projects (O-D10). They must reach a rebuild from the payload itself; if the rebuild read them from `pending/`, unasked projects would differ each day, and this job would stop each night. 8g needs nothing: the job never reads the 168 list.

### D12. The record and the page

`data/.link_cache/nightly_runs.jsonl`, one line for each run: start, finish, result, exit code, seconds waited, the numbers (due, changed first, asked, answered, failed, changed in the payload), the projects that changed, the ones held back with the reason, the cards that moved, whether `changes.jsonl` could be read, the oldest answer after the run, the publication.

| Result | Exit | Good |
|---|---:|---|
| `published`, `unchanged` | 0 | yes |
| `foreign_change`, `unpushed_work`, `refused`, `rebuild_failed`, `publish_failed` | 1 | no |
| `not_published`: a run without `--publish` that found changes | 0 | no |
| wrong usage (no record) | 2 | — |
| `lock_held` | 5 | no |
| `dirty_tree` | 6 | no |
| `city_unavailable` | 7 | no |

**`not_published`** came in with the code. A person starts the first live run without `--publish` (task 5.4). It rebuilds nothing in the tree, so a gazette meets a clean one. The caches keep the new data and the list stays, so the next run with `--publish` publishes them. Until then a sweep that links a project is refused, as after a broken night: do not leave this state over a Wednesday. Tried offline on 2026-12-31: the guard of the sweep refuses (exit 2) and the payload stays uncommitted. Then each later night ends as `dirty_tree` and a new gazette would stop with exit 6, until a person runs `publish_emission.py` without an option.

The section stands between the pending lane and the sweep. It warns when no good run is newer than 60 hours, because Tuesday to Thursday is 48, and when an answer of the city is older than 28 days. The task has a second action, `cycle_status.py`, as the pending lane has.

## Risks / Trade-offs

- [The computer goes off in the 40 seconds between the rebuild of the tree and the commit] → the payload stays uncommitted, and a gazette of the next night stops with exit 6. The list survives, the next run of this job publishes the rest (the exception of D6), and the cycle takes the gazette the night after.
- [The computer goes off after the questions, on a Tuesday, and the sweep of Wednesday links a project] → its guard refuses, as today. The sweep checks nothing new here. 8d can give it the list; until then a person publishes. Two productive sweeps came in December.
- [More commits: up to six a week] → each adds about 3 MB of loose objects, which git later packs to less than 20 KB for each file (measured on the last commits). GitHub Pages builds once for each.
- [The generated pages lag behind the payload] → the four pages keep the numbers of the last gazette until the next one, as after a sweep today.
- [A project in the pending list changes each day] → it is asked each day it changes, and it counts in the 30.
- [The first ten nights take twice the usual time] → 14 minutes, inside the limit.
- [The rule rests on one full pass] → a field outside the table holds back one project and names it. A reviewed change then widens the table.

## Migration Plan

1. Wait for the gates in `tasks.md` group 0.
2. Merge the code. No task starts it.
3. One run by hand in the main checkout with `--max-projects 3 --dry-run`, then without `--dry-run`, on the user's word.
4. Register the task, on the user's word. Observe two nights, one with a change and one without.

Rollback: disable the task. `git revert` takes back a served payload commit; the caches keep the newer data, so the next rebuild would bring it again: revert the code too, or restore the caches from the backup.

## Decided by the user on 2026-12-25

1. **8d is a change of its own** (D10). It is opened on a word of its own, after this change is observed.
2. **The first nights ask more projects** (D2): as many as the 28 days need, about 70 with a start on 2027-01-11. *Not chosen:* 29 from the first night, with a first round that ends 44 days after 8c.
3. **The job stops when `main` holds an unpushed commit of somebody else** (D4, D6): it asks nobody and ends as `unpushed_work`. The price is the refresh of each night on which one waits. *Not chosen:* a commit without a push, which would lie on top of the waiting work; and a push of everything, as the gazette cycle does today.

No question is open.
