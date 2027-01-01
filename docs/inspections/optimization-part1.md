# Optimization board — Part I: the deterministic update cycle (U1–U15, A1–A19)

> Part of the optimization board. The order table and the open questions are in `optimization.md`, the
> decided ones in `optimization-decisions.md`. Item ids (U, A, M, D, O, N) are unchanged.
>
> **The state of every item is in the "Status register" of `optimization.md` (started
> 2026-12-14).** The paragraphs below are true on their dates only.

## Part I — Run the PDF and city-platform update as one deterministic cycle (U1–U8)

This section follows the gen-2 source exploration. It concerns the current approved-record
pipeline. It does not depend on gen-2 and does not put district-page applications into the
approved graph.

**Source and state.** The measured payload at `6b97a83` holds 1,448 records and 676
projects, 統計至 2026-11-12. A targeted refresh selected 101 projects and updated 8 approval
dates, changed 14 statuses, added 6 cases and reported 0 failures. A later dry run selected
94 projects. The rebuild preserved all 1,448 records and 676 project ids. The full suite
reported 1,494 passed, 1 skipped, 4 xfailed. All 12 deployed artifacts matched the commit.

*Replaced on 2026-12-14: see the status register. `urtpe-poll` is disabled since 2026-11-23, and
U-D7 and U-D8 were decided that day.*

**Current boundary (re-measured 2026-11-22).** Two Windows tasks run. `urtpe-poll` runs both
pollers and `publish_release_diff.py` on Sundays at 05:10 (changed from Mondays 06:30 on
2026-11-22). It does not ingest a PDF or update the
Viewer. `urtpe-nightly-sweep` runs the national-portal sweep every night. It can rewrite the
Viewer payload (U9). Nothing schedules an ingest or `refresh_whole_corpus.py`. The full manual
runbook is `docs/pipeline/etl_process.md` §11. `openspec list` reported no active change on
2026-11-19 and again on 2026-11-22. The decisions in the table above stay as ratified. This
section records recommendations, not new decisions. U9, A8 and U-D6 to U-D9 were added on
2026-11-22. The user then decided A8 and U-D6. U-D7 to U-D9 stay proposals.

**Schedule since 2026-12-24 (U-D13):** cycle daily 00:30, pending lane daily 03:00, sweep Wednesday 03:30. The next paragraph keeps the times of its date.

**Current boundary after A4 (2026-11-23).** Two Windows tasks run. `urtpe-cycle` runs daily at 04:00. It polls both sources, and when the archive holds a verified gazette newer than the dataset it ingests it, refreshes, rebuilds, checks and tests, then runs `publish_release_diff.py`. `urtpe-nightly-sweep` runs daily 00:30 to 03:30. `urtpe-poll` is disabled, not deleted. U-D2 is amended for the generated pages only: the cycle still never commits the emission (`data/`, `viewer/`, the TSVs), which stays uncommitted for a person, but `publish_release_diff.py` publishes `docs/release-diff.html`, `docs/coverage-report.html`, `docs/domain-model.html` and `docs/etl_process.html` as one set when the report or the payload counts changed. U-D3 is settled as "supersede": the cycle is the report's only scheduled publisher. A push sends every commit that is ahead of `origin/main`. **Observed 2026-11-25 (7.5b, hand-started):** the cycle's first report publication landed — commit `3ed2f53` (the four generated pages, path-limited) pushed to `origin/main` with the two unpushed doc commits; the remote held it. The cycle stopped twice first, both refusals that waited for a person and then resumed: `post_ingest_check` exit 1 (its initial validation runs before the generation that updates the count sentence in `openspec/config.yaml`, so an ingest that moves the record count stops unattended) and `tests` exit 1 (three pinned-fact tests named their drift; one located its node by `recno`, a coordinate, and now locates by case ids). The hash is finished; the emission stayed uncommitted for a person, per U-D2 = A. A4 is archived; A5 (the cycle commits and pushes the emission) opens only on the user's word.

**A5 decision (2026-11-23).** The user decided that, after a finished cycle, `urtpe-cycle` commits and pushes the emission (`data/`, `viewer/` and the tracked TSVs) to `main`, with no review step. This reverses U-D2 ("generate and stop") for the emission. The user chose to carry it out as a new OpenSpec change, A5, and not to amend A4. A5 opens only on the user's word, after task 7.5 of A4 (the first observed scheduled runs) and after A4 is archived. Nothing in the cycle commits the emission today. A5 must modify the A4 requirement that the coordinator's own use of git is read-only, and it must carry every scenario of that requirement. Open design points, none decided: a path-limited commit of the emission paths only, so another session's staged file is never swept in; a commit only after the tests and the viewer smoke run pass; a verified push; about 23 MB of diff per ingest, which grows the repository; whether the user wants one more check before the push, such as a limit on a drop in record count; how to roll back a bad emission that is already served; and one consistent publication of the emission and the four generated pages, which also removes the A4 risk of pages that describe data the viewer does not serve yet.

