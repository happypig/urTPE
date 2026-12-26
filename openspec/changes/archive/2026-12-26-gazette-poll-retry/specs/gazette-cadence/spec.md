## ADDED Requirements

### Requirement: A check asks the publisher again before it fails

A check SHALL ask the publisher again after a pause when a request gets no answer, when the page holds no link to a PDF, or when the document behind the link is not a PDF. It SHALL make at most three tries. Each try SHALL start with the page, because the publisher can repoint its link between two tries.

A check SHALL NOT ask again after a failure that no answer of the publisher caused, such as a document whose date cannot be read or an archive that cannot be written. A failed try SHALL archive nothing and SHALL NOT change what the next check compares with.

All tries and pauses of one check SHALL end within one time limit, also when the publisher sends its answer slowly. That limit SHALL be shorter than the time that the PDF-cycle coordinator gives to the check, so that the check ends by itself and leaves its record.

A check SHALL leave one record, whatever the number of its tries. The record SHALL say how many tries the check made and why each failed try failed, also when a later try was good.

#### Scenario: The second try is good

- **WHEN** the publisher closes the connection of the first try and answers the second one with a page that names a new gazette
- **THEN** the gazette is archived and the check is recorded as a new gazette
- **AND** the one record says that the check made two tries, with the cause of the first

#### Scenario: The document fails and the link has moved

- **WHEN** the page is read, its PDF cannot be retrieved, and the page names another PDF at the next try
- **THEN** the check retrieves the PDF that the page names now

#### Scenario: Every try fails

- **WHEN** three tries get no answer
- **THEN** the check is recorded once, as failed, with three tries and with the last cause
- **AND** nothing is archived, and the next check compares with what the last good check saw

#### Scenario: A maintenance page

- **WHEN** the publisher answers with a page that holds no link to a PDF, or with a web page in place of the PDF
- **THEN** the check asks again

#### Scenario: A document that cannot be dated

- **WHEN** the publisher serves a PDF and neither the PDF nor the page gives a date for it
- **THEN** the check fails after one try, and the PDF is not retrieved again

#### Scenario: An answer that comes too slowly

- **WHEN** the publisher sends its answer in small pieces and has not finished at the time limit of the check
- **THEN** the check ends at that limit, as failed, with the number of tries that it made
- **AND** the check has ended before the coordinator would end it

#### Scenario: No time for another try

- **WHEN** a try fails and its pause would leave no time for another one
- **THEN** the check ends there, and the record holds the number of tries that it made
