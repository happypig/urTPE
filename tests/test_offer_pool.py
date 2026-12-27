# -*- coding: utf-8 -*-
"""offer-pool-payload-only: a rejected case goes to a project of the payload, or nowhere.

The offer step read every folder of the link cache. On 2026-12-24, 52 of the 733 belonged to no project of the payload:
`09608220` had gone to 犁和165, a unit that the ledger had merged ten days after that (M10). The names here are real ones, and the
folders are built for each test.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "scripts"):
    sys.path.insert(0, str(p))

import verify_view_verified_ids as script  # noqa: E402
from urtpe import links as L  # noqa: E402

NAME = "擬訂臺北市{}土地都市更新事業計畫案"
LIHE102, LIHE165 = "信義區-犁和段一小段-102地號等3筆", "信義區-犁和段一小段-165地號等20筆"
DALONG23 = "大同區-大龍段二小段-23地號等6筆"
DALONG15, DALONG15_OLD = "大同區-大龍段二小段-15地號等2筆", "大同區-大龍段二小段-15地號等7筆"
YUCHENG560 = "南港區-玉成段三小段-560地號等5筆"
YUCHENG545, YUCHENG545_OLD = "南港區-玉成段三小段-545地號等4筆", "南港區-玉成段三小段-545地號等8筆"
WANLONG461, WANLONG519_56 = "文山區-萬隆段二小段-461地號等1筆", "文山區-萬隆段二小段-519地號等56筆"
WANLONG623, WANLONG519_23 = "文山區-萬隆段二小段-623地號等1筆", "文山區-萬隆段二小段-519地號等23筆"
FORMER = {LIHE165: LIHE102, YUCHENG545_OLD: YUCHENG545, WANLONG519_23: WANLONG623}


def core(pid: str) -> str:
    return pid.replace("-", "", 2)


def name_of(pid: str) -> str:
    return NAME.format(core(pid))


@pytest.fixture
def cache(tmp_path, monkeypatch):
    """``cache(folder, …)`` builds the folders, each with the land core that its name spells."""
    monkeypatch.setattr(L, "fetch_taipei_milestones_api", lambda cid: {})
    monkeypatch.setattr(L, "_ALIAS_CACHE", {})
    root = tmp_path / "data" / ".link_cache"
    root.mkdir(parents=True)
    (root.parent / "project_aliases.json").write_text(json.dumps({"aliases": FORMER}, ensure_ascii=False), encoding="utf-8")

    def build(*folders, **extra):
        for pid in folders:
            L.save_project_cache(root, pid, L.DiscoveryResult(project_id=pid, land_core=core(pid), city_case_ids=["1"], **extra))
        return root
    return build


def files(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def saved(root: Path, folder: str) -> dict:
    return json.loads((root / folder / "result.json").read_text(encoding="utf-8"))


def offer(root, source, name, payload):
    outside: dict = {}
    moves = L.offer_rejected_ids(root, {source: {"9": name}}, payload, outside_out=outside)
    return moves, outside


# --- the offer step --------------------------------------------------------------------------------

def test_a_folder_outside_the_payload_never_receives_a_case(cache):
    root = cache(DALONG23, DALONG15_OLD)
    before = files(root)
    moves, outside = offer(root, DALONG23, name_of(DALONG15_OLD), [DALONG23])
    assert moves == [] and files(root) == before
    assert outside == {(DALONG23, "9"): {DALONG15_OLD: ""}}


def test_the_report_knows_whose_former_identity_the_folder_is(cache):
    """09608220: the folder is the former identity of the source itself, so the case is probably the source's own."""
    root = cache(LIHE102, LIHE165)
    before = files(root)
    moves, outside = offer(root, LIHE102, name_of(LIHE165), [LIHE102])
    assert moves == [] and files(root) == before
    assert outside == {(LIHE102, "9"): {LIHE165: LIHE102}}


def test_a_folder_outside_the_payload_does_not_hide_the_owner(cache):
    root = cache(DALONG23, DALONG15, DALONG15_OLD)
    moves, outside = offer(root, DALONG23, name_of(DALONG15), [DALONG23, DALONG15])
    assert moves == [(DALONG23, DALONG15, "9")] and outside == {}
    assert saved(root, DALONG15)["city_case_ids"] == ["1", "9"]
    assert saved(root, DALONG15_OLD)["city_case_ids"] == ["1"]


def test_the_former_identity_of_the_owner_is_no_second_owner(cache):
    root = cache(YUCHENG560, YUCHENG545, YUCHENG545_OLD)
    moves, _ = offer(root, YUCHENG560, name_of(YUCHENG545_OLD), [YUCHENG560, YUCHENG545])
    assert moves == [(YUCHENG560, YUCHENG545, "9")]


