# single-writer-turns Specification

## Purpose
Keeps the tools that write the link cache apart in time: who holds which lock, who waits for whom, and how long.
## Requirements
### Requirement: Every tool that writes the link cache holds the lock of the output tree

A tool that writes `data/.link_cache/` SHALL hold the single-writer lock over the output tree while it writes, also when a person starts it. When another writer holds the lock, the tool SHALL write nothing, SHALL name the holder and SHALL exit 5. The run record of a scheduled job (`sweep_runs.jsonl`), which only gets lines added, is not part of this rule: a job SHALL be able to record there that it found the lock held. The lock SHALL be that of the tree that the tool writes, also when the tool is given another cache directory. A run that writes nothing, such as a dry run, SHALL take no lock. Dated one-off scripts of past incidents and the one-shot measurements `probe_*.py` are outside this requirement.

#### Scenario: A hand-run writer meets a scheduled job

- **WHEN** a person starts `harvest_case_names.py`, `resolve_fallback_nodes.py`, `curated_resolve.py`, `repair_wiped_caches.py`, `rebuild_cache_union.py`, `run_links_from_js.py` or `validate_poc.py` while another run holds the lock
- **THEN** the tool exits 5, names the holder and changes no file
- **AND** it sends no request to a portal

#### Scenario: Another cache directory

- **WHEN** a tool is told to write a cache in a temporary tree while the lock of the real tree is held
- **THEN** it takes the lock of the temporary tree and runs

#### Scenario: A tool is imported

- **WHEN** a test or another script imports one of these tools
- **THEN** nothing is read, asked or written

#### Scenario: A hand-run writer that fails gives the lock back

- **WHEN** such a tool holds the lock and stops with an error
- **THEN** the lock is free afterwards

### Requirement: Looking at a lock changes nothing

The system SHALL offer a way to read who holds a lock. It SHALL create no directory and no file, SHALL remove no lock, also not a stale one, and SHALL report a stale lock, a lock of a dead process and an unreadable lock file as not held, by the same rule that the taking of a lock uses.

#### Scenario: A stale lock

- **WHEN** the lock file names a process that no longer runs
- **THEN** the lock reads as not held
- **AND** the file is still there, unchanged

#### Scenario: No output tree

- **WHEN** the directory of the lock does not exist
- **THEN** the lock reads as not held and the directory is not created

