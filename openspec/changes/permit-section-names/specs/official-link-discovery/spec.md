## ADDED Requirements

### Requirement: A permit is found under the other way of writing its section

The gazette and the permit files of the building authority can write the name of one section in two ways. The system SHALL read the letter `犂`
as `犁` in the name of a section, in the files and in the gazette.

When the files hold no permit at all in the section that the gazette prints, in that district, the system SHALL also compare the section without its leading
place name. The place name SHALL come from the 案名 of the same row, by the rule that the search of the city's platform uses. The shorter name SHALL count
only when the files hold a permit in it, in the same district. When the files know the printed section, the system SHALL compare that name alone.

The district, the 小段 and the full parcel number SHALL agree as before. What a project holds of a permit SHALL be counted with the same names, also where
two projects are compared.

#### Scenario: The files write the other letter
- **WHEN** 犁和段三小段302 is a project, and permit 112使字第0183號 of 2023-12-20 stands on 信義區犂和段三小段0302-0000
- **THEN** the project carries `links.permit` with the number 112使字第0183號 and that day

#### Scenario: The gazette prints a place name before the section
- **WHEN** the gazette prints 崇仁新村青年段一小段 with the parcel 711-3, the 案名 names 崇仁新村, and permit 097使字第0005號 stands on 萬華區青年段一小段0711-0003
- **THEN** the project carries `links.permit` with the number 097使字第0005號

#### Scenario: The files know the printed section
- **WHEN** the files hold a permit in 崇仁新村青年段一小段 on another parcel, and a permit in 青年段一小段 on 711-3
- **THEN** 崇仁新村711-3 gets neither of the two

#### Scenario: The case name names no such place
- **WHEN** a row has the section 崇仁新村青年段一小段 and its 案名 does not name 崇仁新村
- **THEN** no shorter name is compared, and the project has no permit

#### Scenario: Another 小段 or another district
- **WHEN** a permit stands on the same parcel number in 青年段二小段, or in 犂和段三小段 of another district
- **THEN** it does not witness the project

#### Scenario: The neighbour is compared with the holder of the longer name
- **WHEN** a permit lies on four parcels, the project 崇仁新村 holds three of them under the longer name, its neighbour in 青年段一小段 holds one, and the licence of the
  permit is of a later year than the construction of the neighbour
- **THEN** the permit belongs to 崇仁新村 and not to the neighbour