**A5 implementation (2026-11-25; openspec `a5-cycle-emission-publication`, opened at the user's word that day).** The seven open design points above are decided in its `design.md`:

| Point | Decision |
|---|---|
| Path-limited commit | yes. A new child script, `scripts/publish_emission.py`, names its nine paths on the commit command (the five tracked `data/` files, `viewer/projects.data.js`, `viewer/index.html`, `viewer/dashboard.html`, `openspec/config.yaml`). |
| Commit only after tests and smoke | yes. It runs after the hash is recorded finished, so after both. |
| Verified push | yes. The remote is asked whether it holds the commit; `GIT_TERMINAL_PROMPT=0`; 120 s limits. |
| About 23 MB per ingest | accepted. No pruning and no LFS: both would break the `file://` viewer and the deploy check. |
| One more check before the push | **a record-count drop only.** A payload below the committed record count stops the publication. Equal and higher proceed. The trajectory so far only grows (1,444, 1,448, 1,450). A project-count guard was rejected: projects can shrink when families merge. |
| Rollback of a served emission | a person runs `git revert` on its commit. The cycle never rewrites history and never ingests a finished hash again. |
| One consistent publication | the emission publisher runs first, the pages publisher second. These are **two pushes and two Pages builds**, not one: between them the site may show the new data with the old pages, and if the second child fails the lag stays until a retry (`check_deploy.py` reports it stale; the record names the failed stage). The pages never describe data the viewer does not serve. |

Three decisions were not on the board's list. (1) The publisher is a **child script**, not code in the coordinator: the coordinator's own git use stays read-only, and a failed publication is `publish_failed`, never `stopped`, because the hash is already finished. (2) `viewer/dashboard.html` joins the dirty-tree gate's owned paths. The ingest rewrites it and the unattended commit takes it, but the gate did not watch it. (3) `post_ingest_check.py` no longer stops on the config count sentence that its own generation step updates. That ordering bug caused the 2026-11-25 first stop (task 7.5b of A4). The check after generation stays strict.

**What A5 does not promise.** It removes the review of the 23 MB emission. It does not make a gazette run unattended end to end. The pinned populations (the national-badge and joined-node counters) still stop the cycle at `tests` when they drift, and a person re-measures them. Measured rate: **one observation, one stop.** The 2026-11-19 gazette is the only one ingested since all the pins existed, and it moved two judgment pins and the doc-sync pins. Other pin changes came from non-gazette events (the 2026-11-15 membership work, the 2026-11-20 city refresh). The rate is unmeasured. Task 4.2 of A5 (the first new-gazette cycle) measured it on 2026-12-07: the 2026-11-25 gazette ran the full cycle to `publish_report` and no stage stopped. No test file changed between 2026-11-30 and 2026-12-07, so the `tests` stage passed with no re-pin by a person, which is what A11 set out to do. **Task 4.2 ticked 2026-12-13; A5 was archived the same day** as `2026-12-13-a5-cycle-emission-publication`. No cycle was hand-run to tick 4.2.

**Gazette 2026-11-12 is ingested (read 2026-11-22).** Commit `a17a880` (2026-11-18 22:56)
recovered its 4 truncated records and gave 1,448 records and 676 projects. The `ingested: false`
field in `poll_log.jsonl` was true when the poller archived the PDF (2026-11-18 20:31). Nothing
updates it afterwards. A coordinator must not read that field as the present state (U3). Not
read: `index.jsonl`.

### U1 — one deterministic cycle, not polling inside ingestion

**The gap.** `poll_gazette.py` detects a new PDF by content hash. Normal `--links` discovery
returns an existing cache without re-querying the city (`urtpe/links.py:618`). The refresh
changes the cache, not the Viewer payload. Three successful commands can therefore leave
three different layers current at different times.

**Proposed full cycle:**

1. Run `python scripts/poll_gazette.py`.
2. Run `python scripts/poll_p168.py`.
3. Detect a newly archived PDF by content hash and archive entry, not by timestamp or mtime.
4. Ingest the archived PDF with `python -m urtpe.cli <archived.pdf> -o data --viewer viewer
   --links --recover-truncated`.
5. Run `python scripts/refresh_awaiting_caches.py` after a successful ingest when its
   offline selector finds candidates.
6. Rebuild with `python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer
   viewer --links`.
7. Run `python scripts/post_ingest_check.py`.
8. Run `python -m pytest` and `node scripts/viewer_smoke.js`.
9. Review the result, commit only the owned paths and push `main` only if publication was
   approved for that cycle.
10. Verify the remote commit and run `python scripts/check_deploy.py` after the Pages build.

The cycle coordinator calls the existing commands. It does not move scheduling into
`urtpe.cli`, the pollers, or `post_ingest_check.py`. A 168-list change alone does not trigger
PDF ingestion. The separate city-only cadence remains undecided (U7).

**Form: OpenSpec change.** `openspec/specs/gazette-cadence/spec.md` currently requires an
unattended check never to initiate ingestion. The coordinator may initiate a later gated
act, but the specification must say when that act is authorized and what evidence gates it.
This is not a scheduler-only fix.

### U2 — acquisition, cache state, emission and publication stay separate

| Layer | Owner of the write | What success proves | What it does not prove |
|---|---|---|---|
| Archive | poller | the hash-identified PDF or 168 snapshot is held | the PDF was ingested |
| City cache | targeted refresh | selected city replies were merged and reported | the Viewer contains the result |
| Emission | CLI ingest/rebuild | the graph and payload were written | the city reply was current or the case join was correct |
| Reports | `post_ingest_check.py` | checks passed and dependent artifacts regenerated | anything was committed or deployed |
| Deployment | explicit publication step | `origin/main` holds the commit and served bytes match it | unresolved source semantics were reviewed |
| National sweep (added 2026-11-22; this row describes the state before A8) | `urtpe-nightly-sweep`, unattended | a probed candidate was merged into the cache and the no-match ledger | that the crawl held the lock, or that its own rebuild of `viewer/projects.data.js` was accepted, checked or even run |

The sweep is a second emitter of the Viewer payload. It rebuilds through `python -m urtpe.cli
--from-js viewer/projects.data.js -o data --viewer viewer --links` after any run that processes
a candidate (`scripts/fetch_remaining_national_portal.py:568-602`, `:748`). No
`post_ingest_check.py` follows it. U4 assumes a check follows every emission. This is a gap
(U9).

The selected refresh population is evidence-limited. It includes a payload project with an
anchor search key when a cached case has an application date but no approval date. Terminal,
superseded and `無` cases do not qualify. The 101 selections were not a count of stale caches,
changed projects, or every project that might hold an undiscovered case. See
`scripts/refresh_awaiting_caches.py:39` and `urtpe/links.py:2354`.

A completely missing case cannot itself trigger this selector. The 木柵623 project qualified
through existing pending cases; the refresh then found `10804122`. Gen-1 discovery coverage
is not closed by running this refresh every week.

**Form: fix only** to document these boundaries or add a machine-readable refresh candidate
count to an existing report. **Form: OpenSpec change** to widen discovery, change case
membership or claim citywide freshness.

### U3 — make the small safety gaps executable before scheduling

| Gap | Current evidence | Required boundary | Form |
|---|---|---|---|
| Structured gazette result | `poll_gazette.py` prints text; `poll_p168.py` has `--json` | preserve the poller contract; read the archive index for gazette id, SHA-256 and verified path | **fix only** adapter/tests |
| Refresh lock | `refresh_awaiting_caches.py` warns about concurrent writers but takes no lock | acquire `SingleWriterLock` over the `data` tree, as `scripts/refresh_second_id_source.py:96` does; report `LockHeld` and write nothing | **fix only** existing safety contract |
| Lock on the other cache writers (proposed 2026-11-22) | `urtpe/cli.py:567` takes `SingleWriterLock` over `data`. A search of `urtpe/` and `scripts/` found 15 files that mention it: 9 scripts, 4 tests and 2 modules (`urtpe/cli.py`, `urtpe/lock.py`). `fetch_remaining_national_portal.py`, `refresh_whole_corpus.py` and `refresh_awaiting_caches.py` are not among them. Not checked: whether any of them reaches the lock through another module. | the sweep must not write `data/.link_cache/` while another holder has the lock. It reports `LockHeld` and writes nothing except its own run-log line. This is A8. `refresh_whole_corpus.py` stays outside A8 and U-D9 | **fix only** (A8) |
| Candidate-only refresh | `select_candidates()` is offline; 96 cases still awaiting does not mean 96 defects | select first; skip network and cache writes when no candidates exist | **fix only** if kept inside existing command semantics |
| Processed hash | the archive records acquisition, not successful full-cycle publication | an idempotency record names the PDF hash and reached stage; it does not replace archive history | **OpenSpec change** with U1 |

The coordinator must not parse a recno, current payload counts, or `new_gazette` text as
proof that an archived PDF is ready for ingestion. It must use the archived path and verify
its content against the archive entry. A previously processed hash must not be ingested again
merely because a later run started.

The processed-cycle state is operational state, not domain identity. It must not use recno
or `project_id` as the PDF key. A failed cycle remains resumable, but no retry may cross a
CLI refusal. Recovery starts with diagnosis of the recorded failed stage.

### U4 — failure stops the cycle before publication

**Required behavior:**

- Stop immediately on a failed check or command refusal.
- Never use `--allow-reconcile-block` or `--no-archive` to pass a refusal.
- Keep the single-writer lock around cache mutation.
- Publish no output from a failed cycle.
- Leave the previously deployed Viewer untouched after a pre-commit failure.
- Record the PDF hash, command, exit code, failed stage and observation time.
- Do not call an unchanged payload proof that no city case changed.
- Do not treat `post_ingest_check.py` as proof that a case-id binding is semantically right.

A push failure differs from a generation failure. It can leave a local commit ahead of
`origin/main`. The coordinator must report that state rather than discard the commit or
claim deployment. `check_deploy.py` distinguishes fresh, stale and missing served artifacts.
A failed deployment check must not trigger a new ingest or a payload rewrite.

**Not measured:** whether a Pages build can remain green while one or more served artifacts
still lag. `check_deploy.py` currently returns 1 for that state. A bounded deployment wait
needs its own exit contract; it must not turn a failed ingest into a retryable condition.

**Form: OpenSpec change** for cycle states and unattended retry policy. **Fix only** for
structured logs and preservation of the existing refusal behavior.

### U5 — publication needs an explicit mode and one report owner

| Option | Behavior | Consequence |
|---|---|---|
| **A — generate and stop** | run acquisition through verification; write no git commit or push | safest first automation; an operator reviews and publishes |
| **B — publish after all gates pass** | path-limited commit, verified push, Pages build and `check_deploy.py` | removes manual work; requires an explicit standing publication decision |
| C — agent chooses repairs and publishes | model judgment can change the cycle | **rejected**; non-deterministic and outside the bounded repair contract |

`publish_release_diff.py` regenerates, commits and pushes only `docs/release-diff.html`.
`post_ingest_check.py` also regenerates that report. Running both publishers in one cycle
can produce two commits with different timestamps and two Pages builds for unrelated payload
states. Path-limited commits protect unrelated work; they do not merge concurrent commits to
the same report.

A full-cycle run must therefore have one publication owner. The scheduled report-only path
must not commit the same report concurrently. A report-only run outside a full cycle keeps
its existing narrow scope. The solution must state whether the full cycle suppresses,
serializes or supersedes the report-only action. A simple flag that silently disables the
third scheduled action is not enough.

A path-limited commit includes only the cycle's declared paths. It must also protect against
concurrent payload writers and same-path report changes. The commit must contain a coherent
checked state, not files assembled from two different runs. A later successful push does not
repair an earlier failed payload check.

**Form: OpenSpec change** for automatic commit/push and shared report ownership.
**Recommendation: A first; B only after an explicit user decision and failure drills.** No
automatic commit, push or deployment is authorized by this board.

### U6 — validation must cover the cycle, not only its commands

The current commands already supply most gates. The coordinator must preserve their order
and add cycle-level proofs:

1. An unchanged PDF performs no ingest and creates no payload commit.
2. A newly archived, hash-verified PDF reaches ingest exactly once.
3. A refresh with no candidates performs no network calls or cache writes.
4. A `LockHeld` result stops before any cache write.
5. CLI exit 2, 3, 4 or 5 stops without bypass flags or publication.
6. A failed refresh does not get hidden by a later successful rebuild.
7. A rebuild preserves the recno partition and the payload's project ids.
8. Generated reports describe the same payload revision that the Viewer carries.
9. The commit excludes unrelated staged and modified paths.
10. A push or deployment failure is reported separately from an ingest failure.
11. Rerunning a completed PDF cycle does not ingest the same PDF again.
12. A new PDF after a failed cycle cannot make the failed stage look successful.

Test doubles simulate network, CLI refusals, locks and git results. The offline suite must
stay offline. One read-only live smoke run can exercise a temporary archive and output tree.
It must not mutate the real cache, repository or deployed site.

**Form: OpenSpec change** with U1 and U5; test-first tasks precede implementation.

### U7 — a city-platform change can need a different trigger

The PDF cadence and city-platform cadence are independent. A pending case can gain approval
before the next PDF publication. The 2026-11-19 refresh selected 101 projects and found
changes that ordinary cached discovery would not fetch.

A city-only scheduled refresh could run more often than PDF ingestion. It would still need
the candidate selector, single-writer lock, rebuild, checks and publication policy. It must
not re-read or rewrite the four PDF-derived layers as though a new gazette had arrived. The
last rebuild left `raw.tsv`, `clean.tsv`, `merged.tsv` and `review_report.txt` unchanged.

**Options:**

| Option | Trigger | Limit |
|---|---|---|
| **A** | full refresh/rebuild only after successful PDF ingest | simple; pending city approvals wait for the next PDF |
| **B** | PDF cycle plus a less frequent city-only cycle | fresher statuses; needs its own state, cadence and publication decision |
| C | full city discovery for every project on every poll | broad and costly; changes cache semantics and is not justified by this measurement |

**Form: OpenSpec change** for a city-only cadence. **Recommendation: decide it separately
from the PDF coordinator.** The 168-list poller remains an archived programme snapshot; its
change hash is not a complete pending-case change detector.

### U8 — optional agent expansion belongs after deterministic failure logs

**The question:** should an agent participate in periodic ingestion?

**Recommendation: no agent in the normal path.** Poll, ingest, refresh, rebuild, verify and
publish have fixed commands and success conditions. An agent must not decide whether a
refusal is safe to bypass, infer missing data, edit the cache or emitted payload directly,
or publish its own repair.

An optional diagnostic agent can start only after the deterministic coordinator stops. It
can classify the failed stage, compare the archived PDF, cache, payload and saved city reply,
and propose an existing bounded repair or a code change. It must identify records by land
core and approval date, not recno alone.

| Agent permission | Recommendation |
|---|---|
| Read saved logs and source evidence | allowed in a future diagnostic mode |
| Classify a failure and draft an incident report | allowed; not verification |
| Propose an existing bounded repair | allowed; deterministic checks still decide the result |
| Edit production cache or emitted payload | forbidden |
| Add a case id, date or parcel by inference | forbidden |
| Select `--allow-reconcile-block` or `--no-archive` | forbidden |
| Commit, push or publish autonomously | forbidden |
| Replace the coordinator's control flow | forbidden |

Useful triggers are a changed PDF table structure, a repeated case-name mismatch, or a
missing case outside the refresh selector's evidence. A routine pending approval needs no
model judgment.

**Form: fix only** to preserve structured failure bundles for manual diagnosis.
**Form: OpenSpec change** for any agent invocation, tool permissions or repair handoff.
Add this only if failure triage becomes frequent; it is not a prerequisite for U1–U6.

### U9 — the nightly sweep is an unattended writer, and the clock is not a lock (added 2026-11-22; fixed by A8, `2e37855`)

**What exists.** The task `urtpe-nightly-sweep` starts daily at 02:00 and runs
`scripts/fetch_remaining_national_portal.py --deadline 05:00`. This session registered it on
2026-11-18 at the user's request. It is outside the Order table. The task XML holds no
registration date. The first trigger boundary is 2026-11-18 02:00.

**Measured 2026-11-22** (Windows Task Scheduler, the XML of both tasks, the script, `urtpe/cli.py`):

| Fact | Evidence |
|---|---|
| Runs: 11-19, 11-20, 11-22 at 02:00, each exit 0 | `schtasks /query /v` (11-19, 11-20 read earlier; 11-22 read today). The 11-21 run was not read. |
| Only the 11-19 run processed a candidate (1 probe; ledger 73 → 74) | `no_match_ledger.json` last write 11-19 02:01:35. `regen_log.txt` last write 11-19 02:01:46. Both are unchanged on 11-22. |
| A run with no candidate returns before the rebuild and writes nothing | `fetch_remaining_national_portal.py:653-655` |
| A run with any processed candidate rebuilds the payload, match or not | `:746-748`. The 11-19 log shows 676 projects and 1,448 records. |
| The crawl holds no lock. Its child `urtpe.cli` takes `SingleWriterLock` over `data` | `urtpe/cli.py:567`. The sweep's own code has no lock call (search, 2026-11-22). |
| The result of the rebuild does not reach the exit code | `:748` ignores `regenerate_viewer()` and `:750` returns 0 |
| The task keeps no stdout or stderr | task XML has no redirect. Evidence of a run: file times, the ledger and `regen_log.txt` |
| The task needs the user logged on, the machine awake and on AC power | `InteractiveToken`, `DisallowStartIfOnBatteries`. No wake setting. Not tested. |
| The 2026-11-14 probes leave the 14-day window about 2026-11-28 | `no_match_ledger.json` TTL. The first real crawl then runs up to 3 hours. |

**Why the clock is not the guarantee.** Other sessions edit this repository near 02:00. The
payload was rewritten at 2026-11-20 01:55 and the report at 02:06. Commit `6b97a83`
(2026-11-20 03:17) holds both. The sweep that night exited at once. On a night with
candidates, that rebuild would have overlapped the crawl.

**Proposed fix (A8, fix only).**

1. Take `SingleWriterLock` over `data` before the first cache write. On `LockHeld`, write
   nothing except its own run-log line, and exit non-zero.
2. Release it before `regenerate_viewer()`. The child takes the same lock; a held parent lock
   makes the child exit 5. This is a design inference. It is not measured.
3. Skip the rebuild when the run updated no project.
4. Return a non-zero exit when the rebuild fails.
5. Write one line per run (start, candidates, updated, rebuild result) to a log file.

**Not measured:** whether the 11-19 rewrite changed any byte of `viewer/projects.data.js`. A
clean `git status` does not show it, because commits `d9d9eec` (11-19) and `6b97a83` (11-20)
both touched the file after the run. Not measured either: any real crawl, since no candidate
has aged out yet.

**A8 result (2026-11-22, committed as `2e37855` and pushed to `main`).** All five points are in `scripts/fetch_remaining_national_portal.py`.
The crawl lives in `_sweep()`. `main()` takes the lock, calls `_sweep()`, releases the lock,
then rebuilds only if `updated > 0`. Exit codes: 0 ok, 1 rebuild failed, 2 bad `--deadline`,
5 lock held. One line per run goes to `data/.link_cache/sweep_runs.jsonl`. The new tests are in
`tests/test_sweep_lock.py` (17 cases, written before the fix; the first run errored on the
missing `LOCK_ROOT`, and no single assertion was seen failing on its own. Two cases also pass
on the old code). The scheduled task runs the script from the working tree. The committed
code runs at the next 02:00 (2026-11-23); no real run has used it yet. `Last Result` can now be 1 (rebuild failed) or 5 (lock held): read
`sweep_runs.jsonl`, not `Last Result` alone. The full suite reported
1,511 passed, 1 skipped, 4 xfailed. A real dry run of the script exited 0, left no lock file
and wrote no ledger or payload.

**Not measured after A8:** the live child. The tests replace `regenerate_viewer()`. That the
child `urtpe.cli` exits 5 against a parent that holds the lock follows from `urtpe/cli.py:567`
and `tests/test_lock.py:124`. No test starts the real child. No real crawl has run, because
no candidate has aged out.

**Found while doing A8, not changed:** `scripts/run_sweep_until.py` sets `DEADLINE_HOUR` and
`DEADLINE_MINUTE` on the sweep module. Nothing reads those names any more, and it clears
`sys.argv`, so the wrapper runs with the default `06:30` stop. It was already so before A8.
The docstring of the sweep still names `06:30` in its first behaviour list.

**Form: fix only** (A8). Moving the sweep into the A4 coordinator is a separate question
(U-D8).

### U10 — a productive sweep leaves the payload uncommitted, and the next gazette stops on it (added 2026-11-29)

Two measured nights made this visible. On 2026-11-28 00:30 the sweep updated 13 project
caches and rebuilt the payload (`sweep_runs.jsonl`, `status: ok, updated: 13, rebuild: ok`);
on 2026-11-29 00:30 it updated 10 and rebuilt again (`updated: 10, rebuild: ok`). Each
rebuild runs `urtpe.cli --from-js`, which rewrites `data/projects.json` and
`viewer/projects.data.js` (both tracked, both in `urtpe.cycle.OWNED_PATHS` — read from
`urtpe/cycle.py` on 2026-11-29). `git status` after the 11-29 night shows both files
modified and uncommitted.

The failure mode: `dirty_decision` (`urtpe/cycle.py:302`) refuses a cycle run only when a
new gazette is ready AND an owned path is dirty. Quiet mornings hide the state — the cycle
runs detection, exits 0, and never reaches the dirty check (this is why the 11-26 to 11-29
runs at 04:00 all recorded `nothing_new`, exit 0, with the tree dirty since the night of
11-28). The first night a gazette arrives, the cycle stops with `dirty_tree`, exit 6, and a
person must commit two files by hand before any ingest runs. This is the 2026-11-25 shape
(the uncommitted coordinator edits of another session), but with a new cause: the sweep's
own deliberate rebuild.

**Why A8 and A5 did not cover it.** A8 (committed `2e37855`) is a locking fix: take the
lock, release it before the rebuild, skip a rebuild with no update, report a failed
rebuild, log one line. Publication was never in its five points, and the user's word of
2026-11-22 was "start A8, keep the sweep running" — not "let the sweep publish". A5
(2026-11-23) ties `publish_emission.py` to a finished gazette ingest, and its refusal
logic (a record count lower than the committed payload names a defect) presupposes a new
gazette. Neither omission is a defect inside its own scope; the unowned case sits between
them. Until 11-28 no sweep night had updated a project, so the interaction had never run.

**Recommendation (A9), built from the single-publisher principle rather than against it.**
The sweep does not gain a publisher of its own. After a rebuild with updates, the sweep
calls the existing `scripts/publish_emission.py`, which already owns the nine emission
paths, already commits path-limited, already pushes and verifies against the remote, and
already refuses on a dirty `urtpe/` or `scripts/` file. Two adaptations, both
investigated 2026-11-29:

1. **A trigger.** The publisher today has no mode for "publish what the sweep produced".
   Add `--sweep-triggered` (name to settle in the change): the publisher skips the
   record-count drop rule (a sweep never changes the record count) but keeps every other
   refusal — dirty owned paths, unreadable count, the 120 s no-prompt git limits, the
   remote verification. Its own no-op guard still applies: if the payload is already
   committed (a quiet sweep night, or a night where the rebuild wrote identical bytes),
   nothing is committed and exit 0.
2. **A strictness for the sweep specifically.** The sweep's rebuild is a candidate for a
   second `--dry-run`-first step: with `--sweep-triggered --dry-run` the publisher
   reports what it would commit (the byte diff, the record and project counts). The
   04:00 `urtpe-cycle` log then reads `publish_failed`, never a silent drop, if the
   sweep's publisher failed.

**What the sweep does NOT gain.** No second publisher process, no new ownership of
`release-diff.html` (the cycle keeps that), no write to any path outside the nine. The
sweep's only change is one child call after `regenerate_viewer()` returns true. `run_cycle`
is untouched: a `nothing_new` morning with a clean tree stays exit 0, and the sweep's own
`dirty_tree` risk disappears because the sweep commits its own product before morning.

**Priority P1** because the stop is unattended and blocks the entire PDF cycle: the next
gazette will sit in the archive un-ingested until a person notices the cycle log. The
measured exposure window is already open — the tree has been dirty since the 11-28 night.
Steps: read 5b in the order table. It depends on A4, A5 and A8 only because
`publish_emission.py` and `OWNED_PATHS` live in the A4/A5 code; no functional wait.

### U10 decision

U-D10 is in the "Decisions to make" table of `optimization.md`, with its decision and the two
sub-choices. Its copy here was removed on 2026-12-14, so that each decision has one row.

**Alternative rejected.** Let the sweep commit directly with `git add`+`git commit` on its
own. Rejected: it recreates the 2026-08-24 shape — two unattended writers of the tracked
payload, each deciding what is correct. A9 keeps one committer (`publish_emission.py`)
with one set of refusals.

**Implemented 2026-11-29 (commits `f4afe9e`, `125f312`; archived).** Change
`a9-sweep-payload-publication`: `publish_emission.py --sweep-triggered` and
`fetch_remaining_national_portal.py --publish` (default off). Validated in a throwaway clone with
a local bare remote (`openspec/changes/a9-sweep-payload-publication/validation.md`): the rebuild
added exactly the 23 `twur` links the caches held and the payload lacked, with no other project
changed; the sweep mode made one commit of the two owned paths, `chore: nightly sweep rebuild
(twur links added: 23)`; a staged foreign file stayed staged; uncommitted `scripts/` gave exit 2
and, through the sweep, `publish: failed, publish_exit: 2` and sweep exit 1. **`--publish` was added
to the Windows task `urtpe-nightly-sweep` the same day** (only the `<Arguments>` line changed; the
XML before the edit is `urtpe-nightly-sweep.before-publish-20261129.xml` in
`D:\project\urtpe-gazettes\scheduler_backup_20261123\`; roll back by removing ` --publish` from
the arguments). The first unattended night with it (2026-11-30 00:30) ran and ended `no_candidates`, `publish: skipped`. The publish path ran on a real night on 2026-12-04 and 2026-12-10 (`publish: published`, commits `f0c10b0` and `0642958`, both at 00:30:32).

**Interim manual step (no longer needed: the nights of 2026-12-04 and 2026-12-10 published with `--publish`).** After any night whose `sweep_runs.jsonl` line
reads `rebuild: ok`, run by hand: `git add data/projects.json viewer/projects.data.js &&
git commit -m "data: payload from the nightly sweep (<date>)" && git push`. This is a
person's step, not automation, and it closes the dirty-tree window the same morning.

### U11 — the status page cannot show the nightly sweep, so a failed sweep publication hides until the next gazette day (added 2026-11-29)

`scripts/cycle_status.py` builds `cycle_status.html` in the archive root (outside the
repository, local only) from `cycle_log.jsonl` alone. It never reads the sweep's record,
`data/.link_cache/sweep_runs.jsonl`, and the word "sweep" does not appear in the page (read
2026-11-29). The 04:00 cycle writes the page through `_finish` (`scripts/run_cycle.py:201`)
on every outcome, after the 00:30 sweep has finished.

The failure mode comes from A9. If the sweep's publisher refuses (`publish: failed`,
`publish_exit: 2`, for example because someone left `scripts/` edited), the two payload files
stay dirty. On a quiet morning `dirty_decision` (`urtpe/cycle.py:302`) refuses only when a
gazette is ready, so the cycle records `nothing_new`, exit 0, and the page stays green. The
failure then shows as `dirty_tree`, exit 6, on the next gazette day. This is the masking that
created U10. Until then only two places show it: Task Scheduler's "last result" (exit 1) and
a manual read of `sweep_runs.jsonl`. Neither is the page the person opens.

**Recommendation (A10).** The page also reads the newest sweep records and shows, for each:
start and finish time, `status`, `updated`, `rebuild`, `publish` and `publish_exit`. A
`publish: failed` or `rebuild_failed` night shows as stopped. A banner shows when no sweep
record is newer than about 36 hours. The page stays read-only: it reads the sweep log and
writes only its own file. No new writer and no new schedule: the cycle already regenerates
the page after the sweep. `cycle_status.py` knows the repository root (`ROOT`); the archive
root alone does not lead to `data/.link_cache/`.

**What A10 does NOT gain.** No change to `urtpe/cycle.py`, `run_cycle.py` or the sweep. No
write to `sweep_runs.jsonl`. The spec `cycle-status-page` stays true: its second requirement
limits what the generator writes, not what it reads, so the change adds requirements and
modifies none.

**Priority P2.** It is visibility, not a stop. The exposure is real but the person who reads
Task Scheduler sees the failure; the page only makes it appear where the person already looks.

**Timing.** The implementation edits `scripts/cycle_status.py`. An uncommitted edit under
`scripts/` at 00:30 makes the sweep's publisher refuse with exit 2 (`check_code_clean`). Do not
leave that file edited overnight. Finish, test and commit it in one sitting, or wait for the
first unattended `--publish` night to be observed (met: that night was 2026-11-30 00:30, and the file was committed as `8c97fd1`).

### U11 decision

U-D11 is in the "Decisions to make" table of `optimization.md`. Its copy here was removed on
2026-12-14, so that each decision has one row.

**Alternative rejected.** Make the cycle record dirty owned paths even on `nothing_new` runs.
That fixes the masking at its source, but it edits `urtpe/cycle.py` (A9 excluded it) and has a
larger blast radius. Reading the sweep log from the page is the smaller change.

### U12 — a productive sweep night moves the pinned populations of the live payload, so the next gazette's cycle stops at `tests` (added 2026-11-29)

Measured 2026-11-29. The 23 `twur` links of commit `6a67faf` (the first sweep payload published
through A9) made `tests/test_national_badge.py::test_the_counters_on_the_live_payload` fail.
The test pins two populations of the live payload. Run with the test's own rule on the payloads
before and after `6a67faf`: today's rule 1,197 → 1,229 (+32), the narrowed rule 809 → 832
(+23). Every project whose count moved is one of the 23; none outside them moved. The first
assert fired and hid the second pin, so both moved unseen. The pins were re-pinned the same day
(`75355af`).

The failure mode. The cycle's `tests` step runs the whole suite (`python -m pytest -q`,
`urtpe/cycle.py:133`, 1,800 s limit). A single red test makes the step exit 1, and the cycle
stops at `tests` for a new gazette. The runbook calls this stop "the one review gate that
remains" (`docs/pipeline/etl_process.md`, section 11, the A4 decision), so it is by design. The
design assumed that a gazette moves the populations. A sweep moves them too, every productive
night, and nobody reviews a sweep night. Re-pin history: 2026-11-13, 11-14, 11-15, 11-25 and
11-29, five times in 16 days; at least two (11-14 and 11-29) followed a sweep.

How many tests are exposed. A search of `tests/` for the wording "moved:" found 8 exact-count
assertions in 5 tests across 4 files: `test_joined_node_callouts.py` (3), `test_national_badge.py`
(2), `test_section8_anchor_parcel_drift.py` (1), `test_viewer_labels.py` (2). The search can miss
a pin written in other words. On the 23-link event only `test_national_badge.py` moved; the full
suite passed otherwise, so the other pins did not move on that payload. They are exposed to a
sweep that changes the nodes they count.

**Recommendation (A11, revised 2026-11-29 after the advisor's review).** The user asked for the
validation to stay and for no person to review a new gazette. A re-pinned number is a human step,
so the exact live counts go. Four layers keep the validation and need no re-pin:

1. **A differential check on the badge rule (blocks, no number).** The payload carries its own
   flag, `national_badges: true`, on each badged node. The test recomputes the narrowed rule
   independently. Assert that the two node sets are equal. Measured 2026-11-29 on the payloads
   before and after `6a67faf`: 809 and 832 nodes, and 0 nodes differ in either direction. A bug in
   the pipeline's rule or in the test's rule fails the suite. A sweep, a gazette or a cache refresh
   does not, because both sides read the same payload.
2. **Invariants on live data (block).** Facts that hold on any correct payload, for example: no
   badged node sits in a project without `twur`; area pairs never exceed joined nodes; by-case nodes
   never exceed joined nodes (today 36 and 32 against 39). Each invariant is measured on the current
   payload before it is adopted.
3. **Exact counts on a frozen fixture (block).** A small payload kept in `tests/` fixes the exact
   counts of each rule. A rule bug still fails the suite, and the numbers never depend on the data.
4. **Sweep nights: an explained-diff guard in `publish_emission.py --sweep-triggered` (blocks,
   exit 2).** The sweep commits its own payload (A9), so `HEAD` is the last published state and the
   baseline is free. The guard refuses unless the project ids and their order, `published_date` and
   `counts` are unchanged, and only projects that gained or changed `links.twur` differ, and inside
   them only `links.twur`, `links.milestones_national`, `links.twur_name` and the node field
   `national_badges`. Measured on the 23-link event (`6a67faf~1` against `6a67faf`): exactly those
   four fields changed, in 23 projects; no `links.taipei` and no node `links` changed. This is one
   event. The guard fails closed: a change outside the list makes the publication fail (exit 2,
   recorded as `publish: failed`), and the list is widened once, by naming the new kind of change.
   A sweep commit that passes the guard is a reviewed baseline without a person.
   **The guard stays closed once it refuses.** A refusal does not clear itself. The sweep's rebuild re-derives every project from the whole cache, so a cache change that another writer made between two commits (`refresh_awaiting_caches.py` and `refresh_whole_corpus.py` take the lock and rebuild; `harvest_case_names.py` rebuilds and takes no lock; the hand refresh `6b97a83` of 2026-11-20 is an example) lands in the sweep's diff. That diff holds fields outside the list (`links.taipei`, `implementation`, case milestones), never reaches `HEAD`, and is refused again every night. The payload stays dirty until a person commits or reverts the extra change, and the next gazette stops at `dirty_tree`, exit 6. This needs a person and conflicts with
   U-D12's "no person"; the user accepted it on 2026-11-29 (option A); no mitigation is built, and it is reconsidered with real evidence if a refusal ever happens.

**What the exact live counts become.** They stop failing the suite. Layers 1 and 2 replace the
badge pins. A drift line (not an assert) may report them in `post_ingest_check`; this is optional.

**Which pins a sweep can move (measured by reading the 8 asserts).** The two badge pins read
`national_badges` and the twur fields, which a sweep writes. The view-rejected pin (7 ids in 7
projects) reads `links.view_rejected`, which comes from matching a national page, so a sweep can
move it. The other five pins (joined nodes 3, unanchored entries 1, sibling label groups 1) read
`links.taipei`, `orphan_nodes` and `candidate_names`, which the 23-link event did not change; they
move with gazettes and city-cache refreshes. On a gazette day they need an invariant, a fixture, or
a note on why the pin can go. Measure each in the change; some may have no invariant.

**What does not work on a gazette day.** A per-node delta against `HEAD` across a new gazette:
`project_id` churns and `recno` shifts (`AGENTS.md` forbids keying identity on either). Use layers
1 to 3 there. The reconcile gate (`gazette-reconciliation`) already refuses an unexplained change
of the record list, but it compares gazette rows, not derived populations such as badges, so it
does not replace layers 1 to 3.

**A clean tree makes the delta check trivial.** When the working payload equals `HEAD`, the guard
compares nothing; layers 1 to 3 still run. A pass must not be read as coverage of the data.

**Form.** The test changes (layers 1 to 3) are fix only. The guard (layer 4) adds a refusal to the
`sweep-payload-publication` capability: an OpenSpec change with an ADDED requirement only. It edits
`scripts/publish_emission.py`, so it is finished, tested and committed in one sitting, never left
edited at 00:30.

**Priority P1.** The stop is unattended and blocks the PDF cycle, like U10. The interim step makes
it recoverable in minutes, which is why it is not higher.

**Interim step until A11 (obsolete since 2026-11-29).** A11 is applied: the badge pins are a differential
check and the joined-node pins are floors, so a sweep night or a gazette no longer moves a number that a
person must re-pin. The step that stood here (run the three pinned test files after a productive night and
re-pin by hand, as `75355af` did) is not needed. A test that fails now names a real defect.

### U12 decision

U-D12 is in the "Decisions to make" table of `optimization.md`, with its decision and option A.
Its copy here was removed on 2026-12-14, so that each decision has one row.

**Alternatives rejected.** (a) Re-pin by hand after every productive night, or raise a floor by
hand at each gazette review: both need a person, and a missed night stops the next gazette. (b) Let
the sweep or the publisher edit the pins: a second writer of tracked files, and it hides the drift
the pin exists to name. (c) Skip the test in the cycle's `tests` step: it removes the guard for
gazette-made drift as well. (d) Auto re-pin after each ingest: the pin then records the defect it
should catch.

### U13 — a scheduled job that finds the lock held loses its turn (added 2026-12-24)

Read from the code on 2026-12-24, after the sweep became weekly (U-D13). It has not happened yet: none of the 33 sweep records reads `lock_held`. It becomes likely after a late
start: when the computer was off, Windows starts the missed jobs together, as on 2026-12-17 at 09:38 (cycle and sweep, 2 seconds apart).

| # | Finding | Effect | Proposed |
|---|---|---|---|
| a | the sweep exits 5 at once on a held lock (`fetch_remaining_national_portal.py`) | it was one night, and it is one week now | wait for a limited time, then record `lock_held` |
| b | the lock over `data/` is free between two steps of the cycle | the sweep can enter there, and the next step of the cycle exits 5 | a job also waits for the lock that the cycle holds over the archive root for its whole run (`run_cycle.py`, `cycle_lock`) |
| c | the sweep warning counts any record (`cycle_status._sweep_age_hours`) | a run that did nothing because of a lock clears the warning | count from the newest good run, as the pending lane does |
| d | `--deadline` names a clock time (`resolve_deadline`) | after a late start 05:30 means the next day, and Windows ends the run after 2 h 30 with no record | a limit by duration. `scripts/run_sweep_until.py` (open item) wants the same |
| e | seven hand-run scripts write the cache and take no lock (two of them, `run_links_from_js.py` and `validate_poc.py`, were found during the implementation): `harvest_case_names.py`, `resolve_fallback_nodes.py`, `curated_resolve.py`, `repair_wiped_caches.py`, `rebuild_cache_union.py` (the last one found while the change was written; `twur_sweep.py` is a stub that writes nothing) | a hand run beside a scheduled job is the shape of 2026-08-24 | take `SingleWriterLock`, as A1 did for the refresh |

**Form: OpenSpec change (A13)**, because it modifies `cycle-status-page` and the behaviour of the sweep. Row e alone would be a fix only.

### U14 — three kinds of data are asked for by no job, and no record shows it (added 2026-12-24)

The payload of 2026-12-24 has 681 projects and 2,076 city cases (2,079 holdings). Measured that day, offline, by read-only scripts that were not kept.

| Data | Who asks | Last asked | Gap |
|---|---|---|---|
| a new gazette | cycle, daily | 2026-12-24 | none |
| the status of a city case | pending lane, daily | 2026-12-24 | the 12 pages print 2,071 of the 2,076 cases; the status goes to `pending/` only |
| new cases of a project | cycle, after a gazette | 2026-12-23 (681 projects) | none |
| review dates and headers: 103 projects with a case that awaits approval | cycle, after a gazette | 2026-12-23 | small |
| **review dates and headers: the other 578 projects** | **no job** | **2026-11-06** for most (the cache pass of D7, D8 and D13) | **a main gap** |
| **開工 and 使照 of a case that already holds permit data (1,669 cases)** | **no job, and no refresh** | when the data was first read | **a main gap**, see below |
| projects with no national link (25) | sweep, Wednesday | 2026-12-14 for 24 | none |
| **linked national pages (656)** | **no job**; only `urtpe.cli --fresh`, which moves the whole cache aside | **2026-11-02 to 2026-11-04** for most | real, but little changes |

**File times are no proof.** The status page (A12) shows medians of 39 and 119 days on 2026-12-24. Both are times of a write. An offline script wrote 543 of the Taipei files in 49 seconds on 2026-11-15,
and the national pages were read again in November into another file. So the page must show when a project was last *asked*.

**A held permit is never read again.** `refresh_project` skips the implementation layer of a case that already has an entry (`urtpe/links.py`, "re-fetch the cases that lack it"), and
`openspec/specs/cache-freshness/spec.md` asks for exactly that. So 1,669 cases are never asked again, and 333 of them (269 projects) are under construction (施工中) with no 使照 in the cache. Their use permit
will not arrive through any job, the daily refresh included. How many have one today is not measured. A14 must modify that requirement: read the entry again while the case can still change.

**`refresh_whole_corpus.py` does not do what its docstring says:**

- Its checkpoint of 2026-11-04 has 682 finished projects and no reset, so a run today takes 7 projects.
- It asks for no national page again: `fetch_view_page` reads a URL cache with no expiry, which holds 627 of the 656 linked pages. Only the tests call `page_moved` and `case_finished`.
- `--delay` is read by nothing, and no coverage guard runs around a slice (design D5 of the archived change).
- A full pass is about 4,840 requests without permits (one parcel search for each project, two requests for each case), about 6,530 with the permits, and about 8,220 with the reward data too. The design said 2,000 to 2,500.

**How much changes.** National: 614 pages were compared between the copy of August and the copy of November (median 67 days apart). None had another milestone or case id, although the portal had put a new date on most of
them. In the sample of 2026-12-13, 1 of 30 differed. Taipei: not measured; A15 does that. The status words of the pages and of the cache are two vocabularies, so a difference between them is no change.
Only a difference between two readings of the pages is one.

**Proposed (U-D14), in the steps 8b to 8d:**

1. **A14:** a record for each project and source of the last answer, written by every job that asks, and shown on the status page. Then repair the tool: a reset, the delay, a way to read a national page again, and the second reading of a held permit.
2. **A15:** one full city refresh by a person. It closes the gap and gives the change rate.
3. **A6:** a task of its own at 03:30 on the six nights without a sweep, one hour at most, about 29 projects a night, which is 200 to 340 requests. In 28 days that is 24 runs and 696 places for 681 projects. The change log of the pending lane is read only: when it is
   missing or damaged, the job still takes the oldest projects (O-D4). New cases stay under the rules and limits of `find_new_cases.py`.
4. **A16:** about 30 linked pages in each Wednesday sweep, which is a full round in 22 weeks.

*Decided 2026-12-25:* U-D14, with 30 minutes and not one hour. The design is in `openspec/changes/nightly-city-refresh/design.md`. It differs from items 3 and 4 in three points: the number of a night follows from the 28 days (29 on a normal night), the job looks for no new case, and A16 reads 60 pages a week.

**Publication decides the design of A6.** The guard of the sweep mode (A11) refuses a project that changed without a new `twur` link. A refresh that only writes the cache would therefore make the next productive sweep fail, leave the payload dirty, and
stop the next gazette with `dirty_tree`. So the job must rebuild, check and publish in the same run, only when the data changed, with a mode of its own: the changed projects are among those that it asked, and no project loses a case or a link.

**Alternatives rejected.** (a) A scheduled whole-corpus run: thousands of requests in one night, and one stall loses the round. (b) A branch of the cycle: U-D4 keeps the city cadence apart from the PDF ingestion. (c) A trigger on the 168 hash: it is no
change detector for cases (U7).

### U15 — the 168 poll can stop the cycle, and the pending lane covers what it reports (added 2026-12-24)

"168" names three things. Only the third is the subject here.

| What | Used for | Still needed |
|---|---|---|
| the case services of the city (`Get_project168_second`, `_third`, `_fourth`, `get_project168_top`) | dates, permits, rewards and status of every case | yes; only the name says 168 |
| the 168 list, read live (`Get_project168.ashx`) | the second source of case ids in `refresh_project`, and the 核定公告 date as a second check in the row recovery | the ids: the district pages hold them. The date: only here |
| the daily poll (`poll_p168.py`, `p168_snapshots/`) | a change signal, and the 168 figures of `docs/coverage-report.html` | not when A19 is done |

**The poll can hold a gazette back.** `run_cycle.py` stops at a failed poll of either source. The list came back empty on 2026-12-04, 12-05 and 12-06, so three cycles stopped at `poll_p168`. The first of them had just archived
the gazette of 2026-11-25, which was ingested on 2026-12-07. The 168 list decides nothing about a gazette.

**The pages cover the list.** Measured offline on 2026-12-24, the snapshot of that day against the reading of 07:33: 475 of 476 ids are on the 12 pages. The last one is `11512012`. The payload holds it (a parcel search found it on 2026-12-23), and no page row names it, also not under another number. The list had it on 2026-12-23, so the list was ahead of the pages by a day at least. (Corrected the same day: this line called it a renumbered case, without evidence.) `11512011` is not on the pages either, nor on the list. On 2026-11-19 it
was 468 of 468 (`docs/portals/urotpe_district_pages.md` §3, and the dashboard "Taipei Case Sources"). *Trap:* the pages print an id without its leading zero, so fill it to eight digits before a comparison. Without that, 37 cases seem to be missing.

**Measured again on 2026-12-30:** all 476 ids of the list are on the 12 pages. `11512012` came into the list at the poll of 2026-12-23, and the pages still lacked it at 03:00 on 2026-12-29; the reading of 2026-12-30 has it. So the list was 6 to 7 days ahead for this case. The pages changed once between 2026-12-24 and 2026-12-30.
In the other direction, that reading has four new cases that the list does not hold (`11512011`, `11512013`, `11512014`, `11512015`). For the review of A19: the list changed last on 2026-12-25, and `p168_snapshots/` and `pending/readings/` keep each change, so the count over the four weeks needs no further job.

**What only the list holds:** a `MEMO` for 147 cases (mostly a 核定公告 date) and `progress` for 197 cases (all 符合進度; nothing reads it). From 2026-11-15 to 2026-12-23 the list gained 10 cases and changed 3 names; no other field changed.

**A cost that U14 did not count.** `refresh_project` downloads the whole list once for each project (checked with stubs: 5 projects, 5 downloads). A full pass makes 681 more requests than U14 says. A14 reads the list once in a run. (Corrected the same day by A14: one download is three requests, so it was 2,043 more.)

**Proposed:**

1. **A18:** a failed 168 poll is recorded in `cycle_log.jsonl` and shown on the status page, and the cycle goes on. `post_ingest_check.py` then uses the last good snapshot, as it can today. A failed poll of the gazette page still stops the cycle.
   It modifies `pdf-cycle-coordinator`. Amended 2026-12-24 (the user's word): before an ingest the cycle asks the city host about a known case, and without an answer the gazette waits for the next run.
2. **A19:** the poll leaves the cycle. Before that, the coverage report and the second id source read the 12 district pages. They ask the city themselves, as `find_new_cases.py` does; they never read `pending/`, because the two lanes fail
   independently (O-D4). First count, over the four weeks, how often the list has a case before the pages (`11512012` was one). The row recovery keeps its one live read of the list for the 核定公告 date. The old snapshots stay in the archive.

**Alternative rejected.** To end the poll now: the pending lane has had no scheduled run yet, and two readers still need the snapshot or the list.

### Automation items A1–A19

The Status and Notes cells of the two tables below are dated history. The state of each item is
in the status register of `optimization.md` (added 2026-12-14).

| Item | Subject | Priority | Form | Depends on | Status |
|---|---|---|---|---|---|
| A9 | U10 — the sweep publishes its rebuilt payload through `publish_emission.py --sweep-triggered`; the interim hand commit closes the window tonight | **P1** | OpenSpec change | A4, A5, A8 | **implemented, archived and `--publish` added to the Windows task 2026-11-29; the first unattended night (2026-11-30) was quiet; the publish path ran on real nights on 2026-12-04 and 2026-12-10 (`publish: published`, one project each, commits `f0c10b0` and `0642958`; checked 2026-12-13: `origin/main` level, `check_deploy.py` all 12 fresh)** |
| A10 | U11 — the cycle status page shows the newest sweep records, so a failed sweep publication is visible on the page | **P2** | OpenSpec change | A9 | **implemented and validated 2026-11-29 (openspec `a10-cycle-status-sweep-record`; validation on the real sweep record and two drills); task 5.3 observed 2026-11-30 (the 04:00 page shows the 00:30 row `no_candidates`, `publish: skipped`); archived 2026-11-30 as `2026-11-30-a10-cycle-status-sweep-record` (`d3b1f2d`)** |
| A11 | U12 — replace the exact live counts with a differential check, invariants and a frozen fixture, and add an explained-diff guard to the sweep publisher | **P1** | tests: fix only; publisher guard: OpenSpec change (ADDED only), after U-D12 | A9 | **U-D12 decided 2026-11-29. OpenSpec `a11-live-payload-validation`: implemented and committed 2026-11-29: the test layers (114 tests pass on payloads before and after the 23 links and before and after the 2026-11-19 gazette) and the guard (validated on the real 23-link event and four mutations; full suite 1,955 passed, 1 skipped, 4 xfailed). **Task 5.5 observed 2026-12-13:** the guard ran on a live diff on 2026-12-04 and 2026-12-10 and named no violation (each night: one project gained `links.twur`, `links.milestones_national` and `national_badges`; `publish: published`). 41/41 tasks; archived 2026-12-13 as `2026-12-13-a11-live-payload-validation` (1 requirement added to `sweep-payload-publication`)** |

| Step | Item | Priority | Form | Depends on | Notes |
|---|---|---|---|---|---|
| A1 | U3 — refresh takes the single-writer lock over `data` | **P1** | **fix only** | — | existing safety contract; test `LockHeld` before the first write. **Done 2026-11-22; committed as `efc5c32`.** See "A1 to A3 result". |
| A2 | U3 — offline candidate-only fast path | **P1** | **fix only** | A1 | no candidates means no network and no rebuild. **Done 2026-11-22; committed as `efc5c32`.** |
| A3 | U3/U4 — structured poll adapter and failure logs | **P1** | **fix only** | — | no change to acquisition or refusal semantics. **Done 2026-11-22; committed as `28e146a`.** |
| A4 | U1/U3/U4/U6 — deterministic PDF-cycle coordinator | **P1** | **OpenSpec change** | A1–A3 | amend `gazette-cadence`; hash idempotency and failure drills required. **Implemented 2026-11-23** (openspec `a4-pdf-cycle-coordinator`: coordinator `c09eabe`, status page `cb8e6b2`, publisher `fd2a0b5` and `095bd73`; scheduler edited the same day). The first scheduled runs ran on 2026-11-24 and were quiet: the cycle at 04:00 read `nothing_new` (exit 0), the sweep at 00:30 read `no_candidates` (exit 0); nothing was written outside the records (task 7.5, first half). The first new gazette (2026-11-19) arrived on 2026-11-25: the cycle stopped by design with exit 6 `dirty_tree` — the uncommitted code it named was the 6.24 change itself, committed as `070bed0` that morning — and the gazette waited for the next scheduled run. It was then hand-started the same afternoon (7.5b, observed 2026-11-25): the cycle finished, published `3ed2f53` and pushed it. **Archived 2026-11-25** as `2026-11-25-a4-pdf-cycle-coordinator` (`dc98636`). |
| A5 | U5 — report ownership and publication mode | **P1** | **OpenSpec change** | A4; explicit user decision for automatic publication | start with generate-and-stop; one writer for `release-diff.html`. **Shrinks 2026-11-23:** the cycle publishes the four generated pages, so A5 now covers only committing and pushing the emission. **Decided 2026-11-23:** the cycle will commit and push the emission to `main` by itself after every gate passed (U-D2 reversed for the emission). A5 opens as a new change after A4 is archived, on the user's word. **Opened 2026-11-25** as `a5-cycle-emission-publication`, and implemented the same day: see "A5 implementation". **Task 4.2 observed 2026-12-07** (the 04:00 cycle ingested the 2026-11-25 gazette, committed and pushed the emission `8a547f9` and the pages `525ff84`; `check_deploy.py` all 12 fresh); 25/25 tasks; **archived 2026-12-13** as `2026-12-13-a5-cycle-emission-publication` (4 requirements modified in `pdf-cycle-coordinator` and `post-ingest-verification`). |
| A6 | U7 — independent city-only cadence | **P2** | **OpenSpec change** | A4; separate cadence decision | not triggered by a 168 hash alone |
| A7 | U8 — optional read-only diagnostic agent | **P3** | **OpenSpec change** | A4–A6 and measured triage need | never in the normal ingest or publication path |
| A8 | U9 — the nightly sweep takes the lock, releases it before its rebuild, skips a rebuild with no update, reports a failed rebuild | **P1** | **fix only** | — | **started at the user's word 2026-11-22; written, tests green, committed as `2e37855` and pushed to `main`.** It landed before the 2026-11-28 limit. It does not widen A1. See "A8 result" in U9. |
| A13 | U13 — a scheduled job waits for a held lock; honest sweep warning; limit by duration; the seven scripts without a lock | **P1** | **OpenSpec change** `sweep-waits-for-its-turn` | U-D13 | step 8a |
| A14 | U14 — the last-asked record, the repair of `refresh_whole_corpus.py`, and the second reading of held permits | **P2** | **OpenSpec change** `last-asked-record` | A13 | step 8b |
| A15 | U14 — one full city refresh by a person | **P2** | measurement, then data entry | A14 | step 8c; it is the measurement that A6 waits for |
| A16 | U14 — the sweep reads linked national pages again | **P3** | **OpenSpec change** | A13, A14, A6 | step 8d; it needs the publication mode of A6 |
| A17 | `docs/etl_process.html` describes every scheduled job, as `docs/pipeline/etl_process.md` does | **P3** | **fix only** | — | step 8e; the ETL document rule in `optimization.md` keeps the two level after it |
| A18 | U15 — a failed 168 poll is recorded and does not stop the cycle | **P1** | **OpenSpec change** `poll-168-not-fatal` | — | step 8f |
| A19 | U15 — the daily 168 poll ends; the coverage report and the second id source read the district pages | **P3** | **OpenSpec change** | A18, A14, four weeks of good runs of `pending-daily-run` | step 8g |

A1–A3 can land independently without opening a periodic ingest change. They do not authorize
A4. A4 without A5 can generate and verify but cannot publish. A5 decides who may commit and
push. A6 and A7 are separate expansions, not hidden parts of the PDF-cycle implementation.

*Replaced on 2026-12-14: see the status register. `efc5c32` and `28e146a` are on `origin/main`
(checked 2026-12-13), and `urtpe-poll` is disabled since 2026-11-23, so it did not run on
2026-11-29.*

**A1 to A3 result (2026-11-22; A1 and A2 in `efc5c32`, A3 in `28e146a`; not pushed).** The user said "proceed A1~A3 fix".

- **A1.** `scripts/refresh_awaiting_caches.py` takes `SingleWriterLock` over the parent of the
  cache directory (`data/` for the default). On `LockHeld` it exits 5 and writes nothing. It
  releases the lock in `finally`, also when a refresh raises. `--dry-run` writes nothing and
  takes no lock. Checked on the real tree: a run against a lock held by another process
  exited 5 and left no lock file.
- **A2.** The script selects the candidates first, offline, with no lock. A run with no
  candidate takes no lock and exits 0. Otherwise it takes the lock and selects again, because
  another writer may have changed the cache in between. "No candidate, no network" already held
  before A2. What is new is the order, the missing lock on a no-op run, and the second
  selection. The script still has no rebuild step, so there was none to skip.
- **A3.** `poll_gazette.py --json` prints the status, the gazette id, the SHA-256, the archived
  path and `verified`, which comes from `assert_matches_entry`. `verified` is `null` when there
  is no gazette to check, and `false` with a reason when the file no longer matches the index.
  `Poller.record_failure()` records an exception that `poll()` does not catch. Before, such an
  exception escaped as a traceback with no row in `poll_log.jsonl`. `poll_p168.py --json` now
  has a `status` word (`first_seen`, `changed`, `unchanged`, `failed`) and keeps its old keys. A
  failed check prints a `failed` object, appends a `failed` row to `p168_log.jsonl`, and keeps
  `p168_state.json`. The default text output and the exit codes did not change; a golden test
  pins the gazette text.
- **Tests.** `tests/test_refresh_awaiting_lock.py` (10 cases) and `tests/test_poll_adapter.py`
  (20 cases), written before the code. Before the fix, 3 of the 10 and 15 of the 20 failed. Of
  those 15, 8 failed on a missing interface (`--json`, `record_failure`) and 7 on behaviour.
  The rest pin behaviour that already held.
- **Not measured.** No real gazette download ran with the new code: a live `--dry-run --json`
  of both pollers worked and wrote nothing. `refresh_whole_corpus.py` took no lock when A1 to A3 were written; see the last bullet. No
  coordinator reads these results yet (A4).
- **The task runs the working tree.** `urtpe-poll` starts both pollers from the working tree
  on 2026-11-29 at 05:10. Whatever the tree holds then is what runs.
- **Whole-corpus refresh lock (2026-11-23).** `scripts/refresh_whole_corpus.py` took no lock,
  although its docstring and design D1 of the archived change `refresh-whole-corpus` say each
  slice does. It now takes `SingleWriterLock` over `data/` once per slice and gives it back
  after the slice and its checkpoint, so the sweep or a rebuild can run in the gaps. On
  `LockHeld` it exits 5, and the checkpoint keeps the finished slices. `--dry-run` and a run
  with no slice left take no lock. 11 tests in `tests/test_refresh_whole_corpus_lock.py`; 7
  failed before the change, on behaviour. The U3 row above, written on 2026-11-22, lists this
  script as not taking the lock. That was true then. The script stays unscheduled (U-D9).

### Automation decisions

U-D1 to U-D12 are in the "Decisions to make" table of `optimization.md`. Their state is in the
status register there.

**If Part III goes ahead.** The district tables add a second lane to this cycle. See O9. Part I
stays correct for the approved lane and is not rewritten.

### Step 8q — parcels joined with 及 (the register text until 2026-12-29)

**The cause:** `_parse_land` (`urtpe/cleanse.py`) reads `516、543、546 及 546-1地號等4筆` as 516 and 543. With 、 in place of 及 it reads all four. **Measured offline on 2026-12-29** (payload of the 2026-12-17 gazette): 84 of 1,457 approvals in 34 projects; in 80 of the 84 the declared count fits when the two parcels are added; 49 parcels in 26 projects are in no approval of their project. The PDF holds the parcels, so this is a fault of the reader and not a cut cell. **What it costs:** two applications (`09710091`, `09712101`) name 546, which 學府516 does not own without this repair (their count keeps them outside in any case, see O15). No published application names one of the 49 parcels as its first one. The effect on the links and the permits is not measured

**The repair** (built 2026-12-29; the state is at the end of this section): (1) `_parse_land` reads 及 between two parcels as it reads 、; (2) tests with real cells, the one of 學府516 among them, and one where 及 stands before a second section (`及康寧段四小段11`), which must not change; (3) measure on a copy which links, searches and use permits change, because the parcel list decides them; (4) ingest the newest gazette again, because a rebuild with `--from-js` keeps the old parcel lists. Step 25 does not wait for it. *Corrected 2026-12-29:* its merge waits for step 25, because the check of the places needs the code of that step

*Measured again 2026-12-29 (session of 8c), offline and on copies, with a draft rule: 及 between two parcels reads as 、, and not inside parentheses.*

- **Corrected counts:** 85 approvals, 35 projects, 47 new parcels in 26 projects, in place of 84, 34 and 49. 編號 821 does not change (及 stands only in its closing note), and 921 and 1340 were not counted. The 49 could not be repeated.
- No approval loses a parcel, in all 15 archived gazettes. No family, `project_id`, anchor, link, date or permit changes. The flag 缺少地號清單 goes from 7 approvals. The placement of the 3,667 applications stays.
- With the code of 8n and the permit file of 2026-12-26, 8q changes no permit more. Repeat this after 8n is on `main`.
- An offline ingest with the new code ends with 0; the reconcile gate and the coverage guard pass. A rebuild without an ingest gives no difference.
- **Proven the same day** on the branch `parcels-joined-with-ji` (`6b64f0e`): the full suite passed on the present payload and on the payload of an offline ingest (3,774 each). That ingest changes 85 parcel lists and 7 flags, and nothing else. The merge alone changes no published file.
- **8q alone joins neither `09710091` nor `09712101` to 學府516.** Their counts (57 and 56) still refuse them; step 25 joins them, and both are among its 60. The places of the applications were compared with the count rule of `main`, so the check is repeated after step 25.
- *Added the same day:* the rule needed a second form. 及 in a parenthesis whose end was cut away gave a false parcel. The counts 85, 35 and 47 stay.

### Step 8r — two more faults of the same function

*Added 2026-12-29, found and measured by the session of 8c (offline, on copies, on top of 8q; its note is `docs/temp.8r-measurement-2026-12-29.md` in `urTPE-8c`). The cause of all: `_parse_land` takes the spaces out first.*

1. **A false number of five or more digits:** 21 approvals in 10 projects. *Corrected the same day:* only the 3 approvals of 長安140 have a lost separator (`163 164` is two parcels). In the other 18 the cell prints the start of the number twice: `298 298-1` is 298-1 and gives `298298-1`. Checked against the
   printed cells: 18 and 3. `573 -6` stays one parcel, and so do all 718 parcels with a space beside the hyphen.
2. **An unusual closing phrase takes the last parcel** (`383-3 號等26筆`, `916 地號等22土地`): 9 approvals in 7 projects get one parcel more, and one more approval loses a false flag.

**Effect:** no `project_id`, link, date, permit or place of an application changes, also with the 60 entries of step 25. On a trial tree with 8n, 25 and 8q, all 60 keep their notice.

**One ingest for 8q and 8r is possible, with one condition:** with 8r a rebuild of the present payload changes one project (公訓360). So the merge and the ingest stand in one sitting by day, and no scheduled run comes between them. The 58 related test files pass on a merged trial tree, on the present payload and on the one of the ingest. *Open:* the full suite.

### Step 8s — a stable key for the lines of the correction ledger

*Added 2026-12-30. The user asked the session of the identity ledger if the correction ledger can work with the UID, and wanted both answers on the board. Measured by that session. The session of O9 checked the code, the count of approvals without a land core and the two double keys on the payload of 2026-12-30. Built on the same day, see below.*

**The fault.** The spec `correction-ledger` names an approval by "land core and approval date". `default_key()` in `urtpe/ledger.py` uses the whole text of the 地號 cell. When that text changes, a line finds no row, and the ingest still ends with 0 (萬隆519 with 萬隆623, gazette of 2026-12-09). `unmatched-ledger-warning` shows it afterwards; it does not prevent it.

**The proposal.** Match by the land core of the 案名 and the printed date, before any correction. The identity ledger names an approval in the same way (`identity.approval`).

**Built 2026-12-30** on the user's word, as the OpenSpec change `stable-ledger-key`, and on `main` since the same evening. Two statements of the proposal were not complete:

- **The 15 lines do not hold the new key.** `match_land_core` holds the text of a cell, and no program can compute the land core of the 案名 from it (the cell of 犁和段一小段165 begins with parcel 102). So a tracked table, `urtpe/ledger_land_cores.json`, gives the 19 names that these lines need. The ledger file does not change, and a new line states the land core itself. *Decided by the user on 2026-12-30:* the table stays, and no superseding lines are appended for the old ones.
- **A field correction was set on every row that its key fits.** Only a merge confirmation asked for exactly one row. Now both do.

**Proof, on copies.** Each side of the 15 lines fits exactly one row in all nine payloads and in the gazette of 2026-12-23. The nightly ingest of that gazette with the code of `main` and of the branch gives 3,406 files with the same bytes. Without line 15, `main` makes two projects of 萬隆519 and 萬隆623 (682), and the branch keeps one (681). The release-diff report over all 14 archived gazettes is the same page.

**One difference, in the three gazettes of August 2026 only.** 景美501 stands there twice with the date 2005-03-18, because the city printed the second date wrong. The two lines for that date fit two rows and are not applied to these gazettes any more. Before, both rows got the stage 擬訂, also the row of the 變更. The two lines for the right second date matched no row there before, and match none now. No viewer and no page shows it.

**Measured 2026-12-30** on the nine payloads in Git from the gazettes of 2026-10-01 to 2026-12-23:

| | Cell text | Land core |
|---|---|---|
| Approvals whose name changed | 17 (7 in 2026-10-15, 10 in 2026-12-09) | 0 |
| The 15 lines of the ledger | the first line of 萬隆519 fails from 2026-12-09 on, and its successor would fail before | all match in all nine |

The raw PDFs do not show this fault: read alone, all 16 archived PDFs keep the cells of these lines. The text changes where the ingest completes a cut cell from another source.

**Limits.** Ten approvals have no land core and keep the cell text as their key. Two keys name two approvals each (民生134-6 of 2017-08-24, 逸仙294-4 of 2012-08-22); the cell key has the same two. A line whose key fits two rows is not applied and is named in the ledger outcome.

**Rejected: the UID as the key.** The UID is found through land core and date, so with the date it adds a dependency and no strength. Alone it cannot do it: the two approvals of 景美501 have one UID and need opposite stages.

**Order.** 8q and 8r change how the parcels of a cell are read, and not the key of the ledger, so 8s can come before or after them. The rule of 2026-12-30 was: not in the first ingest with the new key, because then a changed result has two possible causes. A trial of that evening separates them on copies (gazette of 2026-12-23): with the key and without 8q and 8r, 0 of 681 projects differ. So the user let 8q and 8r go to `main` on 2026-12-31, before the first new gazette. The archive of 8s still waits for that gazette.

### Step 8t — the ingest keeps a known unit together by its UID

*Added 2026-12-30, from the same question of the user. Decided on 2026-12-31: part 1 is built as a small change, and part 2 waits for a second case.*

**Part 1, only to see it.** `identity.compare().spread` (one UID on two projects) says that a known unit was split, and since step 28 `uid_note` writes it into the reason of a publication. The status page can show it after each ingest. Since step 28 it shows the note already after a good run of 03:00, because `publish_reason` stands there. So part 1 gives the news one to two hours earlier, and also when the applications lane fails. The function is on `main`, so the code does not need step 22; 8s first, because it removes the known cause of a split.

**Part 2, the join itself.** It needs a decision of the user of its own, because the identity ledger is a label today and would become an input of the ingest. The change must settle:

1. It runs after the value corrections and uses the UIDs of approvals only, never a waiting UID of step 22.
2. It uses the path of `confirmed_pairs`, so that the reconcile gate and the coverage gate can explain it.
3. The release-diff report applies the same joins. Otherwise its count chain does not agree with the payload.
4. What happens when the two ledgers disagree, and how a wrong join is undone.
5. What an unreadable identity ledger does to an ingest. Today it cannot stop one.
6. The loop: a wrong merge gives a wrong draft of a UID, and the ingest then enforces it.

**Limits.** It protects only approvals that have a UID. A new approval has none at 00:30, so a new split still needs a person and another ingest. The eight active `confirm_merge` lines have one UID on both sides. This shows that the identity ledger can hold these joins, and not that it can find them, because the UIDs were drafted from a payload that was joined already. These lines stay until part 2 is proven, and the six corrections of a value stay in the correction ledger in any case.

**Measured on 2026-12-31, on copies.** The 90 payloads in Git since 2026-10-05 hold 21 different groupings. One ingest split a unit that was together before: 萬隆519 / 萬隆623, from the gazette of 2026-12-09, ingested on 2026-12-16 and repaired on 2026-12-27. The 16 archived PDFs, read with the reader of today, have no split, with or without the correction ledger. The ledger of today names no project of the newest payload, so part 1 gives no false alarm there. Part 1 cannot see a new approval that stands alone by mistake, because it has no UID.

**The six answers for part 2, as advice.** The strongest reason to wait is number 6: the ledger would change from a label to an input, and all 681 units would become a rule at once.

| # | Question | Advice | Risk | The user decides |
|---|---|---|---|---|
| 1 | When does it run, and with which UIDs? | After the value corrections, before the merge. Only UIDs of approvals. All rows with one UID are joined, also when two rows share a key (2 keys today) | An approval without a UID gets no protection | nothing |
| 2 | Which path? | `confirmed_pairs` of `merge()`, with the source of each pair (`ledger` or `uid`). Print and record each pair that the score alone would not join | The reconcile gate does not explain a join: it blocks only on a total change of all project ids. The record must do it | nothing |
| 3 | The release-diff report | The same function makes the joins in `merge_rows()`. The report names their number | The report joins 懷生249 in the three gazettes of August, so old counts go down by 1 | if old counts may change |
| 4 | The two ledgers disagree; undo | Nothing is chosen. A `confirm_merge` over two UIDs joins, and the page names the conflict. Undo = a `split` entry in the identity ledger, then a new ingest | A `split` takes away the UID join only. Rows that the score or a `confirm_merge` joins stay together | if a `confirm_merge` stays stronger than two UIDs (advice: yes) |
| 5 | An unreadable identity ledger | It stops the ingest before the PDF is read, as exit 8 does for the correction ledger. A missing file stops it too | One bad line of a label file can stop a gazette | **the main question:** stop, or go on without the joins (advice: stop, because a silent split is worse) |
| 6 | The loop: a wrong merge becomes a UID, and then a rule | An entry with evidence `land_core` states only that the name fits. So a draft must not include a project that is new or changed by a UID join, before a person has looked at it | Today a better merge rule repairs a wrong family by itself. With part 2 the UID would keep it wrong | if every UID joins, or only the ones that a person checked |

### Step 8u — section names in the permit files

*Added 2026-12-30, found and measured by the session of O8 (offline, on the held files and on the licence files of that day). Proposed; nothing is open or built.*

**The fault.** `_parse_land_no` (`urtpe/permit_sources.py`) keeps the section as the file writes it, and `match_project_permits` compares the text letter by letter. Two sections have another text there:

| The gazette | The files of data.taipei | Projects | What it costs today |
|---|---|---:|---|
| 信義區犁和段一, 二, 三小段 | 犂和段 (17 use permits, and one licence of step 8v) | 5 | 犁和段三小段302 has 使照 2023-12-20 and no number (`112使字第0183號` of the same day) |
| 萬華區崇仁新村青年段一小段 | 青年段一小段 | 1 | 711-3 has 使照 2008-01-03 and no number (`097使字第0005號` of the same day) |

**The approach (a small OpenSpec change):** `犂` reads as `犁`, and a section fits without its leading place name (the rule of `_section_variants`). It is a change and not a fix, because the requirement "The building-authority permit record witnesses the 使照 date" states the key (district, section, full parcel number); step 5p, of the same kind, was a change too. Tests with the real texts. Then measure on a copy: exactly these two projects may change.

**Three more of the 282 sections of the payload stand in none of the four files:** 中正區河堤五小段, 信義區吳興一小段 and 大同區南海段二小段. Their cause was not looked at.
*Looked at on 2026-12-30 (use-permit files):* the files write 河堤段五小段 and 吳興段一小段. 河堤399 has its number already, because its older rows print 河堤段五小段, and 吳興330 has no use permit yet. 大同區南海段二小段 is one row of
南海段二小段41-4 under a wrong district in the gazette; its other row says 中正區. So no project misses a number today for one of the three. `permit-section-names` does not cover the additional 段: that is a question to the user.

**Built on 2026-12-30** (branch `permit-section-names`, not merged): the two rules above, and exactly the two projects change.

**Order.** After 8n, because both change `urtpe/permit_sources.py`. Before 8v, which needs the same names. It changes the payload, so the merge and a rebuild stand in one sitting.

### Step 8v — the numbers of the building licences

*Added 2026-12-30, from the user's third point on the page of step 29. Measured by the session of O8 on the user's word, on copies. On `main` since 2026-12-31. The decision about the page is O-D23.*

**The question.** Below 建照核發日期 the graph shows 「案10610301·編號699」: the case that states the date, and the row of its approval in the gazette. The row number changes with each gazette (684, 690, 697, 699 and 701 for this one approval since 2026-11-04). The user wants the licence number there.

**The source:** 臺北市歷年建造執照摘要 (`2d9396af-863b-496a-9893-0d2f2a8d8b71`, 91 MB, 9,043 licences of 90 to 114) and 臺北市115年度建造執照摘要 (`43624c8e-c768-4b3c-93c4-595f5af7a9cb`, 2.6 MB, 141 licences, the last of 2026-11-27). They have the form of the use-permit files. The name of the applicant is masked by the city.

**Measured 2026-12-30** on the payload of the gazette of 2026-12-23 (681 projects, 537 with 建照核發日期):

| How the number is found | Projects |
|---|---:|
| through 原核發執照 of the use permit that the project holds | 332 |
| no use permit: a licence on a parcel of the project with the same date | 200 |
| after 8u (two through their use permit, 犁和段二小段261-4 through the licence itself) | 3 |
| only with a rule for a lost letter: the licence files write `？和段` in 21 licences (犁和段一小段102, 犁和段三小段89) | 2 |

- **The date** is the same as at the 審議平台 in 517 and differs in 20: by at most 7 days in 6, by 8 to 60 days in 11, by more in 3. 木柵623 has a licence of 2022-02-17, and the 審議平台 says 2024-11-08.
- **The second way was tested on the 332 known numbers:** it finds a licence for 317, and exactly the known one for 308. The other nine have more than one licence on the site. So the page must be able to show two numbers, and the design must say how a second building is recognised.
- **Eight projects** have a licence of 2026 on their parcels and no date at the 審議平台: 榮星347, 永昌446-1, 三玉482, 蘭雅571, 仁愛654, 通化202, 敦化693, 敦化709-1.

**The approach (OpenSpec change):** the renewal of step 8n also covers the two licence files; the choice of a licence follows the rules of the use permit (after the first approval, 新建, never one that another project holds more of); the payload gets one new field for each project, with number, issue date and source; the page of step 29 reads it.

**To settle in the design:** `？和段`: the letter is absent in the file, and an absent value is never repaired by inference, so the number may show only when the district, each parcel and the date all agree, or not at all; a licence that was cancelled or replaced; more than one licence; the time that 91 MB costs in the gazette night; the place of the new field in the lists of the sweep and of step 8.

**Not used:** the image search of the building authority (`img2.gov.taipei`). The two files answer the question, and its scans show private addresses.

*Built 2026-12-31 (`building-licence-numbers`).* The rule is not the one of the table above: the date of the 審議平台 is not used, because in six projects it is the day of the second building. A project gets a licence when its use permit names it, or when it holds at least half of the parcels of a 新建 licence that is not older than the first approval. `？和段` in 信義區 reads as 犁和段 (the user, 2026-12-30). A project gets all its licences. A replaced one stands in `replaces` of the later one.

### Step 8z — use permits through the building licence

*Added 2026-12-31, from the user's word on the graph: show 「執照尚未上傳」 where the city has a date and 建管處 has no number. Proposed.*

16 projects have a 使照核發日期 and no use permit in the payload. The text would be false for all of them. Each permit stands in the held files, with the day of the city, and its `原核發執照` is the building licence that
`links.licences` holds already: 中山812, 吉林705, 德惠573, 榮星306, 長安63, 南海687, 福和165, 虎林629, 東湖245, 石潭479, 立農566, 百齡354, 陽明771, 圓環385, 市府858 and 大安184. The match of the use permits compares parcels and missed them; the reason is below.

*Added 2027-01-01.* The reason: after 權利變換 the plots of a unit get one new number. The permit states it, and the gazette and the licence state the old ones (吉林705: parcel 923). Change `use-permit-through-the-licence` takes the one permit that names a licence of the unit. In a rehearsal with no network, 17 units gain a number: the 16, each on the day of the city, and 學府段一小段281, which the city does not date yet. One flag changes (榮星306). The units with several permits wait for a second part.

*Added 2027-01-01, later.* The change is on `main` (`6a3ccfd`). The live rebuild equals the rehearsal, project by project, and the publisher pushed it (`afe46fa`).

The same search over all projects gives more:

- **Several buildings.** 13 projects have two or three permits through their licences, and the page shows one or none. 敦化363-1 has 114使字第0058號 (2025-04-29) and 114使字第0062號 (2025-05-06).
- **Only candidates.** 奇岩13, 南港566 and 萬隆463 show no number, because the match could not choose. The licences and the city's day decide the first two; 萬隆463 has three permits.
- **Another building.** 懷生931 shows 104使字第8588號 of 2015-05-22. The city states 2016-05-17, and 105使字第0086號 has that day.

*Added 2027-01-01, part 2.* Change `several-use-permits` (on `main` and public since 2027-01-01, `67b9a89`). Each own use permit shows. In an offline rehearsal 15 projects change content and 2 flag texts change (懷生931, 奇岩13). Decided 2027-01-01: a unit is complete only when each of its licences has a use permit (木柵623 then reads 施工中, 圓環103-2 stays). The unit dates and the dates of each building on the graph are a change of their own.

**Open for the plan:**福和165 lost a permit of its neighbour on purpose (step 8m), so the rule must not bring it back. `select_permit_witness()` gives one permit, and the page and the dashboard read `permit_no`; a list needs a new field.
