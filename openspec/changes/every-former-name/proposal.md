## Why

The user joined 萬隆519 and 萬隆623 with the ingest of 2026-12-27. Since then 萬隆623 has two former names: 519地號等23筆, its own text of 2022, and 519地號等56筆, the project that it was joined with. `data/project_aliases.json` holds both lines,
but the program turned that table around into one former name for each project, so the last line won and the other was never read. No data was lost, because the two cache folders hold the same cases. The next join of a project that has a former
name already can lose some. The join also made two scenarios of `renewal-unit-identity` false: they describe the two projects "as in the payload of 2026-12-17", and that gazette now gives one.

## What Changes

- Every former name of a project is read: when its cache folder is looked up, when the older folders are merged into the current one, and when a rejected case looks for its owner.
- With one former name nothing changes. With more, the name that was read until now stays the first.
- Two scenarios of `renewal-unit-identity` name the payload by its commit, because one gazette can be emitted twice.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cache-freshness`: a project can have more than one former identity
- `renewal-unit-identity`: the wording of two scenarios; no rule changes

## Impact

- `urtpe/links.py`: `load_alias_table`, `resolve_cache_dir`, `_merge_aliased_cache`, `offer_rejected_ids`
- One project of 680 has two former names today, and its emitted data does not change.
