## Why

16 projects hold two or three use permits through their building licences (several buildings, or two
permits of one licence), and the payload holds one `permit_no` or none, so the page shows one permit or
none (board step 8z, measured 2027-01-01 over the held permit and licence files and the live payload).
懷生931 shows 104使字第8588號 of 2015-05-22 beside a city 使照核發日期 of 2016/05/17: that permit is of
another building of the site, and the permit with the city's day (105使字第0086號) shows nowhere.
奇岩13, 南港566 and 萬隆463 show no number at all, because the parcel match could not choose.

## What Changes

- `links.permit.permits` becomes the list of **each** use permit of the project's own buildings, as
  records `{no, date, by, licence}` (today: plain numbers of the parcel-matched candidates). The permits are the ones
  whose `原核發執照` names a licence in `links.licences`; a project whose licences the files do not name
  keeps its parcel-matched witness as the one record, and a project with neither keeps an empty list.
- `permit_no` and `date` keep the one permit the existing rules choose (the 開工 tie-breaker, part 1's
  single licence-named permit). When several permits are the project's own and no rule chooses one, the
  lead is the permit whose date equals the city's 使照核發日期, when exactly one does (奇岩13, 南港566,
  懷生931); otherwise there is no lead and the list alone shows (萬隆463, 圓環103-2). The lead never
  takes part in the disagreement flag: the flag is derived from the whole list.
- `links.permit.ambiguous` disappears: every candidate is shown, so "無法確定" states nothing the list
  does not show better.
- The 使照 row of the viewer renders the list the way the 建照 row renders `links.licences` (each number
  with its date, `等 N 張` when more than two), and the graph card beside 使照核發日期 shows the lead, or
  each number when there is no lead.
- The disagreement flag is derived with the whole list, and when each portal value is confirmed by a
  different permit (懷生931: 105使字第0011號 confirms the national value, 105使字第0086號 the city's), the
  flag names each confirming permit.
- The dashboard's completion candidate takes the **latest** date of the list, not the lead's date: the
  unit is complete when its last building finished (南港566: the second permit is 2025-08-29).

Measured on the data of 2027-01-01: 16 projects change content (the list, and for 懷生931 the flag text
from 皆不符 to 證實國源值 naming 105使字第0011號); every other project that holds a permit changes shape only
(the `permits` key holds records). 福和165 does not change: the permit of its neighbour 福和10-1 is named
through the neighbour's licence, not through any licence of 福和165 (step 8m verified by measurement).

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `official-link-discovery`: the permit witness requirement — a project with several own permits shows
  each of them; the lead choice and the flag derivation change.

## Impact

- `urtpe/links.py`: `_attach_permit_witnesses`, `_attach_permits_through_licences`, `_flag_permit`, and
  the internal read of `links.permit.permits` in `_attach_licences` (the key becomes a list of records).
- `urtpe/permit_sources.py`: `select_permit_witness` keeps its rule; the flag helper names each
  confirming permit.
- `viewer/app.js` (the 使照 row and the construction-chain card), `viewer/dashboard.js` (the completion
  candidate).
- The next rebuild gives a changed payload, so the merge, the rebuild and the publication happen in one
  sitting: the guard of the weekly sweep refuses a change of `links.permit`.
- The change builds on `use-permit-through-the-licence` (part 1, on `main`, not yet archived); it archives
  after part 1, and its delta carries part 1's scenarios.
