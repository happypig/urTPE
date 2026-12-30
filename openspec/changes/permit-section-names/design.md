## Context

Pipeline: PDF -> positional parse -> cleanse -> similarity merge -> `projects.json` and the viewer payload. The link step reads the two
permit files of `permits/` in the archive root, makes an index by (district, section, full parcel number), and gives each project the
permits on its parcels. An ingest does this, and each rebuild (`--from-js`).

Actors: the city, which prints the gazette; the building authority, which writes the files; the gazette cycle and a person, who rebuild;
the reader of the project page.

Measured on 2026-12-30, offline: 281 sections of the payload, 518 sections of the 8,946 held permits. Six sections of the payload stand in
no file:

| Section of the gazette | In the files | Effect today |
|---|---|---|
| 犁和段一小段, 二小段, 三小段 | 犂和段… | 302 has no number; the other four projects have no permit on their parcels yet |
| 崇仁新村青年段一小段 | 青年段一小段 | 711-3 has no number |
| 河堤五小段 | 河堤段五小段 | none: older rows of 河堤399 print 河堤段五小段, and it holds `113使字第0124號` |
| 吳興一小段 | 吳興段一小段 | none: 吳興330 has no building permit yet |

The board names a seventh, 大同區南海段二小段. That is one row of 南海段二小段41-4 under a wrong district (編號 532 of this gazette); the other row
of the project says 中正區. It is no question of a name.

## Goals / Non-Goals

**Goals:** a permit is found when only the way of writing differs; no project gets a permit of another place.

**Non-Goals:**
- **The optional 段** (河堤, 吳興). `_section_form_alternatives` knows this form for the search. No project changes with it today, so the user's
  order for this step does not hold it. It is offered to the user as a question.
- A wrong district. A row with a wrong district is the city's error, and a person corrects it.
- A letter that a file lost (`？和段` in the licence files): board step 8v.
- Another rule for the choice between permits.

## Decisions

**D1. One letter in two forms is folded on both sides, when the name is read.** `section_name()` in `urtpe/permit_sources.py` writes `犂` as `犁`.
The parser of the files and the keys of a project both use it, so no place compares an unfolded name. *Alternative:* change the name on the project side
only, to the form of the files. Rejected: the day on which the authority writes 犁 the permits would be lost. *Alternative:* a Unicode rule.
There is none: NFKC keeps the two letters apart, and a table of all variants would join letters that nobody looked at. The table holds
one pair, and a new pair needs a case.

**D2. The leading place name goes only when the files do not know the printed section.** The printed name is the better evidence. With "both always"
a district that has both 青年段 and another section that ends with 青年段 would join two places. The rule asks the index for its sections once for each run.

**D3. The place name comes from the 案名, through `_section_variants`.** It is the rule of the search, so the search and the permits read one list. A
section whose 案名 names no such place gives no second name, also when its end looks like a section of the files. Cutting the text by itself is
not possible: 仁新村青年段一小段 and 青年段一小段 both read as a section.

**D4. The names count for every project before the choice.** `_attach_permit_witnesses` first counts what each project holds of a permit
(`permit-of-another-project`). It uses the same keys, so a neighbour is compared with the real holder also when that one has the longer name.

**D5. The rule of the renewal does not change.** `held_facts` (`permit-files-renewed`) asks whether the parcels of a held permit are filled, and not
what they say. A folded letter is no loss.

## Risks / Trade-offs

- A new section that the files write in a third way still finds nothing. → It shows as a project with a use-permit day and no number, as today.
- The first place name of a 案名 could be the start of a real section. → D2: a section that the files know is never cut. D3: what is left must be a
  section of the same district in the files, with the same 小段, and the parcel must stand in the permit.
- The payload changes with the merge. → One sitting: merge, backup, rebuild, check that exactly two projects differ, publication.

## Migration Plan

1. `permit-files-renewed` is on `main`.
2. Merge, rebuild and publish in one sitting, on the user's word, not between 23:30 and 06:00.

Rollback: `git revert` of the code, and a rebuild.

Archive order: after `permit-files-renewed`, which modifies the requirement about the permit record. This change adds a requirement of its own
and modifies none.
