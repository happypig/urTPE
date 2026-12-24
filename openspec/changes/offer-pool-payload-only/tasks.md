The measurement that a POC would give is done (2026-12-24, offline, over all 733 folders): the table in `design.md`.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 `tests/test_offer_pool.py`, the offer step: only an outside folder fits; an outside folder beside the owner; the former identity of the same project and of another one; two payload projects; a project under its former folder; the source's own folder
- [x] 1.2 The script: the report names a case that was not offered; no payload, an unreadable one and an empty one stop it before the first request
- [x] 1.3 Confirm that 1.1 and 1.2 are red for the right reason *(over the old pool with the new argument: 6 fail on the wrong target or the missing offer, 3 pass and guard what must stay)*

## 2. The offer pool (board: S3 offer pool)

- [x] 2.1 `urtpe/links.py`: `offer_rejected_ids` takes the payload's project ids
- [x] 2.2 `scripts/verify_view_verified_ids.py`: `--payload`, the refusal, the report line
- [x] 2.3 The callers in the old tests
- [x] 2.4 Measure again with the new code: the last column of the table *(10 real and 455 stress offers, none outside the payload)*

## 3. `09608220` (texts only; no rule changes, so no test is red)

- [x] 3.1 The gate test uses the foreign case `09611231`; the comments and docstrings that called `09608220` foreign say what it is
- [x] 3.2 Correct the reason of `design.md` D2: 萬隆519地號等56筆 and 萬隆623 are one unit, so the spec scenario names no example

## 4. The two decisions of 2026-12-25 (tests first)

- [x] 4.1 `tests/test_offer_pool.py`: the caller and the report name the projects that fit an ambiguous case; the script skips a folder outside the payload, still reads a project under its former folder, and `--dry-run` lists the same projects *(7 red before the code)*
- [x] 4.2 `urtpe/links.py` (`ambiguous_out`), `scripts/verify_view_verified_ids.py` (selection by the payload, two report lines)
- [x] 4.3 The spec: "ambiguous owner" goes, and the pass covers the caches of payload projects
- [x] 4.4 The source itself can be one of the projects that fit (`09611281`): a test, red before the code; the report line; the spec clause and its scenario
- [x] 4.5 Replay the script with the new code on a scratch copy, offline *(4,772 requests, 1 offer, `09611281` named with its two projects; the caches equal those of the second run in D7)*

## 5. Checks and close

- [x] 5.1 `openspec validate --strict`; rehearse the archive on a copy and compare the two requirements with the delta *(2 modified, no other spec changes)*
- [x] 5.2 Full suite, before and after the merge of `main` into the branch *(2026-12-24, twice: on `c680c80` and on `9cf2ef0`; `main` is at `87ad7af`, the base of the branch, so the merge changed nothing)*
- [x] 5.3 The same two checks again after section 4 and the merge of `main` of 2026-12-25 *(on `40284ae`, with `main` at `35a1b6d`)*
