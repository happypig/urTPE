"The operator" marks a task that needs the operator's word on that day. No test counts live data (U-D12), no test reads the live ledger or the published files, and no test reaches the network. Red tests never go to `main`. Nobody appends an entry for a unit before this code is on `main`.

## 1. Measurement (read-only, done before the design)

- [x] 1.1 The units under review, and a backtest of the rule on hidden projects and on five real gazette steps (`design.md`, "Measured")

## 2. Tests first (new files `tests/test_unit_uid.py` and `tests/test_unit_uid_page.py`; offline; red before 3)

- [ ] 2.1 Domain, the dataset: a uid without an approval; the days between the gazette and the append; a project that has another uid; a uid on two projects; a project that the gazette dropped; the group by uid, by land, by a name of a number that is gone; land that fits two uids; without such an entry the same bytes
- [ ] 2.2 Domain, the draft of the units: a new unit with its closed cases; a unit that has a uid; a unit without a case under review; the four reasons for a person; by hand, with a uid, and as a merge
- [ ] 2.3 Domain, the draft of the approvals: one waiting uid by land core; two; by one parcel only; a uid that fits two projects; by hand without and with a uid; the merge into a project, and its refusals; the applications of the same draft
- [ ] 2.4 Domain, the file: the uid of a unit; the project between the gazette and the append; a uid never stands twice; the note about a merge; `problems()`; without a uid of a unit the same bytes
- [ ] 2.5 Adapter: the command `draft --units`, its options and refusals, the append of its output; the text of `status` and of the build
- [ ] 2.6 Acceptance: the page (node harness): each scenario of `viewer-applications`; and from the command to the page
- [ ] 2.7 Confirm that 2.1 to 2.6 are red for the right reason, and name the ones that are green because they hold what must not change

## 3. Domain

- [ ] 3.1 `urtpe/pending.py`: the group by uid. `urtpe/pending_dataset.py`: the placement and the units
- [ ] 3.2 `urtpe/identity.py`: the waiting uids, the draft of the approvals, the merge
- [ ] 3.3 `urtpe/pending.py`: the draft of the units, and the merge that is due in the draft of the applications
- [ ] 3.4 `urtpe/application_records.py`: the list, the note, the file, its check, the words of the new reason

## 4. Adapters

- [ ] 4.1 `scripts/identity_ledger.py`, `scripts/pending_applications.py`, `scripts/publish_applications.py`
- [ ] 4.2 `viewer/applications.js`, `viewer/app.js`; replace the two tests of step 28 that say that a unit has no uid; `python -m urtpe.viewer`

## 5. Proof and documents

- [ ] 5.1 With today's ledger: the dataset and the daily file are the same as before, byte by byte
- [ ] 5.2 With all units under review on a copy of the ledger, through the command: the same pending units, members and possible pairs; only uid fields are added; `problems()` is empty; each link opens its unit in Chrome
- [ ] 5.3 The backtest again, through the real functions: no second uid without a word
- [ ] 5.4 `docs/viewer/applications-page-design.md`, `docs/pipeline/etl_process.md` if it names the draft; a patch for `AGENTS.md` for the operator; the state of the board rows to the session that writes the board
- [ ] 5.5 Full suite (one at a time in all sessions), both `sync_*.py --check`, `openspec validate --all --strict`, the archive on a copy after the four changes before it

## 6. Release

- [ ] 6.1 The operator, after a picture of the page and after steps 25 and 28 are on `main`: merge by day. The merged tree needs a full suite of its own
- [ ] 6.2 The operator, after one good night and after the 60 and the 72 entries: draft the units with the reading of that day, look at the ones for a person, append
- [ ] 6.3 Observe the next publication: the uids are in the file, one link of each form opens on the public page
- [ ] 6.4 The operator: archive, after the four changes before it; rehearse it on a copy first
