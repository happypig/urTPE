## Why

The building authority publishes each use permit (使用執照) in two files on data.taipei: one for the past years and one for the
current year. The pipeline downloads a file only when it is absent. The two held files are of 2026-11-04, and no job replaces them.
So a building that got its use permit after 2026-09-30 does not get it in the viewer.

玉泉40 is such a building. Its permit 115使字第0206號 is of 2026-11-12. Both portals state no use-permit day for it, so the dashboard
shows 施工中 for a finished building, and a reader cannot see why.

The same code keeps a damaged download. Then every later run has no permit at all, until a person deletes the file. The spec says
that SHA-256 decides about a download. No code compares anything.

## What Changes

- **The cycle asks for a newer file on a night with a new gazette**, directly before the rebuild. The rebuild of that night is
  published in the same run, so the payload and the files stay together. No other job replaces a file.
- **A new file replaces the old one only when nothing is lost.** It must be readable, and the two files together must still hold each
  held permit with each of its filled fields. If not, both old files stay.
- **It never stops a gazette.** A failed, late, unreadable or refused download goes into the record with its cause, and the cycle goes on.
- **The status page says what happened**: how many permits are new, or why the files were not renewed.
- **A damaged file is never kept.** The first download, when a file is absent, goes through the same check.
- A person can run the same command by hand. Without `--apply` it writes nothing.

Measured offline on 2026-12-28 with the files that data.taipei served on 2026-12-26 and the rule of `permit-of-another-project`:

| | Result |
|---|---|
| Rebuild with the held files | byte for byte the published payload, 680 projects |
| Rebuild with the new files | 1 project changes: 玉泉40 gets its permit |
| Permits in the current file | 184 held, 220 new, 36 numbers more |
| Held facts (number, day, licence, parcels, start) that the new files lose | 0 of 44,284 |
| The file of the past years | byte for byte the held one |

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-link-discovery`: 1 requirement modified (how the two files are held), 1 added (when a new file replaces a held one).
- `pdf-cycle-coordinator`: 1 requirement added (the step before the rebuild, which never stops the cycle).
- `cycle-status-page`: 1 requirement added (the result on the row of its run).

## Impact

- `urtpe/permit_sources.py`, a new script `scripts/renew_permit_files.py`, `urtpe/cycle.py`, `scripts/run_cycle.py`, `scripts/cycle_status.py`.
- One or two requests to data.taipei on a gazette night. No request on any other night.
- The merge changes no payload. The payload changes when the files change.
- No viewer code, no Windows task, no change of the rule that chooses the permit of a project.

## Not in this change

- A fixed age limit for the files, because each rebuild could then change the payload, and the guard of the sweep refuses that.
- The nightly city refresh (board step 8). It reads the held files and never replaces them.
- The project page. It names a permit only beside a use-permit day of a portal (`viewer-milestone-timeline`). 玉泉40 has no such day, like six
  other projects today, so its page stays the same. Only the dashboard moves it from 施工中 to 已完工.
