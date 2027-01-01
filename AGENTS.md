# AGENTS.md — urTPE

Turns the Taipei City urban-renewal approved-cases gazette (核定案件一覽表) into a
merged, per-project history graph plus a static viewer. Python, pymupdf, no web server.

## Commands (verified on this machine)

```powershell
python -m pytest                      # 5004 collected, ~8-20min (the cycle's step `tests` has 30), fully offline
python -m pytest tests/test_merge.py  # one file
python -m pytest tests/test_merge.py::test_name -q
python -m urtpe.cli source.pdf -o data --viewer viewer --links --recover-truncated
python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer --links
python scripts/post_ingest_check.py   # verify, repair via existing commands, update docs/reports
python scripts/sync_etl_process.py --check
python scripts/sync_domain_model.py --check
python scripts/check_board.py --check # the optimization board: Order table against the register; never a pytest case
```

- Use the **system** interpreter (`C:\Python314\python.exe`, pytest 9.0.1, pymupdf 1.28.2).
  `.venv/` exists but contains only pip — activating it leaves you unable to run tests.
- The count in that first line goes stale whenever tests change. Refresh it with
  `python -m pytest --collect-only -q | Select-Object -Last 1`. It reports **5004 collected**;
  the full run reports **4998 passed, 1 skipped, 2 xfailed** — the skip is deliberate, at
  `tests/test_idempotent_flags.py:117`, because the node payload builder is not exposed and
  the graph test below it covers the behaviour. The 2 xfails are strict and named: the
  offer step refuses the anchor-parcel drifted cases of 華中247 and 吳興163-2
  (`tests/test_membership_verdict.py`), a decided exception (S3-1, 2026-12-23); each
  starts failing the run the day the step accepts them. With no CI, an unnamed skip reads as
  a silently disabled guard.
- **No test reaches the network** (since 2026-12-23, `tests/offline/offline_guard.py`). Answers recorded
  in `tests/fixtures/network_answers.json` are replayed; any other request, also one of a child
  process, is refused and fails the test that made it, by name. Record the answers of a new test with
  `URTPE_RECORD_ANSWERS=tests/fixtures/network_answers.json python -m pytest tests/test_new.py`.
  Before that, 33 tests asked the city's site on every run and a stall of it could stop an ingest.
- **No `pyproject.toml`, no `requirements.txt`, no CI, no lint/typecheck config, no
  pre-commit.** There is nothing to install from or to satisfy; deps are ambient. Don't
  invent a build step or a `make test`.

## Entry point and exit codes

`urtpe/cli.py:main` is the only entrypoint. Exit codes are a contract:

| Code | Meaning | State on disk |
| --- | --- | --- |
| 0 | success | written |
| 2 | reconcile-block: unexplained changes found, `--allow-reconcile-block` not given | the change set written in `change_sets/`; the archive index and the **emission not written** |
| 3 | `TableStructureError` — reader refused the document | **nothing written** |
| 4 | `TripwireFailure` (incl. the census gate) — not provably complete | **nothing written** |
| 5 | `LockHeld` — another run owns this output tree | **nothing written** |
| 8 | `UnreadableLedgerError` — a line of the correction ledger cannot be read; the message names it (6 and 7 are codes of `run_cycle.py`) | **nothing written** |
| 1 | anything else: "no records parsed", an unhandled exception | **not a contract** — diagnose before retrying |

A non-zero exit is a refusal, not a flake. Don't retry past it, don't pass a flag to get
around it. `--allow-reconcile-block` is marked 危險 and `--no-archive` 不建議 in the
help text for a reason.

## Traps

- **Single-writer lock.** `urtpe/lock.py` writes `.pipeline.lock` into the output dir and
  serialises writers, after the 2026-08-24 incident where four concurrent runs each
  treated a half-populated cache as authoritative and 47 project caches were wiped. One
  run per output tree. A new tool that writes the cache takes it with `run_exclusive(cache.parent, work)`. Stale after 6h or a dead PID. Before deleting a lock, check the
  PID is actually gone. `release()` tries for two seconds, because Windows refuses to delete a file that a reader has open (2026-12-30); a file that stays is named with `[WARN]`.
- **`data/` is only half-ignored, and the tracked half is huge.** `.gitignore` has
  `data/*`, but `projects.json` (11.7 MB), `raw.tsv`, `clean.tsv`, `merged.tsv` and
  `review_report.txt` are already tracked, so the rule does not apply to them — gitignore
  never affects tracked paths. Any pipeline run rewrites all of them **plus**
  `viewer/projects.data.js` (8.5 MB): expect a ~23 MB diff from a run you only meant to
  use for checking. Stage deliberately.
- **`viewer/projects.data.js` is both input and output.** `--from-js` loads it and the
  CLI rewrites it, so a bad emission round-trips and propagates. Treat it as state, not
  scratch. What the link step derives from the cache, it must **assign** on every run (`rebuild-renews-cached-values`): the
  loader restores each optional field, so `if not member.implementation` kept the old figures of 62 approvals for days. A result whose `error` is set is no answer and takes nothing away.
