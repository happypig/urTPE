## Why

16 units have a 使照核發日期 and no use permit number. Each of their permits stands in the held files, with the day of the city.
After 權利變換 the plots of a unit get one new parcel number: the permit states that number, the gazette and the building licence
the old ones, so the match by parcels finds nothing (measured 2026-12-31; board step 8z).

## What Changes

- A unit without a use permit takes the permit whose `原核發執照` is a building licence of the unit (`links.licences`), when there
  is exactly one such permit.
- The flag 使照兩源不一致 of such a unit is derived again with that permit.
- Measured on the data of 2027-01-01: 17 units gain `links.permit` (the 16, and 學府段一小段281, whose use permit the city does
  not date yet). One flag changes (榮星306). No licence, node or page code changes.

Not in this change: the units with two or three permits (they need a list in place of `permit_no`).

## Capabilities

### Modified Capabilities

- `official-link-discovery`: the use permit witness can be found through the building licence.

## Impact

- `urtpe/links.py`. The next rebuild gives a changed payload, so the merge, the rebuild and the publication happen in one sitting:
  the guard of the weekly sweep refuses a change of `links.permit`.
- Archive after `permit-files-renewed`, which changes the same requirement, and after `building-licence-numbers`, which made
  `links.licences`.
