"""The about page's published contracts.

`viewer/about.html` answers, in one place, the four questions a policy reader
arriving from PUMA.taipei has and the site's other pages do not answer: under
what license the content may be reused, where the data comes from and how it
was processed, how far the numbers can be trusted, and how to reach the
maintainer.

It replaces the viewer header's 歷次公報差異 link, so it also carries the
reachability contract that link used to hold: the release-diff report is
reachable from the site, by a relative path, in the markup rather than added
by script.

These read the committed file rather than a generator, because the page is
hand-written like the headers are — the contract is about what is published,
not about how it is produced.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
ABOUT = ROOT / "viewer" / "about.html"
VIEWER_INDEX = ROOT / "viewer" / "index.html"
DASHBOARD = ROOT / "viewer" / "dashboard.html"
DEPLOY = ROOT / "viewer" / "deploy.json"
RELEASE_DIFF = ROOT / "docs" / "release-diff.html"
COVERAGE_REPORT = ROOT / "docs" / "coverage-report.html"
APP_CSS = ROOT / "viewer" / "app.css"
DASHBOARD_CSS = ROOT / "viewer" / "dashboard.css"


@pytest.fixture(scope="module")
def about() -> str:
    if not ABOUT.exists():
        pytest.fail("viewer/about.html does not exist — the about page was "
                    "not written")
    return ABOUT.read_text(encoding="utf-8")


# --- the page exists and is zh_TW --------------------------------------------

def test_the_page_declares_traditional_chinese(about):
    m = re.search(r'<html[^>]*lang="([^"]+)"', about)
    assert m, "the page declares no language"
    assert m.group(1) == "zh-Hant", (
        "the about page is for zh_TW readers; got lang=%r" % m.group(1))


def test_the_page_has_a_title(about):
    m = re.search(r"<title>([^<]+)</title>", about)
    assert m and m.group(1).strip(), "the page carries no title"


# --- the license -------------------------------------------------------------

def test_the_license_is_stated_for_the_site_s_own_content(about):
    """CC BY 4.0, scoped to 本站. A license line that read as covering the
    government's data would be a claim this site cannot make."""
    assert "CC BY 4.0" in about or "CC0" not in about and "CC BY 4.0" in about, (
        "the page does not state CC BY 4.0")
    m = re.search(r"[^。\n]*CC BY 4\.0[^。\n]*。", about)
    assert m, "the license is not stated in a full sentence"
    sentence = m.group(0)
    assert "本站" in sentence, (
        "the license sentence is not scoped to the site's own content: %r"
        % sentence)


def test_the_upstream_data_is_covered_by_its_own_terms(about):
    """A separate line: the gazette and both portals follow their own terms.
    It must not sit inside the CC BY 4.0 sentence."""
    m = re.search(r"[^。\n]*(政府資料|公報|機關)[^。\n]*(授權|條款|規定|開放)[^。\n]*。", about)
    assert m, ("no line defers the upstream government data to its own terms; "
               "a reader could read the CC BY 4.0 line as covering it")
    lic = re.search(r"[^。\n]*CC BY 4\.0[^。\n]*。", about)
    assert lic and m.group(0) != lic.group(0), (
        "the upstream-terms line and the license line are the same sentence")


# --- the data sources and the processing -------------------------------------

def test_the_four_data_sources_are_named(about):
    """The district pages are the fourth one since applications-publication: they name the applications."""
    sources = re.search(r'<section id="sources">.*?</ul>', about, re.S).group(0)
    items = re.findall(r"<li>(.*?)</li>", sources, re.S)
    assert len(items) == 4, items
    for text, what in (("核定案件一覽表", "the gazette"), ("<code>gis.uro.taipei</code>", "the Taipei platform"),
                       ("<code>uro.gov.taipei</code>", "the district pages"), ("<code>twur.nlma.gov.tw</code>", "the national portal")):
        assert sum(text in item for item in items) == 1, what + " is not named as a source"
    (gazette,) = [i for i in items if "核定案件一覽表" in i]
    assert "臺北市都市更新處發布" in gazette, "the publisher of the gazette has another name: %s" % gazette
    (pages,) = [i for i in items if "<code>uro.gov.taipei</code>" in i]
    assert "申請" in pages and "每日" in pages, "the item does not say what the district pages give and how often"


