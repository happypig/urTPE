## Context

See `proposal.md` for the motivation. The flow: the archived PDFs are read again, each is merged, and the report renders the
result. One note compares the newest ingested release with `viewer/projects.data.js`. The actors are the report generator (a
step of the daily cycle) and the reader of the published page. The report reads the payload and never writes it.

## Decisions

**D1. The comparison is a pure function in `scripts/release_diff.py`.** It takes the families of the read and the projects of
the payload, and returns the rows that the read lacks, the projects made by recovery, and both differences. The adapter only
writes sentences. The old code sat inside the renderer, so no test could reach it.

**D2. One key: `ReleaseRecord.content_key()`.** Each payload node becomes a `ReleaseRecord`. *Alternative:* `match_families`,
which pairs families for the release transitions. Rejected: it also pairs by project id, and the note must say which rows are missing.

**D3. Keys are counted, not only looked up.** Two part approvals can share a date and a land core. The nodes that were not
recovered use up the read's rows first, so a recovered twin is seen as missing.

**D4. The remainder is printed.** With today's full archive the 2026-11-12 gazette reads 676 projects and the payload of that
day holds 676: recovery made one, and the payload joined two families that the read keeps apart. The net is zero and
recovery alone does not explain it. The note says "1 not explained"; it does not guess the cause.

## Risks / Trade-offs

- [A 案名 without a land core falls back to the cell text on both sides] → the same rule as in the rest of the report.
- [The live page shows no note now, so the fix is not visible] → the real gazette of 2026-11-12 is checked by hand, and the
  tests hold its shape.
