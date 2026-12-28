## MODIFIED Requirements

### Requirement: A rejected view-verified id is offered to its own project

After the verification pass, for each rejected id whose city-name land core matches the cache land core of exactly one other project of the emitted payload at `LINK_THRESHOLD = 0.7`, the system SHALL add the id to that project's `city_case_ids` (appended, never re-ordered — the positional fallback binds by index), fetch its milestones when the target cache does not hold them, and record the move as `adopted_from_view[cid] = source_project_id` on the target cache, with the source recording the rejection. When no other project of the payload matches, the id stays only in `view_rejected`. When more than one project matches, the system SHALL NOT guess — the same rule `data/project_aliases.json` applies to ambiguous pairs: no cache is modified, the id stays only in `view_rejected` with the reason that the verification wrote, and the run report SHALL name the id, the source project and each project that fits. The move SHALL happen under the same single-writer lock and in the same run that writes the source cache. Matching SHALL use the land core, never 編號 or `project_id` (both churn).

The candidates SHALL be the projects of the payload, each read through the cache folder that its id resolves to, so a project whose cache stands in the folder of its former identity is a candidate too. A cache folder that belongs to no project of the payload SHALL never receive an id. Such a folder counts in one way only: when `data/project_aliases.json` names it as a former identity of a payload project, a match with it counts as a match with that project when the system decides whether the owner is ambiguous. This holds for the source project too: when a former identity of its own matches beside another project, the case can be the source's own, so the owner is ambiguous, and the run report SHALL say which of the named projects is the source. Such a folder SHALL NOT make a project the target by itself.

When only folders outside the payload match, no cache is modified. The run report SHALL then name the id, the source project, each of these folders, and the payload project whose former identity the folder is, where there is one. Without a readable payload that holds at least one project, the pass SHALL stop with a non-zero exit before its first request.

#### Scenario: A rejected id lands on its owning project

- **WHEN** rejected id 10202065's city name (大安區辛亥段一小段163地號等5筆) matches the cache land core of exactly one other project of the payload
- **THEN** 10202065 is appended to that cache's `city_case_ids`
- **AND** the target records `adopted_from_view["10202065"] = "中山區-中山段一小段-254地號等13筆"`
- **AND** the run report names the move for both projects

#### Scenario: An id the target already holds is not duplicated

- **WHEN** the offered id is already in the target cache's `city_case_ids` (09807161 → 內湖區-康寧段二小段-262 already holds it)
- **THEN** the id is not appended twice
- **AND** the target still records `adopted_from_view` and the report names the move

#### Scenario: An ambiguous owner is not guessed

- **WHEN** a rejected id's city-name land core matches two or more other projects of the payload
- **THEN** no cache is modified
- **AND** the id stays in the source's `view_rejected` with the reason that the verification wrote
- **AND** the run report names the id, the source and each project that fits

#### Scenario: No matching project

- **WHEN** a rejected id's city-name land core matches no other cache, inside the payload or outside it
- **THEN** the id stays only in `view_rejected`

#### Scenario: Only a folder outside the payload fits

- **WHEN** the project 信義區-犁和段一小段-102地號等3筆 has rejected id 09608220, whose city name (信義區犁和段一小段165地號等20筆) matches only the folder 信義區-犁和段一小段-165地號等20筆, and that folder is no project of the payload
- **THEN** no cache is modified, and the id stays in the source's `view_rejected` with the reason that the verification wrote
- **AND** the run report names the id, the source and the folder, and says that the folder is the former identity of 信義區-犁和段一小段-102地號等3筆

#### Scenario: A folder outside the payload does not hide the owner

- **WHEN** a rejected id's city name (大同區大龍段二小段15地號等2筆) matches the project 大同區-大龍段二小段-15地號等2筆 and also the folder 大同區-大龍段二小段-15地號等7筆, which is no project of the payload and no former identity of one
- **THEN** the id is offered to 大同區-大龍段二小段-15地號等2筆

