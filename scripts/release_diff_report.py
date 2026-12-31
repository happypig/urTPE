"""Build the release-diff report: read each archived PDF, diff it, render HTML.

The adapter around :mod:`scripts.release_diff`. It reads every distinct archived
publication, merges it under the current reader, pairs the releases against
each other, and renders a self-contained HTML page.

Read-only by construction. It writes one HTML file and nothing else: no
pipeline artefact, no viewer data, no archive entry. The single-writer lock and
the ~23 MB emission diff are not touched.

    python scripts/release_diff_report.py [--out docs/release-diff.html]

The completion corpus for each release is every *other* archived publication,
so a 地號 cell the publisher truncated is completed from a sibling release
rather than reported as a missing record. That is the same rule the CLI uses
(``urtpe.cli._corpus_excluding``), and it is what makes the record counts
comparable across releases.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from release_diff import (  # noqa: E402
    ReleaseFamily,
    ReleaseRecord,
    diff_releases,
    excluded_rows_note,
    payload_gap,
    publisher_link_for,
)
import departure_causes as departure_causes_mod  # noqa: E402
from urtpe import corpus as corpus_mod  # noqa: E402
from urtpe import cleanse as cleanse_mod  # noqa: E402
from urtpe import extract as extract_mod  # noqa: E402
from urtpe import ledger as ledger_mod  # noqa: E402
from urtpe import merge as merge_mod  # noqa: E402
from urtpe import reconcile as reconcile_mod  # noqa: E402

ARCHIVE_ROOT = pathlib.Path(
    __import__("os").environ.get("URTPE_ARCHIVE_ROOT")
    or ROOT.parent / "urtpe-gazettes"
)
CORPUS_CACHE = ROOT / ".corpus_cache"

# The publisher's gazette page. Its one PDF link is the live address of the
# newest document, and it is the source of the newest release's link.
PUBLISHER_PAGE = "https://uro.gov.taipei/cp.aspx?n=963B15B39CADB94E"


def fetch_live_publisher_url(page_url: str = PUBLISHER_PAGE) -> tuple[str, str]:
    """The publisher's current PDF link and its 資料更新 stamp.

    Returns ``(url, stamp)``, both empty when the page could not be read. The
    report is generated offline and must not fail because the publisher is
    unreachable; a missing live URL costs the newest release its link, and the
    report says so.
    """
    import urllib.error
    import urllib.request

    try:
        req = urllib.request.Request(page_url, headers={"User-Agent": "urtpe-gazette-poller"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            page = resp.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, TimeoutError):
        return "", ""

    m = re.search(r'href="([^"]*\.pdf)"', page, re.I)
    url = m.group(1) if m else ""
    if url.startswith("/"):
        url = "https://uro.gov.taipei" + url
    stamp_m = re.search(
        r"資料更新[：:]\s*</?[^>]*>?\s*([0-9]{2,4}-[0-9]{1,2}-[0-9]{1,2}[^<]*)", page)
    stamp = stamp_m.group(1).strip() if stamp_m else ""
    return url, stamp


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Release:
    """One archived publication, read under the current reader."""

    def __init__(self, gazette_id: str, path: pathlib.Path, aliases: list[str]):
        self.gazette_id = gazette_id
        self.path = path
        self.aliases = aliases
        self.sha256 = sha256(path)
        self.published_date = ""
        self.calendar = ""
        self.records_read = 0
        #: the highest 編號 that the PDF prints: the document numbers its rows from 1
        self.printed_rows = 0
        self.excluded = 0
        self.excluded_recnos: list[str] = []
        self.completed = 0
        self.duplicate_recnos = 0
        self.tables_found = 0
        self.families: list[ReleaseFamily] = []
        self.record_dicts: list[dict] = []
        self.tripwire_faults: list[str] = []
        self.ledger_applied = 0
        self.ledger_unmatched = 0
        # Whether the pipeline actually ingested this publication, per the
        # archive's own index. A publication that was archived but never
        # ingested is a different thing from one the dataset was built from,
        # and the report must not blur the two.
        self.ingested = False
        self.ingested_record_count = 0
        self.ingested_project_count = 0
        # The publisher URL that served this publication, when the archive
        # index records one. Empty for the publications archived before the
        # field existed — their URLs were never written down.
        self.publisher_url = ""
        self.publisher_stamp = ""

    @property
    def project_count(self) -> int:
        return len(self.families)

    @property
    def record_count(self) -> int:
        return sum(len(f.members) for f in self.families)


def discover_releases(archive_root: pathlib.Path) -> tuple[list[Release], list[tuple[str, pathlib.Path]]]:
    """Every distinct archived publication, oldest first, plus the corpus members.

    Distinct by content hash, not by filename. The city re-uploads a
    byte-identical PDF under a new name, and the archive holds both
    (``核定案件-2026-10-06.pdf`` and ``核定案件-2026-10-13.pdf`` are the same
    bytes). Counting files would report a release that was never published.

    The members are the archive's own: one per indexed publication, keyed on
    its published date. That is the same set the CLI builds, so the corpus
    cache is shared rather than rebuilt.
    """
    by_hash: dict[str, list[pathlib.Path]] = {}
    for path in sorted(archive_root.glob("核定案件-*.pdf")):
        by_hash.setdefault(sha256(path), []).append(path)

    releases: list[Release] = []
    for digest, paths in by_hash.items():
        # The publication date is the document's own 統計至 line, so it is read
        # from the bytes and not from the filename. The filename's date is the
        # publisher's upload stamp and disagrees with it (the 11-03 file is the
        # 10-28 gazette).
        published = extract_mod.find_published_date(str(paths[0])) or ""
        gazette_id = published or paths[0].stem.split("-", 1)[1]
        aliases = [p.name for p in paths]
        releases.append(Release(gazette_id, paths[0], aliases))

    releases.sort(key=lambda r: (r.gazette_id, r.path.name))

    # What the pipeline actually ingested, per the archive's own index. The
    # index is append-only, so the last ``first_ingest`` for a publication is
    # the run that produced the archived data.
    for entry in _read_index(archive_root):
        for r in releases:
            if r.gazette_id != entry["gazette_id"]:
                continue
            # The publisher URL is read from ANY entry that carries one, not
            # only from the ingest entry: a URL learned later (and verified by
            # the digest it serves) is still that publication's address.
            #
            # The stamp is read only from the entry that carries the URL, so a
            # release never inherits another release's 資料更新 date. The stamp
            # is the publisher's timestamp for the document that URL serves.
            if entry.get("publisher_url"):
                r.publisher_url = entry["publisher_url"]
                if entry.get("publisher_stamp"):
                    r.publisher_stamp = entry["publisher_stamp"]
            if entry["event"] not in ("first_ingest", "restored"):
                continue
            r.ingested = True
            r.ingested_record_count = entry["record_count"]
            r.ingested_project_count = entry["project_count"]

    # The corpus members: one per distinct publication, keyed on its published
    # date, exactly as `urtpe.cli._ingest_pdf` builds them from the index.
    members = [(r.gazette_id, r.path) for r in releases]
    return releases, members


def _read_index(archive_root: pathlib.Path) -> list[dict]:
    """The archive's append-only index, as plain dicts.

    Malformed lines are skipped, not fatal — the same rule the archive itself
    applies when it reads its own index.
    """
    path = archive_root / "index.jsonl"
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def build_corpus(members: list[tuple[str, pathlib.Path]]) -> list[dict]:
    """The completion corpus over every archived publication.

    Built once and filtered per release, rather than rebuilt per release. The
    candidate set is the same either way — a candidate carries the gazette it
    came from, so excluding one release's own rows is a filter — but the
    corpus cache is keyed on the member set, and a per-release build would
    miss the cache and rescan every PDF once per release.
    """
    return corpus_mod.build_corpus(members, exclude="", cache_dir=CORPUS_CACHE)


def highest_recno(records: list[dict], excluded_recnos: list[str]) -> int:
    """How many rows the PDF prints, read from its own numbers.

    Not read plus excluded: that sum agrees with itself, so a row that the reader lost without a word would not show."""
    numbers = [str(r.get("recno") or "") for r in records] + [str(n) for n in excluded_recnos]
    return max((int(n) for n in numbers if n.isdigit()), default=0)


def merge_rows(record_dicts: list[dict], ledger=None):
    """(cleansed records, projects, ledger outcome) of one read. The rows given are not changed."""
    raw = extract_mod.to_raw_records(record_dicts)
    clean = cleanse_mod.cleanse_all(raw, cleanse_mod.collect_districts(raw))
    outcome = ledger.apply(clean) if ledger is not None else None
    return clean, merge_mod.merge(clean, confirmed_pairs=outcome.confirmed_pairs if outcome else []), outcome


def read_release(release: Release, corpus: list[dict], ledger_path: pathlib.Path | None) -> None:
    """Read one release under the current reader and merge it.

    Mirrors the CLI's read path: the same corpus rule (every *other* archived
    publication), the same cleansing, the same merge, and the same ledger.

    The ledger matters for the count. It applies on every PDF ingest (D5,
    ledger-confirm-merge), and its ``confirm_merge`` entry unions one pair
    before scoring — so the pipeline's own count for a release is one lower
    than a merge without it. A report that skipped the ledger would disagree
    with the pipeline on every release the ledger touches.
    """
    corpus = [c for c in corpus if c.get("gazette_id") != release.gazette_id]
    records, meta = extract_mod.extract_pdf_with_meta(
        str(release.path), strict=False, corpus=corpus)
    release.record_dicts = records
    release.published_date = meta.get("published_date", "") or release.gazette_id
    release.calendar = meta.get("calendar", "")
    release.records_read = len(records)
    release.excluded = int(meta.get("excluded_count") or 0)
    release.excluded_recnos = [v for v in (meta.get("excluded_recnos") or "").split(",") if v]
    release.completed = int(meta.get("completed_count") or 0)
    release.duplicate_recnos = int(meta.get("duplicate_recnos") or 0)
    release.tables_found = int(meta.get("tables_found") or 0)
    release.printed_rows = highest_recno(records, release.excluded_recnos)

    ledger = None
    if ledger_path is not None and ledger_path.exists():
        ledger = ledger_mod.CorrectionLedger(ledger_path)
    clean, projects, outcome = merge_rows(records, ledger)
    if outcome is not None:
        release.ledger_applied = len(outcome.applied)
        release.ledger_unmatched = len(outcome.unmatched)
    release.families = [_to_family(p) for p in projects]

    from urtpe import tripwire as tripwire_mod
    tw = tripwire_mod.Tripwire()
    pages = _page_count(release.path)
    excluded = {int(v) for v in release.excluded_recnos if v.isdigit()}
    release.tripwire_faults = tw.check(
        records, pages=pages, tables_found=release.tables_found,
        duplicate_recnos=release.duplicate_recnos, excluded_recnos=excluded)
    release.tripwire_faults += tw.check_partition(clean, projects)


def _to_family(project) -> ReleaseFamily:
    members = tuple(
        ReleaseRecord(recno=m.recno, iso_date=m.iso_date, land=m.land,
                      name=m.name, district=m.district)
        for m in project.members)
    return ReleaseFamily(project_id=project.project_id, members=members)


def _page_count(path: pathlib.Path) -> int:
    import pymupdf
    doc = pymupdf.open(str(path))
    try:
        return len(doc)
    finally:
        doc.close()


def reconcile_pair(previous: Release, current: Release) -> reconcile_mod.ReconcileResult:
    """The record-level comparison, from the pipeline's own reconciler.

    Both sides are read without the recovery pass, so the comparison describes
    the published data and not this reader's completions.
    """
    return reconcile_mod.reconcile(
        previous.record_dicts, current.record_dicts,
        previous_id=previous.gazette_id, current_id=current.gazette_id,
    )


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def _esc(text) -> str:
    return html.escape(str(text), quote=True)


def _short(land: str, limit: int = 60) -> str:
    text = " ".join(str(land or "").split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _rec_label(rec: ReleaseRecord) -> str:
    return "%s · %s" % (rec.iso_date or "?", _short(rec.land, 44))


def _render_pdf_link(link) -> str:
    """One release's link to the document the city published for it.

    Two kinds, and the reader can tell them apart: 出版方最新檔 is the live
    link, which serves the newest document; 該版原始檔 is the version-specific
    URL that served this release. A release with neither says so — it does
    not borrow the live link, which would serve a different gazette.
    """
    e = _esc
    if not link.known:
        return '<span class="muted-cell">%s</span>' % e(link.label)
    stamp = ""
    if link.publisher_stamp:
        stamp = '<br><span class="stamp">資料更新 %s</span>' % e(link.publisher_stamp)
    return ('<a class="pdf-link" href="%s" target="_blank" rel="noopener">%s</a>%s'
            % (e(link.url), e(link.label), stamp))


def _render_pdf_link_note(live_url: str, live_stamp: str, newest: str) -> str:
    """How the 原始檔 column's URLs came about, and what is missing."""
    e = _esc
    bits = []
    if live_url:
        bits.append(
            "「出版方最新檔」指向出版方頁面上唯一的一個 PDF 連結，"
            "該連結每次發布都會改指向，所以它只對最新一版成立"
            + ("（出版方資料更新 %s）。" % e(live_stamp) if live_stamp else "。"))
    else:
        bits.append("出版方頁面本次無法讀取，所以最新一版沒有連結。")
    bits.append(
        "「該版原始檔」是該版當初被下載時的版本專屬網址；"
        "這種網址一旦知道就長期有效（實測 2026-10-15 的網址至今仍指向該版）。"
        "封存索引自本次變更起會記錄下載網址，"
        "所以之後每一版都會有屬於自己的連結；"
        "在本變更之前封存的各版沒有留下網址，該欄位顯示「未記錄」而不是指向別版。")
    return ('<p class="lead">%s</p>' % "".join(bits))


