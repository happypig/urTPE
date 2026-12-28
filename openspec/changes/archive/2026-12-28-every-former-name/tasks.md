## 1. Tests first (offline; red before any implementation)

- [x] 1.1 `tests/test_cache_alias_merge.py`: two former folders are merged; a project is read from the former folder that exists
- [x] 1.2 `tests/test_offer_pool.py`: the report knows each former name
- [x] 1.3 Confirm that they are red for the right reason *(2026-12-27: 3 red, on the name that was not read; 2 green, because the last line goes first today too)*

## 2. Adapter

- [x] 2.1 `urtpe/links.py`: the table holds every former name, and its three readers use them
- [x] 2.2 Three older tests that put a table in place give it in the new form

## 3. Proof and documents

- [x] 3.1 On a copy of the live cache, network off: a rebuild of today's payload is byte for byte the same, and no cache file changed
- [x] 3.2 `renewal-unit-identity`: the two scenarios name the payload `46d58b4`
- [x] 3.3 Board, `AGENTS.md`
- [x] 3.4 Full suite; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-27, with `rebuild-renews-cached-values`: 3,735 passed, 1 skipped, 2 xfailed; the rehearsal modified 4 requirements in 2 specs and lost no line)*

## 4. Release

- [x] 4.1 Merge to `main` on the user's word. Then archive *(merged 2026-12-27, `main` = `36454e2`. Archived on the user's word of 2026-12-28)*
