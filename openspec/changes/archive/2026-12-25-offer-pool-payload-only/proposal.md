## Why

The maintainer runs `scripts/verify_view_verified_ids.py` by hand. It moves a case that a project's national page names wrongly to the project that owns it (the offer step, `offer_rejected_ids`). To find the owner, the step reads
every folder of `data/.link_cache`. On 2026-12-24, 52 of the 733 folders belong to no project of the payload. So a case can go to a folder that the dataset does not hold, and such a folder can hide the right owner
(board, "S3 offer pool", M10).

The spec and three comments also use the case `09608220` as their example of a foreign case. That is not true since 2026-11-13: the ledger confirms that 犁和165 and 犁和102 are one unit, and the case is its first plan (board, M7).
A reader who trusts the example removes a right case.

## What Changes

- The offer step offers a case only to projects of the payload. `offer_rejected_ids` needs the payload's project ids, and the script gets `--payload`.
- A folder outside the payload never receives a case. When only such a folder fits, nothing is written, and the run report names the case, the folder, and the project whose former identity the folder is.
- A folder that is the former identity of a payload project still counts when the step decides whether two projects fit. Without that, the step would choose between two
  projects without saying so.
- When two projects of the payload fit, nothing is written, as before, and the run report now names them. The spec loses the reason "ambiguous owner", which the code never wrote.
- The script reads only caches of payload projects, and it prints how many other folders it skipped.
- Without a readable payload the script stops before its first request.
- The example of a foreign case in the spec, the comment of the gate and the test becomes `09611231`: a case of 中南段二小段859 against the project 861. The rule of the gate does not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cache-freshness`: "A rejected view-verified id is offered to its own project" (the candidates); "The refresh verifies view-verified ids by the city's own case name" (which caches the pass reads, and the example of one scenario; the rule of the gate does not change).

## Impact

- Code: `urtpe/links.py` (`offer_rejected_ids`, one comment), `scripts/verify_view_verified_ids.py`. Tests: a new file, and the callers in two old ones.
- No scheduled job runs the offer step, so no task, no status page and no ETL document changes. No cache and no payload changes with this change.
- Archive order: free. `last-asked-record` is the only other open change on this spec, and it modifies two other requirements.
- Scope is measured on the caches of 2026-12-24 18:28 (`design.md`). The names of the folders move with each gazette; the rule does not depend on them.

## Not in this change

- **The live record `view_rejected["09608220"]`.** It stays. `design.md` D5 says what clearing it needs.
- The membership rules S1 to S7, also the `offer` policy (S3-1, 2026-12-23).