- **Live state lives outside the repo** at `D:\project\urtpe-gazettes\` (gazette archive +
  `index.jsonl` + `corrections.jsonl` + `poll_state.json` + `poll_log.jsonl` +
  `change_sets/`), shared by every process that imports `urtpe`.
  Override with `URTPE_ARCHIVE_ROOT` / `URTPE_LEDGER` (or `--archive-root` / `--ledger`).
  `tests/conftest.py` repoints both into a session temp dir precisely because fixture PDFs
  carry a real gazette's 統計至 date and would otherwise overwrite real archive members.
  `change_sets/` is keyed by *publication*, not by run: a re-ingestion overwrites one
  publication's conclusion instead of accumulating competing records.
- **`data/.link_cache/` is the durable middle layer**, not a cache you may clear: per-project
  `result.json`, `view.html`, `portal_index.json` (only the ~110 newest entries — the crawl
  is WAF-capped, so older identities are reachable *only* via this dir), and
  `no_match_ledger.json` (14-day TTL). A project's `parcel_search.json` records which of its
  other parcels the city answered and when (`refresh-searches-every-parcel`); it is not in
  `result.json` because that file's mtime means "when the cases were last read". Losing it
  costs searches, never a case. Its `last_answered.json` says when each source last answered every request for it
  (`urtpe/answers.py`, `last-asked-record`). A new job that asks a portal for a whole project must write it, inside
  `links.listening(...)`; `tests/test_last_answered.py` names every asker. Never read a file time as that proof. `foreign_cases` in `result.json` names the cases that left a
  project because another project owns them (`remove-foreign-cases`), or because their name stands in another
  section (`guard-compares-section`; `owner` is then empty); without it the parcel search
  of 大龍265-7 adds six neighbour cases again. `view_rejected` names the cases that the ownership check refused. **A case that left keeps no data** (`rejected-case-leaves-every-layer`, step 8y): 大安557
  showed the site of 吉林603, because a refresh had read the figures of a rejected case. No refresh asks about such a case (`links.cases_that_left()`), a new source of case ids must skip it too, and
  `remove_foreign_cases()` removes old leftovers. Only the name stays, in `case_case_names`, for a later lift. A value of a foreign case in the payload is a warning (`emission.foreign_values()`) and never a stop. A parcel number names a place only together with its section: the
  city's answer for 文林段四小段176 holds 振興段四小段176 too. The search guard and the removal compare with the same list,
  `links.section_forms()`, and a new caller of `remove_foreign_cases` must give `search_keys`. `case_schedules` holds the word of the city's header
  (`links.schedule_from_top`): a finished case reads 已完工 or 完成成果備查, no refresh reads its permit data again, and the graph writes `[已完工]` for both (`finished-case-status`; `scripts/correct_finished_statuses.py`
  corrects held statuses offline, by hand). `new_cases.json` there holds the runs, the review list
  and the search order of `find_new_cases.py`; losing it costs an order and the first-seen days.
  The CLI and the sweep scripts both write into it;
  whoever runs second must respect the single-writer rule. The `data/.link_cache_backup_*`
  directories (29 on 2026-12-23, plus one `.link_cache_wip_*`) are the state before a past
  incident or a hand-started cache change — do not delete them casually.
- **The manual-correction ledger applies on every PDF ingest.** `--ledger`
  (default `urtpe-gazettes/corrections.jsonl`, `URTPE_LEDGER` override,
  `urtpe/ledger.py`, the `correction-ledger` spec) holds its first entries
  since 2026-11-05 (`confirm_merge` + `land_count` for 吉林676, D5). An
  ingest without the flag still applies it; an explicit empty string opts
  out. `--from-js` keeps families as emitted and never re-merges. An entry
  finds its approval by the land core of the 案名 and the printed date, and only when exactly
  one row fits (`stable-ledger-key`). Write that land core in a new entry. The 15 entries before 2026-12-30 hold
  the text of a 地號 cell, and `urtpe/ledger_land_cores.json` names their land cores; never compute one from a cell. A cell
  text that is not in that list is matched as a cell, and is lost when the text changes (萬隆519 with 萬隆623,
  2026-12-16 to 2026-12-27). The ingest still ends with 0. Each PDF ingest writes the outcome to the git-ignored
  `data/ledger_outcome.json` (`ledger.outcome_document`, `unmatched-ledger-warning`),
  and the status page names each entry that was not applied. A run without a PDF
  must never write or empty it, and `CorrectionLedger.apply` must not write it
  either: the release-diff report applies the ledger to every old gazette. No file
  means "no record", and never "every entry matched".
  **A line that cannot be read stops every reader** (`stop-on-unreadable-ledger-line`): the ingest ends with 8 before it
  reads the PDF, the release-diff report writes nothing, and the status page names the line each time it is written. Repair
  the line itself, by hand: an appended entry cannot supersede a line that nobody can read. Then `run_cycle.py --resume`.
  Never use `--ledger ""` to get past it. A new reader calls `entries()`, or `read_ledger()` when it shows the faults.
- **`data/patched_values.json` holds the value that the gazette gave for each patched field** (`urtpe/patched_values.py`, `patched-value-sidecar`, board
  item O11 part 1): a cut 地號 cell that the reader completes from another gazette, the API recovery, an `auto_fixes` note, a field correction of the ledger. The key is the land core of the 案名 and the approval date **as the
  payload shows them** (`identity.approval`), so 德惠813-1 stands under the corrected 2018-05-10 and not under the printed 2017-05-10 of its ledger entry. It is git-ignored, and only a PDF
  ingest writes it: `--from-js` reads no PDF and must never write or empty it. It belongs to the payload with the same `generated_at`. No file means "not recorded", and never "nothing was patched". A new
  cleansing rule records its change with `patched(...)` beside its note in `auto_fixes`, and any other step that changes a value puts a `Patch` on the record (`urtpe/models.py`). `raw.tsv` holds the cell *after* a completion or a recovery, so it cannot prove an original of those two.
  **`viewer/patched_values.data.js` is the published part of it** (`patched-values-on-the-page`, board step 20b): the same PDF ingest writes it beside the payload (`patched_values.for_page`), and `publish_emission.py` commits it. It holds the 案名,
  the approval date, the field, the source, the old and the new value, and **no note**: the ledger notes are written for us, and the user chose marks without a reason (2026-12-29). `--from-js` never touches it. The page draws a 修正 mark from it (`readPatches` and `patchMark` in `viewer/app.js`), and draws none when the two
  `generated_at` differ, when two approvals fit an entry, or when the value on the page is not the last `new`. A value without a mark is not "as printed", and no text may say so. To make the file
  without an ingest, run `python scripts/write_patched_values_js.py` and commit it with `index.html`, which holds its version: an uncommitted one stops the next gazette (exit 6) and the sweep's publication.
- **`data/project_aliases.json` is tracked configuration, not derived data.** It migrates
  `.link_cache` directories across `project_id` churn and refuses ambiguous pairs;
  regenerate with `scripts/build_project_aliases.py`. A project can have more than one former name (萬隆623 has two since
  2026-12-27), and each is read (`every-former-name`); where only one can count, the last line of the file goes first.
- **`data/departure_causes.json` is a tracked, add-only snapshot of why families left the gazette.** The release-diff report shows each entry beside its 消失 family (未記錄 where none exists). `scripts/build_departure_causes.py` adds entries from the live uro.gov.taipei status table and 核定案 announcement list (~20 GETs, 2 s apart) and never rewrites one; a differing status is printed, not written. A family still printed in the later PDF gets no entry (a district correction or a publisher-truncated cell is a reading artefact, not a removal). The link cache is only a printed cross-check, never a source. It is in `GENERATOR_PATHS`, so an uncommitted snapshot stops the publisher (`openspec/changes/record-departure-causes`, log §46).

## Domain invariants

Violating any of these corrupts output silently rather than raising.

- **編號 is a coordinate, not an identity.** The list is newest-first, the city prepends
  new approvals and edits/ re-dates historical rows, so the shift is not even affine.
  Never key anything durable on it.
- **`project_id` is not stable either** — it is the slug of the latest approval's land
  core and churns (~11% of multi-record families have moved). Within one gazette use
  `recno`; across both portals use the land core
  `{district}{section}{first_parcel}地號等{count}筆`.
- **A 地號 cell fails in two unrelated ways; the distinction decides the response.**
  (a) The city sometimes prints the page number *inside* the last row's 地號 cell — that
  is the reader's fault, stripped only when the digits equal that page. (b) The city
  truncates long cells at the printed row height and never draws the remainder — that is
  the publisher's fault, the text is absent from the PDF. Do not "fix" (b). A cell is
  publisher-truncated iff its text ends in a tail pattern (`、，,` / digit / sub-parcel
  hyphen, the measured `…578、579-` of 編號 1005) **or** it lost its closing phrase while
  showing fewer parcels than its own 案名 declares; a cell whose closing phrase is present
  is never count-checked (48 rows per Gregorian gazette disagree with their 案名 and are
  complete as published). The counter does not strip spaces before tokenising —
  `163 164` is two parcels, `573 -6` one — and closing-phrase variants
  (`地號等22土地`, `地號等2筆(原17筆)土地`, chained `…土地)等 4 筆土地`) are stripped
  chunk-wise so their digits never count as parcels (check-declared-parcel-counts,
  2026-10-26; census in `openspec/changes/check-declared-parcel-counts/poc_findings.md`).
- **Never repair absent data by inference.** Truncated records are excluded and named,
  and the exclusion count is reported, so a short gazette never reads as a faithful copy.
- **Calendars:** ROC (115/8/27) through the 2026-08-27 gazette; Gregorian from the
  2026-09-24 gazette onward. (The boundary was once mislabelled 1151002 because the
  09-24 document was quarantined on release and missing from the archive; it was
  restored by `restore-2026-09-24-gazette` on 2026-10-31.) Both accepted per cell,
  normalised to ISO. `published_date` comes from the document's 統計至 line.
- **About half of the records (53% on 2026-12-31) are repeat stage approvals of the same unit.** Identity is found by
  similarity (`LINK_THRESHOLD = 0.7`, flag band 0.5–0.7), never by equality — parcel
  coverage changes (`13筆(原11筆)`) and renumbering (`689地號(原726地號)`) break exact keys.
- **Manual corrections go in the append-only ledger**, keyed on land core + approval date
  (never 編號), applied after cleansing and before merge. Dated one-off scripts that patch
  emitted output are obsolete by construction.
- **Gazette detection is by content hash, never by timestamp.** The city re-uploads a
  byte-identical PDF and only advances its mtime (measured 2026-10-05: page advertised
  資料更新 115-09-29 while the newest gazette held is 2026-09-24). A `Last-Modified` poller
  would report a new gazette every week for one already held. Hash, reusing the archive's
  existing SHA-256 rather than adding a second digest.
- **Acquisition is separate from ingestion.** `urtpe/poller.py` never ingests and never
  touches the emitted dataset; the single-writer lock serialises writers without deciding
  which writer is correct. Don't wire polling into ingestion. A third component, the
  PDF-cycle coordinator (`scripts/run_cycle.py`, logic in `urtpe/cycle.py`, openspec
  `a4-pdf-cycle-coordinator`), reads the *archive* and may start an ingest under the
  existing gates (U-D1, 2026-11-22). It starts one only for an archived gazette newer than
  the dataset that verifies against its archive entry and whose hash it has not recorded as
  finished or stopped. It never decides from a poller's `new_gazette` word (a hand-started
  poll consumes it), never holds the `data/` lock across its children (each child takes its
  own; a held lock stops the cycle with exit 5 recorded), never passes
  `--allow-reconcile-block` or `--no-archive`, stops at the first non-zero exit (**except the 168
  poll**: the list decides nothing about a gazette, so a failure goes into `poll_causes` of the record,
  the status page marks the row, and the cycle goes on with the last good snapshot; a failed *gazette*
  poll still stops it, after up to three tries of its own in 240 seconds; `poll-168-not-fatal`, `gazette-poll-retry`), refuses
  when its owned paths are dirty, waits (`city_unavailable`, exit 7, hash not marked) when `gis.uro.taipei` gives no answer about a
  known case just before an ingest, because the refresh after it needs that host (never make this question ask for the 168 list; a
  host that fails later still stops the hash), and runs git read-only (`git status`). Its own git use is
  read-only, but it runs two child commands after the hash is finished, emission first
  (`scripts/publish_emission.py`, then `scripts/publish_release_diff.py`): the cycle commits
  and pushes the emission itself (A5, `a5-cycle-emission-publication`, decided 2026-11-23,
  reversing U-D2 for the emission). A failure of either child is `publish_failed`, never
  `stopped`: the hash stays finished. `cycle_log.jsonl`
  and `cycle_state.json` live in the archive root; `cycle_status.html` there is a local,
  unpublished status page. It also reads, and never writes, the records of the weekly sweep
  (`data/.link_cache/sweep_runs.jsonl`, A10): a night with `publish: failed` or `rebuild_failed`
  shows as stopped, and so does a run that reached nothing (it asked nobody, or every search was an error); a second banner warns when no *good* sweep is newer than 8 days. A third section shows when each portal last answered, from each project's `last_answered.json` and never from a file time (a12, `last-asked-record`; no banner). It reads, and never writes, `pending/runs.jsonl` too (`pending-daily-run`): the runs of the pending lane, the age of its data, and a banner when no *good* run is newer than 36 hours. The same holds for `data/.link_cache/nightly_runs.jsonl` (`nightly-city-refresh`): the runs, the projects that wait for a person, a banner after 60 hours without a good run, and one for a project that the city was not asked about for more than 28 days. The sections follow the schedule; each run table holds 60 runs and shows 10 at a time (`weekly-sweep-paged-status`).
  **Schedule since 2026-12-24** (`docs/pipeline/etl_process.md` §1): `urtpe-cycle` daily 00:30 (2 h), `urtpe-pending` daily 03:00 (10 min), `urtpe-nightly-sweep` **Wednesday** 03:30 (up to 90 min of waiting, then 2 h of crawling; Windows limit 4 h). Each starts after the limit of the one before it; do not move one start alone. After a late computer start Windows runs them together, and the
  cycle goes first (`sweep-waits-for-its-turn`): with `--wait-minutes` the sweep waits for the lock of `data/` **and** for the lock that the cycle holds over the archive root, because the cycle leaves `data/` free between
  two steps. It only looks at the second one (`SingleWriterLock.holder()`); never take it from another job. `--max-minutes` limits the crawl from the moment it holds the lock: a `--deadline` that is already past means tomorrow.
  **The nightly city refresh** (`scripts/refresh_nightly.py`, next to the sweep in the layout below) has the task `urtpe-refresh` since 2026-12-31: 03:30 on the six other nights, first night 2027-01-01.
  Between the refresh and the rebuild the cycle looks for cases that no project holds
  (`scripts/find_new_cases.py --apply`, rules in `urtpe/new_cases.py`, `find-new-cases`): it joins a
  case only when its own header fits exactly one project and the city shows it as live, lists the
  unclear ones on the status page, and exits 0 when the city stalls (45 minutes at most). After that, and directly before the rebuild, it renews the files of the
  use permits and then those of the building licences (`scripts/renew_permit_files.py --apply`, and with `--files licences`; `permit-files-renewed`, `building-licence-numbers`): no failure of these two steps stops the cycle. Their results stand in
  `permit_files` and `licence_files` of the record. Resume a stopped hash with
  `python scripts/run_cycle.py --resume <sha256>`; `--dry-run` writes nothing.
- **The publisher serves one PDF link at a time and repoints it on every publication**, so
  the live link names "whatever is newest", not any particular gazette. A *version-specific*
  URL (`…/relfile/18558/10496/<uuid>.pdf`) names one document and stays a durable address
  for it — measured 2026-11-06: the URL that served the 2026-10-15 gazette still serves the
  2026-10-15 document, a different digest from the current one, while a fabricated path
  answers 404. The archive index therefore records `publisher_url` per entry, and a URL is
  accepted only when the document it serves hashes to a digest the archive already holds.
  A release with no recorded URL says so; it never borrows the live link, which serves a
  different gazette.

## Gates — understand before bypassing

- `urtpe/tripwire.py` — completeness gate (編號 contiguity, unparsed dates, pages that
  yielded no table). Deliberately evaluates **before** any artifact is written, because a
  check that runs after the damage is not a check.
- `urtpe/coverage.py` — coverage regression guard over the per-project caches. Raises on a
  flag dropping *and* on a total re-key: when every `project_id` changes, the before/after
  intersection is empty, so a naive diff reports success while all 709 caches are orphaned.
  That is the 2026-08-24 shape.
- If you believe a gate is wrong, fix its blind spot explicitly and add the test — don't
  reach for a bypass flag.

## Layout

- `urtpe/` — the pipeline. `links.py` (64 KB, both portal adapters) is the largest and
  most failure-prone surface; `extract.py` owns the ruled-table reader; `cli.py` wires it.
  `poller.py` / `changeset.py` / `ordering.py` handle gazette cadence and are deliberately
  decoupled from the emitted dataset. `cycle.py` is the coordinator's pure logic (state
  machine, step list, detection); `scripts/run_cycle.py` is its I/O adapter. Keep pure
  cleansing/merge/scoring logic separate from I/O adapters.
- `viewer/` — a static `file://` site. No dev server. After a change of a script or a style, run
  `python -m urtpe.viewer`: it writes their new `?v=` into `index.html` and `dashboard.html`, which are owned paths of
  the cycle. The payload has a `?v=` of its own. The render path is
  exercised by `node scripts\viewer_smoke.js` (a Node DOM-stub harness;
  runs by hand — it reaches no network and is not a pytest case, so
  nothing *automatically* checks it). It is also published to GitHub Pages at
  **`https://happypig.github.io/urTPE`** — the canonical address is recorded once in
  `viewer/deploy.json`, and that path is **case-sensitive**: `/urtPE/` is a different site
  that serves GitHub's "Page not found" document, which a browser will keep rendering over
  from cache, so a stale page reads as a working one. This cost a real investigation on
  2026-10-06. `tests/test_deploy_target.py` checks the capitalisation offline, by reading
  `deploy.json` and `git remote get-url origin` and comparing them;
  `python scripts\check_deploy.py` fetches each artifact and compares it byte-for-byte
  against the `HEAD` blob, reporting **fresh / stale / missing** separately. It reaches the
  network, so it is a command and not a pytest case.
