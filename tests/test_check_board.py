# -*- coding: utf-8 -*-
"""`scripts/check_board.py` finds an Order row and a register row that do not agree.

The board here is a small one of its own. No test reads `docs/inspections/optimization.md`: the cycle runs every case
before it publishes, so a disagreement in that document would then stop a gazette.
"""
from __future__ import annotations

import pytest

from scripts import check_board

BOARD = """\
## Order and dependencies
### Open steps, in the order of execution

| Step | Part | Item | State |
|---:|---|---|---|
| 8a | I | **A13** — waits for a lock | implemented (the first run must be observed) |
| 8 | I | **A6** — nightly refresh | parked (measure first) |
| 19 (page) | III | **O10** — a page | proposed |

### Done steps

| Step | Part | Item | State |
|---:|---|---|---|
| 1 | I | **A1** — the lock | **done**: closed 2026-11-22 |
| 5e | I | **Date order** — of cases | **done**: archived 2026-12-23 |
| 6 | II | **D11 = A** — the count rule | **done**: archived 2026-11-24 |
| 7 | II | **S5**, then **S3** — the choice of rule | **done**: archived 2026-12-23 |
| 7c | IV | **N4** — overrides | **done**: 2026-12-23 |
| 19 (fix) | III | **O10 step 3** — the note | **done**: archived 2026-12-23 |

## Status register
### Open items (state on 2026-12-14)

| Item | State | Since | Evidence | Next action |
|---|---|---|---|---|
| **S3 offer pool** — reads all caches | proposed | 2026-12-13 | M10 | decide |
| **U13**, **A13** (step 8a) — a job loses its turn | implemented | 2026-12-24 | a \\| b | read the record |
| **U7**, **A6** (step 8) — a cadence | parked | 2026-11-22 | U-D4 | 8c |
| **O4**, **O10** (page) — Part III | proposed | 2026-11-19 to 2026-11-21 | Part III | the user |

### Closed items (state on 2026-12-14)

| Item | State | Since | Evidence |
|---|---|---|---|
| **A1**, **A2** | closed | 2026-11-22 | `efc5c32` |
| **Step 5e** — date order of merged cases | archived | 2026-12-23 | `7a48815` |
| **D11** | archived | 2026-11-24 | the Decisions table |
| **S5** — the gate rule? | archived | 2026-12-23 | S5-2 |
| **S3** — the offer step? | closed | 2026-12-23 | S3-1 |
| **N4** — overrides | closed | 2026-12-23 | three entries |
| **O10 step 3** (step 19, the fix) — the gap note | archived | 2026-12-23 | `b8168e3` |
"""


def faults(old="", new=""):
    assert BOARD.count(old) == 1 or not old
    return check_board.compare(BOARD.replace(old, new) if old else BOARD)[1]


def test_a_board_that_agrees_has_no_fault_and_every_step_is_compared():
    pairs, found = check_board.compare(BOARD)
    assert found == []
    assert [p.split(":")[0] for p in pairs] == ["step " + s for s in ("8a", "8", "19 (page)", "1", "5e", "6", "7", "7c", "19 (fix)")]
    assert not [p for p in pairs if p.endswith("?")]


@pytest.mark.parametrize("old, new, step", [
    ("| implemented (the first run must be observed) |", "| proposed |", "8a"),
    ("| implemented | 2026-12-24 | a", "| archived | 2026-12-24 | a", "8a"),
    ("| parked | 2026-11-22 | U-D4", "| proposed | 2026-11-22 | U-D4", "8"),
    ("| closed | 2026-11-22 |", "| observed | 2026-11-22 |", "1"),
    ("**done**: closed 2026-11-22", "**done**: archived 2026-11-22", "1"),
    ("**done**: archived 2026-11-24", "**done**: archived 2026-11-25", "6"),
    ("| closed | 2026-12-23 | S3-1", "| proposed | 2026-12-23 | S3-1", "7"),
    ("| closed | 2026-12-23 | three", "| implemented | 2026-12-23 | three", "7c"),
])
def test_one_changed_cell_is_named_with_its_step(old, new, step):
    [fault] = faults(old, new)
    assert "step %s:" % step in fault and "line " in fault


def test_two_parts_of_one_step_number_are_two_steps():
    [fault] = faults("| archived | 2026-12-23 | `b8168e3`", "| implemented | 2026-12-23 | `b8168e3`")
    assert "step 19 (fix):" in fault


def test_a_longer_name_does_not_stand_for_a_shorter_one():
    """`S3 offer pool` is open and `S3` is closed."""
    [fault] = faults("| **S3** — the offer step? | closed | 2026-12-23 | S3-1 |\n", "")
    assert "step 7:" in fault and "no row" in fault and "S3" in fault


@pytest.mark.parametrize("old, new, words", [
    ("| **D11** |", "| **D12** |", "no row"),
    ("| **N4** — overrides | closed | 2026-12-23 | three entries |", "| **N4** — overrides | closed | 2026-12-23 | x |\n| **N4** | closed | 2026-12-23 | y |", "lines"),
    ("| **N4** — overrides | **done**", "| overrides | **done**", "no bold name"),
    ("(step 8a)", "(step 9z)", "no row of the Order table"),
    ("| proposed | 2026-12-13 |", "| maybe | 2026-12-13 |", "no state word"),
    ("| proposed |\n\n### Done", "| soon |\n\n### Done", "does not fit"),
    ("| **done**: closed 2026-11-22 |", "| closed 2026-11-22 |", "does not fit"),
    ("| parked (measure first) |", "| **done**: closed 2026-12-24 |", "does not fit"),
])
def test_what_cannot_be_compared_is_a_fault_and_never_a_silent_skip(old, new, words):
    assert [f for f in faults(old, new) if words in f]


@pytest.mark.parametrize("old, new, words", [
    ("| 8 | I | **A6** — nightly refresh |", "| 8 | I | **A6** — nightly | refresh |", "line 7 has 5 cells"),
    ("### Closed items", "### Items", "no heading"),
    ("### Done steps\n", "### Done steps\n\n#### Later\n", "no table"),
])
def test_a_table_that_cannot_be_read_is_exit_1(tmp_path, capsys, old, new, words):
    path = tmp_path / "board.md"
    path.write_text(BOARD.replace(old, new), encoding="utf-8")
    assert check_board.main(["--check", "--board", str(path)]) == 1
    assert words in capsys.readouterr().out


def test_the_command_reads_one_file_and_writes_nothing(tmp_path, capsys):
    path = tmp_path / "board.md"
    path.write_bytes(BOARD.replace("\n", "\r\n").encode("utf-8"))
    before = path.read_bytes()
    assert check_board.main(["--check", "--board", str(path)]) == 0
    assert "9 steps agree" in capsys.readouterr().out
    path.write_text(BOARD.replace("| parked | 2026", "| proposed | 2026"), encoding="utf-8")
    assert check_board.main(["--check", "--board", str(path)]) == 1
    assert "DISAGREES" in capsys.readouterr().out
    assert check_board.main(["--check", "--board", str(tmp_path / "none.md")]) == 1
    path.write_bytes(before)
    assert [p.name for p in tmp_path.iterdir()] == ["board.md"] and path.read_bytes() == before
