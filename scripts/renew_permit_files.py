#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Renew the two use-permit files of data.taipei in the archive root (openspec permit-files-renewed, board step 8n).

The gazette cycle runs this directly before its rebuild, and no other job does: a newer file changes the payload, and only
that run publishes it. The rule is in `urtpe/permit_sources.py`: no held permit may be lost. A refusal keeps both held files.

    python scripts/renew_permit_files.py            # a look: asks data.taipei, writes nothing
    python scripts/renew_permit_files.py --apply    # replaces the held files when nothing is lost

By hand, rebuild and publish in the same sitting. Without that the guard of the next sweep refuses its night.
`--accept-loss 115使字第0001號` accepts that the authority withdrew this one permit. It can be given more than once, only by
a person: the cycle never passes it.

Exit codes: 0 renewed or unchanged; 1 refused or failed; 5 a writer holds the lock of `data/`. It looks at no lock of the
archive root, because the cycle holds that one while this runs. `--json` prints one object in ASCII.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import permit_sources  # noqa: E402
from urtpe.lock import EXIT_LOCK_HELD, LockHeld, SingleWriterLock  # noqa: E402

DATA = ROOT / "data"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="replace the held files (default: a look, nothing written)")
    ap.add_argument("--accept-loss", action="append", default=[], metavar="NUMBER",
                    help="a held permit that may go, by its full number; repeatable, for a person only")
    ap.add_argument("--archive-root", default=None, help="archive directory (default: the configured archive root)")
    ap.add_argument("--json", action="store_true", help="print the outcome as JSON")
    args = ap.parse_args(argv)
    root = args.archive_root
    if not root:
        from urtpe.archive import DEFAULT_ARCHIVE_ROOT
        root = DEFAULT_ARCHIVE_ROOT

    code = None
    try:
        out = permit_sources.renew_permit_files(root, accept_loss=args.accept_loss, write=args.apply,
                                                lock=SingleWriterLock(DATA))
    except LockHeld as exc:
        out, code = {"status": "failed", "cause": str(exc), "new": 0, "numbers": [], "newest": ""}, EXIT_LOCK_HELD
    if args.json:
        print(json.dumps(out))
    else:
        text = "permit files: %s, %d new%s%s" % (
            out["status"], out["new"], ", newest " + out["newest"] if out["newest"] else "",
            "" if args.apply else " (a look: nothing written)")
        for line in (text, out["cause"], " ".join(out["numbers"])):
            if line:
                enc = sys.stdout.encoding or "utf-8"
                print(line.encode(enc, "backslashreplace").decode(enc))
    return code if code is not None else 0 if out["status"] in ("renewed", "unchanged") else 1


if __name__ == "__main__":
    raise SystemExit(main())
