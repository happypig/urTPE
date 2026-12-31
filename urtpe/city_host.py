# -*- coding: utf-8 -*-
"""Does the city host (`gis.uro.taipei`) answer at all? One question before a job starts.

Two jobs ask it: the gazette cycle before an ingest (openspec city-host-check), and the nightly city refresh before its first
project (openspec nightly-city-refresh, D9). Its answer goes into no cache.
"""
from __future__ import annotations

from urtpe import cycle

#: What the city host is asked: (case, section, first parcel). Three finished cases of 2002 and 2005 in three districts, each
#: found by its own parcel (measured 2026-12-24). More than one, because the city gives a case a new number at times and
#: empties the old one.
KNOWN_CASES = (("08907101", "仁愛段四小段", "54"),
               ("08909161", "龍泉段一小段", "712"),
               ("09001120", "榮星段六小段", "53"))


def city_answers() -> tuple[bool, str]:
    """Does the city host answer what the refresh will ask it: (answered, why not).

    The three questions of the refresh about one known case: the parcel search, the case header and
    the dates. A failed request or an error page ends the question at once. An EMPTY answer about a
    case that the city certainly holds is no answer either (the refresh would read it as "the case is
    gone" and mark it with 無), but it can also mean that the city moved this one case, so the next
    known case is asked. It never asks for the 168 list, which decides nothing about a gazette."""
    from urtpe import links                                   # only when the question is asked
    empty = []
    for cid, section, parcel in KNOWN_CASES:
        questions = (
            ("parcel search", lambda: any(e.get("case_id") == cid for e in
                                          links.search_taipei_cases_for_node(section, parcel, strict=True))),
            ("case header", lambda: links.fetch_taipei_case_header_api(cid, strict=True).get("CASE_NAME")),
            ("case dates", lambda: links.fetch_taipei_milestones_api(cid, strict=True)))
        for what, ask in questions:
            try:
                good = ask()
            except Exception as exc:  # noqa: BLE001 - whatever failed, the host gave no answer
                return False, cycle.one_line("%s of case %s: %s: %s" % (what, cid, type(exc).__name__, exc))
            if not good:
                empty.append("%s of case %s" % (what, cid))
                break
        else:
            return True, ""
    return False, "empty answers: " + ", ".join(empty)
