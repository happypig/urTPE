# -*- coding: utf-8 -*-
"""The 相關連結 schedule badge treats both approved words as the default state
(refresh-case-status-and-drop-withdrawn-fields task 1.6, D6).

The city's search list uses 已核准 and 已核定 for an approved case (cache,
2026-11-02: 739 / 14). The viewer omitted only 已核准, so one status rendered
as ``[已核定]`` in one project and as nothing in the next. The function is
evaluated from the shipped app.js in Node, not re-implemented here.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP_JS = ROOT / "viewer" / "app.js"


def _badge(values: list[str]) -> list[str]:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    js = APP_JS.read_text(encoding="utf-8")
    m = re.search(r"const scheduleBadgeText = [^\n]+;", js)
    assert m, "scheduleBadgeText must stay a one-line arrow in app.js"
    prog = m.group(0) + f"\nconsole.log(JSON.stringify({json.dumps(values, ensure_ascii=False)}.map(scheduleBadgeText)));"
    r = subprocess.run([node, "-e", prog], capture_output=True, text=True,
                       encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_both_approved_words_omit_the_badge():
    assert _badge(["已核准", "已核定", ""]) == ["", "", ""]


def test_exceptional_states_keep_their_badge():
    assert _badge(["審查中", "自行撤回", "已駁回", "施工中"]) == [
        " [審查中]", " [自行撤回]", " [已駁回]", " [施工中]"]


# ── supersede-headerless-cases-and-discover-new-ids 1.7 ─────────────────────

FIXTURE = ROOT / "tests" / "fixtures" / "viewer" / "supersede_fixture.data.js"
PROBE = ROOT / "tests" / "fixtures" / "viewer" / "_timeline_probe.js"


def _related(pid_part: str) -> list[str]:
    if not shutil.which("node"):
        pytest.skip("node not available")
    r = subprocess.run(["node", str(PROBE), str(FIXTURE), pid_part, "related"],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return [ln[4:] for ln in r.stdout.splitlines() if ln.startswith("REL ")]


def test_a_superseded_case_names_its_successor():
    """立農段五小段-163-2: 11211211 was re-filed as 11409026 (核定 2026/08/18).
    The fixture is that project from the 2026-11-02 payload with
    links.superseded_by = {11211211: 11409026}."""
    rows = _related("立農段五小段-163-2")
    old = [r for r in rows if "case_id: 11211211" in r]
    assert old and "已由 11409026 取代" in old[0], rows
    assert "[" not in old[0].split("—")[-1], "a superseded case carries no status badge"
    new = [r for r in rows if "case_id: 11409026" in r]
    assert new and "取代" not in new[0]


# ── finished-case-status (board step 8i) ────────────────────────────────────

BOXES = ROOT / "tests" / "fixtures" / "viewer" / "boxes_fixture.data.js"
ZHONGZHENG = "中正段一小段-446-1"
FIVE = [f"1101101{n}" for n in range(1, 6)]


def test_both_finished_words_read_complete():
    assert _badge(["已完工", "完成成果備查"]) == [" [已完工]", " [已完工]"]


def _with_statuses(tmp_path, statuses: dict) -> Path:
    """The boxes fixture, with these statuses in 中正446-1: one node with five cases, and one virtual case."""
    text = BOXES.read_text(encoding="utf-8")
    start = text.index("{")
    doc = json.loads(text[start:].rstrip().rstrip(";"))
    (project,) = [p for p in doc["projects"] if ZHONGZHENG in p["project_id"]]
    project["links"]["case_schedules"].update(statuses)
    for ghost in project["links"]["orphan_nodes"]:
        ghost["schedule"] = statuses.get(ghost["case_id"], ghost["schedule"])
    out = tmp_path / "fixture.data.js"
    out.write_text(text[:start] + json.dumps(doc, ensure_ascii=False) + ";", encoding="utf-8")
    return out


def _page(fixture: Path, mode: str) -> list[str]:
    if not shutil.which("node"):
        pytest.skip("node not available")
    r = subprocess.run(["node", str(PROBE), str(fixture), ZHONGZHENG, mode],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return r.stdout.splitlines()


@pytest.mark.parametrize("word", ["已完工", "完成成果備查"])
def test_the_graph_says_that_the_building_stands(tmp_path, word):
    rows = _page(_with_statuses(tmp_path, {FIVE[0]: word, "11406008": word}), "virtual")
    assert [r.split(" ", 1)[1] for r in rows if r.startswith("y=")] == ["284 · 2024-02-06 擬訂 [已完工]"]
    assert [r for r in rows if r.startswith("VIRTUAL")] == ["VIRTUAL (未核定) 變更 [已完工]"]


def test_the_link_list_does_not_name_the_state_of_the_building(tmp_path):
    words = dict(zip(FIVE, ["施工中", "已完工", "完成成果備查", "審查中", "已核准"]))
    links = {r.split("case_id: ")[1][:8]: r for r in _page(_with_statuses(tmp_path, words), "related") if r.startswith("REL ")}
    assert {c for c in FIVE if links[c].endswith("]")} == {FIVE[3]}
    assert links[FIVE[3]].endswith("[審查中]")