- `viewer/applications.js` — applications beside approvals (`applications-in-the-viewer`, board item O8). **One gate, `hasApplications()`:** without `applications_observed_at` in the payload and without
  `window.APPLICATIONS`, the page is the same as before, pixel by pixel. The data comes from the daily file: `index.html` loads `applications.stamp.js?t=<hour>`, then `applications.data.js?v=<digest that the stamp names>`, with two inline scripts before `ui.js` (`tests/test_applications_switch.py`). A missing or damaged file leaves the page of the approvals. A new style for an old part goes behind `.with-applications`. A solid circle is a gazette row and nothing else;
  a word of approval from the city's page stands in 辦理情形記載「…」. The page uses the names of the city's pages: 事業計畫核定一覽表 (核定表) for the gazette, 更新審議辦理情形 for the district pages, 更新案件進度查詢 for the case platform. **Match an application by case number and 行政區**, never by the number or the name alone. `ui.js`, `applications.js` and `app.js` share one scope, so no name stands twice.
  **The block 「怎麼算的？」** (`pending-count-chain`, board step 19b; `countBlock()`) shows the way from the printed rows of the city to the numbers of the header. The lines above 申請案件 come from `counts` of the daily file, and every line below is counted from the rows that the list
  draws. `rows_printed` comes from the reading and `rows_repeated` is counted row by row: never compute one as the remainder of the others, because a lost row would then not show. A chain that does not add up is not drawn. A file without these counts is normal until the next `build`.
  **Below 建照核發日期 and 使照核發日期 stands the number of the licence, and nothing below 開工日期** (`withLicence()` in `app.js`, `licence-numbers-in-the-graph`, board step 38), and the case and its 編號 only in the tooltip. 「執照尚未上傳」 stands only below a date of the last 100 days: an older date without a number is a miss of our own match (board step 8z). A licence without a date of the city draws nothing, because the badge and the filter do not know it before step 35.
  **The uid of a project** (`project-uid-on-the-page`, board step 28) comes from the daily file: the detail shows it behind the title, a selection writes `#project=<project_id>&uid=<uid>`, and `#uid=<uid>` alone opens too. The uid decides, and the `project_id` is the fallback.
  The list can be older than the payload, so a uid counts only for a project of the payload. The search reads it only for a text that starts with `u-`: ten random digits hold a part of many case numbers.
  **One form for every row** (`one-form-for-every-row`, board step 29, with step 27): below the table stands one section for each case, and **each figure of a section belongs to the case that its title names**. The section of an approval reads the 現況
  case only: its dates from `case_milestones`, its plan from the current node, its rewards from `rewards_by_case` of that node, and never from `rewards` or `milestones_taipei` of the project, which hold data of cases under review. An application counts
  for a section only when it is open (one of the two city pages says under review) and newer than the approvals: the first seven digits of its number are the same or higher, or its application date is later. The newest of them has the section, which names the others by number. The last digit is no order. The one exception is a
  split unit (逸仙151 and three more), where each column names its case and the date of its approval, also of an older row. The payload carries `rewards_by_case` only after a rebuild, so this code and a rebuilt payload reach `main` in one sitting.
  **The zones of one plan stand as one** (O-D22): one circle, one row, one section, and one column for each zone in every card. The rule is `planKey()`: same stage, kind of plan, openness and name without the zone, and each case has a zone of its own. `withoutPart()` and `links.name_without_area()` are one rule in two languages; a test
  compares them. **A zone that nobody asked about says 未讀取**; it is never counted as equal and never as 「沒有資料」. The lane still asks about the newest zone only (step 32), so `platform_answers.with_their_zones()` decides what a record shows and `leads()` what is asked.
  **A difference between the pages of the city is marked in the table and in the section** (O-D20): the base is 更新案件進度查詢 for a case under review and 核定表 for an approval, and another value stands beside it with 「(審議)」 or 「(進度)」. Spaces, commas, full stops, brackets, 臺/台, 等, 案, 與, 及 and a zone that only one page writes are no
  difference; the hyphen is one. 國土管理署 is not compared. 目前辦理情形 gives both words in full, first (審議), then (進度), and one word when they agree. The site holds no 實施者 of the platform for an approval, so it says nothing about it. Never publish `app_name` of the platform: it is often a private person.
