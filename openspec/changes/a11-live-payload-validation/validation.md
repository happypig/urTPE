# Validation of a11-live-payload-validation (measured 2026-11-29)

The test layers (group 1) were built in the real tree. The guard (groups 2 and 3) was built and
validated in a scratch clone with a local bare remote, so the real tree's `scripts/` stayed clean for
the 00:30 sweep. Nothing was pushed to GitHub.

## What a sweep changes (the guard's allowed set)

The 23-link event, `6a67faf~1` against `6a67faf`, measured in both payload files:

| Measure | `viewer/projects.data.js` | `data/projects.json` |
| --- | --- | --- |
| Top-level fields that differ | none | none |
| Project ids and order | same | same |
| Projects changed | 23 | 23 |
| Project keys other than `links` and `nodes` that differ | none | none |
| `links.*` sub-keys that differ | `twur` 23, `milestones_national` 23, `twur_name` 23 | the same |
| Node keys that differ | `national_badges` 23 | the same |
| `node.links.*` keys that differ | none | none |
| Node order | same | same |

One event. The guard fails closed, so a night outside this set is refused, not published.

## Group 1: the live-payload tests

The payload's `national_badges` flag equals the test's independent recomputation of the narrowed
rule, node by node: 809 nodes before the event and 832 after, 0 differences each way. The legacy
"today" rule differs from the flag (405 nodes only the rule, 17 only the flag, before), which is why
the "today" pin was a measure of a replaced rule.

The changed tests, run with the payload files served from `git show` of four commits (no file on
disk changed):

| Payload | Result (114 tests in the four files) |
| --- | --- |
| `6a67faf~1` (before the 23 links) | 114 passed |
| `6a67faf` (after) | 114 passed |
| `f65e8eb~1` (before the 2026-11-19 gazette emission, 676 projects, 1,448 records) | 114 passed |
| `f65e8eb` (after it, 677 projects, 1,450 records) | 114 passed |

So no number needed to move across a sweep night or a gazette day. The old pin moved from 808 to
809 on the gazette day and needed a manual re-pin.

Two corrections made while measuring:

1. A tried invariant, "a rejected id is never held by its project", failed on the live payload:
   09608220 on 犁和段一小段-102 is rejected and held on purpose (the refusal that
   `tests/test_section8_anchor_parcel_drift.py` names in its header; the only such case). It was
   not adopted.
2. The mutation tests fail for the stated reason against the previous test file: all three new badge
   tests give `NameError: name '_live' is not defined`.

## Group 2 and 3: the guard

The 21 new tests failed first (17 with `assert 0 == 2`: a change a sweep does not make was
published; 4 passed because they pin behaviour that must not change). With the guard, all 58 tests
in `tests/test_publish_emission.py` pass: the 37 that existed (A5 and A9), untouched, and the 21 new.

Replay of the real event in the clone (committed payloads of `6a67faf~1`, working files of
`6a67faf`):

| Run | Result |
| --- | --- |
| `--sweep-triggered --dry-run` | exit 0, "would commit ... (twur links added: 23)" |
| `--sweep-triggered` | exit 0; one commit of `data/projects.json` and `viewer/projects.data.js`; the message names 23; the local bare remote holds it; clean tree |

Four mutations of the real working files, each from the same pre-event state:

| Mutation | Exit | Commit | Remote moved | Refusal names |
| --- | --- | --- | --- | --- |
| A project removed | 2 | no | no | "the project ids or their order changed", in both files |
| `links.taipei` of one project changed | 2 | no | no | the project and `links.taipei`, in both files |
| `published_date` changed | 2 | no | no | `published_date`, in both files |
| `viewer/index.html` edited | 2 | no | no | the path, "an owned path other than the two payload files" |

## How the guard entered the real tree

**Applied on 2026-11-29**, in one sitting with its commit: `git apply`, `python scripts/sync_etl_process.py`, the `AGENTS.md` counts (1,960 collected), then the full suite on the combined state: 1955 passed, 1 skipped, 4 xfailed. The patch file was then deleted. The steps, kept as the record:

`guard-implementation.patch` (in this change) holds `scripts/publish_emission.py`,
`tests/test_publish_emission.py`, `AGENTS.md` and the publisher paragraph of
`docs/pipeline/etl_process.md`. It is the clone's tracked files against `d35fba1` (the guard commit plus a later documentation
correction that states the guard stays closed), and `git apply --check` passes on the real tree. To apply it, in one sitting:

1. `git apply openspec/changes/a11-live-payload-validation/guard-implementation.patch`
2. `python scripts/sync_etl_process.py`, and update the test counts in `AGENTS.md`.
3. `python -m pytest`, then commit the four files and the regenerated page, path-limited.
4. Delete the patch file from the change.

## Not yet measured

- The guard stays closed once it refuses (design D4): a hand refresh that changes the cache lands in the sweep's diff and is refused every night until a person commits or reverts it. Not measured as an event; read from the code (`refresh_awaiting_caches.py`, `refresh_whole_corpus.py` and `harvest_case_names.py` write the cache and rebuild; none commits) and from the hand refresh `6b97a83` of 2026-11-20. The user accepted it on 2026-11-29 (option A).
- The floors: joined nodes 30 and area pairs 28 were never crossed over 20 payload revisions since 2026-11-04 (current 39 and 36, margins +9 and +8). By-case 30 only applies since the field first appeared (0 before 2026-11-13; 30 then, 32 now, margin +2).
- The first unattended night that runs the guard (the night after it is applied). Read
  `sweep_runs.jsonl` and `publish_log.txt`: either `publish: published`, or a refusal that names a
  project and a field. A refusal on a legitimate night is the signal to widen the allowed set.