def _signed(n: int) -> str:
    return "%+d" % n


def render_html(releases: list[Release], diffs: list, generated_at: str,
                causes: dict | None = None,
                live_url: str = "", live_stamp: str = "",
                ledger_path: pathlib.Path | None = None) -> str:
    e = _esc
    out: list[str] = []
    w = out.append

    w("<!doctype html>")
    w('<html lang="zh-Hant">')
    w("<head>")
    w('<meta charset="utf-8">')
    w('<meta name="viewport" content="width=device-width, initial-scale=1">')
    w("<title>公報發布間差異 · 核定單元總數變化說明</title>")
    w("""<!--
  Generated by scripts/release_diff_report.py. Do not edit by hand.
  Self-contained: no external requests, opens offline from file:// like the viewer.

  Every figure is re-derived by reading each archived PDF under the current
  reader at generation time. Nothing is copied from a previous run.
-->""")
    w("""<style>
  /* The site's one design system: the cream palette the dashboard and the
     viewer share (viewer/app.css, viewer/dashboard.css). Light-only by
     construction — no dark-mode block, or these pages would be the only dark
     ones on the site (openspec: docs-cream-restyle). */
  :root{
    --bg:#fff8f4; --panel:#ffffff; --ink:#211d1d; --muted:#686362;
    --line:#f3d9bf; --accent:#ad4d2a; --tint:#fff1e8; --sun:#fde272;
    --add:#3fae74; --add-bg:#f0fdf4; --drop:#8e2626; --drop-bg:#fdf0ef;
    --warn:#8a5a00; --warn-bg:#fdf3dc; --info:#ad4d2a; --info-bg:#fff1e8;
    --muted-bg:#fdf0e7;
  }
  *{box-sizing:border-box}
  body{margin:0;padding:0 0 64px;background:var(--bg);color:var(--ink);
       font:15px/1.65 "Instrument Sans","Microsoft JhengHei","PingFang TC",system-ui,sans-serif}
  header{background:var(--panel);border-bottom:1px solid var(--line);padding:28px 32px;
         display:flex;align-items:center;gap:12px 16px;flex-wrap:wrap}
  header>div{flex:1;min-width:260px}
  h1{margin:0 0 6px;font-size:22px;letter-spacing:.01em}
  .sub{color:var(--muted);font-size:13px;margin:0;max-width:92ch}
  main{max-width:1240px;margin:0 auto;padding:0 32px}
  section{margin-top:44px}
  h2{font-size:17px;margin:0 0 4px;padding-bottom:8px;display:inline-block;
     padding:0 6px;background:linear-gradient(transparent 58%,var(--sun) 58%)}
  h2 .n{color:var(--muted);font-weight:400;margin-right:10px}
  h3{font-size:14.5px;margin:22px 0 8px}
  .lead{color:var(--muted);font-size:13.5px;margin:10px 0 18px;max-width:92ch}

  table{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:10px}
  th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);
        vertical-align:top}
  th{color:var(--muted);font-weight:600;font-size:12.5px;white-space:nowrap}
  td.num,th.num{font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
  tr.total td{font-weight:650;border-top:2px solid var(--line)}
  .add{color:var(--add);font-weight:650}
  .drop{color:var(--drop);font-weight:650}
  .zero{color:var(--muted)}

  .card{background:var(--panel);border:1px solid var(--line);
        border-top:4px solid var(--accent);box-shadow:6px 6px 0 var(--line);
        border-radius:0;
        padding:14px 16px;margin:12px 0}
  .card.warn{border-color:var(--warn);border-top-color:var(--warn);background:var(--warn-bg)}
  .card.stop{border-color:var(--drop);border-top-color:var(--drop);background:var(--drop-bg)}
  .card.info{border-color:var(--info);border-top-color:var(--info);background:var(--info-bg)}
  .card.add{border-color:var(--add);border-top-color:var(--add);background:var(--add-bg)}
  .ttl{font-weight:650;font-size:14px;margin-bottom:6px}
  .ttl small{display:block;font-weight:400;color:var(--muted);font-size:12.5px;
             margin-top:3px}
  .metric{font-variant-numeric:tabular-nums;font-weight:650}

  .cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
  .kv{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;font-size:13px}
  .kv dt{color:var(--muted)}
  .kv dd{margin:0;font-variant-numeric:tabular-nums}
  code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;
       background:var(--tint);padding:1px 5px;border-radius:4px}
  .pill{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;
        border:1px solid currentColor}
  .p-add{color:var(--add)} .p-drop{color:var(--drop)} .p-warn{color:var(--warn)}
  .p-info{color:var(--info)}
  .pdf-link{color:var(--info);text-decoration:none;border-bottom:1px solid currentColor}
  .pdf-link:hover{color:var(--ink)}
  .stamp{display:block;color:var(--muted);font-size:11.5px;margin-top:2px}
  .muted-cell{color:var(--muted)}
  .org{display:inline-block;border-radius:999px;padding:0 7px;font-size:10.5px;line-height:16px;font-weight:600;white-space:nowrap;color:#fff}
  .o-uro{background:#ad4d2a} .o-nlma{background:#7e22ce}
  .navlink{color:var(--accent);font-size:13px;text-decoration:none;
           border:1px solid var(--line);border-radius:8px;padding:6px 12px;
           white-space:nowrap;flex:none}
  .navlink:hover{color:var(--ink);border-color:var(--accent)}
  details{margin-top:8px}
  summary{cursor:pointer;font-size:13px;color:var(--info)}
  .fam{border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:8px 0;
       background:var(--panel)}
  .fam .head{font-weight:650;font-size:13px}
  .fam .head .pid{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
                  font-size:12.5px}
  .fam ul{margin:6px 0 0;padding-left:18px;font-size:12.5px;color:var(--muted)}
  .fam li{margin:1px 0}
  .legend{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--muted);
          margin-top:12px}
  footer{max-width:1240px;margin:56px auto 0;padding:20px 32px 0;
         border-top:1px solid var(--line);color:var(--muted);font-size:12.5px}
  @media(max-width:700px){ main,header{padding-left:16px;padding-right:16px} }
</style>""")
    w("</head>")
    w("<body>")

    # ---- header ----------------------------------------------------------
    w("<header>")
    # The title block first, then the 關於 chip last (openspec: about-page-links;
    # the mockup rule 2026-11-12): the chip is the navlink style the viewer and
    # the dashboard wear, and it closes the header at the right edge. Relative,
    # so it works from the published site, from a file:// page, and from a
    # clone alike. 關於 links the viewer in turn, and the header's report link
    # that 回專案歷史圖 used to answer is gone.
    w("<div>")
    w("<h1>公報發布間差異 — 核定單元總數變化說明</h1>")
    w('<p class="sub">每一版公報的核定案件重新讀取、比對，說明核定單元總數為何不同。'
      '所有數字於 %s 由 <code>scripts/release_diff_report.py</code> 重新產出，'
      '不抄寫前一次結果。來源：核定表 PDF <span class="org o-uro" title="臺北市都市更新處">都更處</span></p>' % e(generated_at))
    w("</div>")
    w('<a class="navlink" href="../viewer/about.html">關於</a>')
    w("</header>")

    w("<main>")

    # ---- §1 from the gazette to the viewer --------------------------------
    w(_render_chain(releases, ledger_path))

    # ---- §2 the releases -------------------------------------------------
    w('<section id="releases">')
    w('<h2><span class="n">2</span>各版公報</h2>')
    w('<p class="lead">以內容雜湊區分版本：同一份 PDF 被重新上傳時，'
      '檔名會變但位元組相同，那不是一次新的發布。</p>')
    w("<table><thead><tr><th>統計至</th><th>檔案</th><th>原始檔</th>"
      "<th class='num'>核定案件</th>"
      "<th class='num'>核定單元</th><th class='num'>排除</th><th>排除的編號</th>"
      "<th>日曆</th><th>匯入</th><th>狀態</th>"
      "</tr></thead><tbody>")
    newest = releases[-1].published_date if releases else ""
    for r in releases:
        status = "通過" if not r.tripwire_faults else "拒絕"
        cls = "" if not r.tripwire_faults else ' class="drop"'
        excluded = ", ".join(r.excluded_recnos) if r.excluded_recnos else "—"
        ingested = "是" if r.ingested else '<span class="pill p-warn">否</span>'
        link = publisher_link_for(
            r.published_date, recorded_url=r.publisher_url, live_url=live_url,
            publisher_stamp=r.publisher_stamp, live_stamp=live_stamp,
            newest_published_date=newest)
        w("<tr><td><b>%s</b></td><td><code>%s</code></td><td>%s</td>"
          "<td class='num'>%d</td><td class='num'>%d</td><td class='num'>%d</td>"
          "<td><code>%s</code></td>"
          "<td>%s</td><td>%s</td><td%s>%s</td></tr>"
          % (e(r.published_date), e(r.path.name), _render_pdf_link(link),
             r.record_count, r.project_count,
             r.excluded, e(excluded), e(r.calendar), ingested, cls, e(status)))
    w("</tbody></table>")
    w("<p class='lead'>「核定案件」是本次讀取後進入合併的筆數；「核定單元」是合併後的家族數。"
      "「排除」是出版方截斷地號或核定日期欄位而無法信任的筆數，該版不是該公報的忠實副本。"
      "每一版都套用目前的人工修正 ledger。匯入之後才新增的修正，本表已經套用，"
      "viewer 要到下一次匯入公報才會套用。"
      "「匯入」為「否」者表示該版已封存但沒有成為資料集的來源。</p>")
    w(_render_pdf_link_note(live_url, live_stamp, newest))
    w("</section>")

    # ---- §3 the headline -------------------------------------------------
    w('<section id="headline">')
    w('<h2><span class="n">3</span>總數怎麼變的</h2>')
    w('<p class="lead">每一段相鄰版本之間的差異。淨變化由「新生家族」與「消失家族」'
      '組成，兩者都列在下方，數字可以自行驗算。</p>')
    w("<table><thead><tr><th>版本</th><th class='num'>核定案件</th><th class='num'>Δ案件</th>"
      "<th class='num'>核定單元</th><th class='num'>Δ核定單元</th><th class='num'>新生家族</th>"
      "<th class='num'>消失家族</th><th>新核定</th></tr></thead><tbody>")
    prev = None
    for d in diffs:
        if prev is None:
            w("<tr class='total'><td><b>%s</b></td><td class='num'>%d</td>"
              "<td class='num zero'>—</td><td class='num'>%d</td>"
              "<td class='num zero'>—</td><td class='num zero'>—</td>"
              "<td class='num zero'>—</td><td>—</td></tr>"
              % (e(d.previous_id), d.previous_records, d.previous_projects))
        else:
            net_p = d.net_projects
            cls_p = "add" if net_p > 0 else ("drop" if net_p < 0 else "zero")
            net_r = d.net_records
            cls_r = "add" if net_r > 0 else ("drop" if net_r < 0 else "zero")
            w("<tr><td><b>%s</b></td><td class='num'>%d</td>"
              "<td class='num %s'>%s</td><td class='num'>%d</td>"
              "<td class='num %s'>%s</td><td class='num'>%d</td>"
              "<td class='num'>%d</td><td>%d</td></tr>"
              % (e(d.current_id), d.current_records, cls_r, _signed(net_r),
                 d.current_projects, cls_p, _signed(net_p),
                 len(d.born), len(d.dead), d.new_approvals))
        prev = d
    w("</tbody></table>")
    w("</section>")

    # ---- §4 each transition ----------------------------------------------
    w('<section id="transitions">')
    w('<h2><span class="n">4</span>逐版說明</h2>')
    excluded_by_id = {r.gazette_id: r.excluded_recnos for r in releases}
    for d in diffs:
        if d.previous_id == "":
            continue
        w(_render_transition(d, excluded_rows_note(
            d.previous_id, excluded_by_id.get(d.previous_id, []),
            d.current_id, excluded_by_id.get(d.current_id, [])), causes))
    w("</section>")

    # ---- §5 method -------------------------------------------------------
    w('<section id="method">')
    w('<h2><span class="n">5</span>量法與限制</h2>')
    w("""<div class="card info">
      <div class="ttl">家族配對依據<small>成員內容，不是 project_id</small></div>
      <p style="margin:0;font-size:13.5px">同一個家族的識別鍵是
      <b>核定日期 + 案名自帶的土地核心</b>（行政區、段/小段、首筆地號、案名宣告的筆數）。
      project_id 是最新一筆核准的土地核心，會隨筆數與首筆地號變動而變
      （多筆家族約 11% 曾移動過）；若以 project_id 配對，
      每次改名都會被誤讀成一個家族消失、另一個家族新生。<br>
      地號欄位也不是穩定的：出版方在不同版本間會重印該欄位，
      有時只差一個字（實測 2026-08-27 與 2026-09-24 之間有三個單位的
      地號欄位不同）。所以配對以案名的核心為準，
      案名無法解析時才退回地號欄位。</p>
    </div>
    <div class="card">
      <div class="ttl">記錄層與核定單元層分開<small>兩個數字因為不同的原因移動</small></div>
      <p style="margin:0;font-size:13.5px">約七成的核定案件是同一更新單元的階段性重複核准。
      一筆新核准若落在既有家族內，記錄數 +1 而核定單元數不變。核定單元數要等家族聚類結果改變才會動。
      記錄層訊號取自管線自己的 <code>urtpe.reconcile</code>：新核定與淨變化是權威訊號，
      改期、編輯、消失是無法解析的訊號——已發布的資料無法區分「刪除」與「改寫」。</p>
    </div>
    <div class="card">
      <div class="ttl">每一版都重新讀取<small>不是沿用當時的輸出</small></div>
      <p style="margin:0;font-size:13.5px">每一份 PDF 都以目前的讀取器重新讀取並重新合併，
      因此本頁的數字描述的是「這些公報在今天被讀出什麼」，
      而不是「每一版當年被讀出什麼」。歷史的讀取器缺陷（吸收頁碼、截斷長地號欄位）
      已經修正，先前的讀取結果不再沿用。</p>
    </div>
    <div class="card warn">
      <div class="ttl">地號欄位的完成<small>跨版本借列，並非出版方所印</small></div>
      <p style="margin:0;font-size:13.5px">出版方在列印行高處截斷地號欄位時，
      該筆會從同族的其他核准補齊。每一版的完成來源是其餘所有版本。
      補齊後的筆數在統計上是完整的，但它不是該版公報原樣的內容。</p>
    </div>
    <div class="card warn">
      <div class="ttl">被排除的列<small>「消失」不一定是城市移除</small></div>
      <p style="margin:0;font-size:13.5px">若地號欄被出版方截斷，而且無法從同族其他核准補齊，
      該筆會被排除並記下編號。本頁不使用 <code>--recover-truncated</code>，
      所以那一列所屬的家族會被讀成消失或縮小，儘管 PDF 仍印著它。
      排除只記錄編號與頁碼，不記錄案名，因此逐版說明只能列出被排除的編號，
      無法指出是哪一個家族。要確認，請在該版 PDF 內搜尋家族的段/小段與首筆地號。</p>
    </div>""")
    w("</section>")

    w("</main>")
    w("<footer>由 <code>scripts/release_diff_report.py</code> 產生，"
      "純邏輯在 <code>scripts/release_diff.py</code>。唯讀：不寫入管線產物、"
      "不動 viewer、不寫封存索引。</footer>")
    w("</body></html>")
    return "\n".join(out)