- **The use permit of a project** (`urtpe/permit_sources.py`, `links._attach_permit_witnesses`) is chosen by the parcels, and only after the links of **all** projects exist, because the last test compares projects
  (`permit-of-another-project`, board step 8m). A permit goes to the neighbour when another project holds more of its parcels **and** its building licence is of a later year than both construction dates of the city (福和165 showed the permit of
  福和10-1). Never use the parcels alone: a gazette can split one unit into two projects (萬隆519 with 萬隆623, 2026-12-16), and one half would lose its own permit.
  **A project that the parcels give nothing** takes the one permit whose `原核發執照` is a licence of `links.licences`
  (`use-permit-through-the-licence`, board step 8z): after 權利變換 the permit states the new, joined parcel
  number. **Each own use permit shows** (`links._attach_own_permits`, `several-use-permits`, board step 8z part 2): `links.permit.permits` holds a
  record `{no, date, by, licence}` per permit that a licence of `links.licences` names, beside the parcel-matched candidates, in the order of their days; `by` is `licence` only when the licence is the project's by its own parcels,
  because the dashboard's agreed-portals guard holds the `parcels` ones. **A licence is a building:** the dashboard gives no completion date while a licence of `links.licences` has no record
  (木柵623, 圓環103-2), also against a portal date. Never derive `by` from `links.licences`: the licence of each parcel-matched permit stands there (circular). The steps run after `_attach_licences` and must stay there: the licences never depend on a permit found this way. One of them is the **lead** on `permit_no` — the permit of the city's 使照
  day when exactly one matches, else of its 開工 day, else the parcel witness (懷生931 showed the permit of another building; 奇岩13 and 南港566 had none) — and the key `ambiguous` is gone. The lead never witnesses the disagreement flag: `permit_review_flags` reads every own permit,
  one flag per confirming permit, so a lead named by the city's own day can never hide a disagreement. What another project holds is counted from the gazette alone, so a refresh
  of one project never changes the permit of another. The own-permit list belongs to the city's fields of the nightly refresh and never to `SWEEP_LINK_KEYS`.
  The files write some sections in another way (`permit-section-names`, board step 8u): `permit_sources.section_name()` reads 犂 as 犁 on both sides, and a section that the files do not know counts without its leading
  place name (崇仁新村青年段 is 青年段 there). Never shorten a section that the files know, and never compare a section name that did not go through `section_name()`.
  **The two files stand in `permits/` of the archive root, and only `scripts/renew_permit_files.py` replaces them** (`permit-files-renewed`, board step 8n). A newer file changes the payload, so the cycle runs it directly before its rebuild and
  no other job does; never move it before the ingest, because a refused ingest would leave new files beside an old payload. A new pair must hold every held permit with each filled field. The 68 and 91 MB of the past years are not loaded again while the header of the answer shows the held file (`same_past_file()`: its length, and the last year in its name; `past-years-file-unchanged`), and every doubt loads. That rule is for the change of the year, when the current file
  starts again: do not weaken it to compare numbers only. By hand (`--apply`): rebuild and publish in the same sitting. The cycle never passes `--accept-loss`.
