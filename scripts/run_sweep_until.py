#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the targeted portal sweep NOW until a given local deadline (HH MM).

One-off operational launcher for fix-targeted-portal-matcher task 5.2. It passes the
time to the sweep's own --deadline — intervals, ledger, cache writes and regeneration
behave exactly as an overnight run. Until 2026-12-24 it set two module names that the
sweep had stopped to read, so the run went on to the default 06:30.

Usage:
    python scripts/run_sweep_until.py 22 30

Single-writer rule (facts §17): nothing else may read/write data/.link_cache
while this runs. Stop = kill this process tree only.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import scripts.fetch_remaining_national_portal as mod  # noqa: E402


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: python scripts/run_sweep_until.py HH MM", file=sys.stderr)
        return 2
    sys.argv = ["fetch_remaining_national_portal.py", "--deadline", ":".join(sys.argv[1:])]
    return mod.main()


if __name__ == "__main__":
    sys.exit(main())
