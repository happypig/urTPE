## 1. Tests first

- [x] 1.1 Add tests to `tests/test_dashboard_rules.py`: portals agree and the permit is later (the total time uses the portals' day); portals disagree (latest); one portal and a later permit (latest). See the first one fail.

## 2. Page

- [x] 2.1 Exclude the permit from the completion dates in `viewer/dashboard.js` when the city's and the national days agree.

## 3. Acceptance

- [x] 3.1 Compare the derived rows of the real payload before and after: only the five named projects change, and 356 stay completed.
- [x] 3.2 Run the full suite and the viewer smoke; update the test count in `AGENTS.md`, the ETL page and the board.