- **The building licences of a project** (`urtpe/building_licences.py`, `links._attach_licences`; `building-licence-numbers`, board step 8v) stand in `links.licences`: number, day, and `by` (`permit`: a use permit of the project names it; `parcels`: 新建, not before
  the first approval, and the project holds at least half of its parcels). **No date of a portal takes part:** in six projects 建照核發日期 is the day of the second building (榮星53), and a licence found by that date could never disagree with it. Several entries are several
  buildings. A licence that a later one replaced on the same parcels stands only in `replaces`; the files have no field for a cancelled licence, so one that lapsed without a successor cannot be seen. `？和段` in 信義區 is 犁和段 (the use permits of the same authority
  write the letter); read no other lost letter. The two files stand in `licences/` of the archive root (94 MB), and only `renew_permit_files.py --files licences` writes them: never let an ingest or a rebuild download them. `attach_links_to_projects` builds
  `project.links` anew, so a rebuild without a readable file (of the licences **or** of the use permits) writes the emitted value again from `project.licences`. The field belongs to the city's fields of the nightly refresh and never to `SWEEP_LINK_KEYS`.
- **The buildings of a project** (`links.buildings`, board step 40) hold one record per licence: number, day, `zone`, `start` (the earliest 開工 of its use permits, else of the paired case), and the permit that closed it
  (`permit_no`, `permit_date`; absent while none does). The zone pairs by the site area of the licence (其他基地面積 + 騎樓基地面積) against the `Base_Area` of the cases, **by area**: every case that states the figure must
  name one area — several rounds of one area state the same figure legitimately (木柵623: two cases state 2,425 for B基地). A figure that cases of two areas state pairs with neither; nothing is guessed. The graph reads
  the rule dates from the records (earliest licence, earliest start, latest permit when each building has one) and draws each building below each row; while a building is open the 使照 row shows without a date, and its
  line reads 「使照尚未取得」. The box of a case that states the whole unit's 基地面積 shows both figures (O29: 「21,982（全區合計；A區 15,980）」). The list belongs to the city's fields of the nightly refresh; the
  milestones, the licences and the permit records do not change because of it.
- **A unit whose areas are cases of their own** (`-A區`, `(A1基地)`; `split-unit-figures`, board steps 8j and 8k). `links.unit_figures()` finds the record of the whole unit by its 基地面積 (the sum of two or more different
  areas), never by its name, and that record is the project's `implementation`. `implementation_by_area` holds the newest record of each area, and the 執行階段 card draws one column for each. `base_area` is the figure of the
  project list and what it belongs to. **Show a sum only when a record of the city confirms it:** the five areas of 中正446-1 add up to 22,547 m² on 13,578 m² of land. The dates and the rewards still use `select_best_payload`.
  `links.area_of_case()` and the viewer's `casePartKey()` are one rule in two languages; a test compares them.
- `docs/release-diff.html` — why the project count differs between PDF releases. Generated
  by `scripts/release_diff_report.py` (pure logic in `scripts/release_diff.py`), published
  from `main`, and reached from the viewer through the 關於 page (`viewer/about.html`),
  which links the report and the coverage report (`docs/coverage-report.html`); the
  report links back to the about page. All links are relative, so the chain works from
  `file://` too. The report
  re-reads every archived PDF under the *current* reader, so its numbers describe what the
  gazettes yield today, not what each yielded when it was published. Its family identity is
  the **案名's land core**, not the 地號 cell: the cell differs by one character between
  some releases, and keying on it counted three units as both dead and born. Its first section
  (`gazette-count-chain`) shows the way from the rows of the PDF to the counts of the viewer: printed, excluded, read,
  recovered, viewer. It is drawn only when the read plus the recovered rows gives the payload **project by project**, because
  equal totals can hide two opposite faults. Otherwise it gives both counts and the reason, and the page is still published. A
  correction that was appended after the ingest is named only when a second merge without it gives the payload.
- `urtpe/identity.py`, `urtpe/identity_store.py`, `scripts/identity_ledger.py` — the durable identity of a
  renewal unit (`identity-ledger`, board item O1). `project_uid` is opaque and lives only in the append-only
  `urtpe-gazettes/identities.jsonl` (`URTPE_IDENTITY_LEDGER` override); no payload field holds it. The daily file of the applications publishes it (`project_uids`, the entry of `publish_applications.py`). An approval
  is named by the land core of its 案名 and its date, as in the correction ledger, and **not** by its 地號 cell: ten cells
  changed text between two gazettes, and no land core did. `status` and `draft` are read-only; only a person runs
  `append`, and no scheduled task calls the script. A line that cannot be read stops the reader (a skipped one would
  make a known unit look new). Two uids in one project, or one uid on two, is reported and never resolved. **The status page names a uid on two projects and a project with two uids**
  (`split-unit-on-the-status-page`; `cycle_status.compare_units`, which imports `urtpe.identity` inside the function, because the page must load no adapter). It only warns: the ingest does not read this ledger. **The live
  file holds 1,981 entries since 2027-01-01**: each of the 681 projects has one uid (the first 23 came on 2026-12-24, board item O7), and 473 uids stand on units under review. `draft --only <project_id>` (repeatable) limits a
  draft to named units, and `--reading <file>` adds their applications in entries of their own (`draft-named-units`). The
  drafts of these entries and the evidence are in `docs/inspections/identity-draft-2026-12-24/` and `…-2026-12-27/`: they are appended, so do not append them again.
  `draft --application <case_id> --strength <code>` joins a case that names a parcel of the project with another parcel count (`joined-application-notice`, O15). The code is
  the evidence of the entry, and the page says it beside the case; the land rule itself never takes such a case.
  **A uid can stand on no project** (`uid-for-pending-units`, O13): `draft --units --reading <file>` gives one to each unit under review, and the approvals of a later gazette take the same one. Such a uid says which applications
  are one unit and never where they stand, so the land rule places them (`identity.waiting()`). `--uid` states the unit by hand or drafts a merge. Make the draft of the units on the day of the append, after every other draft.
