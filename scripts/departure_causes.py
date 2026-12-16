"""Why families left the gazette: the snapshot's pure logic.

Pure domain logic for ``data/departure_causes.json`` (openspec change
``record-departure-causes``). No network, no PDF, no file I/O: the adapter is
``scripts/build_departure_causes.py``, and the release-diff report reads the
snapshot through :func:`load_snapshot` and :func:`cause_text`.

What the 2026-12-16 hand trace of 2026-08-27 -> 2026-09-24 taught, and so what
this module refuses to do:

- A status class explains a departure only for some classes. Across the 1,425
  rows of the 2026-08-27 gazette, 事業概要業已失效 left in 16 of 18 and 撤銷核准 in
  7 of 8, while 已完工 left in 9 of 445. So an entry keeps the verbatim status and
  its evidence, and a case that is merely in review or completed is a
  *candidate*, never a cause.
- A 變更 case is another approval. A withdrawn 變更 filing does not explain a
  departed 擬訂 row, so a case matches only on land core, stage *and* verb.
- The dated action (an announcement of June 2020) is six years older than the
  departure (the 2026-09-24 clean-up). The two dates are kept apart.
- Two families of the 25 were never removed: a district-cell correction merged
  one into another family, and a publisher-truncated cell made the reader
  exclude the other. Both are still printed in the later PDF, so
  :func:`still_printed` filters them out before an entry is written.
- The announcement list mirrors the gazette from ROC 101 (2012) on; before that
  a missing notice means little. The entry says which.
"""

from __future__ import annotations

import html as html_mod
import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin

from urtpe.cleanse import parse_name_id

SCHEMA = 1
# The 核定案 announcement list holds 1.00-1.12 notices per gazette row per year
# from ROC 101 on, and 0.00-0.67 before (measured 2026-12-16).
NOTICE_COMPLETE_FROM_YEAR = 2012

TERMINAL = ("summary_expired", "revoked", "rejected", "withdrawn")
CAUSE_LABELS = {
    "summary_expired": "概要失效",
    "abolished": "公告廢止",
    "revoked": "撤銷核准",
    "rejected": "駁回",
    "withdrawn": "自行撤回",
    "none_found": "未找到原因",
}
# schedule_from_top's vocabulary (urtpe/links.py) -> this module's cause classes.
_SCHEDULE_CAUSE = {"已失效": "summary_expired", "已撤銷": "revoked",
                   "已駁回": "rejected", "自行撤回": "withdrawn"}


# --- names -------------------------------------------------------------------

def squash(s: str | None) -> str:
    return re.sub(r"\s+", "", s or "")


def _norm(name: str | None) -> str:
    return squash(name).replace("台北市", "臺北市")


def name_core(name: str | None) -> str:
    """The 案名's land core: district|section|first parcel|declared count."""
    district, section, parcel, count = parse_name_id(_norm(name))
    if not (district and section and parcel):
        return ""
    return "|".join([district, section, parcel, "" if count is None else str(count)])


def name_cores(name: str | None) -> set[str]:
    """The land cores a 案名 answers to: the printed count, and the former count.

    A 案名 ``等2筆(原1筆)`` was filed as 1筆, and the city's case row still carries
    the filed count (#22 通化段五小段518, measured 2026-12-16).
    """
    base = name_core(name)
    if not base:
        return set()
    cores = {base}
    m = re.search(r"(\d+)筆[(（]原(\d+)筆[)）]", _norm(name))
    if m:
        district, section, parcel, _ = base.split("|")
        cores.add("|".join([district, section, parcel, m.group(2)]))
    return cores


def same_unit(a: str | None, b: str | None) -> bool:
    return bool(name_cores(a) & name_cores(b))


def stage_kind(name: str | None) -> str:
    n = _norm(name)
    if "概要" in n:
        return "summary"
    if "事業計畫" in n:
        return "plan"
    if "權利變換" in n:
        return "rtp"
    return "plan"


def verb(name: str | None) -> str:
    m = re.match(r"變更(?:[(（]第(.)次[)）])?", _norm(name))
    return ("amend" + (m.group(1) or "")) if m else "new"


