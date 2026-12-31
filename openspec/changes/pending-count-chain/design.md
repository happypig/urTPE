## Context

**Actors.** The city prints 12 district pages. The pending lane reads them each night at 03:00 and publishes the daily file. A reader opens the page and asks where a number comes from.

**Boundary.** 12 pages -> reading (`pending/readings/`) -> dataset (`counts`) -> `viewer/applications.data.js` -> `mergeRows()` of the page -> **the block**.

**Measured on 2026-12-31, read-only**, with the code of the page on the published files (reading of 2026-12-30 05:58, payload of the gazette of 2026-12-23):

```text
3,676 rows printed on the 12 pages
   -1 row with a wrong case number (517-1, step 30)
   -3 rows that name a council meeting and no case
   -0 rows that repeat an application
3,672 applications = 2,116 in projects + 1,556 in 1,079 units without an approval
2,116 = 1,514 with an approval in the gazette (solid circle) + 602 without one (dashed circle, 403 projects)
  625 under review = 23 that the gazette already approved + 114 others in projects + 488 in 473 units
```

- 12 applications wait for a person: 5 are drawn in a project and 7 as a unit of their own. So the page has 1,079 units and the dataset 1,072. The block counts what the page draws.
- 1,514 applications and 1,459 rows of the gazette are two things: one approval can hold two cases. The block says "applications" in every line.
- The daily file holds 3,672 and 3. The 1 stands only in the reading and in `runs.jsonl`, and the number of printed rows is published nowhere. A sum of what the file holds proves nothing.

## Goals / Non-Goals

**Goals:** each number of the header has its way back to the pages of the city; a lost row shows.

**Non-Goals:** the numbers of a former day; the names of the rows that became no application.

## Decisions

### D1 The page computes, and the file gives the top

The lines from 「申請」 down come from `mergeRows()`, the function that makes the list. So the block cannot disagree with the list, also in the hours after a gazette, when the payload is newer than the daily file: the page then draws an application whose
project is gone as a unit of its own, and the block counts it there. *This replaces a point of the design of 2026-12-29, which drew no chain in those hours. A test makes this state.*

The page cannot know the lines above 「申請」. The dataset gives them, because it is the only step that sees both the rows and the applications.

### D2 Three new counts, no new version

`rows_printed`, `rows_set_aside`, `rows_repeated`, beside `meeting_labels_left_out`. `rows_printed` is the sum of `row_counts` of the reading and of its `set_aside`. `rows_repeated` is counted where rows become applications, and not as a remainder: a remainder
would make the chain add up by definition, and a lost row would read as a repeated one.

`SCHEMA_VERSION` stays 1. A new version refuses every kept reading, and an older page ignores a count that it does not know.

### D3 Two checks, and what the block says when one fails

1. `rows_printed - rows_set_aside - meeting_labels_left_out - rows_repeated` is the number of applications in the file.
2. The applications that the page draws are the applications of the file, each one once.

If one fails, the block gives the two numbers and one sentence, and no table. If the three counts are missing, the block says that the source gives no row count yet, and draws the lines from 「申請」 down. It never fails the page.

### D4 The form

A closed `<details>` in the header, after the line of the applications. Its panel opens over the page and closes again, so the header keeps its height, and a phone shows it in the full width.

| 步驟 | 申請 |
|---|---:|
| 更新審議辦理情形 12 個行政區頁面印出的列 | 3,676 |
| 案件編號有誤，暫不採用 | −1 |
| 審議會會議名稱，不是案件 | −3 |
| **申請** | **3,672** |
| 在核定單元內（681 個） | 2,116 |
| 　核定表已有核定（實心圓）／沒有（虛線圓） | 1,514／602 |
| 在沒有核定的單元內（1,079 個） | 1,556 |
| **審議中** | **625** |
| 　核定表已有核定／核定單元內其他／沒有核定的單元內 | 23／114／488 |

Below it: 其中 12 件的歸屬待人工確認. And a link to the gazette chain in `docs/release-diff.html`. That page gets a link back when the operator wants one (open question 5): it is a page of the gazette lane.

A line with 0 is left out, except 「申請」 and 「審議中」. The three terms of the last line always stand there: on 2026-12-29 two different sums gave 599 by chance, and two terms read as the wrong one.

### D5 The first counts

The lane builds the dataset only when the reading, the payload or the identity ledger changed, and new code is none of them. So after the merge the file has no such counts until the next change, or until a person runs `pending_applications.py build`. The run of
03:00 then publishes them. D3 covers the time between.

## Risks / Trade-offs

- [Steps 31 and 32 change `viewer/applications.js`] The block is one function of its own and one call.
- [Step 31 joins a case that the city moved to a new number] It changes how many numbers a project has. The block follows, because it counts what the page draws. Repeat the measurement after it.
- [A reader takes the block as a statement of the city] The first line names the page of the city, and the block says 本站.

## Migration Plan

Merge, then one `build` by hand on the operator's word, or wait for the next change. To go back: revert; the three counts stay in the file and nobody reads them.

## Open Questions

For the operator, each with a recommendation:

1. **Where does the block open?** (a) A small 「怎麼算的？」 at the end of the second line of the header; (b) a line of its own below the header, which takes about 24 pixels on every visit. Recommendation: (a).
2. **Does the block name the row with the wrong number?** Recommendation: no, only the count and the reason. The status page names it for us, and the row is an error of the city that it may correct any day.
3. **Does it say that 12 applications wait for a person?** Recommendation: yes, as one sentence. The page marks these cases already.
4. **The first counts:** a `build` by hand on the day of the merge, or wait? Recommendation: by hand, because a change of the city can take days. It is a live run and needs a word of its own.
5. **A link from `docs/release-diff.html` back to the page?** Recommendation: yes, but as text of the generator, so it appears with the next gazette and needs no run by hand.
