## Why

The release-diff report names the families that left the gazette between two releases
(25 families on 2026-08-27 → 2026-09-24) but not why. On 2026-12-16 the maintainer
and an agent traced those 25 by hand against the uro.gov.taipei status table and its
核定案 announcement list: 16 expired 概要案, 4 revoked or abolished 事業計畫, 3 with no
stated cause, and 2 that were report artefacts (a district-cell correction and a
publisher-truncated cell). That trace took many fetches and lives only in a chat.
The next maintainer who sees "消失 N" has to repeat it, and the evidence moves: a
case status changes, and the announcement that dated a removal is one page among 1,412.

Two measurements shape what is worth storing. Across all 1,425 rows of the 2026-08-27
gazette, a row whose case status is 事業概要業已失效 or 撤銷核准 left in 16 of 18 and 7 of 8
cases; a row whose case is 已完工 left in 9 of 445. A status class explains a departure
only for some classes, so the record must keep the verbatim status and its evidence, not
a bare verdict. And the dated action (an announcement from 2020) is six years older
than the departure (the 2026-09-24 clean-up), so the two dates must be kept apart.

## What Changes

- Add a tracked snapshot `data/departure_causes.json` (same status as
  `data/project_aliases.json`: tracked configuration, un-ignored in `.gitignore`).
  One entry per departed family: the family key, the transition it left in, the
  observed cause class, the verbatim evidence (status text, 案號, official notice title
  and dates, source URLs), and the date it was observed.
- Add `scripts/build_departure_causes.py`: finds the families that left in each
  transition (same reading as the release-diff report), keeps only those truly absent
  from the later PDF, looks each up in the live uro.gov.taipei status table and 核定案
  announcement list, and **adds** missing entries. It never rewrites an existing one;
  a changed status is printed, not written.
- The release-diff report reads the snapshot and shows the cause beside each 消失
  family; a family with no entry reads 未記錄, which is different from an entry that
  records "no cause found". A missing or unreadable file changes nothing else.
- Append one dated entry to `docs/portals/portal_operations_log.md` recording the
  2026-12-16 finding and the base rates above.
- Backfill the snapshot for every transition with a departed family, starting with
  2026-08-27 → 2026-09-24.

Not stored: families that are still printed in the later PDF (a district correction, a
truncation exclusion). The report derives those itself and already says so in its
被排除的列 note.

## Capabilities

### New Capabilities
- `departure-causes`: the snapshot of why families left the gazette, the rules for
  what enters it, and how the release-diff report shows it.

### Modified Capabilities
<!-- none: the report's behaviour is specified in the new capability, so no existing requirement is replaced -->

## Impact

- New: `data/departure_causes.json`, `scripts/departure_causes.py` (pure logic),
  `scripts/build_departure_causes.py` (adapter), tests.
- Changed: `scripts/release_diff_report.py` (reads the snapshot), `.gitignore`
  (negation), `scripts/publish_release_diff.py` (`GENERATOR_PATHS` gains the snapshot, so
  an uncommitted snapshot stops a publish exactly as an uncommitted generator does),
  `docs/portals/portal_operations_log.md` (append), `AGENTS.md` (one bullet).
- Network: the build script issues about 20 GETs to uro.gov.taipei per run (12 district
  tables, 8 announcement pages), 2 s apart. Nothing else touches the network, and the
  report itself stays offline.
- No change to the pipeline, the emitted dataset, the viewer, or the single-writer
  lock: the script writes only its own tracked file.
