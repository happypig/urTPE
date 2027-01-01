"""Report the portal-derived data an emission failed to attach.

`official-link-discovery` and `taipei-implementation-data` both state that link and
implementation data SHALL be attached to an emitted dataset. Neither statement was
checked, so a rebuild without `--links` produced a dataset violating both and reported
success — the viewer then served 709 projects with an empty link set and no milestone
data, and presented the absence as "no data" rather than "no link data".

This module is the missing check. It reads a project list and reports what is absent,
naming the fields, both counts, and the run step that attaches them.
"""
from __future__ import annotations

from typing import Any, Iterable, Sequence

# Fields `official-link-discovery` requires on a project. Absence of all of them
# together means link discovery did not run, which is different from a project that
# genuinely has no portal record.
LINK_FIELDS = ("twur", "taipei", "milestones_national", "milestones_taipei")

# The step that attaches them, named so the cause is readable from the output alone.
LINK_STEP = "link discovery (the --links run step)"

# The flag a node carries when it binds no Taipei case. The viewer draws the
# 北 badge from the same fact (the node's links.taipei), so the flag and the
# badge must agree.
UNPLACED_FLAG_PREFIX = "節點未能對應平台案件"


def _links(project: dict[str, Any]) -> dict[str, Any]:
    value = project.get("links")
    return value if isinstance(value, dict) else {}


def _has_link_data(project: dict[str, Any]) -> bool:
    links = _links(project)
    return any(links.get(f) for f in LINK_FIELDS)


def _has_record_link_data(project: dict[str, Any]) -> bool:
    for node in project.get("nodes") or ():
        links = node.get("links")
        if isinstance(links, dict) and links.get("taipei"):
            return True
    return False


def foreign_values(projects: Sequence[dict[str, Any]]) -> list[tuple[str, str, str]]:
    """[(project id, field, case id)]: the values whose case is not in the case list of their project. Pure.

    rejected-case-leaves-every-layer D8: 大安557 showed the site and the start of construction of 吉林603 for eight weeks,
    and no check looked. This is a finding for a person and no fault of the run: the page published before shows the same
    value, so a stop would only keep the gazette from its readers. Without link data there is nothing to compare."""
    found = []
    for p in projects:
        links = _links(p)
        if "taipei" not in links:
            continue
        held = set(links["taipei"] or ())
        named = [("links." + k, c) for k in ("case_milestones", "case_schedules") for c in links.get(k) or {}]
        named += [("links.milestones_source", c) for c in (links.get("milestones_source") or {}).values()]
        named += [(k, (p.get(k) or {}).get("case_id")) for k in ("implementation", "rewards")]
        named += [("implementation_by_area", a.get("case_id")) for a in p.get("implementation_by_area") or ()]
        for n in p.get("nodes") or ():
            at = "node %s " % n.get("recno")
            named += [(at + "links", c) for c in _links(n).get("taipei") or ()]
            named += [(at + "implementation", (n.get("implementation") or {}).get("case_id"))]
            named += [(at + k, c) for k in ("implementation_by_case", "rewards_by_case") for c in n.get(k) or {}]
        found += [(str(p.get("project_id", "")), field, str(c)) for field, c in dict.fromkeys(named) if c and c not in held]
    return found


def emission_faults(projects: Sequence[dict[str, Any]]) -> list[str]:
    """Report link- and implementation-derived data wholly absent from an emission.

    Returns a list of human-readable faults; empty means the run attached the data.
    Only *wholesale* absence is a fault. Partial coverage is the expected state — the
    portals do not cover every project — so a dataset in which some projects carry link
    data is conforming, and 7 of 709 without is not a defect.

    The one exception is the badge/flag agreement. A node that binds no Taipei
    case renders no 北 badge, and the unplaced-node flag names the same
    condition. The two must agree: a node with neither is silently unbound, and
    a node that binds a case while carrying the flag is a stale finding. Both
    are named, because both are invisible in the viewer.
    """
    faults: list[str] = []
    total = len(projects)
    if not total:
        return ["emission contained no projects"]

    # --- link data ---------------------------------------------------------
    with_links = [p for p in projects if _has_link_data(p)]
    if not with_links:
        faults.append(
            f"no link data on any of {total} projects: none of "
            f"{', '.join(LINK_FIELDS)} is present on any project. This run did not "
            f"execute {LINK_STEP}, so the emitted viewer data cannot render milestone "
            f"cards, portal badges or execution-stage labels. Re-run with --links")

    # --- implementation and reward data ------------------------------------
    with_impl = [p for p in projects
                 if "implementation" in p
                 or any("implementation" in n for n in p.get("nodes") or ())]
    if not with_impl:
        faults.append(
            f"no implementation data on any of {total} projects or their records. "
            f"The implementation and reward cards cannot render. This run did not "
            f"execute {LINK_STEP}")

    faults.extend(_badge_flag_faults(projects))

    return faults


