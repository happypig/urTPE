"""Make `viewer/patched_values.data.js` from `data/patched_values.json`, without an ingest.

A PDF ingest writes both files (openspec patched-values-on-the-page, board step 20b). A person starts this
command for the first file, because the record of the last ingest can be older than the code that publishes
it, and after a change of the format.

    python scripts/write_patched_values_js.py [--data data] [--viewer viewer]

It also writes the new version of the file into the pages of the viewer.

**Commit the file and `index.html` afterwards.** Both are paths of the emission: an uncommitted change stops the next gazette
(exit 6) and the publication of the sweep.

Exit codes: 0 written; 2 refused, nothing written: the record is missing or cannot be read, or it belongs to
another ingest than the payload of the viewer; 5 another run holds the output tree.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.doc_measurements import DocSyncError, load_payload  # noqa: E402
from urtpe import patched_values, viewer  # noqa: E402
from urtpe.lock import run_exclusive  # noqa: E402


def write(data: pathlib.Path, viewer_dir: pathlib.Path) -> int:
    record = data / patched_values.FILENAME
    try:
        document = json.loads(record.read_text(encoding="utf-8"))
        page = patched_values.for_page(document)
        payload = load_payload(viewer_dir / "projects.data.js")
    except (OSError, ValueError, KeyError, TypeError, DocSyncError) as exc:
        print("[ERROR] cannot read %s with its payload (%s: %s); nothing is written. A PDF ingest makes the record."
              % (record, type(exc).__name__, exc), file=sys.stderr)
        return 2
    if page["generated_at"] != payload.get("generated_at"):
        print("[ERROR] %s is of the ingest of %s and the payload of the viewer of %s; nothing is written."
              % (record, page["generated_at"], payload.get("generated_at")), file=sys.stderr)
        return 2
    path = viewer.write_patched_values_js(str(viewer_dir), page)
    if (viewer_dir / "index.html").exists():
        viewer.stamp_assets(str(viewer_dir))
    print("[OK] %s: %d entries, of the ingest of %s. Now commit the file and index.html: both are paths of the emission."
          % (path, len(page["entries"]), page["generated_at"]))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 epilog="Commit the file afterwards: an uncommitted one stops the next gazette.")
    ap.add_argument("--data", type=pathlib.Path, default=ROOT / "data", help="the output tree with patched_values.json")
    ap.add_argument("--viewer", type=pathlib.Path, default=ROOT / "viewer", help="the viewer with projects.data.js")
    args = ap.parse_args(argv)
    if not args.data.is_dir():
        print("[ERROR] no output tree at %s" % args.data, file=sys.stderr)
        return 2
    return run_exclusive(args.data, lambda: write(args.data, args.viewer))


if __name__ == "__main__":
    raise SystemExit(main())
