## 1. Tests first (`tests/test_rebuild_renews_cached_values.py`; offline; red before any implementation)

- [x] 1.1 The figures of an approval: newer ones, none any more, a project without a cache, the order of two bound cases, the record of each case
- [x] 1.2 The two cards of a project without a record
- [x] 1.3 The merge-candidate flag: evidence gone, another target, another number, a project without a result; the other flags stay
- [x] 1.4 Acceptance: a rebuild and an ingest from the same cache write the same project
- [x] 1.5 A search that failed takes nothing away: the figures, the cards, the flag *(added on 2026-12-27 after a trial with a missing cache folder; red on the first version of 2.1)*
- [x] 1.6 Confirm that they are red for the right reason *(2026-12-27: 8 red on the old values; 2 green, because they hold what must not change: a project without a cache, a flag without full evidence)*

## 2. Domain

- [x] 2.1 `urtpe/links.py`: assign the figures and the cards on every run; derive the flag again

## 3. Proof and documents

- [x] 3.1 On a copy of the live cache, network off: today's payload byte for byte; the payload before the ingest of 2026-12-27; a missing cache folder *(see "Measured" in the design)*
- [x] 3.2 Board, `AGENTS.md`, `docs/pipeline/etl_process.md`
- [x] 3.3 Full suite; both `sync_*.py --check`; `openspec validate --all --strict`; rehearse the archive on a copy *(2026-12-27: 3,735 passed, 1 skipped, 2 xfailed; 49 items valid; the rehearsal modified 4 requirements in 3 specs and lost no line)*

## 4. Release

- [x] 4.1 Merge to `main` on the user's word; a rebuild of the live payload is still byte for byte the same. Then archive *(merged 2026-12-27, `main` = `36454e2`; the rebuild on a fresh copy of the live state gave both payload files byte for byte. Archived on the user's word of 2026-12-28)*
