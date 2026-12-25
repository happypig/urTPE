## Context

The actors are a reader of the public viewer, and step 14b, which will write the data. Two files will hold applications. The payload holds those of the approved projects (`links.applications`), and changes with a gazette. The daily file
(`window.APPLICATIONS`) holds the units without a project and what the payload does not have yet. So the two have different ages, and a project can get an application from either.

The present viewer already draws a case without a gazette row as a dashed circle (`links.orphan_nodes`). It says 「(未核定)」 and a word that the pipeline derived from the city's status.

A mock with all real data was checked on 2026-12-25 (1,762 rows, 3,667 applications). This change builds that form.

## Goals / Non-Goals

**Goals:** one list and one graph for approvals and applications; a pending application never reads as an approval; each statement names its source and its time; no change at all without the data.

**Non-Goals:** no data, no publisher, no UID, no new source of truth. The viewer computes no date, no membership and no state.

## Decisions

**D1. One gate for everything.** `hasApplications()` is true when the payload has `applications_observed_at` or when `window.APPLICATIONS` is there. The scripts ask only this, and the page gets the class `with-applications`, so also the styles
of existing parts are behind it. With the payload of today and without the gate, the page would say 「更新處列表未刊載」 for about 2,000 cases, and that is false. *Alternative:* show each part when its field is there. Then a half-filled
payload shows half a page, and no single test can prove that nothing changed.

**D2. A script of its own, `viewer/applications.js`.** It holds what an application is and how it reads. `app.js` keeps the list, the graph and the detail, and calls it at a few places. *Alternative:* all in `app.js`, 300 lines more in the
largest file of the viewer.

**D3. The key is the case number and the 行政區 of the page that prints the row (O-D14).** The viewer uses it to put an application on the node that already draws the case, and to drop an application of the daily file that the payload also
holds. It never matches by the number alone, because four numbers name two cases each, and never by a name, because the city corrects names. Measured on the 2,066 applications of the payload: the same places as by number and name. So the data
does not say where an application is drawn. `application_id` is opaque: it stands in links and in the member lists, and nothing is read out of it.

**D4. The words of the page, and never a word of ours for a state.** The label of a dashed circle is the last part of the status that the city prints. When it says 核定, 核准 or 執行階段, it is 「列表記載「…」」, because the gazette is the only
source of an approval here. The two 目前辦理情形 columns differ by their source only: 更新處列表 and 審議平台. The page never picks one as "the" status.

**D5. The order is the date that a reader can check.** A project stands at its latest approval, a unit at the application date of its newest case under review. The kind of the case selects the date (O-D12). A unit without a date stands at the
month of its case number, for the order only; the row says that the date is not recorded.

**D6. A circle without any date stands after the last dated row with a lower case number.** Before, it stood above every approval. The number is an order and never a date.

**D7. A link names an application, not a unit.** A unit has no durable id, so its link is `#application=<application_id>` of its newest application. It still opens after the approval, inside the project. A link that finds nothing says so and
opens nothing else.

**D8. The time of the data is on the page.** The header names the two readings. A line above it warns when the daily file is missing, when its time is unknown, or when it is 36 hours old or older, the limit that the status page uses for the
pending lane.

**D9. The new rules live in a capability of their own.** They contradict a rule of today at a few points: the label 「(未核定)」, the place of a circle without a date, the marks of a list row, the header and the order of the list, and the rows and
columns of the record table. The requirement `The page without application data` names all of them. *Alternative:* modify the requirements of four specs. They would then describe a page that nobody sees before step 14b.

**D10. The name of a row gives way, and never a mark.** The row of the mock cut off what did not fit. Measured on the 1,762 rows: at a width of 1280 pixels 28 rows lost a mark, 15 of them a warning; at 1024 pixels 787 rows. The whole name stands
in the title of the row and in the detail.

**D11. The words decide, also for a case under review.** 45 applications are 申請報府核定中. The mock printed this phrase alone, and a label with 核定 beside a circle reads like an approval. It now stands in 列表記載「…」, as design §3 says. The user agreed on 2026-12-25.

**D12. The first state after 14b is a file with everything.** No payload holds an application until the next emission, so the daily file holds all 3,667. The viewer needs nothing for it: it finds the circle of each application by its key. The
file holds what the payload does not hold, so with the file the number is always the total of the city.

**D13. A date is compared as a date.** The platform writes `2016/09/12`, and the older code compared it as a text with `2016-11-03`. So 13 pairs of circles and execution dates stood the wrong way round. The user decided on 2026-12-25 to
correct this for the page without application data too. It is a commit of its own, because it is a fix of the rule in `virtual-milestone-nodes` and no part of this change.

## Risks / Trade-offs

- [The payload gets the fields and the daily file is late] → the page works with the payload alone, says that the units are missing, and gives no total of the city.
- [`viewer_smoke.js` stops a gazette after 14b because the header has another text] → the check accepts both texts now, and a test runs it on the fixture with applications.
- [Both files of the fixture come from one reading] → tests change the times and one name by hand. Nobody has seen two real ages side by side.
- [A name of a private person is printed] → the page prints names as the city does (O-D12). The fixtures in the repository hold companies only.

## Migration Plan

The page changes when step 14b writes the data. Rollback of this change alone: `git revert`, then `python -m urtpe.viewer`.

## Open Questions

None for this change. 14b decides the names and the publisher of the daily file.
