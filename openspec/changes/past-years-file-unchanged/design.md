## Context

**Actors.** The gazette cycle runs the command directly before its rebuild. data.taipei serves the files. **Events.** A gazette night between New Year and the day on which the past years hold the old year. **Boundaries.** The step stands beside the path PDF -> positional parse -> raw.tsv -> cleanse -> clean.tsv ->
similarity merge -> merged.tsv -> projects.json (+ viewer) and gives the link step its files. The rule is pure (`same_past_file`); the request stays in `fetch_permit_file`.

The header, as received on 2026-12-31 11:51 (percent-encoded UTF-8 in both forms):

`attachment; filename="Taipei02_90%E5%B9%B4%E8%87%B3114%E5%B9%B4.xml";filename*=UTF-8''Taipei02_90%E5%B9%B4%E8%87%B3114%E5%B9%B4.xml`

| File | Name | Content-Length | Newest entry of the held file |
|---|---|---:|---|
| use permits, past years | `Taipei02_90年至114年.xml` | 68417812, as held | 2025-12-31 (114) |
| building licences, past years | `Taipei01_90年至114年.xml` | 91302358, as held | 2025-12-30 (114) |

## Goals / Non-Goals

**Goals:** no second download of a file that is held already. **Non-Goals:** the file of the current year (2.5 MB, loaded each time); a proof for a file whose bytes changed and whose length and years did not.

## Decisions

**D1. The proof is the length and the last year, and both of the held side come from the held file.** The name `90年至114年` states the last year, and the newest entry of the held file states it too. Rejected: a record with the name beside the files. It is a third thing that must agree with two files, and
it would be absent for the files that are held today, so the first night would download 159 MB to write it.

**D2. One request and not two.** The command opens the request, looks at the header and closes it. A HEAD request was not measured. The server can send a part of the body before the close; that is small.

**D3. Every doubt loads.** No length, a name without `至NNN年`, a held file without a dated entry, another year or another length: the body is loaded and judged as before. So a fault of this rule costs a download and never a permit. When the name states a later year than the held file, the publisher has added a year.

**D4. A correction of the same length stays unseen.** The file is asked for only when the pair would lose a held fact, and that fact is of the year that the name does not hold yet. So such a correction could not help on that night. The next real change of the file brings it.

**D5. The result.** The held file counts as the answer, the fact is still missing, and the word is `refused` as before. The cause adds that the file of the past years did not change, so the status page explains the row.

## Risks / Trade-offs

- [The publisher changes the form of the name] → the body is loaded, as today.
- [The connection is closed while the server sends] → nothing is kept from it, and the next request is a new one.

## Migration Plan

Merge. No data step and no rebuild. Back: `git revert`. The archive comes after `permit-files-renewed` and `building-licence-numbers`. The change only adds a requirement.