def test_the_terms_of_the_district_pages_are_those_of_the_city(about):
    line = re.search(r'<p class="muted">(政府上游資料.*?)</p>', about, re.S).group(1)
    assert all(w in line for w in ("核定表 PDF", "更新審議辦理情形", "都市更新入口網")), line


def test_the_etl_abstract_states_the_flow(about):
    """Concise: from PDF to the per-project history graph the pages render,
    with the merge of repeat approvals named — the one step a reader cannot
    guess from looking at the gazette."""
    assert "歷史" in about or "歷程" in about, (
        "the abstract does not say what the pages render (the history graph)")
    assert re.search(r"(合併|整合|相似)", about), (
        "the abstract does not say how repeat approvals become one project")


# --- the corpus's scope (about-page-scope) -----------------------------------

def _scope_sentence(html: str) -> str:
    """The 資料範圍 paragraph, tags stripped. The paragraph pairs the
    approved cases with the applications, so a naive
    核定.*報核 regex would also hit the flow paragraph; anchor on the
    paragraph's own label instead."""
    m = re.search(r"資料範圍[^<]*(?:<[^>]+>[^<]*)*?(。)", html)
    if not m:
        return ""
    start = html.find("資料範圍")
    end = html.find("</p>", start)
    return re.sub(r"<[^>]+>", "", html[start:end])


def test_the_scope_statement_names_both_populations():
    """A reader who opens the national statistics table sees 433 報核中 and
    compares. The projects and the figures count approved cases only; the
    applications are shown beside them, from another source, and are never
    counted as approvals. The operator chose this sentence (O-D15)."""
    html = ABOUT.read_text(encoding="utf-8")
    sentence = _scope_sentence(html)
    assert sentence, "the page carries no 資料範圍 paragraph"
    assert re.search(r"只(收|納)|僅(收|納|限)|只.*已核定", sentence), (
        "the scope paragraph does not say the corpus is approved-only: %r"
        % sentence)
    assert re.search(r"報核中|審查中|審議中", sentence), (
        "the scope paragraph does not name the in-review pool: %r" % sentence)
    assert ("核定單元與統計只收已核定的案件。申請中的案件取自更新審議辦理情形，"
            "每日更新，另以虛線標示，不計入核定。") in sentence, (
        "the scope paragraph does not carry the operator's sentence: %r" % sentence)
    assert "不在其中" not in sentence and "不是缺漏" not in sentence, (
        "the applications are on the site now: %r" % sentence)


def test_the_gazette_rhythm_is_said_of_the_approvals_only():
    """The page now shows two populations: one moves with each gazette, one each day."""
    sentence = _scope_sentence(ABOUT.read_text(encoding="utf-8"))
    (rhythm,) = [s for s in sentence.split("。") if "隨每期核定表更新" in s]
    assert "核定單元" in rhythm and "核定" in rhythm, rhythm


def test_the_scope_statement_links_both_official_statistics_pages():
    """The two figures a reader could compare against, each linked to the
    page it is read from. A number without its source is a rumour."""
    html = ABOUT.read_text(encoding="utf-8")
    links = re.findall(r'href="(https://uro\.gov\.taipei/[^"]+)"', html)
    assert links, "the city's 推動成果 statistics page is not linked"
    assert any("B649EEAA7A7E35DB" in l for l in links), (
        "the city's statistics page (News_Content.aspx) is not linked")
    national = re.findall(r'href="(https://twur\.nlma\.gov\.tw/[^"]+)"', html)
    assert any("statistics/view/7" in l for l in national), (
        "the national statistics table (view/7) is not linked")


def test_the_scope_statement_dates_each_official_figure():
    """The official pages move. The city's 報核/核定 totals and the national
    報核中 count must each carry the snapshot they name, or a reader reads a
    moving target as a contradiction."""
    html = ABOUT.read_text(encoding="utf-8")
    text = re.sub(r"<[^>]+>", "", html)
    assert re.search(r"1,?480", text), "the city's 1,480 報核 figure is absent"
    assert re.search(r"630", text), "the city's 630 核定實施 figure is absent"
    assert re.search(r"433", text), "the national 報核中 figure is absent"
    assert re.search(r"統計至\s*2026/09/30", text), (
        "the national figure carries no snapshot date")