- `urtpe/applications.py` — one application of the district pages (`application-identity`, board item O2; the key since `application-key`, O14). **The key is
  the case number and the 行政區 of the page that prints the row**, and `application_id` comes from these two. Never group by `case_id` alone: four printed ids name
  two cases each. Never group by name either: 316 names stand under two or more ids, and the city corrects names. A conflict is flagged on both sides and never repaired
  (O-D3). Two case names under one key are one flagged application for a person, also when the ledger holds the key. The identity ledger takes an application as a member
  beside approvals: the entry holds the key and, as evidence, the name (`identity.key()` is what is compared). While the printed name states the land of the latest entry
  (`same_land`), the uid stays; otherwise a person decides, and `identity_ledger.py draft --project … --reading … --application …` drafts the new name for the same unit. The 38
  members of 2026-12-24 have no 行政區: the reader takes it from their name, and nothing rewrites them. A row whose whole name is a council meeting
  (`516次審議會`; three rows of 大安區) is a label and no project (`meeting-label-rows`, O3): count through `part()`,
  and never read "no land core" as "no case", because nine real cases have none.
- `urtpe/pending.py` — where an application belongs (`application-to-unit`, board item O5). The land decides, through the policy
  `application` of `membership_verdict`: the land core, or a **full** parcel number of the unit's own section with a count that the unit declared.
  232-4 is not 232 there; the gate and the parcel searches still read it so. **Never place by `case_id` or by the applicant.** Two units, a number that is
  printed for two cases, a match by the number before the hyphen only, and a held case whose name does not fit all go to a person. Applications that fit
  no project form pending units by land core. `possible_same()` is a report for a person and joins nothing. `identity.draft` uses the same policy.
  The parcels of a unit are the list of `links.own_parcels_of_node` here too (`identity.unit_of`, `pending-reads-own-parcels`): never the parcels of all approvals, because 福和165 once had 10-1 of its neighbour.
- `scripts/pending_applications.py`, `urtpe/pending_dataset.py` — the pending dataset (`pending-dataset`, board item O6). `read` asks the city for the
  12 district pages and keeps `pending/readings/<time>.json`; `build` is offline and writes `pending/projects.pending.json`. A person runs these two;
  `daily` is the one for the task (next entry). `pending/` is git-ignored and has a lock of its own; nothing under `data/` or `viewer/` is written. A reading is used whole or not at
  all (exit 1, the old file stays). The identity ledger decides before the rule. A pending unit has members, and a `project_uid` only when the identity ledger holds one for it; without it there is **no durable id**, and never key on its
  position. An empty `application_date` means that the payload holds none. "Not printed any more" names the new number of a corrected case. `SCHEMA_VERSION` is one
  number for the dataset and for the readings: a new one refuses every kept reading.
  **One exception to "whole or not at all"** (`wrong-case-number-row`, O20; 2026-12-29 printed `517-1` as a case number): a case row whose number alone is wrong is set aside, at most 3 on one page. It gets no application and
  nobody guesses its number; the optional key `set_aside` of the reading, the run record and the status page name it. The row must have its own district and land in its name, so a page of another form is still refused.
- `scripts/pending_applications.py daily`, `urtpe/pending_daily.py` — one day of the pending lane (`pending-daily-run`, board item O9 part 1): read, compare, build, ask the case platform (next entry), record. The
  Windows task `urtpe-pending` (03:00, ten minutes at most, so the city part stops itself after 7, on one clock from the start of the run; `docs/pipeline/etl_process.md` §11.6) runs it, then `cycle_status.py`; no gazette cycle and no sweep calls it, and its failure never
  touches them (O-D4). A reading is kept only when an application differs; the dataset is built only when its `source` digests (reading, payload, identity ledger) differ from the
  files, so run `build` by hand after a change of the placement code. `pending/changes.jsonl` has one line for each pair of kept readings, `pending/runs.jsonl` one for each run, also a
  bad one. **Never compare two readings by `case_id`**: `compare()` uses the `application_id`, so a renamed case is one changed application, with `other_land` when the new name
  states other land. A corrected number is one gone and one new; each names the other number, and nothing joins them. More than 5 applications gone from
  one page is a refusal; `--accept-drop 大安區:8` accepts a real drop for one run and never belongs in the task. With `--publish` a good day also publishes (default off; the task carries it since 2026-12-27; the entry after the next one).
- `urtpe/platform_answers.py` — what the case platform (`gis.uro.taipei`) answered about the open cases (`applications-publication` part A, board step 14b). `daily` asks after the build: the
  newest open case of each pending unit and of each project, also when the link cache holds it (`platform-answers-of-projects`, step 26). About 83 questions a day, so each case has its turn in seven days; no question starts after
  300 seconds, and none is repeated. A held case that the lane never asked about needs four questions, so `due()` takes `FIRST_ROUND` = 20 of them a night, first the ones without a plan or rewards. **Open is what the list or the platform calls open** (`is_open()` names the ends, because
  the platform has steps that the list does not have); the list wins when it calls a case approved. When the list prints the number of another case (敦化449-12 under `11509011`), the number that the project holds is asked too. `application_records.to_ask()` gives the numbers, with the same leads as `records()`. The raw rows stand in the append-only `pending/platform_answers.jsonl`; a row that the platform repeats in one answer (up to 589 times) stands there once, and `more` holds only rows that differ. **It is state and no cache:** without it the lane asks about 1,900 questions again. What is due comes from the
  stored times and never from a comparison inside one run, because a run can stop between two questions. **Here, and only here, the case number alone is the key**, because the platform knows one case for each number.
  So use an answer for an application only when `same_case(printed, answered)` says yes: the city prints four numbers for two cases each. These answers never fill `application_date` of the dataset. A platform that is
  down makes no run bad: `platform` in `runs.jsonl` says what was due, answered and not reached. The lane has a page reader of its own; `scripts/find_new_cases.py` runs in the gazette night and keeps its own.
