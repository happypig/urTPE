## Context

The list `own_parcels` starts in the gazette: the PDF's 地號 cell becomes `raw.tsv`, `clean.tsv` and the record's
parcels in `merged.tsv`, and the anchor record of a project gives the list to its cache. The 案名 passes the same way
and already carries the former parcel, but only `cleanse.py` reads 原, and only from a 地號 cell.

**Actors and events.** *The emission* writes the list from the payload's anchor. *The refresh*, *the discovery* and
*the commands* get it from `anchor_search_key`. *The city* renames the unit in a later approval.

**Boundary.** Reading the former parcels from a name is a pure function of the name and the unit's section. The
two builders of the list call it; no reader changes.

## Decisions

**D1. The anchor's 案名 only.** The latest approval names the former parcel. *Alternative:* the parcels of every
member record (M6 fix 2). Rejected by the measurement: 58 projects and 459 parcels for the same five cases, and each
parcel is one more city search.

**D2. Only the unit's own section.** A parcel number means nothing without its section. The section in force is the
last one the name states before the parcel, inside the brackets or before them.

**D3. Last in the list.** The first element is the search parcel and the second is asked first by the additional
searches (`spread_order`: first, last, middle). A former first parcel is where the city keeps the old cases (振興166-2,
雙連689 and 金華455-3 had one each, found 2026-12-23), so the last place is also the useful one.

**D4. The cache file keeps its time.** Its last-write time means "when the cases were last read". The emission
that follows the payload's list reads no case, so it puts the time back.

## Risks / Trade-offs

- [A neighbour's case under the former parcel is admitted] → the count rule still guards the form, and 0 of the
  refused names pass today.
- [A 原 that names a count and not a parcel, "(原35筆)"] → only digits in front of 地號 are read.

## Migration Plan

Code, then one rebuild. Rollback: `git revert`; the next emission writes the shorter list again.
