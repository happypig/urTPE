## Why

After New Year the current file of data.taipei starts again. The held facts of 2026 are then missing, so `renew_permit_files.py` asks for the file of the past years, and the answer is `refused` until that file holds 2026 (in 2026: 02-23). So each gazette night until then downloads
68 MB of use permits and 91 MB of building licences that the archive root holds already, byte for byte. That is about six or seven nights a year.

The server says enough before the body starts. Measured on 2026-12-31 with one request for each of the four files (session O9): no Last-Modified, no ETag, and `Range` is ignored; but Content-Length equals the held file, and Content-Disposition names the years: `Taipei02_90年至114年.xml`.

## What Changes

- The command opens the request for the file of the past years, reads the header, and closes it without the body when the file is the held one: the same length, and the same last year.
- The held file proves its own last year by its newest entry. No record is kept beside the files.
- The cause of a refusal says that the file of the past years did not change.
- When the header gives no length or no readable year, or when the held file gives no year, the body is loaded as before.

The rule that a new pair holds every held fact stays as it is, and so do the file of the current year, the words of the result and the cycle.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `official-link-discovery`: an unchanged file of the past years is not loaded again

## Impact

`urtpe/permit_sources.py`; both pairs (`permits/`, `licences/`). `docs/pipeline/etl_process.md`, `docs/etl_process.html`, `docs/portals/facts_2_portals.md`, `AGENTS.md`. No payload changes, no rebuild and no data step are needed.
