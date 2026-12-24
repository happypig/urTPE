"""Compare the State column of the Order tables with the status register of the optimization board.

Usage: python scripts/check_board.py [--check]
Both tables are in `docs/inspections/optimization.md`. The register holds the state of an item, and the State column of
"Order and dependencies" mirrors it; sessions changed one and not the other (board review of 2026-12-13). Without a flag
the script prints each step with its rows and then the disagreements. `--check` prints the disagreements only. It reads
that one file and writes nothing. Exit 0: the two agree. Exit 1: they do not, or a table cannot be read.

A step finds its rows by the step number in the Item cell of the register, `(step 8a)`, and without one by the bold name
of the item, `**A4**`. A step that finds no row, or two rows for one name, is a disagreement too: a step that nothing
compares must not read as a step that agrees.

Do not make a pytest case of the real board. The cycle runs every case before it publishes, so two cells of a document
could then stop a gazette (`tests/test_check_board.py` uses a board of its own).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "docs" / "inspections" / "optimization.md"

#: "State words" of the register. The second value says whether an item in that state is done ("What done means").
STATES = {"proposed": False, "decided": True, "in change": False, "implemented": False, "observed": False,
          "archived": True, "closed": True, "parked": False, "waits for an event": False}
ORDER_TABLES = {"### Open steps": False, "### Done steps": True}      # heading -> the table holds done steps
REGISTER_TABLES = ("### Open items", "### Closed items")

_STEP = re.compile(r"\(step (\d+[a-z]?)(?:, the (\w+))?\)|\*\*Step (\d+[a-z]?)\*\*")
_WORD = "|".join(sorted(STATES, key=len, reverse=True))
_CELL = re.compile(r"(\*\*done\*\*: )?(?:(%s)\b)?\s*(\d{4}-\d{2}-\d{2})?" % _WORD)


class BoardError(ValueError):
    """The board has not the form that this script reads."""


def read_table(text: str, heading: str) -> list[dict]:
    """The rows of the first table under a heading, each as {column: cell} with its line number in `line`."""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith(heading)), None)
    if start is None:
        raise BoardError("no heading %r" % heading)
    rows, columns = [], None
    for number, line in enumerate(lines[start + 1:], start + 2):
        if not line.startswith("|"):
            if columns or line.startswith("#"):
                break
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if columns is None:
            columns = cells
        elif len(cells) != len(columns):
            raise BoardError("line %d has %d cells, and its table has %d columns" % (number, len(cells), len(columns)))
        elif not all(re.fullmatch(r":?-+:?", c) for c in cells):
            rows.append({**dict(zip(columns, cells)), "line": number})
    if not rows:
        raise BoardError("no table under %r" % heading)
    return rows


def names(item: str) -> list[str]:
    """The bold names that open an Item cell. `**D11 = A**` names D11 with its decision."""
    return [n.split(" = ")[0] for n in re.findall(r"\*\*(.+?)\*\*", item.split(" — ")[0])]


def steps_named(item: str) -> list[str]:
    """The steps that an Item cell of the register names, as the Order table writes them: `(step 19, the fix)` is `19 (fix)`."""
    return [(m.group(1) or m.group(3)) + (" (%s)" % m.group(2) if m.group(2) else "") for m in _STEP.finditer(item)]


def rows_of(step: dict, register: list[dict]) -> list[tuple[str, list[dict]]]:
    """(what was looked for, the rows found) of one step: by its number, else one search for each name."""
    found = [r for r in register if step["Step"] in steps_named(r["Item"])]
    if found:
        return [("step " + step["Step"], found)]
    return [(n, [r for r in register if n in names(r["Item"])]) for n in names(step["Item"])]


def compare(text: str) -> tuple[list[str], list[str]]:
    """(one line for each step with its rows, the disagreements)."""
    register = [r for heading in REGISTER_TABLES for r in read_table(text, heading)]
    pairs, faults = [], []
    for r in register:
        if r["State"] not in STATES:
            faults.append("line %d: the register has the state %r, which is no state word" % (r["line"], r["State"]))
    steps = []
    for heading, done_table in ORDER_TABLES.items():
        for step in read_table(text, heading):
            at = "line %d, step %s" % (step["line"], step["Step"])
            steps.append(step["Step"])
            done, word, date = _CELL.match(step["State"]).groups()
            if not (done or word) or bool(done) != done_table:
                faults.append("%s: the State cell %r does not fit the table %r" % (at, step["State"], heading[4:]))
                continue
            searches = rows_of(step, register)
            if not searches:
                faults.append("%s: the Item cell has no bold name to look for" % at)
            rows = []
            for wanted, found in searches:
                if len(found) != 1:
                    faults.append("%s: %s in the register for %s" % (
                        at, "lines %s" % ", ".join(str(r["line"]) for r in found) if found else "no row", wanted))
                rows += found
            stands = ["%s since %s (line %d)" % (r["State"], r["Since"], r["line"]) for r in rows]
            pairs.append("step %s: %s = %s" % (step["Step"], step["State"].split(" (")[0], "; ".join(stands) or "?"))
            # One step can hold two items (S5 archived, S3 closed). Its cell then names one of the states, and all are done.
            agrees = (all(STATES.get(r["State"]) for r in rows) if done else True) and (
                not word or word in [r["State"] for r in rows]) and (
                not date or date in [r["Since"] for r in rows])
            if rows and not agrees:
                faults.append("%s: the Order table says %r, the register says %s" % (at, step["State"], "; ".join(stands)))
    for r in register:
        for name in steps_named(r["Item"]):
            if name not in steps:
                faults.append("line %d: the register names step %s, and no row of the Order table has it" % (r["line"], name))
    return pairs, faults


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="print the disagreements only")
    parser.add_argument("--board", type=Path, default=BOARD, help="the board to read (default: the one of this repository)")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        pairs, faults = compare(args.board.read_text(encoding="utf-8"))
    except (OSError, BoardError) as exc:
        print("[ERROR] %s: %s" % (args.board.name, exc))
        return 1
    if not args.check:
        print("\n".join(pairs))
    for fault in faults:
        print("DISAGREES %s" % fault)
    if not faults:
        print("[OK] %s: %d steps agree with the register" % (args.board.name, len(pairs)))
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
