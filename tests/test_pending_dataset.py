# -*- coding: utf-8 -*-
"""The reading of the district pages and the pending dataset (openspec change pending-dataset, board item O6).

Real rows and trimmed projects of 2026-12-24, filled up to 12 pages. No count of live data is pinned."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import pending_applications as CLI  # noqa: E402
from urtpe import applications as A  # noqa: E402
from urtpe import identity as I  # noqa: E402
from urtpe import new_cases as N  # noqa: E402
from urtpe import pending_dataset as D  # noqa: E402
from urtpe.identity_store import IdentityLedger  # noqa: E402

FROZEN = json.loads((ROOT / "tests/fixtures/application_units.json").read_text(encoding="utf-8"))
PROJECTS = copy.deepcopy(FROZEN["projects"])
U = "u-aaaaaaaaaa"
RENAI5, DUNHUA = "大安區-仁愛段五小段-480地號等2筆", "松山區-敦化段二小段-449-12地號等28筆"
SEEN = "2026-12-24T07:33:00+08:00"


def _pages() -> dict[str, list[list[str]]]:
    """12 whole pages: the real rows, a row for each other case that the projects hold, and the three labels."""
    pages = {d: [r for r in FROZEN["rows"] if r[0] == d] for d in N.DISTRICTS}
    printed = {r[1].zfill(8) for rows in pages.values() for r in rows}
    for p in PROJECTS:
        d = p["project_id"][:3]
        # the page does not print the new numbers of these cases yet
        more = {c: n for c, n in p["links"]["candidate_names"].items() if c not in printed and not c.startswith("1151")}
        pages[d] += [[d, cid, name, "", "", "執行階段_更新案已完工"] for cid, name in more.items()]
        printed |= set(more)                    # two projects can hold one case (福和10-1 and 165)
    for i, (d, rows) in enumerate(pages.items()):
        rows.append([d, f"0800{i:04d}", f"擬訂臺北市{d}甲段1地號等2筆土地都市更新事業計畫案", "某街廓", "甲建設股份有限公司", "無"])
    pages["大安區"].append(["大安區", "11011301", "516次審議會", "", "", "事業計畫階段─業經幹事會審查"])
    return pages


#: the trimmed projects hold fewer cases than the real ones, so three new numbers would weigh too much
for _p in PROJECTS:
    if _p["project_id"][:3] in ("松山區", "大安區"):
        for _cid in [c for c in _p["links"]["candidate_names"] if c in ("11510014", "11510009")]:
            _p["links"]["candidate_names"][f"0700{_cid[4:]}"] = "擬訂某案"
for _p in PROJECTS:
    if _p["project_id"] in (DUNHUA, "大安區-仁愛段一小段-92地號等11筆"):
        _p["links"]["candidate_names"].update({f"07{'1' if _p['project_id'] == DUNHUA else '2'}{i:05d}": f"某案{i}" for i in range(30)})
    if _p["project_id"] == RENAI5:
        _p["links"]["case_milestones"] = {"11510016": {"申請權變日期": "2026/10/12"}}
PAGES = _pages()


def reading(pages=PAGES):
    return D.make_reading(copy.deepcopy(pages), SEEN)


def dataset(entries=(), pages=PAGES):
    return D.build(D.rows_of(reading(pages), PROJECTS), PROJECTS, I.replay(list(entries)), observed_at=SEEN, source={})


def entry(data, case_id, district=""):
    (e,) = [e for e in data["applications"] if e["case_id"] == case_id and district in e["district"]]
    return e


def unit_with(pid, *apps):
    (p,) = [p for p in PROJECTS if p["project_id"] == pid]
    members = tuple(dict.fromkeys(I.approval(n) for n in p["nodes"])) + tuple(apps)
    return I.Entry("assign", U, members, new_unit=True, evidence="manual", why="read the rows", by="a person")


def member(case_id, district):
    (r,) = [r for r in PAGES[district] if r[1] == case_id]
    return I.application(r[1], district, r[2])


# ── the lost application (the known limit of O2) ─────────────────────────────

def test_a_corrected_number_is_reported_with_the_number_that_the_name_has_now():
    old = member("11509011", "松山區")
    state = I.replay([unit_with(DUNHUA, old)])
    rows = [A.DistrictRow(*r) for rows in PAGES.values() for r in rows]
    assert A.lost(A.applications(rows), state) == []
    fixed = [r._replace(case_id="11510011") if r.case_id == "11509011" and r.district == "松山區" else r for r in rows]
    (x,) = A.lost(A.applications(fixed), state)
    assert (x.member, x.uid, x.now_under) == (old, U, (("11510011", "松山區", ""),))
    assert len(x.names) == 1 and "大同段一小段393" in x.names[0]


def test_a_new_number_that_has_a_uid_already_says_so():
    old = member("11509011", "松山區")
    state = I.replay([unit_with(DUNHUA, old, I.application("11510011", *old[2:]))])
    rows = [A.DistrictRow(*r) for rows in PAGES.values() for r in rows]
    fixed = [r._replace(case_id="11510011") if r.case_id == "11509011" and r.district == "松山區" else r for r in rows]
    (x,) = A.lost(A.applications(fixed), state)
    assert x.now_under == (("11510011", "松山區", U),)


# ── the page and the reading ─────────────────────────────────────────────────

def html(rows, header=D.HEADER, end="</table></body></html>", links=""):
    cells = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in [header, *rows])
    return f"<html><body>{links}<table>{cells}{end}"


ROW = ["中正區", "9210152", "擬訂臺北市中正區甲段1地號等2筆土地都市更新事業計畫案", "", "", "無"]


def test_a_page_gives_all_six_columns_as_printed():
    assert D.parse_page("中正區", html([ROW])) == [ROW]


@pytest.mark.parametrize("page", [
    html([ROW], end=""), html([]), html([ROW], header=["行政區", "案件編號", "案名"]), "", "<html>blocked</html>",
    html([ROW, ["中正區", "無", "甲", "", "", ""]]), html([ROW, ROW[:5]]), html([ROW, ["大安區", *ROW[1:]]]), html([ROW, D.HEADER])])
def test_a_page_that_is_not_whole_is_refused(page):
    with pytest.raises(D.ReadingError):
        D.parse_page("中正區", page)


def test_a_whole_reading_is_accepted():
    assert len(D.rows_of(reading(), PROJECTS)) == sum(map(len, PAGES.values()))


def _without_district(r): del r["pages"]["文山區"]
def _short_page(r): r["pages"]["大安區"].pop()
def _no_time(r): r["observed_at"] = ""
def _no_name(r): r["pages"]["大安區"][0][2] = ""
def _other_version(r): r["schema_version"] = 99


def _few_held(r):
    r["pages"]["內湖區"] = r["pages"]["內湖區"][-1:]
    r["row_counts"]["內湖區"] = 1


@pytest.mark.parametrize("damage", [_without_district, _short_page, _no_time, _no_name, _other_version, _few_held])
def test_a_reading_that_is_not_whole_is_refused(damage):
    bad = reading()
    damage(bad)
    with pytest.raises(D.ReadingError):
        D.rows_of(bad, PROJECTS)


# ── one row with a wrong case number (wrong-case-number-row) ─────────────────

#: the first row of 北投區 on 2026-12-29. The page prints 11412054 with the same name and an earlier state too.
WRONG = ["北投區", "517-1", "擬訂臺北市北投區振興段四小段656地號等24筆土地都市更新事業計畫及權利變換計畫案",
         "位於臺北市北投區東華街二段102巷以西、東華街二段以東及立農街二段以南街廓，屬於完整街廓", "璞永建設股份有限公司",
         "事業計畫及權利變換計畫階段─業申請幹事會審查"]


def with_wrong(*rows, pages=PAGES):
    new = copy.deepcopy(pages)
    new["北投區"][:0] = [list(r) for r in rows]
    return new


def test_a_row_with_a_wrong_number_stands_apart_in_the_reading():
    printed = with_wrong(WRONG)
    assert D.parse_page("北投區", html(printed["北投區"])) == printed["北投區"]
    r = reading(printed)
    assert r["set_aside"] == {"北投區": [WRONG]} and r["pages"] == PAGES
    assert r["row_counts"]["北投區"] == len(PAGES["北投區"])
    assert D.rows_of(r, PROJECTS) == D.rows_of(reading(), PROJECTS)
    assert D.set_aside(r) == [A.DistrictRow(*WRONG)]
    assert "517-1" not in {a["case_id"] for a in dataset(pages=printed)["applications"]}


def test_a_reading_without_such_a_row_has_the_form_that_it_had():
    assert set(reading()) == {"schema_version", "source", "observed_at", "columns", "row_counts", "pages"}
    assert D.set_aside(reading()) == [] and D.SCHEMA_VERSION == 1


@pytest.mark.parametrize("number", ["517-1", "", "無", "123456", "123456789", "1141205４"])
def test_only_the_number_may_be_wrong(number):
    wrong = [WRONG[0], number, *WRONG[2:]]
    good = [WRONG[0], "11412054", *WRONG[2:]]
    assert D.parse_page("北投區", html([good, wrong])) == [good, wrong]
    for other in (["北投區", number, "516次審議會", *WRONG[3:]], ["北投區", number, "", *WRONG[3:]], wrong[:5], ["大安區", *wrong[1:]]):
        with pytest.raises(D.ReadingError):
            D.parse_page("北投區", html([good, other]))


def test_many_wrong_numbers_are_a_changed_page():
    rows = [[WRONG[0], f"517-{i}", *WRONG[2:]] for i in range(4)]
    good = [WRONG[0], "11412054", *WRONG[2:]]
    assert len(D.parse_page("北投區", html([good, *rows[:3]]))) == 4
    with pytest.raises(D.ReadingError, match="4 rows.*517-0"):
        D.parse_page("北投區", html([good, *rows]))
    with pytest.raises(D.ReadingError):                                      # a page needs a case row
        D.parse_page("北投區", html(rows[:3]))


@pytest.mark.parametrize("damage", [
    [], "517-1", {"北投區": "517-1"}, {"北投區": [WRONG[:5]]}, {"大安區": [WRONG]}, {"某區": [WRONG]},
    {"北投區": [[WRONG[0], "11412054", *WRONG[2:]]]}, {"北投區": [WRONG] * 4}])
def test_a_kept_reading_with_damaged_rows_apart_is_refused(damage):
    bad = {**reading(), "set_aside": damage}
    with pytest.raises(D.ReadingError):
        D.rows_of(bad, PROJECTS)


# ── the dataset ──────────────────────────────────────────────────────────────

def test_every_application_is_an_entry_and_labels_are_counted():
    data = dataset()
    ids = [e["application_id"] for e in data["applications"]]
    assert len(ids) == len(set(ids)) == sum(map(len, PAGES.values())) - 1
    assert data["counts"]["meeting_labels_left_out"] == 1
    assert not [e for e in data["applications"] if "審議會" in e["case_name"]]
    ended = entry(data, "10105031")
    assert not ended["under_review"] and ended["status"].endswith("實施者自行撤回")
    e = entry(data, "11505026")
    assert e["applicant"] == "德運建設股份有限公司 嗎" and e["under_review"]
    assert entry(data, "11511010")["place"] == next(r[3] for r in PAGES["內湖區"] if r[1] == "11511010") != ""


# ── what the city printed (openspec pending-count-chain) ─────────────────────

def counts(pages=PAGES, lose=0):
    kept = reading(pages)
    rows = D.rows_of(kept, PROJECTS)
    return D.build(rows[lose:], PROJECTS, I.replay([]), observed_at=SEEN, source={}, printed=D.printed_rows(kept))["counts"]


def gap(c) -> int:
    """How many rows have no place."""
    return c["rows_printed"] - c["rows_set_aside"] - c["meeting_labels_left_out"] - c["rows_repeated"] - c["applications"]


def _with(district, *rows):
    return {**PAGES, district: [*PAGES[district], *rows]}


def test_each_printed_row_has_its_place():
    c, total = counts(), sum(map(len, PAGES.values()))
    assert (c["rows_printed"], c["rows_set_aside"], c["rows_repeated"], gap(c)) == (total, 0, 0, 0)
    again = PAGES["北投區"][0]
    c = counts(_with("北投區", WRONG, again))
    assert (c["rows_printed"], c["rows_set_aside"], c["rows_repeated"], gap(c)) == (total + 2, 1, 1, 0)


def test_two_names_under_one_number_and_a_repeated_meeting_name_are_repeated_rows():
    """`meeting_labels_left_out` counts a meeting once, so its second row must stand with the repeated ones."""
    label = PAGES["大安區"][-1]
    assert "審議會" in label[2]
    c = counts(_with("大安區", label))
    assert (c["meeting_labels_left_out"], c["rows_repeated"], gap(c)) == (1, 1, 0)
    first = PAGES["內湖區"][0]
    c = counts(_with("內湖區", [*first[:2], "擬訂臺北市內湖區乙段9地號等3筆土地都市更新事業計畫案", *first[3:]]))
    assert (c["rows_repeated"], gap(c)) == (1, 0)


def test_a_lost_row_shows():
    """No count is the remainder of the others, or a lost row would read as a repeated one."""
    assert gap(counts(lose=1)) == 1


def test_a_dataset_made_without_the_reading_states_no_printed_rows():
    assert "rows_printed" not in dataset()["counts"] and "rows_set_aside" not in dataset()["counts"]


def test_the_date_comes_from_the_same_case_or_stays_empty():
    data = dataset()
    held, other = entry(data, "11510016", "大安區"), entry(data, "11510016", "信義區")
    assert held["application_date"] == "2026-10-12" and "no_application_date" not in held["flags"]
    assert other["application_date"] == "" and "no_application_date" in other["flags"]
    assert "conflicting_case_id" in held["flags"] and "conflicting_case_id" in other["flags"]


def test_a_pending_unit_has_members_and_no_identity():
    data = dataset()
    ids = [entry(data, c)["application_id"] for c in ("10105030", "10105031", "11509013")]
    (u,) = [u for u in data["pending_units"] if ids[0] in u["members"]]
    assert u["members"] == ids and u["name"] == "大同區雙連段一小段3地號等44筆" and u["under_review"]
    assert set(u) == {"name", "members", "under_review", "applicant_changes", "for_a_person"}
    assert u["applicant_changes"] == [{"from": "大陸建設股份有限公司", "to": "皇翔建設股份有限公司"}]
    pending = {e["application_id"] for e in data["applications"] if e["placement"]["action"] == "pending"}
    grouped = [i for u in data["pending_units"] for i in u["members"]]
    assert sorted(grouped) == sorted(pending)
    assert all(not e["project_uid"] for e in data["applications"] if e["application_id"] in pending)


def test_the_possible_pairs_show_both_places():
    pairs = dataset()["possible_same_unit"]
    (p,) = [p for p in pairs if "青年段一小段136地號" in p["earlier"]["name"]]
    assert "136-3" in p["later"]["name"] and p["earlier"]["place"] and p["later"]["place"]


def test_the_ledger_decides_before_the_rule():
    data = dataset([unit_with(RENAI5, member("11510016", "大安區"))])
    e = entry(data, "11510016", "大安區")
    assert (e["placement"]["action"], e["placement"]["reason"]) == ("unit", "identity ledger")
    assert (e["project_uid"], e["placement"]["project_id"]) == (U, RENAI5) and "rule_disagrees" not in e["placement"]
    assert entry(data, "11510016", "信義區")["placement"]["action"] == "pending"
    # a project with a uid gives it to the applications that the rule places there
    assert entry(dataset(), "11510016", "大安區")["project_uid"] == ""


def test_a_disagreement_of_the_ledger_and_the_name_is_shown():
    e = entry(dataset([unit_with(RENAI5, member("11511010", "內湖區"))]), "11511010")
    assert e["placement"]["project_id"] == RENAI5 and e["placement"]["rule_disagrees"] == "內湖區-文德段二小段-232地號等4筆"


def test_a_pending_application_that_the_ledger_holds_stays_pending():
    """Its uid stands on no project, so it cannot say where the application belongs (uid-for-pending-units, O13). Until 2026-12-29 the
    action was `unit` with an empty project, and the page showed each application of the unit as a row of its own."""
    data = dataset([I.Entry("assign", U, (member("11510012", "信義區"),), new_unit=True, evidence="manual", why="w", by="b")])
    e = entry(data, "11510012")
    assert (e["placement"]["action"], e["placement"]["project_id"], e["project_uid"]) == ("pending", "", U)
    assert [u["project_uid"] for u in data["pending_units"] if e["application_id"] in u["members"]] == [U]


# ── the command ──────────────────────────────────────────────────────────────

URLS = {d: f"https://uro.gov.taipei/cp.aspx?n=E06DCE2A43AF2B4F&s={i:016X}" for i, d in enumerate(N.DISTRICTS, 1)}


class City:
    """The 12 pages. The entry page is that of 北投區, as on 2026-12-24."""

    def __init__(self, pages=PAGES, broken=""):
        links = "".join(f'<a href="{u.replace("&", "&amp;")}">{d}</a>' for d, u in URLS.items())
        self.pages = {URLS[d]: html(rows, links=links, end="" if d == broken else "</table></body></html>") for d, rows in pages.items()}
        self.pages[N.DISTRICT_PAGE] = self.pages[URLS["北投區"]]
        self.asked = []

    def __call__(self, url):
        self.asked.append(url)
        return self.pages[url]


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(CLI, "PAUSE", 0)
    payload = tmp_path / "data" / "projects.json"
    payload.parent.mkdir()
    payload.write_text(json.dumps({"published_date": "2026-12-17", "projects": PROJECTS}, ensure_ascii=False), encoding="utf-8")
    ledger = tmp_path / "ledger" / "identities.jsonl"

    def go(*args, fetch=None):
        code = CLI.main(["--payload", str(payload), "--ledger", str(ledger), "--out", str(tmp_path / "pending"), *args], fetch=fetch)
        return code, capsys.readouterr()

    go.out, go.ledger, go.root, go.payload = tmp_path / "pending", ledger, tmp_path, payload
    return go


def _files(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_read_then_build(run):
    city = City()
    code, out = run("read", fetch=city)
    assert code == 0, out.err
    assert len(city.asked) == len(set(city.asked)) == 12 and URLS["北投區"] not in city.asked
    code, out = run("build")
    assert code == 0, out.err
    data = json.loads((run.out / CLI.DATASET).read_text(encoding="utf-8"))
    source = data["source"]
    assert data["counts"]["applications"] == sum(map(len, PAGES.values())) - 1 and "meeting labels left out" in out.out
    assert data["counts"]["rows_printed"] == sum(map(len, PAGES.values())) and gap(data["counts"]) == 0
    assert source["gazette"] == "2026-12-17" and len(source["payload_sha256"]) == 64 and source["identity_entries"] == 0
    assert source["payload_commit"] == ""       # the temporary payload is in no commit
    assert set(_files(run.root)) == {str(Path(*p)) for p in (("data", "projects.json"), ("pending", CLI.DATASET),
                                     ("pending", "readings", source["reading"]))}


@pytest.mark.parametrize("broken", ["北投區", "文山區"])
def test_a_cut_page_writes_nothing(run, broken):
    code, out = run("read", fetch=City(broken=broken))
    assert code == 1 and broken in out.err
    assert set(_files(run.root)) == {str(Path("data", "projects.json"))}


def test_a_city_that_stalls_writes_nothing(run):
    def stall(_url):
        raise OSError("timed out")
    assert run("read", fetch=stall)[0] == 1
    assert not list(run.out.rglob("*.json"))


def test_a_refused_build_keeps_the_old_dataset(run):
    run("read", fetch=City())
    assert run("build")[0] == 0
    before = (run.out / CLI.DATASET).read_bytes()
    (kept,) = (run.out / "readings").glob("*.json")
    bad = reading()
    _short_page(bad)
    kept.write_text(json.dumps(bad), encoding="utf-8")
    code, out = run("build")
    assert code == 1 and "大安區" in out.err
    assert (run.out / CLI.DATASET).read_bytes() == before
    kept.write_text('{"cut', encoding="utf-8")
    assert run("build")[0] == 1 and (run.out / CLI.DATASET).read_bytes() == before


def test_a_build_without_a_reading_is_refused(run):
    code, out = run("build")
    assert code == 1 and "run read first" in out.err


def test_a_ledger_line_that_cannot_be_read_stops_the_build(run):
    run("read", fetch=City())
    run.ledger.parent.mkdir()
    run.ledger.write_text("{cut\n", encoding="utf-8")
    assert run("build")[0] == 1 and not (run.out / CLI.DATASET).exists()


def test_a_second_run_is_refused(run):
    with CLI.SingleWriterLock(run.out):
        assert run("read", fetch=City())[0] == CLI.EXIT_LOCK_HELD
        assert run("build")[0] == CLI.EXIT_LOCK_HELD
    assert not list(run.out.rglob("*.json"))


def test_the_build_names_a_corrected_number(run):
    IdentityLedger(run.ledger).append([unit_with(DUNHUA, member("11509011", "松山區"))])
    before = run.ledger.read_bytes()
    pages = copy.deepcopy(PAGES)
    for r in pages["松山區"]:
        if r[1] == "11509011":
            r[1] = "11510011"
    run("read", fetch=City(pages))
    code, out = run("build")
    assert code == 0, out.err
    assert "the exact name now stands under 11510011 in 松山區, which has no uid" in out.out and "大同段一小段393" in out.out
    assert run.ledger.read_bytes() == before


def test_the_commit_of_the_payload_is_empty_after_a_change(tmp_path):
    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=tmp_path, check=True, capture_output=True)
    f = tmp_path / "projects.json"
    f.write_text("{}\n", encoding="utf-8", newline="\n")
    assert CLI.payload_commit(f) == ""
    git("init", "-q")
    assert CLI.payload_commit(f) == ""
    git("add", ".")
    git("commit", "-qm", "x")
    assert len(CLI.payload_commit(f)) == 40
    f.write_text("{ }\n", encoding="utf-8", newline="\n")
    assert CLI.payload_commit(f) == ""


def test_the_tree_is_ignored_and_no_other_writer_knows_it():
    assert "/pending/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    from urtpe import cycle
    assert not [p for p in cycle.OWNED_PATHS if p.startswith("pending")]