def _recovery_sentence(gap) -> str:
    """Which recovered rows separate the read from the payload, by project."""
    detail = ""
    if gap.created:
        detail += "其中 %d 個核定單元是復原列自行成立的（%s）；" % (
            len(gap.created), "、".join(gap.created))
    if gap.joined_rows:
        detail += "另外 %d 筆復原列併入既有核定單元（%s）；" % (
            gap.joined_rows, "、".join(dict.fromkeys(
                pid for pid, _ in gap.rows if pid not in gap.created)))
    return ("差距的來源是復原（recovery pass）：匯入時從市政府 API 補齊了 %d 筆"
            "出版方截斷的列，本頁只讀 PDF，所以看不到這 %d 筆。%s"
            % (len(gap.rows), len(gap.rows), detail.rstrip("；") + "。"))


def gap_sentences(release: Release, doc: dict, reason: str = "") -> list[str]:
    """The difference between one read and the payload, in words. Empty when there is none.

    ``reason`` is what explains the part that recovery does not, when that is proved."""
    counts = doc.get("counts") or {}
    gap = payload_gap(release.families, doc.get("projects", []))
    out = []
    if gap.projects or gap.records:
        out.append(
            "本頁重讀 %s 得到 %d 個核定單元 / %d 筆核定案件，"
            "viewer 顯示 %d 個核定單元 / %d 筆。"
            % (release.published_date, release.project_count, release.record_count,
               counts.get("projects", 0), counts.get("records", 0)))
    if gap.rows:
        out.append(_recovery_sentence(gap))
    if gap.unexplained_projects or gap.unexplained_records:
        out.append("差距中有核定單元 %+d、案件 %+d 無法以復原說明。"
                   % (gap.unexplained_projects, gap.unexplained_records))
    if not gap.holds:
        if not out:
            out.append("本頁重讀 %s 與 viewer 的總數相同（%d 個核定單元 / %d 筆），但核定單元的成員不同。"
                       % (release.published_date, release.project_count, release.record_count))
        out.append("逐一比對成員：%d 個核定單元只在本頁，%d 個只在 viewer。" % (gap.only_in_read, gap.only_in_payload))
        out.append(reason or "原因不明，本頁不推測。")
    return out


