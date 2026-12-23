The measurement that a POC would give is done (2026-12-23): four rules over all 681 projects, offline.

## 1. Tests first (offline; red before any implementation)

- [x] 1.1 The candidate test: one test for each scenario of the delta
- [x] 1.2 The overlap count sees the candidates only; without limits the match works as before
- [x] 1.3 The emission step passes the first approval and the city's dates, and an old permit in the payload goes
- [x] 1.4 Confirm that 1.1 to 1.3 are red for the right reason

## 2. Domain (`urtpe/permit_sources.py`)

- [x] 2.1 The candidate test and its place in the match

## 3. Adapter (`urtpe/links.py`)

- [x] 3.1 The emission step gives the limits

## 4. Re-emit (one sitting with the code)

- [x] 4.1 Rebuild and compare with the prediction: 334 permits, 6 ties, only `links.permit` and 使照 flags differ; a second rebuild changes nothing
- [x] 4.2 The dashboard counts 356 completed projects

## 5. Checks and close

- [x] 5.1 Full suite, viewer smoke test, `post_ingest_check.py --check-only`, `baseline_silent_failures.py`
- [x] 5.2 The board, `AGENTS.md`
- [x] 5.3 `openspec validate --strict`; rehearse the archive on a copy; commit path by path; archive
