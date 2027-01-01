"The operator" marks a task that needs the operator's word on that day. No test counts live data (U-D12), no test reads the live ledger or the published files, and no test reaches the network. Red tests never go to `main`. Nobody appends an entry for a unit before this code is on `main`.

## 1. Measurement (read-only, done before the design)

- [x] 1.1 The units under review, and a backtest of the rule on hidden projects and on five real gazette steps (`design.md`, "Measured")

## 2. Tests first (new files `tests/test_unit_uid.py` and `tests/test_unit_uid_page.py`; offline; red before 3)

- [x] 2.1 Domain, the dataset: a uid without an approval; the days between the gazette and the append; a project that has another uid; a uid on two projects; a project that the gazette dropped; the group by uid, by land, by a name of a number that is gone; land that fits two uids; without such an entry the same bytes
- [x] 2.2 Domain, the draft of the units: a new unit with its closed cases; a unit that has a uid; a unit without a case under review; the four reasons for a person; by hand, with a uid, and as a merge
- [x] 2.3 Domain, the draft of the approvals: one waiting uid by land core; two; by one parcel only; a uid that fits two projects; by hand without and with a uid; the merge into a project, and its refusals; the applications of the same draft
- [x] 2.4 Domain, the file: the uid of a unit; the project between the gazette and the append; a uid never stands twice; the note about a merge; `problems()`; without a uid of a unit the same bytes
- [x] 2.5 Adapter: the command `draft --units`, its options and refusals, the append of its output; the text of `status` and of the build
- [x] 2.6 Acceptance: the page (node harness): each scenario of `viewer-applications`; and from the command to the page
- [x] 2.7 Confirm that 2.1 to 2.6 are red for the right reason, and name the ones that are green because they hold what must not change *(2026-12-29: 68 of 80 red. Twelve were green: no uid and nothing changes, the ledger that knows the approvals, a new unit without a known one, the third case for a person (a lost approval is found today), a unit that fits two projects, by hand as before; and on the page: a unit without a uid, the row, a search for a number, the link of an application, an unknown link, the links inside the page)*

## 3. Domain

- [x] 3.1 `urtpe/pending.py`: the group by uid. `urtpe/pending_dataset.py`: the placement and the units
- [x] 3.2 `urtpe/identity.py`: the waiting uids, the draft of the approvals, the merge
- [x] 3.3 `urtpe/pending.py`: the draft of the units, and the merge that is due in the draft of the applications
- [x] 3.4 `urtpe/application_records.py`: the list, the note, the file, its check, the words of the new reason

## 4. Adapters

- [x] 4.1 `scripts/identity_ledger.py`, `scripts/pending_applications.py`, `scripts/publish_applications.py`
- [x] 4.2 `viewer/applications.js`, `viewer/app.js`; the tests of step 28 that say that a unit has no uid; `python -m urtpe.viewer` *(the two tests of step 28 stay: their file names no uid for a unit, and then the page is as before. One older test of the dataset pinned the first fault and was replaced)*

## 5. Proof and documents

- [x] 5.1 With today's ledger: the dataset and the daily file are the same as before, byte by byte *(2026-12-29: equal with the live ledger of 1,368 entries and with two copies that hold the joined cases)*
- [x] 5.2 With all units under review on a copy of the ledger, through the command: the same pending units, members and possible pairs; only uid fields are added; `problems()` is empty; each link opens its unit in Chrome *(469 of 473 units; the other four have a number of two cases. Same units, members and pairs. All 469 open by each form of the link at 1500 and 520 pixels)*
- [x] 5.3 The backtest again, through the real functions: no second uid without a word *(150 and 476 projects take the uid of their unit; none gets a second one. In the real step to 2026-12-09 the build named a merge and the draft did not, because the uid of the project stood on two: corrected, with a test. A review found that the draft of the units did not see land that only an approval of the ledger states: 0 units today, corrected with two tests)*
- [x] 5.4 `docs/viewer/applications-page-design.md`, `docs/pipeline/etl_process.md` if it names the draft; a patch for `AGENTS.md` for the operator; the state of the board rows to the session that writes the board
- [x] 5.5 Full suite (one at a time in all sessions), both `sync_*.py --check`, `openspec validate --all --strict`, the archive on a copy after the four changes before it *(2026-12-29 on `970cad2`: 3,951 passed, 1 skipped, 2 xfailed of 3,954. `sync_domain_model.py` is current; `sync_etl_process.py` reports the number of tests only, which is refreshed at the merge, as in `AGENTS.md`. All 47 items validate after the rehearsed archive)*
- [x] 5.6 `main` with steps 20b, 25, 28 and 30 taken in: the full suite of the merged tree *(2026-12-30 on `0cc4511`: 4,001 passed, 1 skipped, 2 xfailed of 4,004. The night after it changes only the two published files of the applications, and no test reads them)*

## 6. Release

- [x] 6.1 The operator, after a picture of the page and after steps 25 and 28 are on `main`: merge by day. The merged tree needs a full suite of its own *(2026-12-30, on the user's word, in the evening and after step 8s. The code is the tree `trial-22-with-8s` `c73b5c8`, full suite 4,031 passed, 1 skipped, 2 xfailed of 4,034; only `docs/`, `openspec/` and `AGENTS.md` differ from it)*
- [x] 6.2 The operator, after one good night and after the 60 and the 72 entries: draft the units with the reading of that day, look at the ones for a person, append *(2027-01-01, on the user's word: 473 entries, ledger 1,981)*
- [x] 6.3 Observe the next publication: the uids are in the file, one link of each form opens on the public page *(2027-01-02: the run of 03:00 published 473 unit uids; `#uid=` and `#application=…&uid=` of u-7c52ffd9da open on the public page; 62 notices, 4 for a person)*
- [x] 6.4 The operator: archive, after the four changes before it; rehearse it on a copy first *(2027-01-02, on the user's word, rehearsed on a copy)*