def _viewer_payload() -> dict | None:
    """The dataset that the viewer shows, or None when it cannot be read."""
    try:
        text = (ROOT / "viewer" / "projects.data.js").read_text(encoding="utf-8")
        doc = json.loads(re.sub(r";\s*$", "",
                                re.sub(r"^window\.PROJECTS\s*=\s*", "", text.strip())))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) and isinstance(doc.get("projects"), list) else None


def _is_later(at: str, ingest: str) -> bool:
    """Whether a correction was entered after the ingest. A time that cannot be compared is not later."""
    try:
        return dt.datetime.fromisoformat(at) > dt.datetime.fromisoformat(ingest)
    except (TypeError, ValueError):
        return False


class _LedgerAtIngest(ledger_mod.CorrectionLedger):
    """The ledger without the entries that are later than the ingest."""

    def __init__(self, path, ingest: str):
        super().__init__(path)
        self.ingest = ingest

    def entries(self):
        return [e for e in super().entries() if not _is_later(e.at, self.ingest)]


def corrections_since_ingest(release: Release, doc: dict, ledger_path: pathlib.Path | None) -> list:
    """The corrections that explain why the projects differ, or none.

    The report applies the ledger of today, and the payload holds the ledger of its ingest. A date alone proves nothing:
    a project could be lost on the day of a correction. So the same rows are merged again without the later entries, and
    only a result that equals the payload makes them the reason (gazette-count-chain, D4). `generated_at` of the payload
    is the time of the ingest: a `--from-js` rebuild keeps it."""
    if ledger_path is None or not ledger_path.exists():
        return []
    ingest = str(doc.get("generated_at") or "")
    later = [e for e in ledger_mod.CorrectionLedger(ledger_path).entries()
             if _is_later(e.at, ingest) and not e.accept_removal]
    if not later:
        return []
    _, projects, _ = merge_rows(release.record_dicts, _LedgerAtIngest(ledger_path, ingest))
    return later if payload_gap([_to_family(p) for p in projects], doc.get("projects", [])).holds else []