def test_the_former_identity_of_another_project_makes_the_owner_ambiguous(cache):
    """10303242 on 2026-12-24: two projects of the payload fit, so the step does not choose. (The ledger confirms that these two
    are one unit; the next ingest joins them. The step reads the payload and not the ledger.)"""
    root = cache(WANLONG461, WANLONG519_56, WANLONG623, WANLONG519_23)
    before = files(root)
    moves, outside = offer(root, WANLONG461, name_of(WANLONG519_23), [WANLONG461, WANLONG519_56, WANLONG623])
    assert moves == [] and outside == {} and files(root) == before


def test_a_former_identity_whose_project_left_the_payload_counts_for_nobody(cache):
    root = cache(WANLONG461, WANLONG519_56, WANLONG519_23)
    moves, _ = offer(root, WANLONG461, name_of(WANLONG519_23), [WANLONG461, WANLONG519_56])
    assert moves == [(WANLONG461, WANLONG519_56, "9")]


def test_two_payload_projects_are_still_no_guess(cache):
    root = cache(DALONG23, DALONG15, DALONG15_OLD)
    before = files(root)
    moves, outside = offer(root, DALONG23, name_of(DALONG15), [DALONG23, DALONG15, DALONG15_OLD])
    assert moves == [] and outside == {} and files(root) == before


@pytest.mark.parametrize("payload, fitting", [
    ([WANLONG461, WANLONG519_56, WANLONG623], [WANLONG519_56, WANLONG623]),     # one of them by its former identity
    ([WANLONG461, WANLONG519_56, WANLONG519_23], [WANLONG519_23, WANLONG519_56]),
    ([WANLONG461, WANLONG519_56], None),                                        # one owner: the case is offered
])
def test_the_caller_gets_the_projects_that_fit_an_ambiguous_case(cache, payload, fitting):
    root = cache(WANLONG461, WANLONG519_56, WANLONG623, WANLONG519_23)
    before, ambiguous = files(root), {}
    moves = L.offer_rejected_ids(root, {WANLONG461: {"9": name_of(WANLONG519_23)}}, payload, ambiguous_out=ambiguous)
    assert ambiguous == ({(WANLONG461, "9"): fitting} if fitting else {})
    assert bool(moves) == (fitting is None) and (files(root) == before) == bool(fitting)


def test_a_project_under_its_former_folder_receives_the_case_there(cache):
    """After a gazette renamed the unit, its cache still stands in the old folder."""
    root = cache(YUCHENG560, YUCHENG545_OLD)
    moves, _ = offer(root, YUCHENG560, name_of(YUCHENG545_OLD), [YUCHENG560, YUCHENG545])
    assert moves == [(YUCHENG560, YUCHENG545, "9")]
    assert saved(root, YUCHENG545_OLD)["city_case_ids"] == ["1", "9"]
    assert not (root / YUCHENG545).exists()


def test_the_source_never_offers_to_its_own_folder(cache):
    """The source names itself by the id in its file, which is the former one here."""
    root = cache(LIHE165)
    before = files(root)
    moves, _ = offer(root, LIHE165, name_of(LIHE165), [LIHE102])
    assert moves == [] and files(root) == before


def test_the_payload_ids_cannot_be_left_out(cache):
    with pytest.raises(TypeError):
        L.offer_rejected_ids(cache(DALONG23), {})


# --- the script ------------------------------------------------------------------------------------

@pytest.fixture
def run(tmp_path, monkeypatch):
    """Run ``main()`` over a built cache. ``refresh_project`` is a stub that records who was asked."""
    asked: list[str] = []
    monkeypatch.setattr(script, "refresh_project", lambda cache_dir, pid: asked.append(pid) or {})

    def main(root, payload, *flags):
        path = tmp_path / "projects.json"
        if payload is not None:
            path.write_text(payload if isinstance(payload, str) else json.dumps(
                {"projects": [{"project_id": p} for p in payload]}, ensure_ascii=False), encoding="utf-8")
        return script.main(["--cache", str(root), "--payload", str(path), "--delay", "0", *flags]), asked
    return main


def _rejecting(cache, source, name, *others):
    cache(source, view_verified_case_ids=["1"], view_rejected={"9": {"reason": "r", "shape": "A"}}, case_case_names={"9": name})
    return cache(*others)


def test_the_script_names_a_case_that_only_an_outside_folder_fits(cache, run, capsys):
    root = _rejecting(cache, LIHE102, name_of(LIHE165), LIHE165)
    before = files(root)
    code, asked = run(root, [LIHE102])
    out = capsys.readouterr().out
    assert code == 0 and asked == [LIHE102] and files(root) == before
    line = next(x for x in out.splitlines() if "NOT OFFERED 9" in x)
    assert line.count(LIHE102) == 2 and LIHE165 in line            # the source, and the project of today
    assert "0 offer(s)" in out and "1 not offered" in out


