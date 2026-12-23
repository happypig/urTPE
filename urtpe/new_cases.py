"""Which city cases does a project not hold yet? Pure decisions, no I/O.

openspec change find-new-cases (optimization board, step 5m). The daily refresh reads only the
projects with a case that awaits an approval, so a new application of any other project was not
seen: 12 of them, dated August to December 2026, came in by a search made for another reason.

Two sources name cases, and neither is complete: the city's district pages
(`docs/portals/urotpe_district_pages.md`) and the parcel search. 10405042 is under no parcel of
its unit, and the pages miss a few recent applications. `scripts/find_new_cases.py` asks both and
calls this module.

A case joins without a person only when its name fits exactly ONE project by the unit rule and
the city shows it as live. The name and the status are those of the case's own header: a page row
and its header disagree at times (4 names, district document §4).
"""
from __future__ import annotations

import html as _html
import re
from html.parser import HTMLParser
from typing import NamedTuple

from urtpe import links

DISTRICT_PAGE = "https://uro.gov.taipei/cp.aspx?n=E06DCE2A43AF2B4F"
DISTRICTS = ("中正區", "大同區", "中山區", "松山區", "大安區", "萬華區",
             "信義區", "士林區", "北投區", "內湖區", "南港區", "文山區")
#: A page that lists fewer of the cases we hold in its district is a cut or changed page. Measured
#: 2026-12-23: 156 of 159 in the lowest district, 2,059 of 2,064 in all.
MIN_COVERAGE = 0.9


class Row(NamedTuple):
    case_id: str
    name: str
    status: str


class Decision(NamedTuple):
    """`action`: join, review (a person decides), closed (withdrawn, rejected, lapsed, revoked) or
    stale (the case server gives the number to nothing, or to a case of nobody here)."""

    action: str
    reason: str = ""


# ── the district pages ───────────────────────────────────────────────────────

class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self.links: list[tuple[str, str]] = []
        self._cell: list[str] | None = None
        self._href = ""
        self._text: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            self._cell = []
        elif tag == "a":
            self._href, self._text = dict(attrs).get("href") or "", []

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag in ("td", "th") and self._cell is not None:
            if self.rows:
                self.rows[-1].append(re.sub(r"\s+", " ", "".join(self._cell)).strip())
            self._cell = None
        elif tag == "a" and self._href:
            self.links.append((self._href, "".join(self._text).strip()))
            self._href = ""

    def handle_data(self, data):
        if self._skip:
            return
        if self._cell is not None:
            self._cell.append(data)
        if self._href:
            self._text.append(data)


def parse_district_page(page: str) -> tuple[list[Row], dict[str, str]]:
    """(the case rows, {district: URL} of the district links) of one page.

    A case row has six cells and a seven- or eight-digit second cell; the seven-digit ids are
    legacy ones without their leading zero. The links are read from the page, because the city
    can replace their opaque tokens."""
    p = _Page()
    p.feed(page or "")
    rows = [Row(c[1].zfill(8), c[2], c[5]) for c in p.rows
            if len(c) >= 6 and re.fullmatch(r"\d{7,8}", c[1])]
    found = {}
    for href, text in p.links:
        href = _html.unescape(href)
        district = next((d for d in DISTRICTS if d in text), "")
        if district and re.search(r"cp\.aspx\?n=E06DCE2A43AF2B4F&s=[0-9A-F]+", href):
            found.setdefault(district, "https://uro.gov.taipei/" + href[href.index("cp.aspx"):])
    return rows, found


def table_problem(pages: dict[str, list[Row]], held_by_district: dict[str, set[str]]) -> str:
    """Why the pages must not be used, or "". Checked before a single row is.

    A missing case is only visible against something we know, so each page is compared with the
    cases our projects hold in its district. A cut page would add nothing wrong, but a run that
    used it would read as a complete one."""
    missing = [d for d in DISTRICTS if not pages.get(d)]
    if missing:
        return "no case row for " + "、".join(missing)
    listed = {r.case_id for rows in pages.values() for r in rows}
    for district, held in held_by_district.items():
        if held and len(held & listed) < MIN_COVERAGE * len(held):
            return f"{district}: {len(held & listed)} of {len(held)} held cases listed"
    return ""