def _correction_words(entry) -> str:
    def unit(land: str) -> str:
        return re.split(r"[、,，]|地號", re.sub(r"\s+", "", land))[0]

    if entry.confirm_merge:
        what = "確認合併 %s（核定日 %s）與 %s（核定日 %s）" % (
            unit(entry.match_land_core), entry.match_iso_date, unit(entry.with_land_core), entry.with_iso_date)
    else:
        what = "更正 %s（核定日 %s）的 %s" % (unit(entry.match_land_core), entry.match_iso_date, entry.field)
    return "%s，%s 新增" % (what, entry.at[:10])


def _render_chain(releases: list[Release], ledger_path: pathlib.Path | None) -> str:
    """From the rows of the gazette to the counts of the viewer (gazette-count-chain).

    The report re-reads each release from its PDF. The payload was built by an ingest, and an ingest may do more than read
    a PDF: the recovery pass completes publisher-truncated rows from the city's APIs. Each step here is measured from its
    own source, and a chain that does not hold is replaced by the reason. No time of the payload is printed: the publisher
    compares this text with the committed report.
    """
    e = _esc
    out = ['<section id="chain">', '<h2><span class="n">1</span>從公報到 viewer</h2>']
    doc = _viewer_payload()
    published = str((doc or {}).get("published_date") or "")
    release = {r.published_date: r for r in releases}.get(published)

    def refuse(title: str, rows: list[str]) -> None:
        out.append('<div class="card warn"><div class="ttl">%s</div><ul style="margin:4px 0 0 18px;font-size:13.5px">%s</ul></div>'
                   % (e(title), "".join("<li>%s</li>" % e(r) for r in rows)))

    if doc is None:
        refuse("沒有畫出步驟", ["讀不到 viewer 的資料，所以無法比對。"])
    elif release is None:
        refuse("沒有畫出步驟", ["viewer 的資料來自 %s 的公報，封存中沒有這一版，所以無法比對。" % (published or "未記載日期")])
    else:
        out.append('<p class="lead">viewer 目前的資料來自 %s 的公報。下表說明那份 PDF 的列如何成為 viewer 的兩個數字。'
                   "每一步都由它自己的來源重新量測，並逐一比對核定單元的成員；對不上時不畫，改寫原因。</p>" % e(published))
        gap = payload_gap(release.families, doc.get("projects", []))
        if release.printed_rows - release.excluded != release.record_count:
            refuse("沒有畫出步驟：PDF 的編號對不上", [
                "PDF 印到編號 %d，但本頁讀到 %d 筆、排除 %d 筆。" % (release.printed_rows, release.record_count, release.excluded),
                *gap_sentences(release, doc)])
        elif not gap.holds:
            later = corrections_since_ingest(release, doc, ledger_path)
            reason = ("原因是匯入之後新增的 %d 筆人工修正：%s。不套用時，同一份 PDF 的核定單元與 viewer 完全相同。"
                      "下一次匯入公報時，viewer 會套用。" % (len(later), "；".join(map(_correction_words, later)))) if later else ""
            refuse("沒有畫出步驟：本頁與 viewer 對不上", gap_sentences(release, doc, reason))
        else:
            out.append(_chain_table(release, doc["projects"], gap))
    for r in releases:
        if published and r.published_date > published and not r.ingested:
            out.append('<p class="lead">%s</p>' % e(
                "%s 已封存但沒有匯入：它不在 viewer 的資料裡，但本頁把它算進去了，"
                "所以下方各表的末列與 viewer 的數字本就不同。" % r.published_date))
    out.append('<p class="lead">申請案件的數字（更新審議辦理情形）另有說明：<a href="../viewer/index.html">viewer</a> 標題列的「怎麼算的？」。</p>')
    out.append("</section>")
    return "\n".join(out)


