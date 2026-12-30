## Why

Two finished projects show a use-permit day and no permit number, although their permit stands in the held files of the building
authority. The reader compares the name of the section letter by letter, and the two sources write two names in another way:

| The gazette | The permit files | Projects | What is missing |
|---|---|---:|---|
| 信義區犁和段一, 二, 三小段 | 犂和段 (17 permits) | 5 | 犁和段三小段302: 使照 2023-12-20, `112使字第0183號` of the same day |
| 萬華區崇仁新村青年段一小段 | 青年段一小段 (39 permits) | 1 | 崇仁新村711-3: 使照 2008-01-03, `097使字第0005號` of the same day |

The search of the city's platform already knows the second kind (`_section_variants` in `urtpe/links.py`). The permits do not use it.

## What Changes

- `犂` reads as `犁`, in the files and in the gazette.
- When the files do not know a section as the gazette prints it, the section without its leading place name counts too. The place name
  is read from the 案名, with the rule that the search uses today.
- A section that the files know as printed is compared as today.

Measured offline on the payload of 2026-12-30 (681 projects) and the held files: these two projects get their number, and no other
project changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-link-discovery`: one added requirement, about the names under which a section of the gazette finds a permit.

## Impact

- Code: `urtpe/permit_sources.py` (the letter), `urtpe/links.py` (`_permit_parcel_keys`). No new file, no request, no new field.
- Payload: `links.permit` of two projects. So the merge, a rebuild and its publication stand in one sitting. Without that the guard of
  the next sweep refuses its night, and the nightly refresh (board step 8) ends as `foreign_change`.
- Order: after `permit-files-renewed` (board step 8n), which changes the same file. Before board step 8v (building licences), whose
  files write the same names.
- Not in this change: `河堤五小段` and `吳興一小段`, which the files write with one more 段. See the design, Non-Goals.
