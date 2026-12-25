## Context

The city's header (`get_project168_top.ashx`, `NAME`) is the current word for each case. Every refresh reads it, and
`refreshed_schedule` puts the derived status over the held one. `answers.FINISHED_SCHEDULES` and `_LATER_THAN_APPROVED`
know both finished words since 2026-12-24. Only the first step, header to word, never gave one of them.

The full refresh of 2026-12-25 read every header, so the cache holds the evidence for the correction.

## Goals / Non-Goals

**Goals:** each finished case has the city's own word; the graph says that the building stands; no date, card or
dashboard stage changes.

**Non-Goals:** a status for headers that derive none today; a new request; a repair of folders that no project uses.

## Decisions

**D1. The status keeps the city's word, and the viewer has one word for both.** The two headers are two states: 完成成果備查
comes after 已完工. The cache keeps the difference. For a reader both mean that the building stands, so the graph writes
`[已完工]`. *Not chosen:* one status for both in the cache, because the city's word would then be lost.

**D2. The test is for 已完工 and 完成成果備查, not for 完工 and 備查.** A header such as 申請成果備查 would be a request and no
result. It stays 施工中, as today. The closing words (駁回, 撤回, 失效, 撤銷) and the review words are tested before, so they win.

**D3. The held statuses are corrected by a command, not by the rebuild.** The rebuild copies the status from the cache.
If it derived the status, the cache and the payload would say two things, and `answers.permit_can_change` reads the cache.

**D4. The command corrects finished cases only.** It derives the status from the held header with the same function as a
refresh, and it changes a case only when the result is a finished word. It leaves a case with the status 無 or a closing
status alone: 無 means that the city emptied the case after the header was read.

**D5. The command reads the projects of the payload only,** as `remove_foreign_cases` does. A folder of an older identity
is not in use. It keeps the last-write time of `result.json`, which means "when the cases were last read".

**D6. The link list hides both words.** E11 (2026-11-12) keeps construction and completion out of that list. Without the
second word, 265 cases would get a badge there.

## Risks / Trade-offs

- **The city calls a case finished by mistake.** The header is read at every refresh, so a later word wins again.
- **A late 使照 does not arrive** (accepted, see the proposal). The national portal and the permit file can still give it.
- **The longer label.** 271 nodes get a word in the graph. The width of a label is computed with the badge, and the smoke
  test runs over the payload with the new statuses.

## Migration Plan

One sitting by day, on the user's word: merge, backup, `correct_finished_statuses.py` (look, then `--apply`), rebuild,
checks, publication. Going back: restore the backup and revert the payload commit.
