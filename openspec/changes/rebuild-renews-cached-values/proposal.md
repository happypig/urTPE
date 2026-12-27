## Why

A reader of the viewer saw old figures on 62 approvals until 2026-12-27. The user had asked for a second ingest of the gazette of 2026-12-17, to join 萬隆519 and 萬隆623. That ingest also changed the figures (doors, area, permit) of approvals in
56 other projects and the merge-candidate flag of three, although no refresh ran in between: the link cache held the new values for days. The cause is the rebuild. `--from-js` loads the emitted payload, and the link step then
kept each figure that the payload brought in. The gazette cycle, the weekly sweep and the planned nightly city refresh all end with such a rebuild, so what they fetch reaches the card of the project and not its approvals.

## What Changes

- A rebuild that reads the cache takes the figures of each approval from the cache, as a PDF ingest does. It removes figures whose case has no record any more.
- The same holds for the two cards of a project (執行階段 and 獎勵) when no case has a record.
- The merge-candidate flag (`片段家族合併候選`) is derived again on each emission. A held flag without evidence goes, and one with an old number of cases gets the number of today.
- A project without a result, or with a result that names a failed request, keeps what the payload holds.
- No rule for the choice of a case changes. The payload of today does not change: a rebuild of it is byte for byte the same.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taipei-implementation-data`: the snapshots of the records and the two cards come from the cache on a rebuild too
- `case-record-join`: the record of each case survives a rebuild on an unchanged cache, and follows a changed one
- `case-merging`: the merge-candidate flag is derived again on each emission

## Impact

- `urtpe/links.py`: `attach_links_to_projects`, `_flag_fragment_families`. No new field, no schema change, no request.
- `nightly-city-refresh` (board step 8) needs this: its rule already allows the three node fields that change.
- `publish_emission.py --sweep-triggered` refuses a night that carries figures of a hand refresh, as it does today for the project card. This change adds the node figures to that same diff, and no new cause.
