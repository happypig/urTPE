## 1. Tests first: the figures (`tests/test_cycle_status.py`)

Tests build a cache directory and a payload in `tmp_path` and set file times with `os.utime`. Nothing touches the real cache.

- [x] 1.1 Four linked projects with national pages of 3, 40, 100 and 100 days give linked 4, cached 4, oldest 100, median 70, 3 at 30 days or more
- [x] 1.2 A payload project with no `twur_view_id` is counted as not linked and adds no page age
- [x] 1.3 A cache directory that is not in the payload is counted on the stranded line and is absent from every age figure
- [x] 1.4 The Taipei age is the `result.json` mtime, and the section text says "last write"
- [x] 1.5 A damaged `result.json` is skipped and the other projects are counted
- [x] 1.6 A missing cache directory, and an unreadable payload, each give a section that says no cache reading is available, and the rest of the page is unchanged
- [x] 1.7 No project at all gives zero figures and no division error (median of an empty list)

## 2. Tests first: reading changes nothing (`tests/test_cycle_status.py`)

- [x] 2.1 `write_page` leaves every cache file's bytes and mtime unchanged and writes only the page
- [x] 2.2 The cycle table and the sweep table render byte-for-byte the same with and without the section
- [x] 2.3 The page with the section has no external script, stylesheet or font, and `write_page` still refuses a path in the repository
- [x] 2.4 `write_page(root)` with the archive root only (the coordinator's call) still produces a page with the section
- [x] 2.5 The page's cache path equals the sweep's own cache location (`ROOT / "data/.link_cache"`), as the sweep-record path is pinned
- [x] 2.6 Run the new tests and confirm they fail for the stated reasons before any implementation starts (2026-12-13: 14 of 14 new tests fail - `cache_freshness`, `CACHE_STALE_DAYS`, `CACHE_DIR` and `PAYLOAD` do not exist and `write_page()` takes no `cache_dir`; the 53 existing tests pass)

## 3. The generator (implementation)

- [x] 3.1 `scripts/cycle_status.py`: `CACHE_STALE_DAYS`, the cache and payload path constants, `cache_freshness(...)` and the reader
- [x] 3.2 Render the section; `render(..., freshness=None)` and `write_page(..., cache_dir=None, payload=None)` keep their current behaviour when the new arguments are absent
- [x] 3.3 Update the module docstring: the third source, why the payload is read, the stranded rule
- [x] 3.4 Groups 1 and 2 pass

## 4. Documentation

- [x] 4.1 `docs/pipeline/etl_process.md`: one sentence naming the freshness section; regenerate `docs/etl_process.html` with `python scripts/sync_etl_process.py`

## 5. Validation

- [x] 5.1 Generate the page against the real cache into a temporary archive root and compare the figures with the measured ones (677 live, 652 linked, 620 national pages at 30 days or more, 53 stranded) (2026-12-13: all four equal; also 651 cached pages, Taipei oldest 28; 0.26 s)
- [x] 5.2 Run the full suite and `python scripts/sync_etl_process.py --check` (2026-12-13: 1,971 passed, 1 skipped, 4 xfailed; both doc checks current)