# ── which project ────────────────────────────────────────────────────────────

class Units:
    """The units of the payload, and which of them a case name fits by the unit rule."""

    def __init__(self, units: dict[str, "links.Unit"]):
        self._units = dict(units)
        self._known: dict[str, list[str]] = {}
        self._by_district: dict[str, list[str]] = {}
        for pid, u in self._units.items():
            self._by_district.setdefault(u.land_core[:3], []).append(pid)

    def accepts(self, project_id: str, name: str) -> bool:
        u = self._units.get(project_id)
        return bool(u) and links.membership_verdict(name, u, "gate").accept

    def fits(self, name: str) -> list[str]:
        """Every project the name fits. The district is the name's own: a page can hold a row
        of another district."""
        name = name or ""
        if name not in self._known:
            core = links.extract_landcore_from_case_name(name)
            self._known[name] = [pid for pid in (self._by_district.get(core[:3], self._units) if core else ())
                                 if self.accepts(pid, name)]
        return self._known[name]


def is_open_question(name: str, holders, units: Units) -> bool:
    """Is this case worth a look? True when no holder's own unit rule accepts its name.

    A holder that the name does not fit does not count: the refresh can let a neighbour's case in
    by the stem form (大龍265-7), and that must not keep the case from its own project."""
    return not any(units.accepts(pid, name) for pid in holders)


# ── join, review or closed ───────────────────────────────────────────────────

_APPLIED = ("申請計畫日期", "申請權變日期", "申請概要日期")


def applied_on(header: dict, milestones: dict) -> str:
    """The earliest application date of a case as YYYY-MM-DD, or ""."""
    dates = [milestones.get(k) for k in _APPLIED]
    dates += [header.get(k) for k in ("plan_app_date", "plan_app_date2", "outline_app_date")]
    return min((str(d)[:10].replace("/", "-") for d in dates if d), default="")


def city_status(header: dict) -> str:
    """The status word of a case from its header. `schedule_from_top` reads 核定 as an approval;
    the 概要 approvals say 業經本府核准."""
    word = str(header.get("NAME") or "").strip()
    return links.schedule_from_top(header) or ("已核准" if "核准" in word else "")


def decide(header: dict, milestones: dict, fits: list[str], latest_approval: str) -> Decision:
    """What to do with a case that no fitting project holds.

    `latest_approval` is the date (YYYY-MM-DD) of the newest gazette row of the one project the
    name fits. An application that is still under review and older than that row is unclear: the
    three of 成功段三小段3 are from before its approval of 2026-12-15, and nothing says whether the
    approval replaced them. The city gives recent applications new numbers and its pages print the
    old ones for weeks (`11509011` is `11510011` now), so a number that fits nothing is no finding."""
    if not fits:
        return Decision("stale", "the case server gives this number to no unit of ours")
    if len(fits) > 1:
        return Decision("review", "the name fits %d projects" % len(fits))
    status = city_status(header)
    if status in links.TERMINAL_SCHEDULES:
        return Decision("closed", status)
    word = str(header.get("NAME") or "").strip()
    if word in ("", "無"):
        return Decision("review", "the city states no status")
    if status == "審查中":
        applied = applied_on(header, milestones)
        if not applied:
            return Decision("review", "under review with no application date")
        if latest_approval and applied <= latest_approval:
            return Decision("review", "under review, but applied %s, before the approval of %s"
                            % (applied, latest_approval))
        return Decision("join", status)
    if status:
        return Decision("join", status)
    return Decision("review", "unknown status word: %s" % word)
