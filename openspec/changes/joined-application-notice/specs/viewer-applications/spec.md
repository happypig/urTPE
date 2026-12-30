## ADDED Requirements

### Requirement: The page says that a person joined an application

An application that a person joined SHALL show this at its circle in the graph, at its number in the table, and in a note below the graph. The note SHALL say how much of the land was confirmed, both parcel counts, whether the applicant is an implementer of the project,
and that the number is later than the first one of the project when it is. The strength and the applicant are two statements. The words SHALL be 抽查的地號多數相同，筆數相近 for `parcels_most`, 抽查的地號有相同者，但筆數不同，可能是範圍調整 for `parcels_part`, and
只確認案名的地號在本單元內，其他範圍未確認 for `parcel_named`. The notice SHALL NOT depend on the block of the newest case under review, because a closed case has none.

The row of the project SHALL have the mark 含人工併入的申請, and 標記 SHALL have a filter for these applications. A joined application SHALL NOT show 待人工確認 for this reason. A part that the record does not state SHALL be left out, and SHALL NOT show as 0. In a row that is no project of the payload, the page SHALL NOT compare the case with
a project.

#### Scenario: A withdrawn case

- **WHEN** a project holds a withdrawn application that a person joined with `parcel_named`
- **THEN** its circle, its table row and one note say that it was joined by a person, and the note says that only the parcel of the case name was confirmed
- **AND** the row of the project has the mark 含人工併入的申請

#### Scenario: The filter

- **WHEN** the reader selects 人工併入的申請 under 標記
- **THEN** only the projects with such an application show

#### Scenario: A case name without a count

- **WHEN** the case name of a joined application states no parcel count
- **THEN** the note has no sentence about the counts, and no 0筆 is on the page

#### Scenario: The project is gone

- **WHEN** the application file names a project that the payload does not hold any more, and one of its applications was joined
- **THEN** the application has a row of its own without a notice that compares it with 本專案

#### Scenario: No joined application

- **WHEN** no application of the page was joined with a strength
- **THEN** the page is the same as before, except that 標記 names the new filter with the number 0
