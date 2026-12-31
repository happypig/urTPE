"""The pending dataset: every application of one reading of the district pages, and where it belongs. No I/O.

openspec change pending-dataset (optimization board, O6). It is a dataset beside the approved graph and not a part
of it: a row without a 編號 in that graph corrupts it without an error. `scripts/pending_applications.py` reads the
pages, keeps the reading, and builds the dataset from it.

A reading is used whole or not at all. The placement is `urtpe/pending.py`; the identity ledger comes before it,
because a person wrote it.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from urtpe import applications, identity, links, new_cases, pending

SCHEMA_VERSION = 1
HEADER = ["行政區", "案件編號", "案名", "區位", "實施者", "目前辦理情形"]
MAX_SET_ASIDE = 3       # for one page: one cell is a typing error, many are a changed column


class ReadingError(ValueError):
    """A reading that is not complete, or not one."""


# ── one reading ──────────────────────────────────────────────────────────────

def parse_page(district: str, html: str) -> list[list[str]]:
    """The six columns of every row, or ReadingError. Each of the 12 pages of 2026-12-24 held one header, and
    then case rows only, so a row of another form is a changed page and not a row to pass over. The one exception is a
    case with a wrong number (`_wrong_number`); `make_reading` sets it aside."""
    if "</html>" not in (html or "").lower():
        raise ReadingError(f"{district}: the page is cut")
    page = new_cases._Page()
    page.feed(html)
    if not page.rows or page.rows[0] != HEADER:
        raise ReadingError(f"{district}: no table with the six known columns")
    rows = page.rows[1:]
    wrong = [r for r in rows if _wrong_number(district, r)]
    _check_rows(district, [r for r in rows if r not in wrong])
    _check_set_aside(district, wrong)
    return rows


def district_of(html: str) -> str:
    """The district of a page that does not say which one it is: the entry page (北投區 on 2026-12-24)."""
    page = new_cases._Page()
    page.feed(html or "")
    district = next((r[0] for r in page.rows[1:] if r), "")
    if district not in new_cases.DISTRICTS:
        raise ReadingError(f"the entry page is not a district page: {district!r}")
    return district


def _is_row(r) -> bool:
    return isinstance(r, list) and len(r) == len(HEADER) and all(isinstance(c, str) for c in r)


def _is_number(text: str) -> bool:
    return bool(re.fullmatch(r"[0-9]{7,8}", text))


def _wrong_number(district: str, r) -> bool:
    """A case row in every way but its number (openspec change wrong-case-number-row). On 2026-12-29 the city printed
    517-1 as the number of 振興段四小段656, and that one cell of 3,676 rows stopped the whole reading. The land in the
    name is the difference between a case and a line of another table. Nobody guesses the number."""
    return (_is_row(r) and r[0] == district and not _is_number(r[1])
            and bool(links.extract_landcore_from_case_name(applications.land_name(r[2]))))


def _check_set_aside(district: str, rows) -> None:
    if len(rows) > MAX_SET_ASIDE:
        raise ReadingError(f"{district}: {len(rows)} rows have no case number, and {MAX_SET_ASIDE} is the limit for one page: "
                           + ", ".join(repr(r[1]) for r in rows[:5]))


def _check_rows(district: str, rows) -> None:
    if not rows:
        raise ReadingError(f"{district}: no case row")
    for r in rows:
        if not (_is_row(r) and _is_number(r[1]) and r[2]):
            raise ReadingError(f"{district}: not a case row: {r!r}")
        if r[0] != district:
            raise ReadingError(f"{district}: a row of {r[0]}")


def make_reading(pages: dict[str, list[list[str]]], observed_at: str) -> dict:
    """The reading of the parsed pages. `set_aside` is there only when a page has such a row, so the version stays: a new
    one refuses every kept reading, and an older reader loses nothing."""
    apart = {d: wrong for d, rows in pages.items() if (wrong := [r for r in rows if _wrong_number(d, r)])}
    pages = {d: [r for r in rows if r not in apart.get(d, ())] for d, rows in pages.items()}
    return {"schema_version": SCHEMA_VERSION, "source": new_cases.DISTRICT_PAGE, "observed_at": observed_at,
            "columns": list(applications.DistrictRow._fields),
            "row_counts": {d: len(rows) for d, rows in pages.items()}, "pages": pages,
            **({"set_aside": apart} if apart else {})}


def set_aside(reading) -> list[applications.DistrictRow]:
    """The rows that the reading does not use, because their case number is no number."""
    apart = reading.get("set_aside", {})
    if not isinstance(apart, dict) or not all(isinstance(rows, list) for rows in apart.values()):
        raise ReadingError("the rows that were set aside cannot be read")
    for district, rows in apart.items():
        if district not in new_cases.DISTRICTS or not all(_wrong_number(district, r) for r in rows):
            raise ReadingError(f"{district}: a row was set aside that is not a case with a wrong number")
        _check_set_aside(district, rows)
    return [applications.DistrictRow(*r) for rows in apart.values() for r in rows]


def printed_rows(reading) -> dict:
    """What the city printed, for `build` (pending-count-chain). It comes from the reading and not from the rows that `build` gets,
    because a row that is lost on the way there must show."""
    apart = len(set_aside(reading))
    return {"rows_printed": sum(reading["row_counts"].values()) + apart, "rows_set_aside": apart}


def rows_of(reading, projects) -> list[applications.DistrictRow]:
    """The rows of a kept reading, checked again: a file can be cut or edited after it was written. With no projects only
    its form is checked: an old reading needs not list the cases of a newer payload."""
    if not isinstance(reading, dict) or reading.get("schema_version") != SCHEMA_VERSION:
        raise ReadingError("not a reading of this version")
    if not re.match(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", str(reading.get("observed_at") or "")):
        raise ReadingError("no observation time")
    pages, counts = reading.get("pages"), reading.get("row_counts")
    if not isinstance(pages, dict) or not isinstance(counts, dict):
        raise ReadingError("no pages")
    if missing := [d for d in new_cases.DISTRICTS if d not in pages]:
        raise ReadingError("no page for " + "、".join(missing))
    for district, rows in pages.items():
        _check_rows(district, rows)
        if len(rows) != counts.get(district):
            raise ReadingError(f"{district}: {len(rows)} rows, and {counts.get(district)} were read")
    set_aside(reading)
    held = defaultdict(set)
    for p in projects:
        held[p["project_id"].split("-")[0]].update((p.get("links") or {}).get("candidate_names") or {})
    listed = {d: [new_cases.Row(r[1].zfill(8), r[2], r[5]) for r in rows] for d, rows in pages.items()}
    if problem := new_cases.table_problem(listed, held):
        raise ReadingError(problem)
    return [applications.DistrictRow(*r) for rows in pages.values() for r in rows]


# ── the dataset ──────────────────────────────────────────────────────────────

class _Ledger:
    """What the identity ledger says about the projects and the applications."""

    def __init__(self, projects, state: identity.State):
        report = identity.compare(projects, state)
        self.state = state
        self.uid = {**report.settled, **{pid: uid for pid, (uid, _) in report.partial.items()}}
        self.projects = identity.stands_on(report)
        self.waiting = identity.waiting(projects, state, report)


def _placed(app, places: pending.Places, ledger: _Ledger) -> tuple[dict, str]:
    """(the placement, the uid). An entry of the ledger decides; the rule then only agrees or not. When the pages print
    other land, or two cases, under the number of the entry, a person decides and the uid is evidence only.

    An entry can only decide with a project to name. A uid that stands on none leaves the place to the rule, and the
    placement keeps it as `waiting_uid` (uid-for-pending-units, O13): a unit that no gazette has approved, and the days
    between its approval and the entry of the operator. A uid on two projects needs the rule to name one of them."""
    rule = places.place(app)
    out = {"action": rule.action, "reason": rule.reason, "project_id": rule.project_id, "fits": list(rule.fits),
           "known_as": list(rule.known_as), "applicant_of_latest_approval": rule.applicant}
    uid = ledger.state.uid_of(app.member)
    if not uid:
        return out, ledger.uid.get(rule.project_id, "")
    on = ledger.projects.get(uid, [])
    held = applications.other_case(app, ledger.state)
    if not on and (held or rule.action != "pending"):
        out["waiting_uid"] = uid
    if held:
        out.update(action="person", project_id="", fits=list(dict.fromkeys([*on, *rule.fits])),
                   reason=rule.reason if len(app.names) > 1 else "the identity ledger holds this number for other land",
                   ledger={"project_uid": uid, "case_name": held})
        return out, ""
    if not on:
        return out, "" if rule.action == "person" else ledger.uid.get(rule.project_id) or uid
    if len(on) > 1 and rule.project_id not in on:
        out.update(action="person", reason="the identity ledger holds its unit on two or more projects", project_id="",
                   fits=list(dict.fromkeys([*on, *rule.fits])))
        return out, ""
    if rule.action == "unit" and rule.project_id not in on:
        out["rule_disagrees"] = rule.project_id
    out.update(action="unit", reason="identity ledger", project_id=on[0] if len(on) == 1 else rule.project_id)
    if (strength := ledger.state.evidence.get(identity.key(app.member))) in identity.JOIN_STRENGTHS:
        out["joined"] = strength
    return out, uid


def _dates(projects) -> dict[tuple[str, str], str]:
    return {(p["project_id"], cid): new_cases.applied_on({}, milestones) for p in projects
            for cid, milestones in ((p.get("links") or {}).get("case_milestones") or {}).items()}


def _flags(app, applied: str) -> list[str]:
    return [flag for flag, is_set in (
        ("conflicting_case_id", app.conflict), ("two_case_names", len(app.names) > 1), ("no_application_date", not applied),
        ("no_applicant", not app.rows[-1].implementer), ("printed_with_different_fields", len(app.rows) > 1)) if is_set]


def _unit(u: pending.PendingUnit) -> dict:
    return {"name": u.name, **({"project_uid": u.uid} if u.uid else {}), "members": [a.application_id for a in u.members],
            "under_review": any(a.under_review for a in u.members),
            "applicant_changes": [{"from": a, "to": b} for a, b in u.applicant_changes],
            "for_a_person": f"its land fits the units {'、'.join(u.fits)} of the identity ledger" if u.fits
            else "two applicants are under review at once" if u.two_applicants else ""}


def build(rows, projects, state: identity.State, *, observed_at: str, source: dict, printed: dict | None = None) -> dict:
    """The dataset of one reading. `source` names the inputs; the caller read them. `printed` are the `printed_rows` of the
    reading; without them the counts do not say how many rows the city printed, and nothing here guesses it."""
    apps = applications.applications(rows, projects)
    cases = [a for a in apps if not a.meeting_label]
    places, ledger, dates = pending.Places(projects), _Ledger(projects, state), _dates(projects)
    entries, open_ = [], []
    for a in cases:
        placement, uid = _placed(a, places, ledger)
        two = len(a.names) > 1          # which of the two cases a project holds is unknown
        applied = "" if two else next((d for pid in places.holders(a) if (d := dates.get((pid, a.case_id)))), "")
        row = a.rows[-1]
        entries.append({"application_id": a.application_id, "case_id": a.case_id, "case_name": a.case_name,
                        "status": a.status, "under_review": a.under_review, "district": a.district,
                        "place": row.place, "applicant": row.implementer, "application_date": applied,
                        "project_uid": uid, "placement": placement, "flags": _flags(a, applied),
                        **({"printed": [r._asdict() for r in a.rows]} if two else {})})
        if placement["action"] == "pending":
            open_.append(a)
    units = pending.pending_units(open_, state, ledger.waiting)
    of_unit = {a.application_id: u.uid for u in units for a in u.members if u.uid}      # also a new case that the ledger does not hold
    for e in entries:
        e["project_uid"] = of_unit.get(e["application_id"], e["project_uid"])
    actions = Counter(e["placement"]["action"] for e in entries)
    return {
        "schema_version": SCHEMA_VERSION, "observed_at": observed_at, "source": source,
        "note": "members are application_ids; a pending unit has " + (
            "a durable identity only where it has a project_uid" if any(u.uid for u in units) else "no durable identity") + ", and its order follows case_id",
        "counts": {"applications": len(entries), "under_review": sum(e["under_review"] for e in entries),
                   "meeting_labels_left_out": len(apps) - len(cases),
                   # counted row by row, also for a meeting: as the remainder it would hide a lost row
                   **(printed or {}), "rows_repeated": sum(len(a.rows) - 1 for a in apps),
                   **{k: actions[k] for k in ("unit", "person", "pending")}, "pending_units": len(units),
                   "pending_units_under_review": sum(any(a.under_review for a in u.members) for u in units)},
        "applications": entries,
        "pending_units": [_unit(u) for u in units],
        "possible_same_unit": [
            {side: {"name": u.name, "members": [a.application_id for a in u.members],
                    "place": u.members[-1].rows[-1].place, "applicant": u.members[-1].rows[-1].implementer}
             for side, u in (("earlier", early), ("later", late))} for early, late in pending.possible_same(units)],
        "not_printed_any_more": [
            {"case_id": x.member[1], "district": x.member[2], "case_name": x.member[3], "project_uid": x.uid,
             "names_now_under_this_id": list(x.names),
             "ids_now_with_this_name": [{"case_id": c, "district": d, "project_uid": u} for c, d, u in x.now_under]}
            for x in applications.lost(apps, state)],
    }
