## 1. Tests first

- [x] 1.1 In `tests/test_permit_sources.py`: the parser keeps the 子號, drops a zero 子號, and folds full-width digits.
- [x] 1.2 In a new `tests/test_permit_full_parcel_numbers.py`: another 子號 does not match (雙連208); the own permit wins over a neighbour's with more shared 母號 (南港384); the emission step hands over full numbers. See them fail.

## 2. Domain

- [x] 2.1 `urtpe/permit_sources.py`: `_parse_land_no` returns the full number; correct the comments that name the mono key.

## 3. Adapter

- [x] 3.1 `urtpe/links.py`: the permit step passes the full parcel number.

## 4. Acceptance

- [x] 4.1 Rebuild the payload. Every project's permit equals the measured rule's (331 permits, 3 undecided, 310 confirmed), and the dashboard shows 352 completed with only the four named stage changes.
- [x] 4.2 Full suite, post-ingest check, a second rebuild without a difference.
- [x] 4.3 Record the live reading of the six in `docs/portals/urotpe_api.md`; update the board, the test count and the generated pages.