def test_the_scope_statement_does_not_hand_copy_the_sites_own_count():
    """The site's count moves with every gazette. The scope paragraph names
    the corpus's rule and the official pools' snapshots; the site's own
    moving figures stay where the pages compute them (the meta line, the
    dashboard), so this paragraph cannot go stale against the payload."""
    html = ABOUT.read_text(encoding="utf-8")
    sentence = _scope_sentence(html)
    assert sentence, "the scope paragraph is missing"
    assert not re.search(r"680|1,?444", sentence), (
        "the scope paragraph hand-copies the site's own count, which moves "
        "with the next gazette: %r" % sentence)


def test_the_truncated_record_rule_is_stated(about):
    """The rule that keeps a short gazette from reading as a complete one:
    excluded and named, never repaired by inference."""
    m = re.search(r"[^。\n]*(截斷|排除)[^。\n]*。", about)
    assert m, "the page does not state what happens to truncated records"
    sentence = m.group(0)
    assert ("具名" in sentence or "列出" in sentence or "標示" in sentence
            or "排除" in sentence), (
        "the truncation sentence does not say the records are excluded and "
        "named: %r" % sentence)
    # Repair may be mentioned only to be negated (不以推測補值). An
    # affirmative repair word outside a 不/非/無 scope means the page
    # promises what the pipeline refuses to do.
    negated = re.search(r"(不|非|無|絕)[^。，]{0,6}(推測|推估|補值|修復)", sentence)
    affirmative = [m for m in re.finditer(r"(推測|推估|補值|修復)", sentence)
                   if not negated or m.start() > negated.end()]
    assert negated and not affirmative, (
        "the truncation sentence must negate repair, not promise it: %r"
        % sentence)


def test_the_full_etl_writeup_is_linked(about):
    m = re.search(r'<a[^>]+href="(\.\./docs/etl_process\.html[^"]*)"', about)
    assert m, "the full ETL write-up (docs/etl_process.html) is not linked"
    assert (ABOUT.parent / m.group(1)).resolve() == (
        ROOT / "docs" / "etl_process.html").resolve()


# --- the two reports and the policy tie-in -----------------------------------

def test_the_release_diff_report_is_linked(about):
    m = re.search(r'<a[^>]+href="([^"]+)"[^>]*>([^<]*)</a>', about)
    links = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>([^<]*)</a>', about)
    report_links = [(h, t) for h, t in links
                    if h == "../docs/release-diff.html"]
    assert report_links, (
        "the about page carries no link to the release-diff report; "
        "it links %r" % (links,))
    assert report_links[0][1] == "歷次公報差異", (
        "the release-diff link's label is not the one a reader would look "
        "for: %r" % (report_links[0][1],))
    assert (ABOUT.parent / report_links[0][0]).resolve() == RELEASE_DIFF.resolve()


def test_the_coverage_report_is_linked(about):
    """The coverage report was unreachable from the site before the about
    page — the point of this page is that it no longer is."""
    links = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>([^<]*)</a>', about)
    cov = [(h, t) for h, t in links if h == "../docs/coverage-report.html"]
    assert cov, (
        "the about page carries no link to the coverage report; it links %r"
        % (links,))
    assert cov[0][1] == "資料覆蓋度報告"
    assert (ABOUT.parent / cov[0][0]).resolve() == COVERAGE_REPORT.resolve()


def test_each_report_has_a_one_sentence_abstract(about):
    """A reader must be able to decide whether to open the report. A bare
    link name does not do that; a section does not survive into tests."""
    text = re.sub(r"<[^>]+>", "", about)
    for label, marker in [
        ("release-diff", "公報"),
        ("coverage", "覆蓋"),
    ]:
        assert marker in text, "the %s abstract is missing" % label
    # the two abstracts name what each report establishes
    assert re.search(r"(總數|件數|專案數).{0,40}(不同|差異|變化)", text), (
        "the release-diff abstract does not say what the report establishes")
    assert re.search(r"(完整|不重複|覆蓋).{0,60}(證明|檢查|驗證)", text), (
        "the coverage abstract does not say what the report establishes")