def test_the_script_offers_to_the_payload_project(cache, run, capsys):
    root = _rejecting(cache, DALONG23, name_of(DALONG15), DALONG15, DALONG15_OLD)
    code, _ = run(root, [DALONG23, DALONG15])
    assert code == 0 and f"OFFERED 9: {DALONG23} -> {DALONG15}" in capsys.readouterr().out
    assert saved(root, DALONG15)["adopted_from_view"] == {"9": DALONG23}


def test_the_script_names_a_case_that_two_projects_fit(cache, run, capsys):
    """The step was silent about such a case until 2026-12-25, so a person could not decide it."""
    root = _rejecting(cache, WANLONG461, name_of(WANLONG519_23), WANLONG519_56, WANLONG623, WANLONG519_23)
    before = files(root)
    code, _ = run(root, [WANLONG461, WANLONG519_56, WANLONG623])
    out = capsys.readouterr().out
    assert code == 0 and files(root) == before
    line = next(x for x in out.splitlines() if "NOT OFFERED 9" in x)
    assert all(pid in line for pid in (WANLONG461, WANLONG519_56, WANLONG623))
    assert "0 offer(s)" in out and "1 not offered" in out


def test_the_source_itself_can_be_one_of_the_projects_that_fit(cache, run, capsys):
    """09611281 (519地號等56筆), the one real case of this shape: 萬隆623 rejects it, 萬隆519 fits it, and so does the former text of
    623. The case can be the source's own, so nothing is written, and the report says which of the two is the source."""
    root = _rejecting(cache, WANLONG623, name_of(WANLONG519_56), WANLONG519_56, WANLONG519_23)
    before = files(root)
    code, _ = run(root, [WANLONG519_56, WANLONG623])
    out = capsys.readouterr().out
    assert code == 0 and files(root) == before and "0 offer(s)" in out
    line = next(x for x in out.splitlines() if "NOT OFFERED 9" in x)
    assert f"{WANLONG623} (the source itself, by its former identity)" in line
    assert WANLONG519_56 in line and line.count("the source itself") == 1


def test_the_script_does_not_read_a_folder_outside_the_payload(cache, run, capsys):
    """24 such folders were selected in an offline replay of 2026-12-25. Two of them became the "source" of cases that the unit
    of today had always held."""
    root = _rejecting(cache, DALONG15_OLD, name_of(DALONG15), DALONG15)
    cache(DALONG23, view_verified_case_ids=["1"])
    before = files(root)
    code, asked = run(root, [DALONG23, DALONG15])
    out = capsys.readouterr().out
    assert code == 0 and asked == [DALONG23] and files(root) == before
    assert "OFFERED" not in out and "1 folder(s) outside the payload skipped" in out


def test_the_script_reads_a_project_under_its_former_folder(cache, run, capsys):
    root = cache(YUCHENG545_OLD, view_verified_case_ids=["1"])
    code, asked = run(root, [YUCHENG545])
    assert code == 0 and asked == [YUCHENG545_OLD]
    assert "0 folder(s) outside the payload skipped" in capsys.readouterr().out


def test_a_dry_run_lists_the_same_projects_and_asks_nobody(cache, run, capsys):
    root = cache(DALONG23, DALONG15_OLD, view_verified_case_ids=["1"])
    before = files(root)
    code, asked = run(root, [DALONG23], "--dry-run")
    out = capsys.readouterr().out
    assert code == 0 and asked == [] and files(root) == before
    assert DALONG23 in out and DALONG15_OLD not in out
    assert run(root, "not json", "--dry-run")[0] == 1


@pytest.mark.parametrize("payload", [None, "", "not json", "[]", '{"projects": []}', '{"projects": [{}]}'])
def test_the_script_stops_without_a_payload_and_asks_nobody(cache, run, capsys, payload):
    root = _rejecting(cache, DALONG23, name_of(DALONG15), DALONG15)
    before = files(root)
    code, asked = run(root, payload)
    assert code == 1 and asked == [] and files(root) == before
    assert "payload" in capsys.readouterr().err
    assert not list(root.parent.glob(".pipeline.lock"))              # the lock is free again


def test_each_former_name_of_a_project_is_known(cache):
    """every-former-name: 519地號等56筆 is a former name of 萬隆623 too since 2026-12-27, beside 519地號等23筆."""
    root = cache(WANLONG461, WANLONG623, WANLONG519_56, WANLONG519_23)
    (root.parent / "project_aliases.json").write_text(
        json.dumps({"aliases": {WANLONG519_56: WANLONG623, WANLONG519_23: WANLONG623}}, ensure_ascii=False), encoding="utf-8")
    for old in (WANLONG519_56, WANLONG519_23):
        outside = {}
        assert L.offer_rejected_ids(root, {WANLONG461: {"9": name_of(old)}}, [WANLONG461, WANLONG623], outside_out=outside) == []
        assert outside[(WANLONG461, "9")][old] == WANLONG623
