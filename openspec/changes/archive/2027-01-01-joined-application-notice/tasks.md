## 1. Measurement (read-only)

- [x] 1.1 The 60 cases against the rule, the ledger and the applicants of all approvals (`design.md`)
- [x] 1.2 The parcel search for the 21 cases of the same applicant that have no strength, and their strength by D9 *(2026-12-29: 181 read-only questions, one second apart, none failed. Of the 22: 8 `parcels_most`, 4 `parcels_part`, 10 `parcel_named`)*

## 2. Tests first (offline; red before any implementation)

- [x] 2.1 The ledger: the evidence of a member, after a second entry, a split and a merge
- [x] 2.2 The draft of a joined case: the entry, the parcel of an earlier approval, and each refusal; the strength of a renamed case
- [x] 2.3 The dataset: the strength, and nothing for `land_core`, `manual`, other land or two names
- [x] 2.4 The record: the applicant against all approvals, the counts, a name without a count, the later number, no field without a project
- [x] 2.5 The page: the circle, the table, the note, the mark, the filter, a unit row, a missing count, a page without a joined case
- [x] 2.6 Acceptance: the command, an append to a temporary ledger, the dataset, the records and the page
- [x] 2.7 Confirm that 2.1 to 2.6 are red for the right reason *(2026-12-29: 54 of 59 red. Five were green, because they hold what must not change: the land rule, the two schema numbers, the file and the page without a joined case, the row of a project that is gone)*

## 3. Domain

- [x] 3.1 `urtpe/identity.py`: the strengths and `State.evidence`
- [x] 3.2 `urtpe/pending.py`: the draft of a joined case
- [x] 3.3 `urtpe/pending_dataset.py` and `urtpe/application_records.py`: the strength and the field

## 4. Adapters

- [x] 4.1 `scripts/identity_ledger.py`: `--strength`, and the other projects with the parcel
- [x] 4.2 `viewer/applications.js`, `viewer/app.js`; `python -m urtpe.viewer`

## 5. Proof and close

- [x] 5.1 With today's ledger: the dataset and `applications.data.js` are the same as before *(2026-12-29: equal to the live dataset, and to the published file byte by byte)*
- [x] 5.2 With all 60 on a copy of the ledger, through the command: exactly 60 records change, `problems()` is empty, and each case shows its notice in the graph, the table and the notes; no label is cut off *(2026-12-29: 60 records change, each in `project_id` and `joined` only; pending units 1,072 to 1,026; in Chrome each of the 60 shows its notice in the three places, 43 rows have the mark, no label is cut off and none covers another one, at 1482 and 504 pixels)*
- [x] 5.3 `docs/viewer/applications-page-design.md`: the field *(`docs/pipeline/domain_model.md` does not name the evidence of an entry)*
- [x] 5.4 Full suite; `openspec validate --all --strict`; both `sync_*.py --check`; rehearse the archive on a copy *(2026-12-29, on `2f86900`: 3,821 passed, 1 skipped, 2 xfailed of 3,824. After it one message of the command changed, checked with its six test files. The merged tree needs a full suite of its own. Rehearsal: + 4, ~ 1, and no line lost)*
- [x] 5.5 The file of the 60 entries for the user, one entry for each case *(git-ignored: `docs/temp.join-60-draft-not-yet.jsonl` of the main tree; it holds the 38 of the older file too, so append only this one)*

## 6. After the merge (the user's word for each step)

- [x] 6.1 The first good night after the merge publishes the same records as before *(2026-12-31 03:00: unchanged, published)*
- [x] 6.2 The user appends the entries; after the next night 60 records have the field, and the public page shows the notices *(2027-01-01: 60 records with the field, each with its ledger entry; the public page shows the notices)*
- [x] 6.3 Archive after `applications-publication` and `applications-in-the-viewer` (design, Migration Plan 5) *(2027-01-01, on the user's word)*
