# -*- coding: utf-8 -*-
"""Which land core stands in the 案名 of each approval that the correction ledger names by its cell? (stable-ledger-key)

The 15 lines before 2026-12-30 hold the text of a 地號 cell. This one-shot script made `urtpe/ledger_land_cores.json` from
the payloads of nine ingests in Git: where the cell and the date of a line fit a row, the 案名 stands beside it. It stops when
two rows fit or when two payloads state different land cores. It reads the ledger and never writes it.

    python scripts/ledger_land_cores_20261230.py <ledger>            # compare with the table
    python scripts/ledger_land_cores_20261230.py <ledger> --write
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe.ledger import LAND_CORES_PATH, normalize_land, read_ledger  # noqa: E402
from urtpe.links import extract_landcore_from_case_name  # noqa: E402

PAYLOADS = ("d23dbca", "1cb32f4", "3f63e0d", "6b97a83", "f0c10b0", "0642958", "c15fab5", "71ffe34", "3d00f60")


def names(ledger: Path) -> list[dict]:
    entries, faults = read_ledger(ledger)
    assert entries and not faults, faults
    # the payload shows a corrected date, and the line names the printed one
    wanted = {(normalize_land(land), iso): (iso, e.to if e.field == "iso_date" else iso) for e in entries for land, iso in e.keys}
    found: dict[tuple[str, str], set[str]] = {key: set() for key in wanted}
    for commit in PAYLOADS:
        blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:data/projects.json"], capture_output=True, check=True).stdout
        nodes = [n for p in json.loads(blob)["projects"] for n in p["nodes"]]
        for (land, iso), dates in wanted.items():
            rows = [n for n in nodes if n["date"] in dates and normalize_land(n["land"]) == land]
            assert len(rows) < 2, (commit, land, iso)
            found[land, iso] |= {extract_landcore_from_case_name(n["case_name"]) for n in rows}
    assert all(len(cores) == 1 and "" not in cores for cores in found.values()), found
    return [{"land": land, "iso_date": iso, "land_core": core} for (land, iso), (core,) in sorted(found.items())]


if __name__ == "__main__":
    text = "[\n" + ",\n".join(json.dumps(n, ensure_ascii=False) for n in names(Path(sys.argv[1]))) + "\n]\n"
    if "--write" in sys.argv:
        LAND_CORES_PATH.write_text(text, encoding="utf-8", newline="\n")
    print("%d names, %s" % (text.count("land_core"), "equal" if json.loads(text) == json.loads(LAND_CORES_PATH.read_text(encoding="utf-8")) else "DIFFERENT"))
