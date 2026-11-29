# Validation of a9-sweep-payload-publication (measured 2026-11-29)

This file records what group 6 of `tasks.md` measured. Nothing here touched GitHub, the real
repository's history, or the real `data/.link_cache/`.

## Method

1. `git clone --bare` the repository to a local bare remote, then clone that bare remote. The
   clone's `origin` is the local bare remote (checked before every side-effecting command).
2. Copy (`cp -r`, never a link) the real `data/.link_cache/` (1,368 entries, 84 MB) into the clone.
3. Copy the four changed files (`scripts/publish_emission.py`,
   `scripts/fetch_remaining_national_portal.py`, `tests/test_publish_emission.py`,
   `tests/test_sweep_publication.py`) into the clone and commit them there (`79cbe04`, clone only),
   so the clone's tracked code is clean as the publisher requires.
4. Point `URTPE_ARCHIVE_ROOT` and `URTPE_LEDGER` into the scratch directory for the rebuild, so
   nothing outside the clone could be written.

## Task 6.2: the payload diff

Gap measured before the rebuild, from the caches and the committed payload (HEAD `81d66a6`):

| Measure | Value |
| --- | --- |
| Projects in the payload | 677 |
| Payload projects with `links.twur` | 627 |
| Payload projects whose cache holds `twur_url` | 650 |
| Cache has, payload lacks (the gap) | **23** |
| Payload has, cache lacks | 0 |

The rebuild (`python -m urtpe.cli --from-js viewer/projects.data.js -o data --viewer viewer
--links`, 17 s, exit 0) modified exactly two tracked files: `data/projects.json` and
`viewer/projects.data.js`. Compared with `HEAD`:

- Projects changed: **23**. The set equals the measured gap.
- `links.twur` added: **23**; lost: 0.
- Fields that differ: `links` in 23 projects, `nodes` in 22 of them (the national nodes that
  join once the link exists). No other field and no other project.
- Project ids and their order, `published_date` (`2026-11-19`) and `counts` (677 projects, 1,450
  records) are unchanged. So a sweep commit does not move the date that the cycle's "newer than
  the dataset" test reads.

## Task 6.3: dry runs

- `publish_emission.py --sweep-triggered --dry-run`: exit 0. It named the commit it would make:
  `chore: nightly sweep rebuild (twur links added: 23)`. Nothing committed or pushed.
- `publish_emission.py --dry-run` (the default mode): exit 0 with the same payload (the count is
  equal, so its guard passes). The default mode's guards are unchanged; the tests pin the count
  refusal in both directions.

## Task 6.4: the real publication in the clone

`publish_emission.py --sweep-triggered`: exit 0. One commit (`d03c8e9`), message
`chore: nightly sweep rebuild (twur links added: 23)`, holding only `data/projects.json` and
`viewer/projects.data.js`. The local bare remote held the commit. The tree was clean afterwards.

## Task 6.6: the two refusals and the foreign file

| Case | Result |
| --- | --- |
| A file outside the owned paths staged by "another session" | Exit 0. The commit held only the two owned paths. The foreign file stayed staged. |
| A tracked file under `scripts/` with an uncommitted change | Exit 2, "the code that wrote the emission has uncommitted changes". No commit. The remote did not move. |

## Task 6.5: the sweep's own hand-off

A driver script in the scratch directory ran the clone's `fetch_remaining_national_portal.py`
with `--publish --max-projects 1`. The crawl and the rebuild were doubles (the rebuild copied in
the payload measured above). The single-writer lock, `publish_payload()` and the child command
were real.

| Case | Sweep exit | Run record | Git |
| --- | --- | --- | --- |
| Clean code | 0 | `status: ok, rebuild: ok, publish: published` | One commit, the two owned paths, remote holds it, clean tree |
| `scripts/` dirty | 1 | `status: ok, rebuild: ok, publish: failed, publish_exit: 2` | No commit. The rebuilt payload stayed on disk. |

The child's output is in `publish_log.txt` beside `regen_log.txt`.

## Not covered by this validation

- The Windows task `urtpe-nightly-sweep` does not carry `--publish`. The user adds it.
- No real push to GitHub was made. The push path was exercised against a local bare remote, and
  the 120 s limits and the no-prompt environment are pinned by the A5 tests.
- The real sweep at 00:30 has not run with `--publish`. The first unattended night is the
  observation that remains.
- The sweep mode commits any changed owned path, not only the two payload files. A person who
  edits `viewer/index.html` and leaves it uncommitted overnight would see that file in a commit
  named "nightly sweep". The cycle's dirty-tree gate already treats all nine paths as owned.
