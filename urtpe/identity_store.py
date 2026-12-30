"""The identity ledger on disk: read it whole, append a checked set, never rewrite.

It lives beside the correction ledger, outside the working tree, for the same reason. Two things
differ (openspec change identity-ledger). A line that cannot be read stops the reader: a skipped
line would make an assigned unit look new, and a second uid would be made for it. And reading makes
neither the file nor its folder, because the default path is the live one from every worktree.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from urtpe import identity

DEFAULT_IDENTITY_PATH = Path(
    os.environ.get("URTPE_IDENTITY_LEDGER")
    or Path(__file__).resolve().parents[2] / "urtpe-gazettes" / "identities.jsonl"
)


def parse_entries(text: str, path: Path | str) -> list[identity.Entry]:
    """Every entry of a text that was read from `path`; the line number is in the error. A caller that also needs the digest
    of the file gives the text of the bytes that it counted, because the operator can append between two reads."""
    out = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            out.append(identity.Entry.from_json(json.loads(line)))
        except ValueError as exc:  # JSONDecodeError and IdentityError
            raise identity.IdentityError(f"{path}, line {number}: {exc}") from None
    return out


def load_entries(path: Path | str) -> list[identity.Entry]:
    """Every entry of a file, a draft included."""
    return parse_entries(Path(path).read_text(encoding="utf-8"), path)


def dump_entries(entries) -> str:
    return "".join(json.dumps(e.to_json(), ensure_ascii=False) + "\n" for e in entries)


class IdentityLedger:
    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path is not None else DEFAULT_IDENTITY_PATH

    def read(self) -> list[identity.Entry]:
        return load_entries(self.path) if self.path.exists() else []

    def state(self) -> identity.State:
        return identity.replay(self.read())

    def append(self, entries) -> identity.State:
        """Append a set as a whole, after the ledger was replayed with it."""
        entries = list(entries)
        state = identity.replay(self.read() + entries)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # a hand edit can leave the last line without its end, and two entries on one line are none
        torn = self.path.exists() and self.path.read_bytes()[-1:] not in (b"", b"\n")
        with self.path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(("\n" if torn else "") + dump_entries(entries))
        return state
