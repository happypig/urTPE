"""Add the observed cause of each departed family to data/departure_causes.json.

openspec change ``record-departure-causes``. A durable tool (undated), run by a
person; the nightly cycle does not run it. The pure rules live in
``scripts/departure_causes.py``; this file reads the PDFs and the city's two
public pages and writes the one tracked file.

What it does, per transition between consecutive archived gazettes:

1. Finds the families that left (same reading and diff as the release-diff
   report, without the reconciliation pass the report adds for its headline).
2. Drops every family whose section and first parcel are still printed in the
   later PDF. Those are reading artefacts (a corrected district cell, a cell
   the reader excluded as publisher-truncated), not removals.
3. Looks the rest up in the live uro.gov.taipei status table (12 districts) and
   the 核定案 announcement list (8 pages of 200), 2 s apart, once per run.
4. Adds the entries that are missing. It never rewrites one; a status that
   differs from the stored entry is printed and left alone.
5. Prints a cross-check against ``data/.link_cache`` (read-only, nothing stored):
   every case whose live status differs from the cache, or that the cache lacks.

The link cache is not a source. Measured 2026-12-16, the cache for the three
unexplained families was last written 2026-11-06 and holds no announcements.

Usage:
    python scripts/build_departure_causes.py --dry-run
    python scripts/build_departure_causes.py --only-left-in 2026-09-24
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import departure_causes as dc  # noqa: E402
import release_diff_report as rdr  # noqa: E402
from release_diff import diff_releases  # noqa: E402

STATUS_PAGE = "https://uro.gov.taipei/cp.aspx?n=E06DCE2A43AF2B4F"
NOTICE_PAGE = ("https://uro.gov.taipei/News.aspx?n=84B16ECE22E9FD00"
               "&sms=CC49E1BF66CBBEB8&page=%d&PageSize=200")
SNAPSHOT = ROOT / "data" / "departure_causes.json"
CACHE_DIR = ROOT / "data" / ".link_cache"


def fetch(url: str, pause: float) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        page = r.read().decode("utf-8", "replace")
    time.sleep(pause)
    return page


def fetch_cases(pause: float) -> list[dict]:
    base = fetch(STATUS_PAGE, pause)
    links = dc.require_rows(list(dc.parse_district_links(base, STATUS_PAGE).items()),
                            "the district menu")
    cases: list[dict] = []
    for name, url in links:
        rows = dc.require_rows(dc.parse_status_table(fetch(url, pause), url),
                               "the %s status table" % name)
        print("[INFO] %s: %d cases" % (name, len(rows)), file=sys.stderr)
        cases += rows
    return cases


def fetch_notices(pause: float) -> list[dict]:
    first = fetch(NOTICE_PAGE % 1, pause)
    notices = dc.parse_notice_list(first, NOTICE_PAGE % 1)
    for p in range(2, dc.max_page(first) + 1):
        notices += dc.parse_notice_list(fetch(NOTICE_PAGE % p, pause), NOTICE_PAGE % p)
    print("[INFO] %d announcements" % len(notices), file=sys.stderr)
    return dc.require_rows(notices, "the announcement list")


def raw_text(path: pathlib.Path) -> str:
    import pymupdf
    doc = pymupdf.open(str(path))
    try:
        return "".join(dc.squash(page.get_text()) for page in doc)
    finally:
        doc.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(SNAPSHOT))
    ap.add_argument("--archive-root", default=str(rdr.ARCHIVE_ROOT))
    ap.add_argument("--only-left-in", default="", help="one release id, e.g. 2026-09-24")
    ap.add_argument("--pause", type=float, default=2.0, help="seconds between requests")
    ap.add_argument("--dry-run", action="store_true", help="print, write nothing")
    args = ap.parse_args(argv)

    archive_root = pathlib.Path(args.archive_root)
    releases, members = rdr.discover_releases(archive_root)
    if not releases:
        print("[ERROR] no archived publications in %s" % archive_root, file=sys.stderr)
        return 2
    pairs = [(releases[i - 1], releases[i]) for i in range(1, len(releases))]
    if args.only_left_in:
        pairs = [p for p in pairs if p[1].gazette_id == args.only_left_in]
        if not pairs:
            print("[ERROR] %s is not a release with a predecessor" % args.only_left_in,
                  file=sys.stderr)
            return 2
    need = {r.gazette_id: r for p in pairs for r in p}
    corpus = rdr.build_corpus(members)
    ledger = pathlib.Path(__import__("os").environ.get("URTPE_LEDGER")
                          or (archive_root / "corrections.jsonl"))
    for r in releases:
        if r.gazette_id in need:
            print("[INFO] reading %s" % r.gazette_id, file=sys.stderr)
            rdr.read_release(r, corpus, ledger)

    departed = []  # (previous release, current release, family)
    for prev, cur in pairs:
        d = diff_releases(prev.gazette_id, cur.gazette_id, prev.families, cur.families)
        departed += [(prev, cur, fam) for fam in d.dead]
    print("[INFO] %d departed families over %d transition(s)" % (len(departed), len(pairs)),
          file=sys.stderr)

    # 2. Reading artefacts first, so the network is not touched for nothing.
    texts: dict[str, str] = {}
    todo, skipped = [], []
    for prev, cur, fam in departed:
        m = dc.latest_member(fam)
        if cur.gazette_id not in texts:
            texts[cur.gazette_id] = raw_text(cur.path)
        if dc.still_printed(texts[cur.gazette_id], m.name):
            skipped.append((cur.gazette_id, fam.project_id))
        else:
            todo.append((prev, cur, fam, m))
    for left_in, pid in skipped:
        print("SKIP  %s  %s  (still printed in the later PDF: a reading artefact)"
              % (left_in, pid))
    if not todo:
        print("nothing to look up")
        return 0

    # 3. The city's two pages.
    cases = fetch_cases(args.pause)
    notices = fetch_notices(args.pause)
    observed = dt.date.today().isoformat()

    new_entries, cross = [], []
    for prev, cur, fam, m in todo:
        implementer = ""
        for rec in prev.record_dicts:
            if str(rec.get("recno")) == str(m.recno):
                implementer = rec.get("implementer", "")
                break
        entry = dc.build_entry({"name": m.name, "iso": m.iso_date, "land": m.land,
                                "implementer": implementer},
                               cur.gazette_id, cases, notices, observed)
        new_entries.append(entry)
        # 5. read-only cross-check against the link cache.
        live = {c["case_id"]: c["status"] for c in cases if dc.same_unit(c["name"], m.name)}
        rp = CACHE_DIR / fam.project_id / "result.json"
        if rp.exists():
            try:
                cached = dc.cache_status_texts(json.loads(rp.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                cached = {}
            cross += dc.cross_check(fam.project_id, live, cached)
        else:
            cross.append("%s: no link-cache directory" % fam.project_id)

    out = pathlib.Path(args.out)
    existing = []
    if out.exists():
        existing = json.loads(out.read_text(encoding="utf-8")).get("entries", [])
    merged, diffs = dc.merge_entries(existing, new_entries)
    have = {dc.entry_key(e) for e in existing}
    added = [e for e in new_entries if dc.entry_key(e) not in have]
    for e in added:
        print("ADD   %s  %s  %s" % (e["left_in"], e["land_core"], dc.cause_text(e)))
    for line in diffs:
        print("CHANGED (not written)  " + line)
    print("\ncache cross-check (printed only, nothing stored): %d line(s)" % len(cross))
    for line in cross:
        print("  " + line)
    print("\n%d added, %d already recorded, %d skipped, %d changed-not-written"
          % (len(added), len(new_entries) - len(added), len(skipped), len(diffs)))

    if args.dry_run:
        print("dry run: nothing written")
        return 0
    if added:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(dc.dumps(merged), encoding="utf-8", newline="\n")
        print("written %s" % out)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValueError as exc:
        print("[ERROR] %s" % exc, file=sys.stderr)
        raise SystemExit(1)
