## Why

Since 2026-12-25 the viewer can show applications (step 16), but no job gives it the data. A reader who asks "what happens on this land now" still finds only what the gazette approved. The pending lane reads the 12 district pages each day and builds
a dataset of 3,667 applications, and that dataset stays on one computer. The operator decided on 2026-12-24 (O-D10) that an application without an approval gets a file of its own that is published each day, and that an application of a project with
approvals is published with the gazette (board item O9 part 2, step 14b; design in `docs/viewer/applications-page-design.md` §6).

The district pages have no application date and no plan data. The city's case platform (審議平台) has both, so the order that the operator chose needs a regular read of it.

## What Changes

Three parts, each with its own tests and its own way to `main`:

- **Part A, the answers of the case platform.** The daily run of the pending lane also asks `gis.uro.taipei` about the newest case under review of each unit: about 68 requests each day. The answers stay in `pending/`. The 473 cases that were read on
  2026-12-25 are the first store. Nothing is public.
- **Part B, the daily file.** A publisher commits `viewer/applications.data.js` and `viewer/applications.stamp.js`, and nothing else, after a good day. The page loads them, the about page says so, and the applications are public. Publication is off
  until the task asks for it.
- **Part C, the payload fields.** The rebuild inside the gazette cycle writes the applications of a project into the payload. Every other rebuild carries them as they are. The operator decides about this part after one gazette with part B
  (decision 1 of the design). It goes to `main` only after the gazette night that proves the seven waiting changes.

**Different from the design of 2026-12-24, §6:** no snapshot file and no new step of the ingest. The payload itself carries the fields through a rebuild, so there is no second state that can be lost (design D8).

## Capabilities

### New Capabilities

- `applications-publication`: which application stands in which published file, how the case platform is asked, when the daily file is published, and how the payload keeps the applications.

### Modified Capabilities

- `pending-dataset`: the lane may write two files under `viewer/` when it is asked to publish; the build of the dataset still makes no request, and the answers of the platform stand beside the dataset.
- `cycle-status-page`: the section of the pending lane also shows the publication (added).
- `viewer-related-links`: the about page no longer says that applications under review are absent.

## Impact

- New: `urtpe/platform_answers.py`, `urtpe/application_records.py`, `scripts/publish_applications.py`, their tests; in the published tree `viewer/applications.data.js` (3.0 MB, 372 KB compressed) and `viewer/applications.stamp.js`.
- Changed in part A and B: `scripts/pending_applications.py`, `scripts/cycle_status.py` (the pending section only), `viewer/index.html`, `viewer/about.html`, `viewer/deploy.json`, `docs/pipeline/etl_process.md`,
  `docs/etl_process.html`, `AGENTS.md`.
- Changed in part C: `urtpe/cli.py` (one option, and the fields that a rebuild carries), `urtpe/cycle.py` (that option in the step `rebuild`).
- The Windows task `urtpe-pending` gets one more word, `--publish`. The operator changes it. Its time, its limit of ten minutes and the other two tasks stay.
- `main` gets one unattended commit each day, also on a day without a change (15 KB a day after Git packs it).
- Not changed: `scripts/find_new_cases.py`, which the cycle runs and the next gazette must prove; the nine paths of the emission publisher, `cycle.OWNED_PATHS`, the guard of the sweep's publication, the order of the steps of the cycle, the PDF ingest, the two append-only ledgers.
- Archive order: after `application-key` and after `applications-in-the-viewer`. `pending-daily-run` is archived since 2026-12-25. No requirement that this change modifies is modified by another open change.

## Not in this change

- **The UIDs of the units under review** (step 22) and the pending chain (step 19b).
- **The 608 closed units:** their dates need 608 more requests, and they are off in the first view.
- **A mark on the page for a change since yesterday.** `pending/changes.jsonl` holds it, and no reader has asked for it.
