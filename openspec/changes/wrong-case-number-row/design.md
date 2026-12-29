## Context

`pending_dataset._check_rows` refuses a page when one row is not a case row. The rule was made on 2026-12-24, when all 12 pages held case rows only. Five days later one cell of 3,676 rows was wrong. The rule protects against a page that changed its form,
and that protection must stay.

The same page still prints `11412054` with the same name and an earlier state (業已辦理公開展覽). So the wrong row is probably the newer state of that case, but nothing on the page proves it.

## Decisions

**D1. Set aside, never repair.** The row could be read as `11412054`, by its name. But five names stand under two numbers on a normal day, and "never repair absent data by inference" is a rule of this project. So the row gets no number, and a person reads it on the status page.

**D2. Only the number may be wrong.** The row must have six columns, its own district and a name that states land. The land is the difference between a case with a typing error and a line of another table. A row with the number 「無」 and the name 「甲」 still refuses the page. Nine
real cases have no land in their name; if one of them gets a wrong number, a person looks at it.

**D3. At most 3 on one page.** One cell is a typing error. Many are a changed column. The limit is for each page, as the limit of 5 lost applications is.

**D4. The key `set_aside` is optional.** It is `{district: [rows]}`, and it is written only when there is such a row. `row_counts` counts the case rows, so an older reader accepts the file. The check of a kept reading looks at these rows too.

**D5. The run record names the row each day, not only the reading.** A reading is kept only when an application differs. On a quiet day no reading is written, and the row still stands on the city's page.

**D6. A damaged number of a known case counts as lost.** The application is gone, and the limit of 5 counts it. The change log says so. The names of the rows in the run record show the reason.

## Risks

- *A person does not see the row.* The status page names it each day, but it gives no warning banner. The row is one case of 3,676, and its older row is still published.
- *The city uses a new form of number.* Then new cases are set aside until there are more than 3 on one page, and the reading is refused from then on. The status page names each one before that.
