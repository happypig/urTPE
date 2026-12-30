## Context

**Actors.** The operator is the only one who appends to the identity ledger. The pending lane reads the city's list each day at 03:00, builds the dataset and publishes the daily file. The gazette cycle runs at 00:30 and can approve a unit. A reader keeps links.

**Events.** The operator appends uids for units; the city adds an application to a unit, corrects a number or a name; a gazette approves a unit; the operator appends the approvals, days later; the gazette cuts a unit out again.

**Boundaries.** The gazette path stays as it is: PDF -> positional parse -> raw.tsv -> cleanse -> clean.tsv -> similarity merge -> merged.tsv -> projects.json (+ viewer). This change reads the payload, a reading of the city's list and the ledger. The rules are pure (`identity`, `pending`, `pending_dataset`, `application_records`); reading and writing stay in the scripts.

**Words.** A *waiting uid* is a uid that holds applications and stands on no project of the payload. Most have no approval at all. One whose approvals the gazette dropped is a waiting uid too.

## Measured on 2026-12-29 (read-only, payload of the gazette 2026-12-17, reading of 2026-12-24)

| | |
|---|---|
| Pending units, under review | 1,072, 473 |
| Applications of the 473 | 775; 263 units have one, 144 two, 66 three or more |
| Units with a closed case beside the open one | 137 |
| Units with several land cores (another parcel count) | 69 |
| Units with two applicants under review at once | 0 |
| Units with a number that is printed for two cases | 4 |

**Backtest: does a unit keep its uid when a gazette approves it?** Projects were hidden from the payload, each pending unit got a uid in memory, and the projects came back.

| Hidden | Projects that came back | Take the uid of their unit | For the operator | Second uid without a word |
|---|---:|---:|---:|---:|
| first approval after 2023-01-01 | 152 | 151 | 1 | 0 |
| first approval after 2015-01-01 | 485 | 479 | 6 | 0 |
| five real steps, 2026-10-28 to 2026-12-17 | 5 | 5 | 0 | 0 |

The six are units whose land has two names (`166-2` and `168-3` of 振興), so two pending units fit one project. In the real steps one more thing came: 萬隆519 had a uid already, and a pending outline of it fitted after a new gazette. That is a merge.

*Limits.* There is one reading, so the city's corrections of a pending number were not measured. The backtest uses today's list for old gazettes.

## Goals / Non-Goals

**Goals:** a link to a unit that survives a new number and the approval; no second uid for one unit without a word; nothing worse on the page on any day.

**Non-Goals:** a uid for the 599 units without a case under review; a choice between two uids; another land rule; an entry in the ledger; one form of the detail (step 29).

## Decisions

**D1. A uid that stands on no project does not place an application.** Today `_placed()` gives such an application the action `unit` with an empty project. It cannot know a project, so the land rule places it, as it does without an entry. Three results follow:

- the rule says pending: the application stays in its pending unit, and the unit has the uid;
- the rule says a project: the application stands in it. This is the time between the gazette and the operator's append, and without this rule the applications would leave the approved project for days;
- the rule leaves it to a person: so it stays.

The dataset keeps the waiting uid of a placed application in `placement.waiting_uid`, as evidence. *Alternative:* a special case for uids without an approval. A project that the gazette drops gives the same rows of one application, so the wider rule is also the simpler one.

**D2. A uid on two projects places an application only when the rule names one of them.** Otherwise a person decides. Today it gives the same empty project (萬隆519 and 萬隆623 were such a pair until 2026-12-27).

**D3. The uid joins, then the land.** `pending_units()` first puts the applications of one uid together, also when their land differs, because a person can have joined them. Every other application joins by the land rule, and it is compared with each name that the ledger holds for the uid, also of a number that the city does not print any more. So a corrected
number stays in its unit. An application that fits two waiting uids stands alone and is one for a person. Without an entry the groups are the ones of today.

**D4. The draft of the units is a mode of its own.** `draft --units --reading <file>` drafts for units and for nothing else. The output of `draft --reading` stays as it is, and its entries go first. An entry holds all applications of the unit, the closed ones too, with the evidence `land_core`. These go to the operator, with the reason:

- a number that is printed for two cases (4 units today): O-D11 says that a doubtful unit waits;
- two applicants under review at once;
- the land of the unit is one that the ledger holds for a project. A person joined a case of another parcel count (step 25), and the city can print the same case under a new number. The land rule leaves it outside, so a new uid would be the second one;
- the land is one that only an approval of the ledger states: the project has another name and other parcels now, or the gazette dropped it. This was true for 0 of the 469 units on 2026-12-29, but the draft is repeated with each reading;
- the land fits two waiting uids.

`draft --units --reading <file> --application <case_id>` drafts such a unit by hand, with an empty reason. `--uid <uid>` gives it to a unit that has a uid. When the unit has another waiting uid, this is a merge.

