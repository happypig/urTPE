## Context

Actors: the maintainer, who starts `scripts/verify_view_verified_ids.py` by hand; the city platform, whose own case name decides; the national portal, whose project page names case ids.

Event: the gate rejects a case id that a project's national page names. The offer step then looks for the owner by the land core of the city's name. Boundary: `data/.link_cache/`, written under the lock of `data/`. The payload
(`data/projects.json`) is read and never written.

A folder of the link cache outlives its project. A gazette changes the `project_id` of a unit, and the old folder stays. `data/project_aliases.json` names the former identity of 17 projects, and `load_project_cache` joins the cases
of such a folder to the project of today.

## Measurement (2026-12-24, offline, read-only)

The payload of the 2026-12-17 gazette (681 projects) and the caches of 2026-12-24 18:28 (733 folders with a land core). 52 folders are no project of the payload; 17 of these are a former identity.

*Real input:* the 11 gate rejections that the caches hold. *Stress population:* the 1,061 pairs of a project and a case that its parcel search rejected and it does not hold (M9's method). The stress population shows how the rule
behaves. No job offers these cases.

| What fits | Real | Stress | Example | Before | Payload only | This change |
|---|---:|---:|---|---|---|---|
| one payload project, nothing else | 10 | 450 | | offer | offer | offer |
| only a folder outside the payload | 1 | 5 pairs, 2 ids | `09608220`; `11301311`, `11008201` | **offer to that folder** | none | none, named |
| one payload project, and an outside folder of the same unit | 0 | 5 pairs, 5 ids | `10703311`, `09303020`, `11306071` | none | offer | offer |
| one payload project, and the former identity of another one | 0 | 5 pairs, 2 ids | `10303242`, `09206051` | none | **offer to one of the two** | none |

The other pairs have no owner (594) or a name without a parcel (2). With the new code, over a copy of the caches: 10 and 455 offers, none to a folder outside the payload, and each to a project that holds the case
already. So no cache would get a new case today.

The last row is new since M10. The gazette of 2026-12-09 split 萬隆519地號等56筆 from 萬隆623, because the text of a confirmed merge no longer matched. The city names `10303242` "519地號等23筆". That is the former text of 623, and its
folder is outside the payload. A pool of payload projects only sees 519地號等56筆 (similarity 0.85) and would give it the case.

**The two are one unit** (the user, 2026-11-10; the corrected ledger entry of 2026-12-23), so that offer would not harm: the next PDF ingest joins them, and the row is then empty. The measurement holds no case where a former identity
separates two units that are really different. D2 is a precaution for that shape and rests on no observed fault.

## Goals / Non-Goals

Goals: a case never goes to a folder that the dataset does not hold; such a folder does not hide an owner; the report names what was not offered; the example in the spec is true. Non-goals: another membership rule, a change of a cache
or of the payload, a schedule for the script.

## Decisions

### D1 — The caller gives the payload's project ids, and the argument is required

`offer_rejected_ids(cache_dir, rejected, project_ids)`, as `remove_foreign_cases` and `HeldCases` take them. An optional argument would keep the old pool for a caller that forgets it. Each id is resolved with `resolve_cache_dir`. A
filter over the folder names would lose a project whose cache still stands under its former id. The step writes into the folder that it read, so no second folder appears for such a project.

### D2 — A former identity can block an offer and can never receive one

A folder outside the payload counts as the project whose former identity it is. So two folders of one project are one owner, and two projects of the payload stay two, until the ledger or a
person joins them. Rejected: to ignore every outside folder (the step would then choose one of two projects that both fit, as in the last row of the table), and
to offer the case to the project of today when only its former identity fits. The second one is a new membership rule (S3-1 keeps the rule).

### D3 — When only an outside folder fits, the report says it and no cache changes

The function hands these hits to the caller through an out-parameter, as the parcel search does with `dropped_out`. The report line names the folder and the project of today. For `09608220` that project is the source itself: a sign
that the case is the source's own. No new reason goes into `view_rejected`. That field is in the payload, and an unexplained change of it would stop the next sweep's publication (the A11 guard).

### D4 — Without a payload the script stops before its first request

A missing payload would make every rejection "no owner", and the run would look clean. The script reads the payload when it holds the lock, so no ingest can replace it during the run.

### D5 — `09608220`: the texts change, the record stays

The rule of the gate is right, so no test is red for this part. The new example is a real foreign case: `09611231` is the first plan of 中南段二小段859 (偉祥建設, 2009-01-06), and 861 is a unit of its own (its 都市更新會, 2009-09-17).
Both declare one parcel, so only the parcel test can refuse the case. No national page names this pair today. In the 681 projects, `09608220` is the only rejected id in the project's own section.

What the next refresh of 犁和102 does was replayed offline on a scratch copy, with a stub for every request:

| Start | After the refresh |
|---|---|
| the record as it is | no change; the case stays |
| the record cleared by hand | **the record is written back, and the case and its dates leave the cache file.** The next load joins them again from the folder of 犁和165 |
| the same, without the folder of 犁和165 | the record is written back, and the case is lost |
| the gate knows parcel 165 as the unit's own | the record is lifted by the refresh itself, and stays away |

The cause: page 79 of the national portal names this one case, the 地號 cell of the latest approval lists 102, 159 and 161, and its 案名 has no 原165. A list that a person writes into the cache does not last, because each emission
takes it from the payload again. So clearing the record needs a rule by which the gate knows the parcels of the unit's earlier approvals (M6 fix 2). That is a membership rule and needs the user's word. The daily refresh does not
select this project, so the first job that would write the record back is a full refresh (step 8c).

### D6 — Two projects fit: the report says it, and no cache changes (the user, 2026-12-25)

The live requirement said two things: no cache is modified, and `view_rejected` records "ambiguous owner". The code did the first, and the run said nothing. The spec now says what happens, and the report names every project that fits. A
reason in `view_rejected` was rejected for the cause in D3. In 3,672 case numbers of the caches and the 12 district pages, 4 cases fit two projects, all of them 萬隆519 and 萬隆623. One of them, `09611281`, would come up in the next run: 萬隆623 rejects it (it declares 56 parcels, and 623 had 1 and 23), and 萬隆519 fits it, and so does the former text of 623. So the source is one of the two, and the report says which one. The rejection itself is a rule of the gate and older than this change: a refresh of 萬隆623 before the next ingest takes the case off 623, and 萬隆519 keeps it.
The nearest other pair is 南港531 and 南港531-4: the case `10907302` scores 0.95 and 0.64, below the limit of 0.7. So the list is probably empty after the ingest that joins the two.

### D7 — A folder outside the payload is no source (the user, 2026-12-25)

The script now selects only caches of payload projects, as the daily refresh does. Two offline runs on scratch copies, every answer from the caches:

| | with the folders outside | without |
|---|---:|---:|
| folders read | 588 | 564 |
| requests | 4,964 | 4,772 |
| offers | 5 | 1 |
| cases that a project gains or loses through these folders | 0 | 0 |
| projects with a wrong record in `adopted_from_view` | 2 | 0 |

The two are 文山區-萬慶段一小段-95 and 大安區-懷生段三小段-249. They would say that they took their own three cases over from a folder of the same unit with a wrong district (中山區, 中正區), and the payload shows that field. The 24 folders
hold 70 cases, and a payload project holds each of them. If that changes, the next load still joins the cases of a former identity (`_merge_aliased_cache`); a case that only an unknown folder holds stays there, unread by this script.
The selection needs the payload, so it moved behind the lock, and `--dry-run` needs a readable payload too.

## Risks / Trade-offs

- [A wrong pair in `project_aliases.json` blocks a right offer] → the case stays with its source and nothing is lost; the file refuses ambiguous pairs.
- [Two old ids of one project] → `load_alias_table` keeps one of them. The other one counts as unknown and is only named.
