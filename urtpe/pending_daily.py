"""One day of the pending lane: what changed between two readings, and what follows from it. No I/O.

openspec change pending-daily-run (optimization board, O9 part 1). `scripts/pending_applications.py daily` reads the
pages and calls this module.

An application is named by its `application_id`, never by its `case_id` alone: four printed numbers name two cases each.
The id is made from the number and the district (application-key, O14), so a renamed case is one changed application. A
corrected number is one application gone and one new; `compare` names the other number at both and joins nothing.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime

from urtpe import applications, identity

#: More applications than this gone from one page: the page is not used. No page lost a row in net between 2026-11-19 and
#: 2026-12-24, and the city can correct the three conflicting numbers of 松山區 at once. The smallest page has 210 rows.
#: A starting point; the review of the interval (O-D6) checks it.
MAX_GONE = 5
#: The limits of one run, in seconds from its start (applications-publication, design point 2). The task has ten minutes,
#: and Windows ends it then with no record. No question to the case platform starts after the first; the city part ends at
#: the second.
ASK_SECONDS = 5 * 60
READ_SECONDS = 7 * 60
#: The publisher starts before READ_SECONDS or not at all, and ends here. The record and the status page follow.
PUBLISH_END = READ_SECONDS + 90
KINDS = ("new", "gone", "changed")
#: The results of a good run. `refused` (a check said no), `failed` (something broke) and `locked` are not good.
GOOD = ("updated", "rebuilt", "unchanged")
_FIELDS = (("district", "district"), ("case_name", "case_name"), ("place", "place"), ("applicant", "implementer"), ("status", "status"))


# ── two readings ─────────────────────────────────────────────────────────────

def _printed(app) -> set:
    """What the pages print for it. The order of rows and a leading zero of the number are no difference."""
    return {r._replace(case_id=app.case_id) for r in app.rows}


def _value(app, attribute: str) -> str:
    return " / ".join(sorted({getattr(r, attribute) for r in app.rows}))


def _entry(kind: str, app, **more) -> dict:
    return {"kind": kind, "application_id": app.application_id, "case_id": app.case_id, "case_name": app.case_name,
            "district": app.rows[-1].district, **({"meeting_label": True} if app.meeting_label else {}), **more}


def _names(app) -> set[str]:
    return set(map(identity.normal_name, app.names))


def _other_land(old, new) -> bool:
    """Does the number name other land now? The city can use a number again, so a person must look. Most applications
    are not in the identity ledger, and then this line is the only place that shows it."""
    return _names(old) != _names(new) and not (
        len(old.names) == len(new.names) == 1 and applications.same_land(old.case_name, new.case_name))


def _changed(old, new) -> dict:
    fields = {name: {"from": _value(old, attribute), "to": _value(new, attribute)} for name, attribute in _FIELDS
              if _value(old, attribute) != _value(new, attribute)}
    return _entry("changed", new, **({"other_land": True} if _other_land(old, new) else {}), fields=fields)


def _elsewhere(app, names, others) -> dict:
    """Where a case can have come from or gone to: the numbers with its exact name, the districts with its number."""
    found = {"same_name_under": {o.case_id for o, has in others if o.case_id != app.case_id and has & names},
             "same_number_in": {o.district for o, _ in others if o.case_id == app.case_id and o.district != app.district}}
    return {k: sorted(v) for k, v in found.items() if v}


def compare(before, after) -> list[dict]:
    """The applications that are new, gone or printed differently, from the rows of two readings."""
    old, new = ({a.application_id: a for a in applications.applications(rows)} for rows in (before, after))
    gone, came = [a for i, a in old.items() if i not in new], [a for i, a in new.items() if i not in old]
    arrived = [(a, _names(a)) for a in came]
    # the names that their number does not print any more: of a gone case, or of a number that names another one now
    left = [(a, _names(a)) for a in gone]
    left += [(a, lost) for i, a in old.items() if i in new and (lost := _names(a) - _names(new[i]))]
    out = [{**_changed(old[i], a), **_elsewhere(a, _names(old[i]) - _names(a), [x for x in arrived if x[0].case_id != a.case_id])}
           for i, a in new.items() if i in old and _printed(old[i]) != _printed(a)]
    for kind, apps, others in (("gone", gone, arrived), ("new", came, left)):
        for a in apps:
            out.append(_entry(kind, a, place=_value(a, "place"), applicant=_value(a, "implementer"),
                              status=_value(a, "status"), **_elsewhere(a, _names(a), others)))
    return out


def counts(changes) -> dict[str, int]:
    found = Counter(c["kind"] for c in changes)
    return {k: found[k] for k in KINDS}


def batch(earlier: dict, later: dict, changes, accepted_drop=None, recovered=False) -> dict:
    """One line of the change log. `earlier` and `later` are {"file", "observed_at"} of the two readings."""
    return {"from": earlier["file"], "to": later["file"], "from_observed_at": earlier["observed_at"],
            "to_observed_at": later["observed_at"], "counts": counts(changes),
            **({"accepted_drop": accepted_drop} if accepted_drop else {}), **({"recovered": True} if recovered else {}),
            "changes": changes}


# ── the limit ────────────────────────────────────────────────────────────────

def _over_limit(changes) -> dict[str, list[dict]]:
    gone = defaultdict(list)
    for c in changes:
        if c["kind"] == "gone":
            gone[c["district"]].append(c)
    return {d: found for d, found in gone.items() if len(found) > MAX_GONE}


def drop_problem(changes, accepted: dict[str, int]) -> str:
    """Why the new reading must not be used, or "". New rows do not make up for the ones that are gone."""
    bad = {d: found for d, found in _over_limit(changes).items() if len(found) > accepted.get(d, 0)}
    if not bad:
        return ""
    said = "; ".join(f"{d}: {len(found)} applications of the last kept reading are gone ("
                     + ", ".join(c["case_id"] for c in found[:5]) + (", ..." if len(found) > 5 else "") + ")"
                     for d, found in bad.items())
    return (f"{said}. The limit is {MAX_GONE} for one page. If the city really removed them, run once with "
            + " ".join(f"--accept-drop {d}:{len(found)}" for d, found in bad.items()))


def accepted(changes, accepted: dict[str, int]) -> dict[str, int]:
    """The drops over the limit that a person accepted, with the real numbers."""
    return {d: len(found) for d, found in _over_limit(changes).items() if d in accepted}


# ── the dataset and its age ──────────────────────────────────────────────────

def build_reasons(dataset, reading_sha256: str, payload_sha256: str, identity_sha256: str) -> list[str]:
    """Which inputs differ from those that the dataset names. Read from the dataset and not from what this run did, so
    a build that failed is made by the next run."""
    source = dataset.get("source") if isinstance(dataset, dict) else None
    if not isinstance(source, dict):
        return ["no dataset"]
    return [word for word, key, now in (("reading", "reading_sha256", reading_sha256), ("payload", "payload_sha256", payload_sha256),
                                        ("identity ledger", "identity_sha256", identity_sha256)) if source.get(key) != now]


def data_state(dataset, records, confirmed: tuple[str, str], now: str) -> dict:
    """How old the data of the dataset is. `confirmed` is (reading, time) when this run read the pages well.

    The reading can be ten days old and the data still be right, so the age counts from the last time when the pages
    agreed with the reading of the dataset."""
    source = dataset.get("source") if isinstance(dataset, dict) else None
    if not isinstance(source, dict) or not source.get("reading"):
        return {"data_reading": "", "data_observed_at": "", "data_confirmed_at": "", "data_age_hours": None}
    reading, observed = source["reading"], str(dataset.get("observed_at") or "")
    at = confirmed[1] if confirmed[0] == reading else next(
        (r["data_confirmed_at"] for r in reversed(records) if r.get("data_reading") == reading and r.get("data_confirmed_at")), observed)
    try:
        age = round((datetime.fromisoformat(now) - datetime.fromisoformat(at)).total_seconds() / 3600, 1)
    except (TypeError, ValueError):
        age = None
    return {"data_reading": reading, "data_observed_at": observed, "data_confirmed_at": at, "data_age_hours": age}