- `scripts/publish_applications.py`, `urtpe/application_records.py` — the publication of the applications (`applications-publication` part B1, board step 14b). `application_records.records()` is the one place that makes a
  published record; `viewer/applications.js` reads it. The application date is the one of the plan kind in the case name (O-D12) and never `applied_on()`. A record names no circle of the graph, because the page finds it.
  **The link cache and the lane's answers both hold a case, and the newer reading counts, part by part** (step, dates, plan, rewards). Never take the time `permits` for the plan of an open case: a refresh passes over that case and still notes the time for the project, so the plan has no known time and an answer wins (`_Cache.plan`).
  When the city corrected a number, the record keeps the number that the project holds and names the new one in `printed_as`, so the check for "once" uses the **shown** number and the 行政區, as the page does.
  The data file also names the uid of each project, and each retired uid with the one that holds its unit now (`uid_list()`, `project-uid-on-the-page`). They come from the ledger bytes whose digest was checked. **A doubtful uid never stops a publication**: two uids in one project, or one uid on two projects, leave these projects
  without a uid, and a line `[WARN] …` names them. `daily` keeps that line in `publish_reason` of the good run, and the status page shows it. The operator repairs it in the ledger; nothing here chooses.
  The publisher owns `viewer/applications.data.js` and `viewer/applications.stamp.js` and no other path. It refuses (exit 2, nothing written) after a bad run, on a dataset that is not the newest, on an uncommitted payload or code, off `main`,
  during a merge, while the gazette cycle or a writer of `data/` holds its lock (it only looks), when an application is missing or stands twice, and **when local `main` holds a commit of another job that is not pushed**: a push sends every
  commit that is ahead. Exit 1 is a commit or a push that did not land; the next good day repairs it. It must end 510 seconds after the start of the lane's run, so it has limits of its own for each Git step. The two files are **not**
  in `cycle.OWNED_PATHS`: a failed publication must never stop a gazette. No test reads the published files of the live tree, because the cycle runs the suite in the gazette night. `node scripts/viewer_smoke.js` reads them only from a folder that is given as its second argument, so the cycle, which gives none, never depends on them. Both are in `viewer/deploy.json`: `check_deploy.py` reports them stale between a push at 03:0x and the end of the Pages build.