**D5. The approval takes the waiting uid.** `identity.draft()` compares each project without a uid with the names of the waiting uids. It reads the ledger only, because the operator can draft without a reading. Exactly one uid that fits by land core, and fits no other project: the approvals are assigned to it. Two uids, a fit by one parcel only, a uid that fits
two projects, or a uid with approvals that no record matches: the operator decides. `--project <id>` by hand refuses a silent choice too: it asks for `--uid <uid>`, or `--uid new`.

**D6. A merge can be drafted.** `draft --project <id> --uid <uid>` for a project that has a uid drafts the merge of the waiting one into it, with an empty reason. The older uid is retired and still opens (step 28). The tool had no draft for a merge, and one of the five real gazettes needed it. A uid that stands on another project is refused. The draft of the applications lists each
one whose waiting uid must be merged.

**D7. The file.** A unit gets `uid`. In the time between the gazette and the append, the list `project_uids` names the new project with the waiting uid of its applications, when it is exactly one. So `#uid=…` opens on every day. When the project has a uid of its own, the note of the run says that a merge is due. Two waiting uids in one project without a uid: none is named, and the
note says so. A uid never stands on a project and on a unit; the project goes first. `problems()` reports a uid that stands twice, and an application that has a placement and no project. Neither can come from ordinary data, because a finding stops the publication.

**D8. The link of a unit is `#application=<id>&uid=<uid>`.** The application goes first, as in every link that holds one, and the uid is the fallback. A copy of an older page reads `application` as today. `#uid=<uid>` alone also opens. The tooltip of a unit has words of its own.

**D9. No schema number changes.** A new number of the dataset refuses every kept reading. Each new key stands only where a waiting uid is, so a ledger without one gives the same bytes.

## Functions that this change touches

| File | Function | What |
|---|---|---|
| `urtpe/identity.py` | `waiting()`, `_waiting_uid()` new; `draft()`, `draft_by_hand()` | the waiting uids and their names; an approval takes one; the merge |
| `urtpe/pending.py` | `pending_units()`, `PendingUnit`; `draft_units()`, `draft_unit_by_hand()` new; `_single_uids()`, `draft_applications()` | the group by uid; the draft; a uid that this draft gives to a project; the merge that is due |
| `urtpe/pending_dataset.py` | `_placed()`, `_unit()`, `build()` | D1, D2, D3 |
| `urtpe/application_records.py` | `uid_list()`, `uid_note()`, `document()`, `problems()`, the words of a reason | D7 |
| `scripts/identity_ledger.py` | `make_draft()`, `print_status()` | `--units`, `--uid`, the number of waiting uids |
| `scripts/pending_applications.py`, `scripts/publish_applications.py` | the text of the build, `make_files()` | the merge that is due; the entries for the list |
| `viewer/applications.js`, `viewer/app.js` | `addUids()`, `uidLink()`, `rowHash()`, `openFromHash()` | D8 |

## Risks / Trade-offs

- **The city uses a number again for other land.** → The entry holds the name, and `other_case()` leaves the application to a person, as today. When it was the only application of its unit, its row keeps the uid, so the link still opens it with the mark 待人工確認.
- **A pending unit is no fact of the city.** The land rule joins applications, and it can be wrong. → The operator can split or merge, and an old uid still opens. The 1,072 units are grouped this way on the page today.
- **The draft gets old.** A gazette between the draft and the append can approve a unit, and the append does not see it. → The draft is made on the day of the append. A unit that was approved in between has a waiting uid, and D5 takes it.
- **New units come with each reading.** → This is a regular act of the operator, as with new projects. A unit without a uid looks as today.

- **The page is quicker than the draft.** Between the gazette and the append, the list names a new project with the waiting uid also when its case names one parcel of the project only. The draft gives such a project to the operator. If the operator then decides for `--uid new`, a uid that was public for some days
  changes its row. → No such project came in the backtests. The operator sees the public uid before the decision, and a kept link with the application still opens.

## Migration Plan

1. Merge by day on the operator's word, after steps 25 and 28 are on `main` and published. The files stay the same, because no waiting uid exists.
2. After one good night, and after the 60 and the 72 entries: the operator makes the draft of the units with the reading of that day, looks at it, and appends it.
3. The next run at 03:00 publishes. Check: one uid for each unit under review that was drafted, `problems()` is empty, one link of each form opens.

**Rollback:** revert the merge **before** the first append. After it, the old code would show the units as rows of one application, so withdraw the entries first.

Archive after `applications-publication`, `applications-in-the-viewer`, `joined-application-notice` and `project-uid-on-the-page`.

## Open Questions

None. The operator read the words of the tooltip with a picture on 2026-12-29 and changed 「這個編號不變」 to 「這個編號原則上不變」, because a merge of two units retires one number. The text of a project, which came with step 28, says the same now.