def _badge_flag_faults(projects: Sequence[dict[str, Any]]) -> list[str]:
    """The nodes whose badge state and flag state disagree.

    The badge comes from a node's ``links.taipei`` (the viewer draws 北 from
    it). The flag ``節點未能對應平台案件`` says the same thing in words. A
    node that has one and not the other is a finding the reader cannot see.

    The check only applies to a project that link discovery reached. A run
    without ``--links`` binds none, so every node would trip it — and a check
    that fires on every run is a check nobody reads. The wholesale-absence
    fault above already names a run with no link data at all.

    A project counts as reached when its own links carry anything: an empty
    link set means discovery found no portal record for it, which is the
    expected state for a project the portals do not cover.
    """
    faults: list[str] = []
    silent: list[str] = []
    stale: list[str] = []
    for project in projects:
        # one-stage-for-each-unit: the stage and its note are assigned on every run and
        # are no discovery data — a links dict that holds only them is still the empty
        # link set of a project the portals do not cover
        if not {k: v for k, v in _links(project).items() if k not in ("stage", "stage_note")}:
            continue  # discovery found nothing for this project
        pid = project.get("project_id", "?")
        for node in project.get("nodes") or ():
            recno = node.get("recno")
            where = "%s node %s" % (pid, recno)
            has_case = bool((node.get("links") or {}).get("taipei"))
            flagged = any(f.startswith(UNPLACED_FLAG_PREFIX)
                          for f in (node.get("review_flags") or ()))
            if not has_case and not flagged:
                silent.append(where)
            elif has_case and flagged:
                stale.append(where)

    if silent:
        preview = "; ".join(silent[:10])
        more = f" (+{len(silent) - 10} more)" if len(silent) > 10 else ""
        faults.append(
            f"{len(silent)} node(s) bind no Taipei case and carry no "
            f"{UNPLACED_FLAG_PREFIX} flag: they render no 北 badge and name no "
            f"review finding, so the loss is invisible: {preview}{more}")
    if stale:
        preview = "; ".join(stale[:10])
        more = f" (+{len(stale) - 10} more)" if len(stale) > 10 else ""
        faults.append(
            f"{len(stale)} node(s) bind a Taipei case but still carry the "
            f"{UNPLACED_FLAG_PREFIX} flag that says they bind none: the flag is "
            f"stale: {preview}{more}")
    return faults


def emission_partial(projects: Sequence[dict[str, Any]]) -> list[str]:
    """Report coverage that is partial, so a regression against a prior run is visible.

    Informational, not a fault. The portals do not cover every project, so these counts
    are expected to be less than the project total on a healthy emission.
    """
    notes: list[str] = []
    total = len(projects)
    if not total:
        return []

    with_links = [p for p in projects if _has_link_data(p)]
    if with_links and len(with_links) < total:
        notes.append(
            f"link data covers {len(with_links)} of {total} projects; "
            f"{total - len(with_links)} have no portal record")

    with_record = [p for p in projects if _has_record_link_data(p)]
    if with_record and len(with_record) < len(with_links):
        notes.append(
            f"record-level links cover {len(with_record)} of {len(with_links)} "
            f"projects that carry project-level links")

    with_impl = [p for p in projects if "implementation" in p]
    if with_impl and len(with_impl) < total:
        notes.append(
            f"implementation data covers {len(with_impl)} of {total} projects")

    with_rewards = [p for p in projects if "rewards" in p]
    if with_rewards and len(with_rewards) < total:
        notes.append(
            f"reward data covers {len(with_rewards)} of {total} projects")

    return notes