def _core_of(name: str, land: str = "") -> str:
    core = name_core(name)
    if core:
        return core
    from urtpe.ledger import normalize_land
    return normalize_land(land) if land else ""


# --- keys --------------------------------------------------------------------

def latest_member(family):
    """The family's newest approval; ties go to the lower 編號 (list is newest-first)."""
    return max(family.members, key=lambda m: (m.iso_date, -m.recno))


def family_key(member, left_in: str) -> tuple[str, str, str]:
    """(land core, latest approval date, release it left in).

    Built from ``ReleaseRecord.content_key`` so it is the identity the report
    already matches families on. Never the 編號 or the project_id.
    """
    iso, core = member.content_key()
    return (core, iso, left_in)


def entry_key(entry: dict) -> tuple[str, str, str]:
    return (entry["land_core"], entry["latest_approval"], entry["left_in"])


# --- status and notices ------------------------------------------------------

def classify_status(text: str | None) -> str | None:
    """The cause class of a case status, or None for a status that is no cause.

    Reuses the repo's one mapping (``urtpe.links.schedule_from_top``). A case
    under review, approved, under construction or completed returns None.
    """
    from urtpe.links import schedule_from_top
    return _SCHEDULE_CAUSE.get(schedule_from_top({"NAME": text or ""}))


def parse_roc_date(s: str | None) -> str:
    m = re.match(r"^\s*(\d{2,3})-(\d{1,2})-(\d{1,2})\s*$", s or "")
    if not m:
        return ""
    return "%04d-%02d-%02d" % (int(m.group(1)) + 1911, int(m.group(2)), int(m.group(3)))


def parse_notice(title: str | None) -> dict | None:
    """An action notice's kind, the 案名 it names, and its effective date.

    Returns None for a title that is not an approval, abolition or revocation.
    """
    t = squash(title)
    if not t:
        return None
    if t.startswith("公告核定"):
        kind = "approval"
    elif t.startswith("公告廢止") or t.startswith("廢止"):
        kind = "abolished"
    elif (t.startswith("撤銷") or t.startswith("公告撤銷")) and "公告核定" not in t:
        kind = "revoked"
    else:
        return None
    names = re.findall(r"「([^」]+)」", t)
    m = re.search(r"自民國(\d+)年(\d+)月(\d+)日零時起生效", t)
    effective = ("%04d-%02d-%02d" % (int(m.group(1)) + 1911, int(m.group(2)),
                                      int(m.group(3)))) if m else None
    return {"kind": kind, "names": names, "effective": effective}


def _notice_matches(parsed: dict, name: str) -> bool:
    stage = stage_kind(name)
    return any(same_unit(n, name) and stage_kind(n) == stage for n in parsed["names"])


# --- an entry ----------------------------------------------------------------

def _implementer_matches(cases: list[dict], implementer: str) -> list[dict]:
    want = squash(implementer)
    if not want:
        return cases
    same = [c for c in cases if squash(c.get("implementer")) == want]
    return same or cases


