"The operator" marks a task that needs the operator's word on that day. No test counts live data (U-D12), no test reads the live ledger or the published files of the live tree, and no test reaches the network. Red tests never go to `main`, because the gazette cycle runs its suite.

The branch `uid-on-the-page` starts from `join-other-count` (`089fd99`), so the code of step 25 is in it (the user's word of 2026-12-29; it replaces "the code waits until step 25 is on `main`").

## 1. Measurement (read-only, done before the design)

- [x] 1.1 The size and the time of the list, the doubtful projects, and what happened to `project_id` and uid in the last six gazette changes (`design.md`, "Measured")

## 2. Tests first (new files `tests/test_project_uid_file.py` and `tests/test_project_uid_page.py`; offline; red before 3)

- [x] 2.1 Domain: `uid_list()`: a settled and a partial project; a project without an application; a project without a uid; two uids in one project; one uid on two projects; a chain of two merges; an empty ledger. Ledger states made in the test
- [x] 2.2 Domain: the file: one project on each line, sorted; the same bytes when the projects come in another order; `parse()` gives the list back; a document without a list is the file of today, byte for byte; `problems()` finds nothing new
- [x] 2.3 Adapter: the publisher in a temporary repository: the list comes from the ledger whose digest was checked; an appended uid is in the next file; a doubtful uid is left out, the exit code is 0, and the note names the project; the published list and the digest come from one read of the ledger
- [x] 2.4 Adapter: the daily command keeps the note of a good publication and nothing else of its output; no note when nothing is in doubt; after a failure the error stands first, and an error alone reads as before; the status page prints it in the row of the run
- [x] 2.5 Acceptance: the page (node harness): each scenario of `viewer-applications`: the title, the search with a current and a retired uid and with a number that a uid holds, each form of the link, a renamed project, a missing file, a unit; the uid is escaped like every text of a file
- [x] 2.6 Confirm that 2.1 to 2.5 are red for the right reason, and name the ones that are green because they hold what must not change *(2026-12-29: 34 of 44 red: no function, no field, no link, no note. Ten were green: no text about uids on a good day, an error alone, no uid in the list or for a project that the page does not have, a project without a uid, a search for a number, an unknown uid, an old link, an application link, and the page without the file)*

## 3. Domain

- [x] 3.1 Read `application_records.py`, `identity.py` and `viewer/applications.js` of step 25 again; correct the design where they changed *(2026-12-29: no signature that this change uses is different; `joined` and `State.evidence` are new and stay out of the list. The search rule D9 is new)*
- [x] 3.2 `urtpe/application_records.py`: `uid_list()`, `document()`, `data_file()`

## 4. Adapters

- [x] 4.1 `urtpe/identity_store.py`: a reader that takes a text; `load_entries()` uses it, with the same errors
- [x] 4.2 `scripts/publish_applications.py` and `_publish()` of `scripts/pending_applications.py`
- [x] 4.3 `viewer/applications.js`, `viewer/app.js`, `viewer/app.css` (behind `.with-applications`), then `python -m urtpe.viewer` for the new `?v=`

## 5. Proof and documents

- [x] 5.1 On copies: the publisher makes the file from the live payload and a copy of the ledger; every application record is the same as in the file of the day; the length of the whole run *(2026-12-29, read-only on the live files and on a copy of the ledger: without the list the new file is equal to the published one of today, byte by byte; 680 projects, 680 different uids, no note, 44,106 bytes more; the files are made in 1.6 s)*
- [x] 5.2 `node scripts/viewer_smoke.js` with and without the folder of the daily file; the page in a browser, wide and narrow; a picture and the words of the page for the operator *(2026-12-29: both smoke runs are good. In Chrome, at 1440 and 504 pixels, each of the 680 links `#uid=…` opened its project with one selected row, no title was wider than its place, and no error came; 60 old links and 60 links with a changed name opened too. Four pictures for the operator)*
- [x] 5.3 `AGENTS.md` (the entries of the identity ledger, the publication and the page), `docs/viewer/applications-page-design.md` §5, `docs/pipeline/etl_process.md` and its page; the state of the board rows goes to the session that writes the board
- [x] 5.4 Full suite (one at a time in all sessions), both `sync_*.py --check`, `openspec validate --all --strict` *(2026-12-29, on `6e8ab22`: 3,865 passed, 1 skipped, 2 xfailed of 3,868. After it only documents changed. The archive was rehearsed on a copy after the three changes before it: + 4, and no line lost)*

## 6. Release

- [x] 6.1 The operator, after a picture of the page and after the merge of step 25: merge by day, not on a Tuesday evening. The merged tree needs a full suite of its own *(2026-12-29: the operator saw the pictures and approved the place, the style and the words. 2026-12-30: `main` with step 25 is in the branch; the merge itself is still a word of the operator)* *(2026-12-30, 08:13, `7d0eb85`, on the operator's word; the suite on the same tree: 3,893 passed, 1 skipped, 2 xfailed of 3,896)*
- [x] 6.2 Observe the first publication with the list: the commit adds the list and nothing unexpected, `check_deploy.py` is fresh, one link of each form opens on the public page *(2026-12-31, `be5a5d4`: 680 UIDs for 680 projects, no note; on the public page the uid alone, project and uid, the old project link, a changed name with a uid, an unknown uid and a project without a uid all give the correct page)*
- [x] 6.3 The operator: archive, after `applications-publication` and `applications-in-the-viewer`; rehearse it on a copy first *(2026-12-31, on the operator's word)*
