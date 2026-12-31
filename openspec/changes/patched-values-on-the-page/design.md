## Context

**Actors.** The city prints a gazette. The gazette cycle (`scripts/run_cycle.py`, 00:30) ingests it without a person. A person corrects values through the ledger. A reader opens the page from GitHub Pages or from `file://`.

**Events.** A gazette is ingested; the emission is published; the sweep or a repair rebuilds the payload with `--from-js`; the pending lane publishes the applications at 03:00.

**Boundary.** PDF -> parse -> cleanse -> ledger -> merge -> `projects.json`, `patched_values.json` -> `viewer/projects.data.js`, **`viewer/patched_values.data.js`** -> commit -> page.

**Measured on 2026-12-29, read-only.** The live sidecar exists since the ingest of 2026-12-27 and has the `generated_at` of the published payload, also after the rebuild of 2026-12-28 (`71ffe34`). Its 19 entries each find one
approval of the payload by 案名 and approval date, and the new value stands there. 案名 and date together name one approval each, for all 1,457.
The payload already holds the printed 案名 of every approval in `name_raw`, so 11 of the 17 published originals stand there too. It does not say which name was patched, or by what, and it has no original of a date, a stage, a count, a district or a parcel.

## Goals / Non-Goals

**Goals:** the page can read what was printed; the file cannot disagree with the payload without a reader of it seeing that; our notes stay with us.

**Non-Goals:** a change of the payload (O-D7), a change of the page in part 1, a reason text.

## Decisions

### D1 A file of its own, owned by the ingest

| | A. A file of its own | B. A field in the payload | C. In the daily file of the applications |
|---|---|---|---|
| Published | in one commit with the payload | in the payload | at about 03:03, hours after the gazette |
| After a `--from-js` rebuild | stays, and still fits: a rebuild keeps `generated_at` | the loader must carry it, or it is lost without an error | stays |
| Against a decision | no | O-D7 | mixes two lanes (O-D4, O-D5) |

A, decided by the user on 2026-12-29. It is a script (`window.PATCHED_VALUES = …`) and no JSON file, because the page also opens from `file://`, where it cannot fetch.

### D2 What the file holds

`schema_version`, `generated_at`, `published_date`, and `entries`. Each entry: `case_name` and `date` of the approval, both as the node shows them, `field`, `source`, `original`, `original_recorded`, `new`.

- **No `reason`, for any source.** The page shows the kind, the old value and the new value, and nothing else. A note that nobody reads there would still be published. A test puts a note into the ledger and looks for it in the file.
- **No date of the patch, no land core, no 編號.** The page needs none of them. 編號 is a coordinate and no identity.
- **No `stage_index`.** It is a number of the pipeline that follows 階段, and no page shows it. It is left out by name, so a new field of a later correction is published and not dropped without a word.
- **All steps of one field, in their order.** The last `new` is the value on the page. An entry whose original is not recorded stays, with no field and no value.
- One entry on each line, and LF, so a commit shows which value changed.

### D3 Who writes it

- The ingest, in both places where it writes the payload of the viewer: an explicit `--viewer`, and the sibling `viewer/` of the output tree. It writes this file **before** `projects.data.js`, because
  `write_projects_js` stamps the pages, and part 2 lets it stamp the version of this file too. If a run dies between the two files, their `generated_at` differ, and D5 draws no mark.
- Never a `--from-js` rebuild, and never a refused run. This is the rule of the sidecar.
- `scripts/write_patched_values_js.py`, by hand: for the first file, and after a change of the format. It takes the lock of `data/`, as the ingest does. It refuses (exit 2, nothing written) when the sidecar is
  missing or cannot be read, and when its `generated_at` is not the one of the viewer's payload: then the two belong to two ingests.
  Its result must be committed. An uncommitted owned path stops the next gazette (exit 6) and the publication of the sweep.

### D4 Who commits it

`scripts/publish_emission.py`, as the tenth emission path, and so `urtpe.cycle.OWNED_PATHS` holds it too. The sweep mode needs no change: a sweep never writes the file, and a changed one is a refusal there already, as for
each path other than the two payload files. `viewer/deploy.json` names it.

Both lists have a test that every path exists and is tracked. So the first file is a part of the commit of part 1. **If a new gazette is ingested before the merge, make the file again** in the live tree with the command, and commit it.
No test compares the published file with the published payload, because the cycle runs the suite in the gazette night, and a test of live data must not stop a gazette.

### D5 When the page draws a mark (part 2)

Three things must be true: the two `generated_at` are equal, exactly one approval of the payload has the 案名 and the date, and the value on the page is the last `new` of the field. If not, there is no mark and no error.

The version of the file in `index.html` must come from its content. The version of the payload changes only with the date and the two counts, so a browser could keep an old file after a new correction. This needs the
reference in `index.html`, so it belongs to part 2, together with the unversioned-reference report of `urtpe/viewer.py`. It has a version of its own and is not in `_SITE_ASSETS`: a new gazette must not make the scripts look changed.

### D6 The form of a mark (part 2, designed 2026-12-31 on the page of step 29)

A small 修正 behind the value, as a native `<details>`: a click, Enter or Space, and a tap open it, with no script of ours, and the pointer shows the same text as a tooltip. It opens **inside** its cell. A box above the table would be cut off, because
the table scrolls sideways (`.table-wrap`). It states the kind, the value of the gazette and the value of the site. The note of an `auto_fixes` entry stays in its own column, as before.

- **Where.** In the table, in the column of the field. The table has no column for 行政區, so its mark stands in the line below the title, when the project shows the corrected 行政區, and it names the approval. A field that the page does not show gets no mark. The graph and the list get none: the graph is a drawing
  of fixed widths, and each of its circles has a row in the table.
- **A change with no recorded original** has no field (D2), so the third condition of D5 cannot apply. Its mark stands in the column 自動修正.
- **「印為」 and 「讀得」.** The gazette prints a 案名, a date, a 行政區, a 地號 cell and two names. A parcel list, a count and a 階段 are what our reader took from it, so the page says 由核定表讀得 there.
- **Several steps on one field** are one mark: the first original, every kind, the last value.
- A long text shows the part that differs (`differingPart` of step 29).
- The kinds: 自動修正 (`auto_fix`), 人工修正 (`ledger`), 由另一期核定表補全 (`completion`), 由市府網站查詢補全 (`recovery`). An unknown one reads 修正.

The smoke check reads the file as a browser does: a damaged one stops nothing, because the gazette cycle runs that check.

## Risks / Trade-offs

- [The file is on `main` and no page reads it until part 2] It is small, and each ingest renews it. Part 2 then needs no ingest.
- [A person appends a correction and expects a mark at once] A correction reaches the payload with the next ingest, and the file with it.
- [Two open changes modify one requirement] The text here starts from the one of `find-new-cases`. Archive that one first; if the order changes, compare the bodies again.

## Migration Plan

1. Merge part 1 with the first file. The next ingest writes the file by itself.
2. To go back: revert the commit. No other file depends on it.

## Open Questions

None. The user looks at the page before the merge of part 2.