def build_entry(latest: dict, left_in: str, cases: list[dict], notices: list[dict],
                observed: str) -> dict:
    """One snapshot entry for a family that left in ``left_in``.

    ``latest``: the family's newest row (name, iso, implementer).
    ``cases``: rows of the city's status table (case_id, name, implementer,
    status, source_url). ``notices``: rows of the 核定案 list (date, title, url).
    """
    name, iso = latest["name"], latest["iso"]
    core, stage, vb = _core_of(name, latest.get("land", "")), stage_kind(name), verb(name)

    cands = [c for c in cases
             if same_unit(c["name"], name) and stage_kind(c["name"]) == stage
             and verb(c["name"]) == vb]
    cands = _implementer_matches(cands, latest.get("implementer", ""))
    terminal = [c for c in cands if classify_status(c["status"])]
    classes = {classify_status(c["status"]) for c in terminal}
    unique = len(classes) == 1
    status = None
    if unique:
        c = terminal[0]
        status = {"text": c["status"], "case_id": c["case_id"],
                  "source_url": c.get("source_url", "")}

    parsed = [(n, parse_notice(n["title"])) for n in notices]
    action_notices = [(n, p) for n, p in parsed
                      if p and p["kind"] in ("abolished", "revoked") and _notice_matches(p, name)]
    action = None
    cause = next(iter(classes)) if unique else "none_found"
    if action_notices:
        n, p = max(action_notices, key=lambda np: np[0]["date"])
        action = {"date": n["date"], "effective": p["effective"],
                  "title": n["title"], "url": n.get("url", "")}
        cause = p["kind"]

    approvals = [n for n, p in parsed
                 if p and p["kind"] == "approval" and n["date"] == iso
                 and _notice_matches(p, name)]
    year = int(iso[:4]) if iso[:4].isdigit() else 0
    notice = {"found": bool(approvals),
              "date": approvals[0]["date"] if approvals else None,
              "title": approvals[0]["title"] if approvals else None,
              "coverage": "complete" if year >= NOTICE_COMPLETE_FROM_YEAR else "partial"}

    if cause == "none_found" or (len(classes) > 1):
        listed = cands if len(classes) > 1 else [c for c in cands if c not in terminal]
    else:
        listed = []
    return {
        "land_core": core, "latest_approval": iso, "left_in": left_in,
        "cause": cause, "action": action, "status": status,
        "approval_notice": notice,
        "candidates": [{"case_id": c["case_id"], "text": c["status"]} for c in listed],
        "observed": observed,
    }


def still_printed(later_text: str, name: str) -> bool:
    """Whether the later PDF still prints a family's section and first parcel.

    ``later_text`` is the PDF's raw text with whitespace removed. A hit means
    the departure is a reading artefact (a corrected district cell, or a cell
    the reader excluded as publisher-truncated), not a removal.
    """
    _district, section, parcel, _count = parse_name_id(_norm(name))
    if not (section and parcel):
        return False
    return bool(re.search(re.escape(section) + re.escape(parcel) + r"(?![\d\-])", later_text))


# --- the snapshot file -------------------------------------------------------

def _sig(e: dict) -> tuple:
    return (e.get("cause"), (e.get("status") or {}).get("text"),
            (e.get("action") or {}).get("date"))


def merge_entries(existing: list[dict], new: list[dict]) -> tuple[list[dict], list[str]]:
    """Add the missing entries; never rewrite one. Differences are returned as text."""
    merged = {entry_key(e): e for e in existing}
    diffs: list[str] = []
    for e in new:
        k = entry_key(e)
        if k not in merged:
            merged[k] = e
        elif _sig(merged[k]) != _sig(e):
            diffs.append("%s: stored cause=%s status=%s; observed cause=%s status=%s"
                         % ("|".join(k), merged[k].get("cause"),
                            (merged[k].get("status") or {}).get("text"),
                            e.get("cause"), (e.get("status") or {}).get("text")))
    out = sorted(merged.values(), key=lambda e: (e["left_in"], e["land_core"], e["latest_approval"]))
    return out, diffs


def dumps(entries: list[dict]) -> str:
    ordered = sorted(entries, key=lambda e: (e["left_in"], e["land_core"], e["latest_approval"]))
    return json.dumps({"schema": SCHEMA, "entries": ordered}, ensure_ascii=False,
                      indent=1, sort_keys=True) + "\n"


def load_snapshot(text: str | None) -> dict:
    """Index the snapshot by key. A missing or broken file is an empty index."""
    if not text:
        return {}
    try:
        data = json.loads(text)
        entries = data["entries"]
        return {entry_key(e): e for e in entries}
    except (ValueError, KeyError, TypeError):
        return {}


