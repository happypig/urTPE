## ADDED Requirements

### Requirement: A rejected case leaves every layer of the cache

When the ownership check of the refresh rejects a case, the case SHALL leave the project's case list and every per-case layer of its cache in the same run: the dates, the status, the header, the figures of the execution stage, the rewards and the name of the search. The rejection record SHALL stay, and so SHALL the city's own name of the case, because the re-decision and the offer to the owner read it.

#### Scenario: Figures that were read in the run of the rejection do not stay

- **WHEN** a refresh reads the figures and the rewards of `10001252` for the project 犁和段三小段89, and the ownership check of the same run rejects the case, because the city names it for 寶清段三小段353-2
- **THEN** the saved cache holds no dates, status, header, figures or rewards of `10001252`
- **AND** `view_rejected` holds the case with its reason, and the city's name of the case is held

#### Scenario: The owner still gets the offer

- **WHEN** the check rejected a case in the run before, and the pass over the caches collects the rejections for the offer step
- **THEN** the case is offered with the city's name

### Requirement: A case with a record of leaving is not asked again and does not come back

A case that has a record in `view_rejected` or `foreign_cases` and that the project does not hold SHALL NOT be asked about by a refresh: no dates, no header, no figures and no rewards. While the record stands, no source SHALL add the case to the project: the parcel search, the 168 list, the title search of the national portal, the national page and the cache folder of a former project id.

#### Scenario: A rejected case that kept its dates is not asked

- **WHEN** the cache of 大安段一小段557 holds a rejection of `09511211` and still holds the dates of the case, and a refresh runs
- **THEN** no request names `09511211`
- **AND** the refresh writes no figures and no rewards of the case

#### Scenario: The 168 list names a rejected case

- **WHEN** the cache holds a rejection record and no other data of a case, and the 168 list names the case with the section and the parcel of the project
- **THEN** the case does not enter the case list, and the record stays

#### Scenario: A former cache folder holds the case

- **WHEN** the cache holds a rejection record of a case, and the folder of a former id of the project holds the case with its dates
- **THEN** the case and its dates do not enter the project

#### Scenario: The parcel search returns a rejected case

- **WHEN** the parcel search of a refresh returns a case that the ownership check rejected, also with a name that the unit accepts now
- **THEN** the case does not enter the case list, and the record stays for a person

### Requirement: Data of a case that left is found and removed

`remove_foreign_cases()` SHALL also find the data that a case with a record of leaving left in the cache of a project that does not hold it, and SHALL name the project, the case and the layers. With the word to apply, it SHALL remove this data, keep the record and the city's name of a rejected case, make the backup, and keep the file time, as for a foreign case. These findings SHALL stand apart from the foreign cases, SHALL NOT count for the limit, and SHALL NOT write a record. Data of a case without a record SHALL stay.

#### Scenario: The leftovers of a rejected case go

- **WHEN** the cache of 大安段一小段557 holds a rejection of `09511211` and its dates, status, header, figures and rewards, and the command runs with `--apply`
- **THEN** these layers hold no `09511211`, and all other cases are unchanged
- **AND** the rejection record and the name stay, and `foreign_cases` gets no entry
- **AND** a second run finds nothing

#### Scenario: A look writes nothing

- **WHEN** the command runs without `--apply`
- **THEN** it prints each project, case and layer, and no file changes

#### Scenario: A case list that is empty

- **WHEN** a cache holds dates of a case, no case list and no record of that case
- **THEN** the data stays