def _chain_table(release: Release, projects: list[dict], gap) -> str:
    e = _esc
    recovered = {str(recno) for _, recno in gap.rows}
    absent = [n for n in release.excluded_recnos if n not in recovered]
    steps = [
        ("PDF 印出的列", "", "%d" % release.printed_rows),
        ("讀取器排除的列" + ("（出版方截斷，編號 %s）" % "、".join(release.excluded_recnos) if release.excluded_recnos else ""),
         "", "−%d" % release.excluded if release.excluded else "0"),
        ("<b>本頁的讀取</b>", "%d" % release.project_count, "%d" % release.record_count),
        ("匯入時復原的列", "+%d" % len(gap.created), "+%d" % len(gap.rows)),
        ("<b>viewer</b>", "%d" % len(projects), "%d" % sum(len(p.get("nodes", [])) for p in projects)),
    ]
    out = ['<table class="chain"><thead><tr><th>步驟</th><th class=\'num\'>核定單元</th><th class=\'num\'>核定案件</th></tr></thead><tbody>']
    for label, n_projects, n_records in steps:
        shown = label if label.startswith("<b>") else e(label)
        out.append("<tr><td>%s</td><td class='num'>%s</td><td class='num'>%s</td></tr>" % (shown, n_projects, n_records))
    out.append("</tbody></table>")
    if gap.rows:
        out.append('<p class="lead">%s</p>' % e(_recovery_sentence(gap)))
    if absent:
        out.append('<p class="lead">編號 %s 被出版方截斷，也沒有復原，兩邊的數字都不含。</p>' % e("、".join(absent)))
    return "\n".join(out)