def cause_text(entry: dict | None) -> str:
    """How the report words a family's recorded cause."""
    if entry is None:
        return "未記錄"
    parts = [CAUSE_LABELS.get(entry.get("cause"), str(entry.get("cause")))]
    action = entry.get("action")
    if action and action.get("date"):
        parts[0] += "（%s）" % action["date"]
    notice = entry.get("approval_notice") or {}
    if entry.get("cause") == "none_found" and notice.get("found") is False:
        parts.append("核定公告：未找到" + ("" if notice.get("coverage") == "complete"
                                         else "（早期公告不完整）"))
    parts.append("觀察 %s" % entry.get("observed", ""))
    return "｜".join(parts)


# --- the printed cross-check -------------------------------------------------

def cache_status_texts(result: dict) -> dict[str, str]:
    """case_id -> status text from a link-cache result.json (str or {NAME})."""
    out = {}
    for cid, v in ((result or {}).get("case_headers") or {}).items():
        out[str(cid)] = v if isinstance(v, str) else str((v or {}).get("NAME", ""))
    return out


def _cid(c: str) -> str:
    return str(c).lstrip("0") or "0"


def cross_check(label: str, live: dict[str, str], cache: dict[str, str]) -> list[str]:
    """Lines for every case whose live status differs from the cache, or is missing."""
    cached = {_cid(k): v for k, v in cache.items()}
    lines = []
    for cid, text in live.items():
        c = _cid(cid)
        if c not in cached:
            lines.append("%s: case %s live '%s' is not in the cache" % (label, cid, text))
        elif cached[c] != text:
            lines.append("%s: case %s live '%s' vs cache '%s'" % (label, cid, text, cached[c]))
    return lines


# --- the fetched pages -------------------------------------------------------

class _Cells(HTMLParser):
    """Rows of cell texts, each cell also keeping its first link."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[tuple[str, str]]] = []
        self._row = None
        self._cell: list[str] = []
        self._href = ""
        self._in = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._in, self._cell, self._href = True, [], ""
        elif tag == "a" and self._in and not self._href:
            self._href = dict(attrs).get("href", "") or ""

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._row is not None and self._in:
            self._row.append((re.sub(r"\s+", " ", "".join(self._cell)).strip(), self._href))
            self._in = False
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._in:
            self._cell.append(data)


class _Anchors(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._text = dict(attrs).get("href", "") or "", []

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, "".join(self._text).strip()))
            self._href = None

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)


def parse_status_table(page: str, source_url: str) -> list[dict]:
    """Case rows of one district's 更新審議辦理情形 table."""
    p = _Cells()
    p.feed(page)
    rows = []
    for r in p.rows:
        cells = [c for c, _ in r]
        if len(cells) >= 6 and re.match(r"^\d{6,8}$", cells[1] or ""):
            rows.append({"case_id": cells[1], "district": cells[0], "name": cells[2],
                         "implementer": cells[4], "status": cells[5],
                         "source_url": source_url})
    return rows


def parse_notice_list(page: str, base_url: str) -> list[dict]:
    """Rows of the 核定案 announcement list: ISO date, title, absolute link."""
    p = _Cells()
    p.feed(page)
    rows = []
    for r in p.rows:
        if len(r) >= 3 and re.match(r"^\d+$", r[0][0]) and parse_roc_date(r[2][0]):
            rows.append({"date": parse_roc_date(r[2][0]), "title": r[1][0],
                         "url": urljoin(base_url, r[1][1]) if r[1][1] else ""})
    return rows


def parse_district_links(page: str, base_url: str) -> dict[str, str]:
    """District name -> table URL, from the status page's district menu."""
    p = _Anchors()
    p.feed(page)
    out = {}
    for href, text in p.links:
        if len(text) == 3 and text.endswith("區") and "E06DCE2A43AF2B4F" in href and "s=" in href:
            out[text] = urljoin(base_url, html_mod.unescape(href))
    return out


def max_page(page: str) -> int:
    nums = [int(n) for n in re.findall(r"page=(\d+)&(?:amp;)?PageSize=", page)]
    return max(nums) if nums else 1


def require_rows(rows: list, what: str) -> list:
    """Zero rows means the page changed shape, not that there is nothing to record."""
    if not rows:
        raise ValueError("parsed zero rows from %s; the page layout may have changed" % what)
    return rows
