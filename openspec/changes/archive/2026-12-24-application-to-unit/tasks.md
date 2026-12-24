## 1. Measurement (read-only)

- [x] 1.1 Read the 12 district pages once (2026-12-24) and measure the fits, the groups, the pairs and the draft again (`design.md`)

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 A fixture of real rows and trimmed projects
- [x] 2.2 The policy: the golden table, the second section, the count rule, the four older policies unchanged
- [x] 2.3 The placement: one unit, two units, a conflict, the short number only, a held case that does not fit, no land core
- [x] 2.4 Pending units: the applicant, two applicants at once, "possible same unit" and what must not be reported
- [x] 2.5 The draft: 文德232 is decided; 福和10-1 and 萬隆623 still go to a person
- [x] 2.6 Confirm that 2.2 to 2.5 are red for the right reason

## 3. Domain

- [x] 3.1 `urtpe/links.py`: the policy
- [x] 3.2 `urtpe/applications.py`: under review and ended
- [x] 3.3 `urtpe/pending.py`: the placement, the pending units, the possible pairs
- [x] 3.4 `urtpe/identity.py`: the doubt check

## 4. Checks and close

- [x] 4.1 Run the module on the whole reading and compare with 1.1
- [x] 4.2 Full suite; both `sync_*.py --check`; nothing under `data/` or `viewer/` changed
- [x] 4.3 `docs/portals/urotpe_district_pages.md`, `AGENTS.md`, the board
- [x] 4.4 `openspec validate --strict`; rehearse the archive on a copy
