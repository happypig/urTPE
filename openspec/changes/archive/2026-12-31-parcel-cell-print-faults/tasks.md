The measurement that a POC would give is done (2026-12-29, offline, see `design.md`): each rule alone and both together, over all 15
archived gazettes and through a PDF ingest on a copy.

## 1. Tests first (offline)

- [x] 1.1 Red: a blank between two numbers in real cells: a start printed twice (`298 298-1`), a parcel printed twice (`814 814`), a lost separator (`163 164`), a lost hyphen (`680 11`)
- [x] 1.2 Red: the last parcel in front of each printed form of the closing phrase (`383-3 號等26筆`, `916 地號等22土地`, 共, no 地號, printed twice, cut)
- [x] 1.3 Red: `202 等 1 筆` gives its parcel without the flag for a missing list; the later steps read the right parcels; a two-section cell is corrected at a rebuild
- [x] 1.4 Guards, green before and after: `573 -6` is one parcel, the count of the record, the usual closing phrase, a rebuild keeps the list of a one-section cell
- [x] 1.5 Confirm that 1.1 to 1.3 are red for the right reason, and 1.4 green

## 2. Domain (`urtpe/cleanse.py`)

- [x] 2.1 The blank between two numbers
- [x] 2.2 The closing phrase

## 3. Proof on copies (no request, nothing live)

- [x] 3.1 The final code against the measured rules: every record of the 15 gazettes and of `raw.tsv`
- [x] 3.2 A rebuild from the present payload changes 公訓360 only; a PDF ingest gives the predicted lists and no other difference
- [x] 3.3 Full suite on the present payload, and on the payload of the ingest (2026-12-30, gazette 2026-12-23, with `main` at `d960872`; the ingest gives the same 113 lists and 8 flags as with the gazette before)
- [x] 3.4 `openspec validate --strict`; rehearse the archive of both changes on a copy; the test count in `AGENTS.md`

## 4. Live, together with `parcels-joined-with-ji` (each step on the user's word)

- [x] 4.1 Repeat on copies the comparison of the permits and of the place of each application with `permit-files-renewed`, `join-other-count`, `uid-for-units` and `stable-ledger-key` *(2026-12-30, on `trial-22-8n` `93c2c8a`, which is `main` `eb1d284` plus `permit-files-renewed`; payload of 2026-12-30. 0 of 332 permits differ, and 0 of 333 with the files of 2026-12-26. 0 of 3,672 applications move, with ledgers of 1,368, 1,435 and 1,507 entries. The page file, the draft of the units, the families, the ids and the applied corrections are equal. It holds for the same code and the same payload)*
- [x] 4.2 The order: `permit-files-renewed` is on `main`, and one ingest with the ledger key of `stable-ledger-key` went before, from a gazette or by hand, so that a changed payload has one cause only *(2026-12-31: no new gazette came, so the proof is a trial on copies: with the ledger key and `permit-files-renewed`, and without this change, an ingest gives the published projects again, 0 of 681 differ. The live ingest then carried this change too)*
- [x] 4.3 If that ingest came from a new gazette, measure 4.1 again on its payload: the 113 lists and 8 flags, the one list of a rebuild alone (公訓360), the applications *(not necessary: no new gazette came, and the payload was the one of 4.1)*
- [x] 4.4 The last proof: one PDF ingest with the merged code on a copy, with copies of the archive and of both ledgers *(2026-12-30, on the user's word, gazette 2026-12-23: `93c2c8a` against the same tree with both changes. The difference is 113 parcel lists and 8 flags in 48 projects, nothing else in the payload; `clean.tsv` and `merged.tsv` differ in the same 114 rows, `raw.tsv` in none, the link cache in `own_parcels` of 40 projects. The tree without both changes gives the published projects again, with the 14 entries of the ledger applied. In the review report, the pairs 425 and 985 with 1223 of 萬隆519 rise from 0.648 to 0.666, inside one project. No request, no write outside the copies, the live digests are equal before and after. The release-diff page is equal with both codes, and so are the families of all 14 different gazettes)*. If the ingest of 4.2 comes from a new gazette, run it once more on that one; the user's word covers this
- [x] 4.5 In one sitting by day, on the user's word of that day, with no scheduled run between: a backup, the merge of both changes, one ingest of the newest gazette, its publication *(2026-12-31, on the user's word: `main` `937f5eb`, together with steps 8u and 26, one ingest of the gazette 2026-12-23 (exit 0, 14 corrections applied, 1 superseded, 0 unmatched) and a rebuild, payload `f966d80`. Against the payload before it: 113 parcel lists and 8 flags in 48 projects, as measured, and `links.permit` of three projects from step 8u and the new permit files; the ids and their order are equal; `raw.tsv` stays)*
- [x] 4.6 Archive *(2026-12-31, on the operator's word)*