- `scripts/publish_emission.py` — run by `run_cycle.py` after a finished ingest, **before**
  `publish_release_diff.py` (openspec `a5-cycle-emission-publication`). It owns the ten
  emission paths and no other: `data/projects.json`, `data/raw.tsv`, `data/clean.tsv`,
  `data/merged.tsv`, `data/review_report.txt`, `viewer/projects.data.js`, `viewer/patched_values.data.js`,
  `viewer/index.html`, `viewer/dashboard.html`, `openspec/config.yaml` (the emission's own count
  sentence, which `post_ingest_check` rewrites). It commits them in one path-limited commit and
  pushes `main`, verified against the remote, with the same no-prompt environment and 120 s
  limits as the pages publisher. It writes no file. It refuses (exit 2, nothing committed) on
  a tracked file under `urtpe/` or `scripts/` with an uncommitted change, on an unreadable
  record count, and on a record count **lower** than the committed payload's (the dataset
  only grows, so a drop names a defect; equal and higher proceed). Exit 1 is a push that did
  not land; a retry pushes the commit that is already ahead. A person can run it by hand,
  with `--dry-run` first. Roll back a served emission with `git revert`; the cycle never
  rewrites history. Every path it commits is in `urtpe.cycle.OWNED_PATHS` (a test asserts it),
  so another session's uncommitted edit to one stops the cycle before the ingest.
  **`--sweep-triggered`** (A9, `a9-sweep-payload-publication`, board U10): the sweep (weekly since 2026-12-24)
  (`fetch_remaining_national_portal.py`) rebuilds the payload after a night that links projects
  and commits nothing, so the tree would stay dirty until the first new gazette stopped the cycle
  with `dirty_tree` (exit 6; measured 2026-11-29). With `--publish` (**default off**; the task
  `urtpe-nightly-sweep` has carried it since 2026-11-29, added by the user's word) the sweep runs the publisher once
  in this mode, after a rebuild that followed an update. The mode skips only the count-drop guard
  (a sweep never changes the record count), keeps the code-clean and readable-count refusals, and
  refuses (exit 2) when it cannot count the projects that gained a `twur` link. The commit reads
  `chore: nightly sweep rebuild (twur links added: N)`, never "gazette". The sweep is not a second
  publisher: it commits nothing. A failed publication is `publish: failed` + `publish_exit` in
  `sweep_runs.jsonl` and exit 1; it never undoes the night's cache updates.
  **The explained-diff guard** (A11, `a11-live-payload-validation`): in this mode the publisher also
  refuses (exit 2, nothing committed, the first violations named) unless the change is one a sweep
  makes. No owned path other than `data/projects.json` and `viewer/projects.data.js` may differ. In each
  of those files the project ids and their order and every top-level field except `generated_at` and
  `counts` stay the same, and each changed project gained or changed `links.twur` and differs only in
  `links.twur`, `links.milestones_national`, `links.twur_name` and the node field `national_badges`,
  with the same nodes in the same order (measured on the 23 links of `6a67faf`). The list fails
  closed: a night outside it shows as `publish: failed` on the status page, and a reviewed change
  widens `SWEEP_LINK_KEYS` or `SWEEP_NODE_KEYS`. A refusal does not clear itself: a cache change that
  another writer made (a hand refresh) lands in every later night's diff, so a person must commit or
  revert it. The default mode never runs the guard.
- `scripts/refresh_nightly.py`, `urtpe/nightly.py` — the nightly city refresh (`nightly-city-refresh`, board step 8). **Its Windows task `urtpe-refresh` runs it since 2027-01-01 with `--publish`; a live run by hand needs the user's word.** It asks the
  city about each project at least once in 28 days (dates, headers, permits; no parcel search, no 168 list, no national site), and first about the projects whose case changed in `pending/changes.jsonl`. The age of an answer is the
  oldest of its sources (`nightly.last_asked`), and the status page counts with the same function. Runbook, results and exit codes: `docs/pipeline/etl_process.md` §11.7.
  - **The rule of the publication is one function, `nightly.explain()`**, for the job and for `publish_emission.py --asked FILE`. Only asked projects may differ, only in the fields of `CITY_PROJECT`, `CITY_LINKS` and `ASKED_NODE`; no case, no `twur` link and no node
    may go, and no case may newly read 無. A new payload field is refused until a person sorts it: `tests/test_nightly_rules.py` reads the emitted fields from the source and fails. `--asked` also refuses while `main` holds a commit of other work that is not pushed.
  - **Never leave a change of a rebuild unpublished** (merged code, a refresh by hand, a new permit file). The job rebuilds a copy before its first question and ends as `foreign_change`, and the sweep refuses too.
  - `asked_projects.json` in the link cache and `data/.nightly_backup/` belong together. The list says whose change is the job's own, also after the computer went off in the middle; the copies hold the earlier, published data. Do not delete one alone.
    `data/.nightly_copy/` is the tree of one run and may go when no run holds `.portal-job.lock`.
  - **Two locks:** `take_job_turn` takes `data/.portal-job.lock` first and `.pipeline.lock` second. The sweep and this job hold the first one for their whole runs, because the lock of `data/` is free during a rebuild and the guard of each refuses the changes of the other.
- `scripts/publish_release_diff.py` — run by `run_cycle.py` after a finished ingest (the
  weekly `urtpe-poll` task that used to run it is disabled; the cycle, daily 00:30, is the
  only scheduled publisher). It owns four generated pages and no other path:
  `docs/release-diff.html`, `docs/coverage-report.html`, `docs/domain-model.html`,
  `docs/etl_process.html`. It publishes them as one set, commits, and pushes to `main`,
  which is the branch Pages publishes from, only when the release-diff report differs from
  the committed one (generation stamp ignored) or the payload's project or record count
  differs from the committed payload's. When neither differs it leaves the other three pages
  alone. It refuses (exit 2) on an unreadable count or an uncommitted generator source,
  reads the counts and never writes the payload, never ingests and writes nothing under
  `data/` or `viewer/`. A retry after a failed push pushes the commit that is already ahead.
  Every git command runs with `GIT_TERMINAL_PROMPT=0` and `GCM_INTERACTIVE=never`, and `push` and
  `ls-remote` time out after 120 s: unattended, a refused credential must fail fast and name itself
  rather than wait for a browser prompt. Fix it with `gh auth login` or one push by hand.
  Two hazards are closed, both measured 2026-11-09:
  - **The commit is path-limited, not merely path-scoped in the `git add`.** A `git commit`
    without a path limit takes the whole index, and the index holds whatever another
    session has staged. The step names its owned paths on the commit command, so another
    session's file is neither committed nor discarded, and stays staged for them.
  - **The push is verified against the remote.** `git push origin main` pushes the `main`
    ref; on a detached HEAD the commit the step made lives on `HEAD`, git answers
    "Everything up-to-date" and exits 0, and the remote never moves. The step asks the
    remote afterwards whether it holds the commit, and reports a failure when it does not.
  A failed push is reported, and the committed pages are then ahead of the served ones —
  which `check_deploy.py` reports as stale. A push sends every commit that is ahead of
  `origin/main`, not only these pages.
- `scripts/` — 202 files, of which 117 are `probe_*.py`. Undated ones (`poll_gazette.py`,
  `fetch_remaining_national_portal.py`, `build_project_aliases.py`, `stranded_report.py`)
  are durable tools; dated ones (`*_2026MMDD`) and `probe_*.py` are one-shot archaeology.
  `post_ingest_check.py` validates all emitted layers, runs standing checks, and uses
  the existing recovery/rebuild commands for named defects. It updates
  `docs/etl_process.html`, `docs/domain-model.html`, `docs/release-diff.html` and
  `docs/coverage-report.html` only after a successful recheck. It never commits,
  pushes or bypasses a CLI refusal. Use `--check-only` for a read-only pass.
  `sync_etl_process.py` and `sync_domain_model.py` own marked `data-doc-field`
  regions; `--check` reports stale fields without writing. Historical prose stays
  outside the markers.
- `data/`, `data_test/` — generated output; gitignored except the six tracked files above.
- `openspec/` — 35 specs, spec-driven workflow. **`openspec/config.yaml` holds the
  authoritative project context** (calendars, identity rules, the 編號 warning) plus
  per-artifact rules and the test-first gate. Read it before proposing a change.
  `openspec/changes/` holds `archive/` plus the in-flight changes. Run `openspec list`
  before proposing one — another session may already have opened it.
  `pending-dataset` (2026-12-24) is the newest spec.

## Docs — which one answers your question

- `docs/portals/facts_2_portals.md` — portal reference: endpoints, field maps, open issues, priorities.
- `docs/portals/portal_operations_log.md` — append-only dated record; **new sessions append at the
  bottom**, and it is what keeps citations like "§6.7" or "§18 rule 1" resolving.
- `docs/pipeline/cli_flow_v2.md` — current CLI/link-discovery flow. It grew by accretion and its
  line numbers are cited from outside (`openspec/changes/archive/2026-10-05-no-silent-data-loss/proposal.md`
  pins line 83, and `scripts/baseline_silent_failures.py` asserts that row still reads
  "recommended"). **Append; do not insert above it.**
- `docs/pipeline/domain_model.md` — entity/mermaid model: the record→graph path, the gazette cadence layer
  (archive, ledger, poller, change sets), `project_uid`, the applications and the units under review, the evidence beside
  a value (original values, use permits, building licences), the rules of membership, and the state files.
  `docs/domain-model.html` — its self-contained bilingual rendering (no CDN, opens from
  `file://`). Current-payload facts carry `data-doc-field` markers; regenerate with
  `python scripts/sync_domain_model.py`. `docs/etl_process.html` follows the same
  rule via `python scripts/sync_etl_process.py`. The full PDF-to-publication runbook is
  `docs/pipeline/etl_process.md` §11; it keeps polling, ingestion, bounded repair, report generation,
  path-limited commit and deployment verification separate. `docs/history/cli_flow.archive.md` — dead, archived.
- `docs/audits/gazette-churn.md`, `docs/audits/stranded-cache-dirs.md` — generated; do not hand-edit.
- `docs/audits/dataset_completeness_audit.md` — the 2026-10-26 post-`recover-truncated-rows-via-api`
  audit: per-gazette record→project binding, the 718→709→694 viewer-count history, and
  record churn between consecutive publications (only 1151002 churns). Generated scripts
  were ad-hoc; the method is reproduced in its Appendix A.
- `docs/pipeline/sync_architecture.md` — the PDF-heartbeat + two-portals sync design; was the design
  `gazette-ingest-cadence` was cut from.
- `docs/viewer/viewer-UX.md` — viewer improvement backlog, one numbered entry (`viewer-UX §N`)
  per proposal with problem, design, trade-offs and spec impact. Append; do not renumber.
  An entry is a candidate — open an openspec change before implementing it.
- `docs/temp.*` — ignored paste pad, deliberately untracked.

## Conventions

- Commit prefixes in use: `feat:`, `fix:`, `docs:`, `chore:`, `openspec:` (archiving a
  change is `openspec: archive <name> and sync its four spec deltas`).
- **A MODIFIED requirement must carry every scenario of the requirement it replaces**,
  and the archive **aborts** if one is missing: it exits 1, names the missing scenario
  by name, and changes no file. But the guard is narrower than it looks. Verified in
  the installed openspec (`dist/core/specs-apply.js:285` → `findMissingCurrentScenarios`,
  2026-11-09): it compares scenario **names only**, is multiplicity-aware, and **masks
  fenced code-block lines** before counting — a fence opens on 3+ backticks **or 3+
  tildes**, closing on the same character at the same length or longer
  (`dist/core/parsers/code-fence.js`). So the **prose is unprotected**, and so is a
  fenced `#### Scenario:` and any other `####` heading — a delta that drops those archives
  cleanly and the archive reports nothing. The delta must carry the live body too,
  verbatim or extended. The archive rewrites the shared `openspec/specs/` tree, so copy
  `openspec/` to a temp dir and run it there first: it reports what it applied
  (`+ 4, ~ 2, - 0`), and the synced specs can be compared against that copy before the
  real run. `scripts/probe_spec_unprotected.py <commit> <spec-path>` finds the content
  the guard does not protect. `node scripts/probe_fence_mask_diff.js` diffs the Python
  probes' fence mask against the installed `buildCodeFenceMask` itself — run it after
  touching either probe, rather than re-deriving the rule from the JS.
- Test-first is enforced by openspec: every test-writing task must be checked before any
  implementation task, or the change declares `> POC: <reason>` as the first non-heading
  line of `tasks.md`.
- Comments and docstrings here explain *why* and cite the incident or the spec section
  that forced the choice. Match that; generic comments are noise in this codebase.

## Verification

```powershell
python scripts\baseline_silent_failures.py   # standing silent-failure findings
```

Item 5 of that script asserts `docs/cli_flow_v2.md` still describes `--links` as
"recommended" — `--links` is advisory **by design** (D5); the coverage guard is what
covers the default path. Changing that wording is a behaviour change, not a docs fix.