def test_the_puma_policy_pages_are_linked(about):
    """The dashboard supports these two pages; the about page says so and
    links them, so a policy reader can see the connection both ways."""
    links = re.findall(r'<a[^>]+href="(https://puma\.taipei/[^"]+)"', about)
    assert links, "no PUMA policy page is linked"
    assert any(" policies" in l or "%E6%94%BF%E7%AD%96" in l for l in links), (
        "the PUMA links do not point at policy pages: %r" % links)
    assert any("pillar=h" in l for l in links), (
        "the housing policy page (pillar=h) is not linked")


def test_the_contact_is_the_threads_address(about):
    m = re.search(r'<a[^>]+href="(https://www\.threads\.com/[^"]+)"', about)
    assert m, "no contact link"
    assert m.group(1) == "https://www.threads.com/@twhappypig", (
        "the contact is not the maintainer's Threads address: %r"
        % m.group(1))


# --- self-contained ----------------------------------------------------------

def test_the_page_makes_no_request_to_render(about):
    """No script, no stylesheet from another file, no image. The page renders
    from `file://` with the network off; its palette is inline. A request the
    page issues on its own would fail from file:// or hang the render."""
    assert "<script" not in about, "the page carries a script tag"
    in_src = re.findall(r'src="(https?://[^"]+)"', about)
    assert in_src == [], "the page loads %s from another origin" % in_src
    assert not re.search(r'<link[^>]+href="https?://', about), (
        "the page pulls a stylesheet from another origin")
    assert not re.search(r'<link[^>]+href="(?!https?:)[^"]+\.css', about), (
        "the page pulls a stylesheet file; its palette must be inline")
    assert not re.search(r'@import\s+url\(', about)


def test_the_page_uses_the_cream_design_system(about):
    """One design system across every published page: the cream palette the
    dashboard and the viewer share. The docs pages' slate palette (—ink:
    #0f172a, hairline #cbd5e1) would make the reports read as a different
    site, and a dark-mode block would make them the only dark pages on it."""
    assert "#fff8f4" in about, "the cream ground token is absent"
    assert "#211d1d" in about, "the cream ink token is absent"
    assert "#f3d9bf" in about, "the cream hairline token is absent"
    assert "#ad4d2a" in about, "the cream accent token is absent"
    assert "#0f172a" not in about and "#cbd5e1" not in about, (
        "the page still carries the docs pages' slate palette")
    assert "prefers-color-scheme" not in about, (
        "the page carries a dark-mode block; the cream system is light-only")


def test_the_three_doc_pages_use_the_cream_design_system():
    """The generators emit the palette, so the pin reads the emitted files:
    cream tokens in, slate and the dark block out. The domain-model page is
    hand-written; the same pin covers it once it joins the system."""
    for path in ("docs/etl_process.html", "docs/release-diff.html",
                 "docs/coverage-report.html", "docs/domain-model.html"):
        html = (ROOT / path).read_text(encoding="utf-8")
        assert "#fff8f4" in html, "%s lacks the cream ground token" % path
        assert "#0f172a" not in html, (
            "%s still carries the slate ink token" % path)
        assert "prefers-color-scheme" not in html, (
            "%s still carries a dark-mode block" % path)


# --- one 關於 control across the site's headers -------------------------------

def test_the_site_headers_share_one_about_chip():
    """The mockup rule (2026-11-12): every published page closes its header
    with the same 關於 chip — the navlink style the viewer and the dashboard
    already wear — as the header's last element, at the right edge. The doc
    pages' floated text link and the ETL page's inline-styled link inside the
    subtitle predate it and read as a different control on every page."""
    cases = {
        "viewer/index.html": APP_CSS,
        "viewer/dashboard.html": DASHBOARD_CSS,
        "docs/release-diff.html": None,
        "docs/coverage-report.html": None,
        "docs/etl_process.html": None,
    }
    for path, css_path in cases.items():
        html = (ROOT / path).read_text(encoding="utf-8")
        header = re.search(r"<header>(.*?)</header>", html, re.S)
        assert header, "%s carries no header" % path
        body = header.group(1)
        m = re.search(
            r'<a class="navlink"[^>]*href="[^"]*about\.html"[^>]*>關於</a>', body)
        assert m, (
            "%s's 關於 link is not the navlink chip the other pages wear" % path)
        tail = body[m.end():].strip()
        assert tail in ("", "</div>"), (
            "%s carries markup after the 關於 chip: %r" % (path, tail))
        css = css_path.read_text(encoding="utf-8") if css_path else html
        assert ".navlink{" in css or ".navlink {" in css, (
            "%s renders the chip but defines .navlink nowhere" % path)
        assert "border-radius: 8px" in css or "border-radius:8px" in css, (
            "%s's chip rule lacks the 8px radius" % path)