#### Scenario: The former identity of another project makes the owner ambiguous

- **WHEN** a rejected id's city name matches one project of the payload, and also a folder outside the payload that `data/project_aliases.json` names as the former identity of another project of the payload
- **THEN** no cache is modified, because two projects of the payload fit

#### Scenario: The former identity of the source makes the owner ambiguous

- **WHEN** (as in the payload of `c15fab5`, before the two were joined) the project 文山區-萬隆段二小段-623地號等1筆 has rejected id 09611281, whose city name (文山區萬隆段二小段519地號等56筆) matches the project 文山區-萬隆段二小段-519地號等56筆 and also the folder 文山區-萬隆段二小段-519地號等23筆, the former identity of the source
- **THEN** no cache is modified
- **AND** the run report names both projects and says that 文山區-萬隆段二小段-623地號等1筆 is the source

#### Scenario: A project whose cache stands under its former identity is a candidate

- **WHEN** the only match is a payload project whose cache still stands in the folder of its former identity
- **THEN** the id is appended to the cache in that folder, and the move names the payload's project id
- **AND** no new cache folder is created

#### Scenario: The payload cannot be read

- **WHEN** the payload is missing, is not readable or holds no project
- **THEN** the pass stops with a non-zero exit, sends no request and modifies no cache

#### Scenario: Every former identity of a project is known

- **WHEN** 文山區-萬隆段二小段-623地號等1筆 has two former identities, 519地號等56筆 and 519地號等23筆, and the rejected id of another project matches only the folders of these two
- **THEN** no cache is modified
- **AND** the run report names 文山區-萬隆段二小段-623地號等1筆 beside each of the two folders

### Requirement: An aliased cache directory is merged, not shadowed

When a project's current cache directory exists and an **aliased** directory
(the project's former identity, per `data/project_aliases.json`) also exists,
the system SHALL **merge** the aliased directory's content into the current
one rather than ignoring it. A project can have more than one former identity, and
the system SHALL merge the directory of each. A project without a current directory
is read from the directory of a former identity: when more than one exists, from the
one whose line stands last in the table.

The merge SHALL add the aliased directory's case ids and per-case milestones
that the current directory lacks, and SHALL keep the current directory's own
content on a conflict. The current directory's identity fields (its own
`project_id` and `land_core`) SHALL NOT be overwritten — the current id is the
one the dataset holds.

**Reason:** the current directory can be a stub. A run that wrote a fresh
directory under a project's new identity, before the old directory's content
was carried over, left the richer directory unreadable — `resolve_cache_dir`
returned the current directory whenever it existed, so the alias was never
consulted. The result was silent: two nodes kept the flag
`節點未能對應平台案件` although the case and its milestones were in the cache
all along (南港566: case `10708311`, 核定 2019-11-20, and `10006032`, 核定
2016-02-25).

#### Scenario: A stub and a richer aliased directory are merged

- **WHEN** a project's current cache directory holds one case id and an aliased
  directory holds three
- **THEN** the current directory holds all three case ids
- **AND** the current directory's own `project_id` and `land_core` are unchanged

#### Scenario: A conflict keeps the current directory's value

- **WHEN** both directories carry milestones for the same case id and they
  differ
- **THEN** the current directory's value is kept

#### Scenario: No aliased directory changes nothing

- **WHEN** a project has no aliased directory
- **THEN** the cache is read and written exactly as before

#### Scenario: The merge is reported

- **WHEN** a merge added case ids or milestones to a project's cache
- **THEN** the run names the project and what was added

#### Scenario: A project with two former identities

- **WHEN** `data/project_aliases.json` names 文山區-萬隆段二小段-519地號等56筆 and
  文山區-萬隆段二小段-519地號等23筆 as former identities of 文山區-萬隆段二小段-623地號等1筆, and both directories exist
- **THEN** the current directory gets what it lacks from both of them
- **AND** nothing is written when it lacks nothing
