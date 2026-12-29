## Context

- **Actors:** the reader of the public page; the operator, who decides each merge and each data step; the city, which prints two pages about a case and one gazette.
- **Events:** a gazette (new payload), the daily file of the applications at 03:00, the answers of the platform about open cases (seven days for one round).
- **Boundaries:** the page only shows. It computes no date, no state and no membership. The payload comes from the link step, which reads the cache; the daily file comes from `application_records.records()`. The flow is PDF -> raw.tsv -> clean.tsv -> merged.tsv -> projects.json (+ viewer).
- The form, the names and the rules are decisions of the user on a mock (2026-12-29). `docs/viewer/applications-page-design.md` §11 holds them with the measurements. This file holds only what the build adds.

## Goals / Non-Goals

**Goals:** each figure on the page belongs to the case that its section names; one form for every row; the names of the city; no warning gets lost; the page without application data does not change by one character.

**Non-Goals:** new questions to the platform (step 26); a new form for the list, the dashboard or the about page; a change of the project object `rewards`, which other consumers read.

## Decisions

### D1. `rewards_by_case` on the current node, always by case number

The figures have two fields, `implementation` and `implementation_by_case`, because the second came later. One field is enough here: `{case_id: payload}`, also for one case. It stands on the current node only. On every node it would be about 390 KB for data that no part of the page shows.

*Not chosen:* to change `rewards` of the project. The dashboard and `approved-case-supplies-card` depend on its rule. *Not chosen:* the daily file as the carrier: it speaks of applications, and an approval is no application.

The field is assigned on every answered run and set to empty on the other members, as `rebuild-renews-cached-values` asks. The loader of `--from-js` and the graph builder carry it, otherwise the next rebuild drops it without an error.

### D2. The page says "this site has no …", not "the case has no …"

For 23 current approvals the cache has no rewards: the city answered 21 of them with nothing, and nobody asked about the other two. The payload does not say which. So the text speaks of this site: 「本站沒有這個案件的獎勵資料」. It is also true for a payload that was built before this change.

### D3. Dates of a row with several cases

18 projects have a current row for two or more cases. Their dates are equal, except in one project (吉林508: three of 25). One card shows them. A date that differs shows both values with their numbers. The prototype showed the later one without a word.

### D4. The table of a split unit stays

`implementation_by_area` holds the newest record of each area. In 4 of 19 units one area has its newest case on an older row of the gazette. The table stays, because each column names its case and its approval date (step 8k). It has the whole width of the section: in one of three columns a reader at 1280 pixels saw no value at all. A field with 0 in every area is not listed. It is the only place where a section shows another case than the current one, and the
spec says so.

### D5. A number of another form

`caseOrder()` gives 0 for `20120612`. With "the same or higher" a 0 would be newer in a project whose approvals have no number either. So a number of another form never decides; the date does.

### D6. The gate

The title of the page changes in `init()` behind `hasApplications()`, and not in `index.html`, because the page without the file must stay as it was. New styles stand in the block of the applications. The header holds links, so it is markup now: every value goes through `escapeHtml`.

### D7. Order of the commits

This change, the red tests, the names (one commit, with the existing tests that hold a name), the form, the field, the documents. The names come before the form, so no new text is written twice. A test that says "this word does not show" must get the new word in the same commit, or it passes for the wrong reason.

One assertion is turned round on purpose. Step 16 forbade 「執行階段」 in the block of a case under review, because the name could say that the case is under construction. The user decided on 2026-12-29 that the cards have the names of the city's tabs. The section says that the case is under review, and that its data can
change.

## Risks / Trade-offs

- The dates card gets shorter (median 26 to 10, three or fewer in 174 projects), and in 412 projects 建照, 開工 or 使照 leave the cards. → The graph still shows them.
- 18 open cases of projects have no figures and no rewards until step 26 has asked. → The section says 未讀取. Step 26 should be on `main` some days before this change.
- The mark 更新審議辦理情形仍列審議中 is long, and the name of the project gave way to it in the list. → The list has the short mark 仍列審議中 with the full text as its tooltip (the user, 2026-12-29). The graph and the detail keep the full text, so a phone shows it too.

## Migration Plan

1. Steps 25 and 28 reach `main`. Take `main` into the branch, run the full suite again.
2. In one sitting, on the user's word: merge, backup, rebuild of the payload from the cache under the lock, proof that only `rewards_by_case` differs, publication, `check_deploy.py`. Not on a Tuesday evening, and finished before 23:30.
3. The way back: `git revert` of the merge and of the payload commit together.

## Open Questions

None for the build. The user has not yet seen every derived name (核定專案 for the first kind of row, 辦理情形記載, 進度查詢記載); the finished page shows them.