def _render_transition(d, excluded_notes: list[str] | None = None,
                       causes: dict | None = None) -> str:
    e = _esc
    o: list[str] = []
    w = o.append
    net_p = d.net_projects
    cls_p = "add" if net_p > 0 else ("drop" if net_p < 0 else "zero")

    w('<h3 id="t-%s">%s → %s</h3>' % (e(d.current_id), e(d.previous_id), e(d.current_id)))

    # The headline: what moved and why, in one card.
    w('<div class="card %s">' % ("add" if net_p > 0 else ("stop" if net_p < 0 else "info")))
    w('<div class="ttl">核定單元數 %s → %s（%s）'
      '<small>家族新生 %d、消失 %d、擴張 %d、縮小 %d</small></div>'
      % (d.previous_projects, d.current_projects, _signed(net_p),
         len(d.born), len(d.dead), len(d.grew), len(d.shrank)))
    w('<dl class="kv">')
    w("<dt>核定案件</dt><dd>%d → %d（%s）</dd>"
      % (d.previous_records, d.current_records, _signed(d.net_records)))
    w("<dt>新核定</dt><dd>%d 筆</dd>" % d.new_approvals)
    if d.calendar_previous != d.calendar_current:
        w("<dt>日曆</dt><dd>%s → %s <span class='pill p-warn'>已變更</span></dd>"
          % (e(d.calendar_previous or "—"), e(d.calendar_current or "—")))
    else:
        w("<dt>日曆</dt><dd>%s（未變）</dd>" % e(d.calendar_current or "—"))
    if d.redated or d.edited or d.vanished:
        w("<dt>歷史列變動</dt><dd>改期 %d、編輯 %d、消失 %d</dd>"
          % (d.redated, d.edited, d.vanished))
    if d.recovered:
        w("<dt>本讀取器補齊</dt><dd>%d 筆</dd>" % d.recovered)
    w("<dt>僅改名</dt><dd>%d 個家族（成員未變，project_id 改變）</dd>" % d.renamed)
    w("</dl>")
    if d.blocking:
        w('<div class="card stop" style="margin-top:12px">')
        w('<div class="ttl">管線會拒絕這一次匯入</div><ul style="margin:4px 0 0 18px;font-size:13px">')
        for b in d.blocking:
            w("<li>%s</li>" % e(b))
        w("</ul></div>")
    w("</div>")

    # An excluded row (publisher-truncated 地號 cell) can read as a removal.
    # The notes are built in release_diff.excluded_rows_note, per side.
    if excluded_notes:
        w('<div class="card info"><div class="ttl">被排除的列'
          '<small>說明見 §4</small></div>')
        for note in excluded_notes:
            w('<p style="margin:4px 0 0;font-size:13.5px">%s</p>' % e(note))
        w("</div>")

    # The identity of the movement, in named families.
    if d.born or d.dead:
        w('<div class="cols">')
        if d.dead:
            w('<div class="card"><div class="ttl">消失的家族（%d）'
              '<small>這一版沒有任何成員留下</small></div>' % len(d.dead))
            for fam in d.dead:
                # The recorded cause (data/departure_causes.json), or 未記錄.
                entry = (causes or {}).get(departure_causes_mod.family_key(
                    departure_causes_mod.latest_member(fam), d.current_id))
                w('<details><summary>%s <span class="muted-cell">— %s</span></summary>'
                  % (e(fam.project_id), e(departure_causes_mod.cause_text(entry))))
                w("<ul>")
                for m in fam.members:
                    w("<li>%s</li>" % e(_rec_label(m)))
                w("</ul></details>")
            w("</div>")
        if d.born:
            w('<div class="card"><div class="ttl">新生的家族（%d）'
              '<small>這一版所有成員都是新的</small></div>' % len(d.born))
            for fam in d.born:
                w('<details><summary>%s</summary>' % e(fam.project_id))
                w("<ul>")
                for m in fam.members:
                    w("<li>%s</li>" % e(_rec_label(m)))
                w("</ul></details>")
            w("</div>")
        w("</div>")
    else:
        w('<div class="card"><div class="ttl">沒有家族消失，也沒有家族新生'
          '<small>淨變化 %s 全部來自既有家族的擴張或縮小</small></div></div>'
          % _signed(net_p))

    if d.grew or d.shrank:
        w('<h3>既有家族的變動</h3>')
        for change in d.grew:
            w('<div class="fam"><div class="head"><span class="pid">%s</span></div>'
              % e(change.current.project_id if change.current else ""))
            if change.added:
                w('<div style="font-size:12.5px;color:var(--add)">+%d 筆</div>' % len(change.added))
                w("<ul>")
                for m in change.added:
                    w("<li>%s</li>" % e(_rec_label(m)))
                w("</ul>")
            if change.removed:
                w('<div style="font-size:12.5px;color:var(--drop)">−%d 筆</div>'
                  % len(change.removed))
                w("<ul>")
                for m in change.removed:
                    w("<li>%s</li>" % e(_rec_label(m)))
                w("</ul>")
            w("</div>")
        for change in d.shrank:
            if change in d.grew:
                continue
            w('<div class="fam"><div class="head"><span class="pid">%s</span></div>'
              % e(change.previous.project_id if change.previous else ""))
            if change.removed:
                w('<div style="font-size:12.5px;color:var(--drop)">−%d 筆</div>'
                  % len(change.removed))
                w("<ul>")
                for m in change.removed:
                    w("<li>%s</li>" % e(_rec_label(m)))
                w("</ul>")
            w("</div>")
    return "\n".join(o)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "docs" / "release-diff.html"))
    ap.add_argument("--archive-root", default=str(ARCHIVE_ROOT))
    ap.add_argument("--no-live-url", action="store_true",
                    help="do not fetch the publisher's current PDF link "
                         "(the newest release then carries no link)")
    args = ap.parse_args(argv)

    archive_root = pathlib.Path(args.archive_root)
    if not archive_root.exists():
        print("[ERROR] archive root not found: %s" % archive_root, file=sys.stderr)
        return 2

    # Before any gazette is read: without one of its lines the ledger gives other families for every release, so the
    # old report stays (stop-on-unreadable-ledger-line).
    ledger_path = pathlib.Path(
        __import__("os").environ.get("URTPE_LEDGER")
        or (archive_root / "corrections.jsonl"))
    faults = ledger_mod.read_ledger(ledger_path)[1]
    if faults:
        print("[ERROR] %s" % ledger_mod.UnreadableLedgerError(ledger_path, faults), file=sys.stderr)
        return 2

    releases, members = discover_releases(archive_root)
    if not releases:
        print("[ERROR] no archived publications found in %s" % archive_root, file=sys.stderr)
        return 2

    # The publisher's live PDF link, for the newest release. A failure here
    # costs that release its link and nothing else: the report says the URL
    # is unknown rather than failing the run.
    live_url = live_stamp = ""
    if not args.no_live_url:
        live_url, live_stamp = fetch_live_publisher_url()
        print("[INFO] publisher link: %s" % (live_url or "(unavailable)"),
              file=sys.stderr)

    print("[INFO] building the completion corpus over %d publication(s)"
          % len(members), file=sys.stderr)
    corpus = build_corpus(members)
    for r in releases:
        print("[INFO] reading %s (%s)" % (r.gazette_id, r.path.name), file=sys.stderr)
        read_release(r, corpus, ledger_path)

    diffs = []
    for i, r in enumerate(releases):
        if i == 0:
            diffs.append(diff_releases("", r.gazette_id, [], r.families))
            continue
        prev = releases[i - 1]
        rec = reconcile_pair(prev, r)
        diffs.append(diff_releases(prev.gazette_id, r.gazette_id,
                                   prev.families, r.families, reconciliation=rec))

    generated_at = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    # The recorded causes of departures (record-departure-causes). A missing or
    # broken file is an empty index: every 消失 family then reads 未記錄.
    snapshot = ROOT / "data" / "departure_causes.json"
    try:
        causes = departure_causes_mod.load_snapshot(snapshot.read_text(encoding="utf-8"))
    except OSError:
        causes = {}
    html_text = render_html(releases, diffs, generated_at, causes=causes,
                            live_url=live_url, live_stamp=live_stamp, ledger_path=ledger_path)
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_text, encoding="utf-8")
    print("[INFO] written %s (%d releases, %d transitions)"
          % (out_path, len(releases), len(diffs) - 1), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
