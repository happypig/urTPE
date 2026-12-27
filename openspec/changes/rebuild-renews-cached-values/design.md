## Context

Pipeline: PDF -> positional parse -> `raw.tsv` -> cleanse -> `clean.tsv` -> similarity merge -> `merged.tsv` -> `projects.json` and the viewer payload. A rebuild (`--from-js`) starts at the emitted payload and runs only the link step
again. The actors are the gazette cycle, the weekly sweep and a person after a refresh by hand; the reader sees the result in the viewer.

The loader restores each optional field, so that a rebuild *without* `--links` loses nothing. The link step assigns the links, the base area and the areas of a split unit on every run. It did not do so for three others:

| Field | Before | Effect |
|---|---|---|
| `implementation` of a node | set only when empty | the reloaded figures stayed for ever |
| `implementation_by_case` of a node, both cards of a project | set only when the cache has records | they stayed after the last record was gone |
| the flag `片段家族合併候選` | added, never removed; same target means "already there" | old evidence and an old number stayed |

## Goals / Non-Goals

**Goals:** a rebuild and an ingest that read the same cache write the same project.

**Non-Goals:** another rule for which case supplies the figures; the other review flags (each of them has its own clearing already); a new field that says when a figure was read.

## Decisions

**D1. The link step assigns, the loader stays as it is.** *Not chosen:* the loader drops the fields. Then a rebuild without `--links`, and a project without a cache, would lose them.

**D2. The first bound case with a record stays the one of the approval.** The order of the bound cases decides, as before. A plain overwrite inside the loop would have given the last one.

**D3. No record means no figures, but only in a result without an error.** This is what an ingest writes. The refresh keeps the held record when the city does not answer. A missing cache folder is another case: it starts a live search, and when that fails
the result is empty and names the error. Such a result takes nothing away. The first version of this change did not know this path; it cleared the figures of 中山254 in a trial with its folder moved away and the network off (2026-12-27). None of the 680 live caches has an error.

**D4. The merge-candidate flag needs the results of all projects.** It says that every case of one project stands in the search result of exactly one other. When a project has no result, or one with an error, the absence of a flag proves nothing, so a held flag that names another project stays.

## Risks / Trade-offs

- [A damaged cache folder would now also take the figures of the approvals] -> `urtpe/coverage.py` stops an emission that loses links, as before, and `post_ingest_check.py` reads the payload after it.
- [A change of the code that changes a rebuild must go live in one sitting (`nightly-city-refresh`, D8)] -> measured: it changes nothing in the payload of `4030016`, so the merge needs no data step.

## Measured (2026-12-27, offline, on a copy of the live cache)

| Rebuild | Code of `main` | This change |
|---|---|---|
| Today's payload (`4030016`) | byte for byte equal | byte for byte equal; no cache file changed |
| The payload before it (`00a239b`), against today's | 62 nodes with old figures and 3 with an old flag, outside 萬隆623 | equal in 679 of 679 common projects; only 萬隆623 differs, which a PDF ingest must join |
| Today's payload, the cache folder of 中山254 missing, no network | its figures and cards stay; its links are lost (exit 0) | the same |

The last row shows an older gap that this change does not close: such a rebuild loses the links of the project and ends with 0.

## Migration Plan

Merge. No data step. Rollback: `git revert`; the next ingest writes the figures as it does today.