# --- the hand-written doc pages are bilingual (docs-bilingual) ----------------

BILINGUAL_DOCS = ("docs/etl_process.html", "docs/domain-model.html")


def test_the_hand_written_doc_pages_default_to_zh_tw():
    """The site's readers are zh_TW policy readers; the two hand-written doc
    pages opened English or English-default, a different language from every
    page that linked the reader there. Both now open zh_TW: the document
    element declares zh-Hant, and the CSS pair hides the other rendering."""
    for path in BILINGUAL_DOCS:
        html = (ROOT / path).read_text(encoding="utf-8")
        assert re.search(r'<html lang="zh-Hant"[^>]*>', html), (
            "%s does not declare lang=zh-Hant on the document element" % path)
        css = html.replace(" ", "")
        assert "html:not(.zh) .zh{display:none}".replace(" ", "") in css, (
            "%s's CSS does not hide the zh rendering when English is selected" % path)
        assert "html.zh .en{display:none}".replace(" ", "") in css, (
            "%s's CSS does not hide the English rendering in zh_TW mode" % path)


def test_the_language_switch_sits_beside_the_about_chip():
    """The mockup rule: the switch packs against the 關於 chip at the header's
    right edge, not centre-aligned between the title and the chip. The chip
    stays the header's last link."""
    for path in BILINGUAL_DOCS:
        html = (ROOT / path).read_text(encoding="utf-8")
        header = re.search(r"<header>(.*?)</header>", html, re.S).group(1)
        switch = re.search(r'class="switch"', header)
        assert switch, "%s carries no language switch" % path
        between = header[switch.end():]
        m = re.search(r'<a class="navlink"[^>]*href="[^"]*about\.html"', between)
        assert m, (
            "%s's 關於 chip does not follow the language switch" % path)
        prefix = between[:m.start()].strip()
        assert "<a" not in prefix and "<label" not in prefix, (
            "%s carries markup between the switch and the 關於 chip: %r"
            % (path, prefix))
        after = between[m.end():].strip()
        assert "<a" not in after, (
            "%s's 關於 chip is not the header's last link" % path)


def test_the_domain_model_page_ships_both_renderings_in_one_dom():
    """The browser pass (docs-bilingual task 3.2) caught the domain model still
    wearing its pre-change anatomy: English prose bare in the DOM — the h1, the
    five h2s, the layer h4s, the leads — so `html.zh .en{display:none}` had
    nothing to hide and a fresh visit showed both renderings at once. Pairing
    like the ETL page is the fix. The en==zh pin does not transfer: this page
    also carries name+gloss anatomy (a technical name verbatim plus a zh-only
    gloss), so zh legitimately exceeds en."""
    html = (ROOT / "docs/domain-model.html").read_text(encoding="utf-8")
    en = len(re.findall(r'<span class="en">', html))
    zh = len(re.findall(r'<span class="zh">', html))
    assert en >= 40 and zh >= 40, (
        "the domain-model page carries %d en / %d zh span pairs — its English "
        "prose is still bare text the CSS pair cannot hide" % (en, zh))
    assert zh >= en, (
        "the domain-model page has more en than zh spans: %d en vs %d zh — an "
        "English passage lost its zh partner" % (en, zh))
    # A span nested inside a span of the other language renders in neither
    # mode: the outer rule hides the inner one with it. The browser pass
    # caught one h3 lost this way.
    for outer in ("en", "zh"):
        nested = re.findall(
            r'<span class="%s">(?:(?!</span>).)*?<span class="%s">'
            % (outer, "zh" if outer == "en" else "en"), html, re.S)
        assert not nested, (
            "the domain-model page nests a %s span inside a %s span — it "
            "renders in neither mode" % ("zh" if outer == "en" else "en", outer))


