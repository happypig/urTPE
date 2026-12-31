## Why

Below 建照核發日期 the graph names a case and a row of the gazette (`案10610301·編號699`). The row number changes with each gazette: 684, 690, 697, 699 and 701
for this one approval since 2026-11-04. The user decided (O-D23) that the number of the building licence (建造執照) stands there. No source that the
pipeline reads today holds that number for a project without a use permit.

The building authority publishes it on data.taipei, in the form of the use-permit files that the pipeline reads already:

| File | Dataset | On 2026-12-30 | Updated |
|---|---|---|---|
| past years (歷年) | `2d9396af-863b-496a-9893-0d2f2a8d8b71`, 91 MB | 9,043 licences, 2001-01-03 to 2025-12-30 | once a year, last on 2026-02-23 |
| current year | `43624c8e-c768-4b3c-93c4-595f5af7a9cb`, 2.6 MB | 141 licences, 2026-01-06 to 2026-11-27 | each month |

Measured offline on the payload of 2026-12-30 (681 projects), with the section names of `permit-section-names`: **all 537 projects with 建照核發日期 can have a number**, and
eight more have a licence of 2026 that the city's platform does not state yet.

## What Changes

- The link step reads the two licence files and gives each project the licences of its buildings: number and day. It finds them through the use permit
  of the project, or through its parcels.
- A project with several buildings has several licences (20 projects). A licence that a later one replaced on the same parcels is no building (3 licences in 2 projects).
- The gazette cycle renews the two files directly before its rebuild, by the rule of `permit-files-renewed`: no held licence may be lost.
- The status page shows the result, and it warns when a current-year file is not updated any more.
- An ingest or a rebuild never asks data.taipei for a licence file.

**Not in this change:** the page. Part 2 of board step 29 draws the numbers (O-D24). Until then nobody sees a difference.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-link-discovery`: added requirements about the licences of a project and about the held licence files.
- `pdf-cycle-coordinator`: one added requirement, the renewal of the licence files.
- `cycle-status-page`: one added requirement, the result of that renewal and a file that stands still.

## Impact

- Code: `urtpe/building_licences.py` (new), `urtpe/permit_sources.py`, `urtpe/graph.py`, `urtpe/cli.py`, `urtpe/links.py`, `urtpe/cycle.py`, `scripts/renew_permit_files.py`, `scripts/run_cycle.py`, `scripts/cycle_status.py`; and `urtpe/nightly.py` when board step 8 is on `main`.
- Payload: one new field, `links.licences`, in 545 projects. So the merge, the first files, a rebuild and the publication stand in one sitting.
- Archive root: a new folder `licences/` with two files, 94 MB.
- Requests: one a gazette night (2.6 MB). The 91 MB come only when a held licence would be lost: on each gazette night from New Year until the past-years file holds the old year. In 2026 that
  was on 02-23, so about six or seven nights.
- Order: after `permit-files-renewed` (8n) and `permit-section-names` (8u). Before part 2 of board step 29.
- Documents: `docs/pipeline/etl_process.md` and `docs/etl_process.html` (English and zh_TW) in the same commit as the code, and `AGENTS.md`.
