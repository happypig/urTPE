# -*- coding: utf-8 -*-
"""When did a portal last ANSWER for a project? (openspec change last-asked-record, board A14)

The status page showed the last-write times of the caches. They are no proof: an offline script wrote 543 of those files
in 49 seconds on 2026-11-15. So every job that asks a portal for a whole project writes ``last_answered.json`` beside the
project's ``result.json``: one time for each source. It is not a field of ``result.json``, because the last-write time of
that file means "when the cases were last read" (``links.cache_is_stale_for``).

Standard library only: the status page reads this file and must not load the network adapters.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

RECORD = "last_answered.json"

#: search = the parcel search with the unit's first parcel; dates, headers, permits = data2, the basic data and data3 of
#: each case; national_page = the linked page; national_search = the title search of the national portal.
SOURCES = ("search", "dates", "headers", "permits", "national_page", "national_search")

APPROVAL_FIELDS = ("核定日期", "權變核定日期", "概要核准日期")
#: Statuses that close a case without an approval. 已撤銷 (revoke-dead-schedule, 2026-11-10): approved, then withdrawn by
#: the government; 7 cases.
TERMINAL_SCHEDULES = ("自行撤回", "已駁回", "已失效", "已撤銷")
#: The building stands: nothing in the permit data is still to come.
FINISHED_SCHEDULES = ("已完工", "完成成果備查")


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _time(value) -> datetime | None:
    try:
        return datetime.fromisoformat(value).astimezone()
    except (TypeError, ValueError):
        return None


def read(folder) -> dict[str, str]:
    """{source: ISO time}. A missing or damaged record reads as "no record", which costs a question and never a case."""
    try:
        data = json.loads((Path(folder) / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {s: data[s] for s in SOURCES if _time(data.get(s))} if isinstance(data, dict) else {}


def note(folder, sources, when: str) -> None:
    """The portal answered every request of ``sources`` for this project in a reading that started at ``when``. The other
    sources keep their times, and a time never goes back. The caller holds the lock of the tree and has saved the cache.
    Never creates the folder: one without a ``result.json`` would hide the aliased folder of the project (D9c-2a)."""
    unknown = set(sources) - set(SOURCES)
    if unknown or _time(when) is None:
        raise ValueError(f"not a source or not a time: {sorted(unknown)} {when!r}")
    folder = Path(folder)
    if not sources or not folder.is_dir():
        return
    held = read(folder)
    new = {**held, **{s: when for s in sources if s not in held or _time(held[s]) < _time(when)}}
    if new != held:
        part = folder / (RECORD + ".part")          # a stop between the two steps must not damage the record
        part.write_text(json.dumps({s: new[s] for s in SOURCES if s in new}, indent=1), encoding="utf-8")
        os.replace(part, folder / RECORD)


def approved_and_live(status: str, dates: dict | None) -> bool:
    """Only such a case has permit data: 無 is a case that the city moved to a new number and emptied (D13)."""
    return status not in TERMINAL_SCHEDULES and status != "無" and any((dates or {}).get(f) for f in APPROVAL_FIELDS)


def permit_can_change(status: str, dates: dict | None, entry: dict | None) -> bool:
    """Can the 開工 and 使照 data of this case still change?

    The status alone cannot tell: on 2026-12-24, 128 cases with a 使照 date still read 施工中 and 207 had no status."""
    return (approved_and_live(status, dates) and not (entry or {}).get("Ulic_Date")
            and status not in FINISHED_SCHEDULES)


def applies(result: dict) -> set[str]:
    """The sources that a project (its ``result.json``) has something to ask of."""
    status, held = result.get("case_schedules") or {}, result.get("implementation") or {}
    out = {"search", "dates", "headers", "national_page" if result.get("twur_view_id") else "national_search"}
    if any(permit_can_change(status.get(c, ""), d, held.get(c)) for c, d in (result.get("case_milestones") or {}).items()):
        out.add("permits")
    return out
