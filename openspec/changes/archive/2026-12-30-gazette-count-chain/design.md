## Context

`gap_sentences()` (change `gap-note-one-key`) compares the report's read of a gazette with the viewer's payload of it, with one identity for a record on both sides. It answers "why is there a difference". It does not show the way from the PDF to
the viewer when there is none, and it can miss a difference.

## Decisions

**D1. A section of the report, not a page (the user, 2026-12-25).** Only the generator of the report holds the PDF read after each gazette. A section needs no new owner, no new owned path and no entry in `viewer/deploy.json`.

**D2. Every number comes from its source.** The printed rows are the highest 編號 that the PDF prints, over the rows that were read and those that were excluded; the document numbers its rows from 1 without a gap, and the completeness gate holds
that. The read comes from the merge. The recovered rows come from the comparison of the records. The last line comes from the payload. A printed count that was calculated as read plus excluded, or a recovery that was calculated as payload minus
read, would always add up and would prove nothing.

**D3. The test is the partition, not the totals.** Take the recovered rows that the read lacks out of the payload, and drop the projects that are then empty. The remaining groups of record identities must equal the groups of the read, counted with
multiplicity. That implies that both totals agree, and it finds the case that totals hide: one project too many and one too few. Measured 2026-12-25 on the gazette of 2026-12-17: with the ledger of the ingest 0 groups differ of 681; with
one more confirmation, one group only in the read and two only in the payload.

**D4. A reason is proved or not given.** The payload's `generated_at` is the time of the ingest: a `--from-js` rebuild keeps it (`urtpe/cli.py`; four rebuilds of 2026-12-23 kept 04:02:51). Entries of the ledger with a later `at` are not in the
payload. The generator merges the same rows again without them. Only when that partition equals the payload's does the section name them as the reason. An entry can hold an earlier `at` than the moment of its append; the reason is then "not known",
which is less, but not wrong.
*Rejected:* to name each later entry without the second merge. A correction of one date and a lost project on the same day would then read as cause and effect.
*Rejected:* to compare with `data/ledger_outcome.json`. It gives counts of entries, is git-ignored, and adds nothing to the second merge.

**D5. A chain that does not hold is not drawn, and the page is still published.** The exit code stays 0, because the other sections do not depend on the payload. The same holds when there is no readable payload, or when its gazette is not in the
archive: the section says so.

**D6. The step of the recovery is always in the chain, also with 0.** The requirement of the note forbids a *sentence* about recovery when there is no difference. A row of the table with 0 is the statement that this step added nothing.

**D7. No time of the payload in the text.** The publisher compares the report with the committed one and ignores only its own stamp. A date of an appended correction is stable and may be shown.

**D8. The section is the first one.** The two counts are the first thing that a reader compares. The other sections move by one number; their ids stay. Nothing links to a section of this page (searched 2026-12-25 in `viewer/`, `docs/`, `scripts/`
and `tests/`).

## Risks

- **A stricter test draws the chain less often.** A record whose 案名 has no land core falls back to its 地號 cell, and two prints of that cell would read as two records. The section then says that the cause is not known. On the two gazettes of the
  proof this does not happen.
- **The second merge costs time.** It is about one second and runs only when the chain does not hold and a later entry exists. It reads no PDF.
