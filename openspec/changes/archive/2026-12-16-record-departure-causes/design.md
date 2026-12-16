## Context

The release-diff report (`scripts/release_diff_report.py`, pure logic in
`scripts/release_diff.py`) re-reads every archived PDF and diffs consecutive releases.
It names departed families but holds no reason. See proposal.md for the motivation and
the 2026-12-16 measurements.

Actors: the maintainer, who reads the report; the city, which prints the gazette and
publishes two uro.gov.taipei pages (the 更新審議辦理情形 status table, one table per
district, and the 核定案 announcement list, 1,412 notices on 8 pages of 200); the nightly
cycle, which publishes the report.

Boundaries:
- The report is deliberately PDF-only (module docstring: no pipeline artefact, no viewer
  data, no archive entry). The snapshot keeps that true: it is a small tracked input the
  report reads, like `data/project_aliases.json` is for the cache migration, and the
  report never touches the network.
- Pure logic (key, classification, notice matching, merge) lives apart from I/O
  (PDF reading, HTTP, file write), as the report and `release_diff.py` already split.
- The single-writer lock guards `data/` runs of the pipeline. The build script writes only
  `data/departure_causes.json`, never the link cache, so it takes no lock.

Measured on 2026-12-16 (from `scratchpad`, reproducible by the build script):
- The status class is a strong predictor only for two classes. Of the 2026-08-27 rows,
  事業概要業已失效 left in 16 of 18, 撤銷核准 in 7 of 8; 已完工 or 完成成果備查 left in 9 of
  445, and no row whose case is still in review stayed (2 left, 0 stayed).
- The announcement list mirrors the gazette from ROC 101 on (1.00 to 1.12 notices per
  gazette row per year for ROC 101–114; 0.00 to 0.67 before), so a missing notice means
  something only for approvals dated 2012 or later.
- Dated actions are far older than the departure: three 事業計畫 abolitions were
  announced in June–July 2020 and left the gazette on 2026-09-24.

## Goals / Non-Goals

**Goals:**
- Keep the verbatim evidence for each departure, with the action date apart from the
  departure date, so a later reader can re-judge it.
- Show the cause beside the family in the report, and "未記錄" when nobody looked.
- Make a rerun safe: add-only, deterministic file bytes.

**Non-Goals:**
- Not a verdict engine. The class names what the evidence says; it does not claim the
  city's reason (the notices state an action, not a basis).
- No automatic run in the cycle. A new transition's departed families read 未記錄 until
  someone runs the build; that is honest and cheap. Wiring it into the nightly cycle
  needs its own decision (the cycle is an acquisition/ingest coordinator).
- No change to the pipeline, the dataset, the viewer or the link cache.
- Cases #13, #16 and #19 of the first trace stay "none-found": the evidence does not
  explain them, and the snapshot says so.

## Decisions

**D1. A tracked snapshot file, filled by a script, not hand-written and not derived at
render time.** Alternatives: the report reads the link cache directly (breaks the
PDF-only rule, shows today's status for a past transition, cannot reproduce from a clean
clone); a log entry only (the report cannot show it). The snapshot freezes an
observation with its date.

**D2. Sources are the live uro.gov.taipei pages, not `data/.link_cache`.** The first
recommendation named the cache. Measured afterwards: the cache for the three unexplained
families was last written 2026-11-06, ten weeks before the trace, and it holds no
announcements, which date the action and decide whether an approval was ever announced.
Both pages are public, unauthenticated GETs. The script fetches 12 district tables and 8
announcement pages, 2 s apart, once per run. The status text is mapped with the existing
`schedule_from_top` vocabulary in `urtpe/links.py`, so the repo keeps one mapping.
Maintainer decision 2026-12-16: the cache is read only as a **printed cross-check**. For each
departed family the build prints every case whose live status differs from the cache's
`case_headers`, and every case the cache lacks. Nothing from the cache is stored. The read
is read-only, so the single-writer rule for the cache is not touched.

**D3. Entry shape.**
```
key:     land_core ("district|section|first parcel|count"), latest_approval (ISO), left_in (release id)
cause:   summary_expired | abolished | revoked | rejected | withdrawn | none_found
action:  {date, effective, title, url}            # from an announcement, else null
status:  {text, case_id, source_url}              # verbatim, from the status table, else null
approval_notice: {found, date, title, coverage}   # from 核定公告; found=false is explicit;
                                                  # coverage is "complete" for approvals dated 2012+, else "partial"
candidates: [{case_id, text}]                     # non-terminal cases seen, for none_found
observed: ISO date of the build run
```
The key uses the land core the report already uses (`_name_core`), so the report finds
an entry with the same function that built the family key.

**D4. Cause precedence.** An announced 公告廢止 or 撤銷 notice for the family's 案名
wins (it is dated); else a terminal status (事業概要業已失效, 撤銷核准, 駁回, 自行撤回);
else none_found. A case under review or already approved is never a cause: it goes in
`candidates`. Matching a case to a family uses the 案名 land core (with its count), the stage (概要
or 事業計畫) and the verb (擬訂 or 變更 and its 次), because the same land core carries
several cases (概要, 事業計畫, a later re-filing, a withdrawn 變更). Where several cases
still match, the implementer printed in the gazette row picks one; if the candidates then
hold more than one terminal class, the entry is none_found and lists them all.

**D5. Only truly absent families.** The build searches the later PDF's raw text (spaces
removed) for the family's section and first parcel. A hit means the row is still printed,
so the departure is a reading artefact and no entry is written; the build lists it as
skipped. This reproduces the manual trace that found #8 and #9.

**D6. Add-only.** Entries are never rewritten. A differing status is printed. A person
edits the file to change an entry, in a commit that explains why. Output is sorted by
key and written with fixed formatting, so a no-op rerun is byte-identical.

**D7. The snapshot joins `GENERATOR_PATHS`.** The publisher refuses to publish while a
generator source is uncommitted, because the page would be one no commit explains. The
snapshot is an input of the page, so it gets the same rule.

## Risks / Trade-offs

- [The status table and the announcement list change shape or move] → the parsers fail
  loudly (zero rows is an error, not an empty result), and the snapshot already holds
  what was seen.
- [A 案名 matches the wrong case] → match on the full 案名 and report every candidate; a
  family with several candidate cases and no terminal one is none_found, never guessed.
- [A cause class over-reads] → classes are named for what the source says (the notice
  says 廢止, the status says 撤銷核准); the file keeps the verbatim text and the spec
  forbids stating the city's reason.
- [A stale snapshot misleads] → each entry carries its observed date; the report shows it.
- [The announcement list is incomplete before ROC 101] → `approval_notice.found=false`
  is evidence only for approvals from 2012 on; the build records the year and the report
  note says so.
- [Hand-editing the file] → allowed, in a commit; the build never overwrites.

## Migration Plan

1. Land the pure logic and tests, then the adapter, then the report change.
2. Run the build once for every transition with a departed family; review the entries
   by hand against the 2026-12-16 trace (the 25 of 2026-08-27 → 2026-09-24 are the
   fixture of record).
3. Commit the snapshot, then publish the report. Rollback: `git revert` the commit; the
   report falls back to 未記錄.