def test_the_domain_model_page_has_no_bare_english_prose():
    """The pin that names the defect the browser pass caught: every English
    prose passage sits in a `.en` span, so the zh default hides it. Technical
    names stay verbatim by spec — code elements and one-word names are
    exempt — so the scan flags only runs of three or more Latin words outside
    an `.en` span. It caught two while being written: `is a coordinate`
    classed as zh, and `= land core slug` bare."""
    html = (ROOT / "docs/domain-model.html").read_text(encoding="utf-8")
    body = html.split("</head>")[1]
    body = re.sub(r"<script.*?</script>", "", body, flags=re.S)
    body = re.sub(r'<span class="en">.*?</span>', "", body, flags=re.S)
    body = re.sub(r"<code>.*?</code>", "", body, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", body)
    bare = re.findall(r"(?:[A-Za-z][A-Za-z'’\-]*\s+){2,}[A-Za-z][A-Za-z'’\-]*", text)
    assert not bare, (
        "the domain-model page carries English prose outside .en spans — it "
        "shows in both renderings: %r" % bare[:10])


def test_the_domain_model_switch_starts_unchecked():
    """The switch label names what checking it does (English), so over a
    zh_TW default it must ship unchecked — the browser pass caught it
    pre-checked, first click a no-op."""
    html = (ROOT / "docs/domain-model.html").read_text(encoding="utf-8")
    m = re.search(r'<label class="switch"><input type="checkbox" id="lang"'
                  r'(?P<attrs>[^>]*)>', html)
    assert m, "the domain-model page carries no language switch"
    assert "checked" not in m.group("attrs"), (
        "the domain-model switch ships checked; the label says English but "
        "the page shows zh_TW, and the first click does nothing")


def test_the_etl_page_ships_both_renderings_in_one_dom():
    """Pairing-based, like the domain model: one DOM, two renderings, the
    toggle a two-line class flip. If the en/zh span counts diverge, a passage
    lost its pair and one language shows a hole."""
    html = (ROOT / "docs/etl_process.html").read_text(encoding="utf-8")
    en = len(re.findall(r'<span class="en">', html))
    zh = len(re.findall(r'<span class="zh">', html))
    assert en >= 40 and zh >= 40, (
        "the ETL page carries %d en / %d zh span pairs — too few to be the "
        "bilingual page the change asks for" % (en, zh))
    assert en == zh, (
        "the ETL page's en/zh span counts diverge: %d en vs %d zh — a passage "
        "lost its pair" % (en, zh))


# --- the doc pages' back links (about-page-links) -----------------------------

def test_the_three_doc_pages_link_back_to_the_about_page():
    """A reader who lands on a report from a search result has no route to
    the license, the sources or the contact unless the page itself carries
    the 關於 link. The link sits at the header's right edge."""
    for path in ("docs/etl_process.html", "docs/release-diff.html",
                 "docs/coverage-report.html", "docs/domain-model.html"):
        html = (ROOT / path).read_text(encoding="utf-8")
        header = re.search(r"<header>(.*?)</header>", html, re.S)
        assert header, "%s carries no header" % path
        links = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>([^<]*)</a>',
                           header.group(1))
        about_links = [(h, t) for h, t in links
                       if h == "../viewer/about.html"]
        assert about_links, (
            "%s carries no 關於 back link; its header links %r"
            % (path, links))
        assert about_links[-1][1] == "關於", (
            "%s's back link is not labelled 關於" % path)
        # rightmost: the 關於 link is the last <a> in the header
        anchors = re.findall(r"<a\b", header.group(1))
        last = re.search(r'<a[^>]*href="\.\./viewer/about\.html"', header.group(1))
        assert last, "%s's 關於 link is not in the header" % path
        after = header.group(1)[last.end():]
        assert "<a" not in after, (
            "%s's 關於 link is not the header's rightmost link" % path)


