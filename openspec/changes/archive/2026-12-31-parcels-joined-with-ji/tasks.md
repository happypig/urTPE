The measurement that a POC would give is done (2026-12-29, offline, see `design.md`): the last archived gazette ingested with the
old and the new rule, and all 15 gazettes merged with both.

## 1. Tests first (offline)

- [x] 1.1 Red: the list of real cells (學府516, 編號 921, 1340, 302 及 303, 漢中24 with a parcel printed twice), and 及 in the own part of a two-section cell
- [x] 1.2 Red: a cell that holds nothing but the pair gives its list, and the record carries no flag for a missing list
- [x] 1.3 Red: the parcels that the search, the unit rule and the permit match read hold both parcels
- [x] 1.4 Guards, green before and after: 及 in a remark (closed and cut parentheses), 及 in front of another section, the count, the rebuild from a payload
- [x] 1.5 The fallback to the 案名 for a count above one gets a cell that is still unreadable
- [x] 1.6 Confirm that 1.1 to 1.3 are red for the right reason, and 1.4 and 1.5 green

## 2. Domain (`urtpe/cleanse.py`)

- [x] 2.1 The separator in `_parse_land`, and the comment on the fallback

## 3. Proof on copies (no request, nothing live)

- [x] 3.1 The final rule against the measured one: every record of the 15 gazettes
- [x] 3.2 A rebuild from the present payload gives the present payload; a PDF ingest gives the predicted 85 approvals and no other difference
- [x] 3.3 Full suite on the present payload, and on the payload of the ingest
- [x] 3.4 `openspec validate --strict`; rehearse the archive on a copy; the test count in `AGENTS.md`

## 4. Live (each step on the user's word)

- [x] 4.1 Repeat on copies, on the present payload and on the payload of an ingest, the comparison of the permits and of the place of each application *(2026-12-30, together with `parcel-cell-print-faults`: the numbers stand in its task 4.1, and its tasks 4.2 to 4.4 come before the sitting)*
- [x] 4.2 In one sitting by day, with no scheduled run between: a backup, one merge of this change and `parcel-cell-print-faults`, one ingest of the newest gazette under the lock, its publication *(2026-12-31, on the user's word: `main` `937f5eb`, together with steps 8u and 26, one ingest of the gazette 2026-12-23 (exit 0, 14 corrections applied, 1 superseded, 0 unmatched) and a rebuild, payload `f966d80`. Against the payload before it: 113 parcel lists and 8 flags in 48 projects, as measured, and `links.permit` of three projects from step 8u and the new permit files; the ids and their order are equal; `raw.tsv` stays)*
- [x] 4.3 Archive *(2026-12-31, on the operator's word)*
