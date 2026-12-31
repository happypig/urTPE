# -*- coding: utf-8 -*-
"""The current approval carries the rewards of its own cases (openspec one-form-for-every-row, O19).

The payload keeps one set of rewards for a project, and in 11 projects it came from a case that nobody had approved. The page
shows the current approval only, so it needs the rewards of exactly that case."""
import copy

import pytest

from tests.test_rebuild_renews_cached_values import FIX, _load, _payload
from tests.test_rebuild_renews_cached_values import _disc as _disc_of
from urtpe import graph as G
from urtpe import links as L

PID, A, B = FIX["names"]["大龍265"], "10908271", "10908272"          # three approvals; one binds more than one case
OLD = {"F": "1", "case_id": A}


def _disc(**fields):
    return _disc_of(PID, **fields)


def _rebuild(tmp_path, disc, on=(), doc=None):
    """Rebuild the project from `disc`. `on` names the approvals ("current", "other") whose loaded node holds an old field."""
    doc = doc or _payload(PID)
    pg = doc["projects"][0]
    for n in pg["nodes"]:
        n.pop("rewards_by_case", None)
        if ("current" if n["recno"] == pg["anchor_recno"] else "other") in on:
            n["rewards_by_case"] = {A: copy.deepcopy(OLD)}
    (p,) = _load(tmp_path, doc)
    if disc is not None:
        L.attach_links_to_projects([p], {PID: disc})
    return p, next(m for m in p.members if m.recno == p.anchor_recno), [m for m in p.members if m.recno != p.anchor_recno]


@pytest.fixture
def both(monkeypatch):
    """Each approval stands for both cases, in the order B, A."""
    monkeypatch.setattr(L, "_match_case_by_date", lambda *a, **k: None)
    monkeypatch.setattr(L, "resolve_node_cases", lambda *a, **k: [B, A])


def test_the_rewards_belong_to_the_case_of_the_approval(tmp_path, monkeypatch):
    """The set of the project may come from another case; it stays as it is, because other pages read it."""
    monkeypatch.setattr(L, "_match_case_by_date", lambda *a, **k: None)
    monkeypatch.setattr(L, "resolve_node_cases", lambda *a, **k: [A])
    p, now, others = _rebuild(tmp_path, _disc(rewards={B: {"F": "7"}}))
    assert p.rewards == {"F": "7", "case_id": B} and not now.rewards_by_case, "B is no case of this approval"
    p, now, others = _rebuild(tmp_path, _disc(rewards={A: {"F": "5"}, B: {"F": "7"}}))
    assert now.rewards_by_case == {A: {"F": "5", "case_id": A}}
    assert others and not any(m.rewards_by_case for m in others)


def test_one_row_for_two_cases_holds_both(tmp_path, both):
    _, now, others = _rebuild(tmp_path, _disc(rewards={A: {"F": "5"}, B: {"F": "7"}}))
    assert now.rewards_by_case == {B: {"F": "7", "case_id": B}, A: {"F": "5", "case_id": A}}
    assert not any(m.rewards_by_case for m in others)


def test_a_split_unit_holds_the_rewards_of_an_older_case_of_an_area(tmp_path, monkeypatch):
    """逸仙151: the current row is B區 only, and A區 has its newest case on an older row. The page shows both columns in every card."""
    monkeypatch.setattr(L, "_match_case_by_date", lambda *a, **k: None)
    monkeypatch.setattr(L, "resolve_node_cases", lambda *a, **k: [B])
    monkeypatch.setattr(L, "unit_figures", lambda *a, **k: {"whole": "", "areas": [{"area": "A區", "case_id": A, "approved": "2019-01-08"}, {"area": "B區", "case_id": B, "approved": "2019-02-26"}]})
    figures = {A: {"Old_Doors": "1"}, B: {"Old_Doors": "2"}}
    p, now, others = _rebuild(tmp_path, _disc(rewards={A: {"F": "5"}, B: {"F": "7"}}, implementation=figures))
    assert now.rewards_by_case == {B: {"F": "7", "case_id": B}, A: {"F": "5", "case_id": A}} and not any(m.rewards_by_case for m in others)
    p, now, _ = _rebuild(tmp_path, _disc(rewards={A: {}, B: {"F": "7"}}, implementation=figures))
    assert list(now.rewards_by_case) == [B], "a case without rewards has no entry"


def test_a_case_without_rewards_has_no_entry(tmp_path, both):
    _, now, _ = _rebuild(tmp_path, _disc(rewards={A: {}, B: {"F": "7"}}))
    assert list(now.rewards_by_case) == [B]


def test_an_old_field_goes_also_from_an_approval_that_is_not_the_current_one(tmp_path, both):
    _, now, others = _rebuild(tmp_path, _disc(rewards={}), on=("current", "other"))
    assert others and not now.rewards_by_case and not any(m.rewards_by_case for m in others)


def test_a_failed_request_and_a_missing_cache_take_nothing_away(tmp_path):
    failed = L.DiscoveryResult(project_id=PID, land_core="", status="unresolved", error="Taipei search failed: <urlopen error timed out>")
    assert _rebuild(tmp_path, failed, on=("current",))[1].rewards_by_case == {A: OLD}
    (p,) = _load(tmp_path, _payload(PID))
    p.members[0].rewards_by_case = {A: OLD}
    L.attach_links_to_projects([p], {})
    assert p.members[0].rewards_by_case == {A: OLD}


def test_the_payload_holds_it_and_a_rebuild_without_links_keeps_it(tmp_path):
    p, now, others = _rebuild(tmp_path, None, on=("current",))
    nodes = {n["recno"]: n for n in G.build_project_graph(p, "", "")["nodes"]}
    assert nodes[now.recno]["rewards_by_case"] == {A: OLD}
    assert not any("rewards_by_case" in nodes[m.recno] for m in others), "an empty field is not written"