def test_header_order_puts_about_last():
    """One rule across the site's headers: 關於 is the rightmost site link;
    政策儀表板 and 專案歷史圖 sit to its left in their current positions."""
    cases = {
        "viewer/index.html": (["dashboard.html"], "about.html"),
        "viewer/dashboard.html": (["index.html"], "about.html"),
    }
    for path, (before_targets, about_target) in cases.items():
        html = (ROOT / path).read_text(encoding="utf-8")
        links = re.findall(r'<a class="navlink"[^>]*href="([^"]+)"[^>]*>', html)
        assert links, "%s carries no navlinks" % path
        assert links[-1] == about_target, (
            "%s's 關於 link is not the rightmost navlink: %r" % (path, links))
        for target in before_targets:
            assert target in links[:-1], (
                "%s's %s link is not to the left of 關於" % (path, target))


def test_every_local_link_resolves(about):
    """A relative link that does not resolve on disk is the 404 the viewer
    cannot see: the page renders and the link is dead."""
    for href in re.findall(r'href="([^"]+)"', about):
        if href.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = (ABOUT.parent / href.split("#")[0]).resolve()
        assert target.exists(), "the about page links to a missing file: %s" % href


# --- the reachability chain ---------------------------------------------------

def test_the_viewer_header_links_to_the_about_page(about):
    """In the markup, not added by script: a reader who lands on a payload
    that fails to load can still reach the about page."""
    html = VIEWER_INDEX.read_text(encoding="utf-8")
    links = re.findall(r'<a class="navlink" href="([^"]+)">([^<]*)</a>', html)
    about_links = [(h, t) for h, t in links if h == "about.html"]
    assert about_links, (
        "the viewer's header carries no 關於 link; it carries %r" % (links,))
    assert about_links[0][1] == "關於"
    assert (VIEWER_INDEX.parent / about_links[0][0]).resolve() == ABOUT.resolve()


def test_the_viewer_header_no_longer_links_the_report():
    """The replacement is deliberate: the report is reachable from the about
    page, and the header link that named one report in pipeline jargon is
    gone."""
    html = VIEWER_INDEX.read_text(encoding="utf-8")
    links = re.findall(r'<a class="navlink" href="([^"]+)">([^<]*)</a>', html)
    targets = [h for h, _ in links]
    assert "../docs/release-diff.html" not in targets, (
        "the viewer's header still links the release-diff report directly; "
        "it now belongs one hop away, on the about page")


def test_the_dashboard_header_links_to_the_about_page():
    """The dashboard is where policy readers land; the 關於 link must be
    reachable from there too."""
    html = DASHBOARD.read_text(encoding="utf-8")
    links = re.findall(r'<a class="navlink"[^>]*href="([^"]+)"[^>]*>([^<]*)</a>', html)
    about_links = [(h, t) for h, t in links if h == "about.html"]
    assert about_links, (
        "the dashboard's header carries no 關於 link; it carries %r" % (links,))
    assert about_links[0][1] == "關於"
    assert (DASHBOARD.parent / about_links[0][0]).resolve() == ABOUT.resolve()
    # the back link to the viewer stays pinned
    assert any(h == "index.html" for h, _ in links), (
        "the dashboard's back link to the viewer is gone")


# --- the deploy record --------------------------------------------------------

def test_the_about_page_is_listed_as_a_deploy_artifact():
    """Otherwise its served bytes are never compared against the committed
    build, and it can serve superseded content while every check passes."""
    data = __import__("json").loads(DEPLOY.read_text(encoding="utf-8"))
    assert "viewer/about.html" in data["artifacts"], (
        "the about page is not listed among the deploy artifacts; the "
        "deployment check does not cover it")


# --- the chain survives regeneration ------------------------------------------

def test_the_reports_are_generated_at_the_paths_the_page_links():
    """The generators' own output paths are the ones the about page links. A
    generator that moved its output would leave the page linking a file
    nothing writes any more."""
    import subprocess
    for script, expected in [
        (ROOT / "scripts" / "release_diff_report.py", RELEASE_DIFF),
        (ROOT / "scripts" / "coverage_report.py", COVERAGE_REPORT),
    ]:
        text = script.read_text(encoding="utf-8")
        default = re.search(r'--out", default=str\(ROOT / "([^"]+)" / "([^"]+)"\)', text)
        assert default, "%s declares no default output path" % script.name
        assert (ROOT / default.group(1) / default.group(2)).resolve() == expected.resolve(), (
            "%s writes %r but the about page links %s"
            % (script.name, "/".join(default.groups()), expected))
