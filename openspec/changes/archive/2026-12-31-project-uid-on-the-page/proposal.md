## Why

A reader who keeps a link to a project loses it when a gazette renames the project or joins it with another one. The page names a project by its `project_id`, and the pipeline makes that id from the land of the latest approval. In the last six gazette changes nine ids
went away (seven of them in the gazette of 2026-10-28), and a link to an old id opens nothing. The operator gave each of the 680 projects a permanent `project_uid` on 2026-12-27, but it stands only in the identity ledger, outside the
repository. No published file holds it, so no reader can use it (optimization board, step 28, item O18).

The first plan was to publish the uid with the applications inside the payload. The user decided against that part on 2026-12-29 (O-D17), so the daily file of the applications is the only carrier. It is made each night, and it needs no new gazette.

## What Changes

- The daily file `viewer/applications.data.js` also holds a list "project to uid", and the uids that a merge has retired.
- A project whose uid is in doubt stands without one. The publication goes on, and the record of the run names the project. The status page shows it.
- The page shows the uid beside the title of a project, finds a project by it when the search starts with `u-`, and opens `#uid=<uid>`.
- Selecting a project writes `#project=<project_id>&uid=<uid>`. The uid decides first, and the `project_id` is the fallback. Each old link still works.
- Without the application file the page stays the page of the approvals, and nothing of this shows.

Not in this change: a uid for a unit under review (step 22), a uid in the payload, the dashboard, an entry in the ledger.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `applications-publication`: the daily file carries the uids of the projects, and a doubtful one is left out and named
- `viewer-applications`: the page shows a uid, finds it, and opens a link with it

Both capabilities stand only in open changes today (`applications-publication`, `applications-in-the-viewer`). So this change adds requirements and modifies none, and its archive comes after those two.

## Impact

- `urtpe/application_records.py`: a new function for the list; `document()` and `data_file()` write it. No new schema number.
- `urtpe/identity_store.py`: the reader of the ledger also takes a text, so that the list comes from the bytes whose digest was checked.
- `scripts/publish_applications.py`, `scripts/pending_applications.py`: the note about a doubtful uid.
- `viewer/applications.js`, the search and the link reader in `viewer/app.js`, `viewer/app.css`, and the new `?v=` in `viewer/index.html`.
- Size: 680 lines, 44 KB before compression, beside a file of 3 MB. It adds no request and no step to the gazette night.
- **Order:** step 25 changes `application_records.py` and `viewer/applications.js` first. This change is built on its branch (`join-other-count`, `089fd99`; the user's word of 2026-12-29), so a merge of this branch also carries step 25. The merge comes after the one of step 25.
