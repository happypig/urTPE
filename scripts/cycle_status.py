#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write the cycle status page: the recent PDF-cycle runs on one local page.

openspec change a4-pdf-cycle-coordinator, capability `cycle-status-page`. This is the optional
part of the change: delete `specs/cycle-status-page/` and this file, and the coordinator does
not notice (`run_cycle.py` imports it best effort).

It reads `cycle_log.jsonl` in the archive root and writes ONE file, `cycle_status.html`, beside
it. That is outside the repository on purpose: GitHub Pages serves the repository, and an
operational log must not be committed or published by accident. A path inside the repository
is refused.

A stopped schedule writes no new page, so a warning computed only at generation time would
never appear. The newest record's time is embedded, and a small inline script compares it with
the clock when the page is OPENED. The page is self-contained (no script, stylesheet or font
from anywhere else), light-only, with the project's cream tokens.

A second table shows the nightly sweep (openspec change a10-cycle-status-sweep-record, board
U11/A10). Since A9 a refused sweep publication leaves the payload dirty, and `dirty_decision`
refuses only when a gazette is ready, so a quiet cycle records `nothing_new` exit 0 and the cycle
table stays green until the next gazette day. The page therefore also READS the newest records of
`data/.link_cache/sweep_runs.jsonl` and never writes them. That file is under the repository, not
the archive root, so its path is resolved from this module's `ROOT`; a test pins the path to the
sweep's own (`ROOT / RUN_LOG_NAME` in `fetch_remaining_national_portal.py`), because importing the
sweep from here would reconfigure stdout and load the network adapters. The sweep writes naive
LOCAL times, so a time without an offset is read as the machine's local time. A missing or
damaged sweep record gives an empty sweep table, never an error.

A third section shows when the portals last answered (openspec changes a12-cache-age-on-status-page and
last-asked-record). It reads the record that each asking job writes (`last_answered.json`, `urtpe/answers.py`), and never
the time of a file: an offline script wrote 543 caches in 49 seconds on 2026-11-15. The page READS `data/.link_cache/`
and the payload `viewer/projects.data.js` and never writes them. A project without a record is counted as such. A cache
directory whose project is not in the payload is counted as stranded and kept out of the figures. No banner: the state is
known and would show every night. A missing cache or an unreadable payload gives a section that says so, never an error.

A fourth section shows the newest search for new cases and its review list (openspec change
find-new-cases). The cycle keeps nothing of what a step prints, so a case that needs a person was
lost in the night. The page READS `data/.link_cache/new_cases.json` and never writes it.

A fifth section shows the runs of the pending lane (openspec change pending-daily-run). The page READS
`pending/runs.jsonl` and never writes it. The cycle writes this page at 00:30 and that lane runs at 03:00, so the task of
the lane starts this script after its run; without that, the page of the cycle would warn every evening. The task of the
weekly sweep (Wednesday 03:30) does the same.

A sixth section, between that lane and the sweep, shows the runs of the nightly city refresh (openspec change
nightly-city-refresh). The page READS `data/.link_cache/nightly_runs.jsonl` and never writes it. It names each project that is
held back until a person looks at it, and each one that never answers. It warns when no good run is newer than 60 hours
(there is none on Wednesday), and when the city was not asked about a project for more than 28 days. It counts that age with
the rule of the job (`urtpe/nightly.py`).

A failed poll of the city's 168 list does not stop a cycle (openspec change poll-168-not-fatal), so nothing else would
show it: a quiet run stays quiet. The page marks the row, and it warns with the time of the last good poll. That time comes
from `p168_state.json` in the archive root, which every good poll writes, also one by hand. The page only reads that file.

A correction of the ledger that matched no row at the last PDF ingest is named in the part of the cycle (openspec change
unmatched-ledger-warning). The ingest prints it, and nobody reads the output of a night that ended well. The page only reads
`data/ledger_outcome.json`, which every PDF ingest writes and no rebuild touches. No file is "no record", never "all matched".
The page also reads the ledger itself, and names a line that cannot be read: such a line stops the next ingest, and a person can
repair it before a gazette has to wait (openspec change stop-on-unreadable-ledger-line).

The sections follow the order of the schedule: cycle, pending lane, nightly refresh, sweep (openspec change weekly-sweep-paged-status). The
file holds every row, and the script shows PAGE_SIZE of them at a time, so a page without a script hides nothing.

    python scripts/cycle_status.py [--archive-root PATH] [--out PATH]
"""
from __future__ import annotations

import argparse
import html as _html
import json
import os
import re
import statistics
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from urtpe import answers, cycle, ledger, nightly as refresh_rules  # noqa: E402

PAGE_NAME = "cycle_status.html"
LOG_NAME = "cycle_log.jsonl"
P168_STATE_NAME = "p168_state.json"      # `STATE_NAME` of `scripts/poll_p168.py`; a test pins the two
STALE_HOURS = 36
SWEEP_STALE_HOURS = 8 * 24      # one run a week, on Wednesday: a missed one shows on Thursday
SHOW_RUNS = 60                  # of each table of runs
PAGE_SIZE = 10

#: The sweep's own record, relative to the repository. A copy of `ROOT / RUN_LOG_NAME` in
#: `scripts/fetch_remaining_national_portal.py`; `tests/test_cycle_status.py` pins the two together.
SWEEP_LOG_REL = Path("data/.link_cache/sweep_runs.jsonl")
SWEEP_LOG = ROOT / SWEEP_LOG_REL
NEW_CASES = ROOT / "data" / ".link_cache" / "new_cases.json"
LEDGER_RECORD = ROOT / "data" / ledger.OUTCOME_FILENAME
LEDGER = ledger.DEFAULT_LEDGER_PATH

#: The run record of the pending lane and its good results. Copies of `RUNS` in `scripts/pending_applications.py` and of
#: `GOOD` in `urtpe/pending_daily.py`, which load the network adapters; `tests/test_cycle_status.py` pins them.
PENDING_LOG = ROOT / "pending" / "runs.jsonl"
PENDING_GOOD = ("updated", "rebuilt", "unchanged")
#: result -> (style, label), the same four styles as above. An unknown word is `stopped`, so it is never hidden.
PENDING_STYLE = {"updated": ("finished", "已更新"), "rebuilt": ("finished", "已重建"), "unchanged": ("quiet", "沒有變動"),
                 "refused": ("stopped", "被拒絕"), "failed": ("stopped", "失敗"), "locked": ("waiting", "鎖被占用")}
#: What became of the publication of a good run (openspec applications-publication): (style of the row or "", label).
PUBLISH_STYLE = {"published": ("", "已發布"), "skipped": ("waiting", "略過"), "refused": ("stopped", "未發布（被拒絕）"), "failed": ("stopped", "發布失敗")}

#: The link caches and the emitted payload, read (never written) for the freshness section
#: (openspec change a12-cache-age-on-status-page). `CACHE_DIR` is the sweep's `ROOT` and the payload
#: is the sweep's `viewer/projects.data.js`; `tests/test_cycle_status.py` pins both.
CACHE_DIR = ROOT / "data" / ".link_cache"
#: The record of `scripts/refresh_nightly.py`; a test pins the path and the words.
NIGHTLY_LOG = CACHE_DIR / "nightly_runs.jsonl"
NIGHTLY_STALE_HOURS = 60        # Tuesday 03:30 to Thursday 03:30 is 48: the sweep has the night between them
NIGHTLY_STYLE = {"published": ("finished", "已發布"), "unchanged": ("quiet", "沒有變動"), "not_published": ("waiting", "有變動，未發布"),
                 "lock_held": ("waiting", "鎖被占用"), "city_unavailable": ("waiting", "市府沒有回應"),
                 "foreign_change": ("stopped", "有未發布的其他變更"), "unpushed_work": ("stopped", "有未推送的其他提交"),
                 "dirty_tree": ("stopped", "有未提交的變更"), "refused": ("stopped", "未發布（被拒絕）"),
                 "rebuild_failed": ("stopped", "重建失敗"), "publish_failed": ("stopped", "推送失敗")}
PAYLOAD = ROOT / "viewer" / "projects.data.js"
CACHE_STALE_DAYS = 30
_DAY_NS = 86400 * 10 ** 9

#: sweep style -> label. The same four styles as the cycle table, so a failed night is not mistaken
#: for a quiet one: finished (linked projects and rebuilt), quiet (nothing to do), stopped (needs
#: a person), waiting (another writer held the lock).
SWEEP_LABEL = {"finished": "完成", "quiet": "沒有更新", "stopped": "失敗", "waiting": "鎖被占用"}
SWEEP_GOOD = ("finished", "quiet")      # what the warning counts from, as PENDING_GOOD does for its lane

#: outcome word -> (style, label). Four styles, so a stopped run is not mistaken for a quiet
#: one: finished, quiet (nothing to do), stopped (needs a person), waiting (a busy moment).
STYLE = {
    "ingested": ("finished", "已匯入"),
    "nothing_new": ("quiet", "沒有新公報"),
    "already_done": ("quiet", "已完成過"),
    "refused": ("stopped", "被拒絕"),
    "stopped": ("stopped", "已停止"),
    "awaiting_diagnosis": ("stopped", "等待診斷"),
    "locked": ("waiting", "鎖被占用"),
    "dirty_tree": ("waiting", "工作樹未提交"),
    "city_unavailable": ("waiting", "市府主機沒有回應"),
    "another_cycle": ("waiting", "另一個週期在跑"),
    "publish_failed": ("stopped", "發布失敗"),
}


def default_output_path(archive_root: Path | str) -> Path:
    return Path(archive_root) / PAGE_NAME


def assert_outside_repo(path: Path | str) -> None:
    """Refuse any path inside the repository: Pages serves it, and git would commit it."""
    p = Path(path).resolve()
    r = ROOT.resolve()
    if p == r or r in p.parents:
        raise ValueError("refusing to write the status page inside the repository: %s" % p)


def _read_records(archive_root: Path) -> list[dict]:
    log = Path(archive_root) / LOG_NAME
    if not log.is_file():
        return []
    out = []
    for line in log.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def _read_sweep_records(path: Path | str) -> list[dict]:
    """The sweep's run lines. READ ONLY. A missing file is no record; a line that is not a JSON
    object is skipped, so one damaged line never hides the other nights."""
    log = Path(path)
    if not log.is_file():
        return []
    out = []
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict):
                out.append(rec)
    return out


def _read_pending_records(path: Path | str) -> list[dict]:
    """The run lines of the pending lane, or of the nightly refresh. READ ONLY. A file that cannot be opened is no
    record: neither job may keep the page of the gazette cycle from its reader (O-D4)."""
    try:
        return _read_sweep_records(path)
    except OSError:
        return []


def _read_p168_state(archive_root: Path | str) -> dict | None:
    """The state of the 168 poller, written by its last good poll. READ ONLY. None when it cannot be read."""
    try:
        return json.loads((Path(archive_root) / P168_STATE_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _p168_failed(r: dict) -> bool:
    """A run that polled the 168 list and got no good answer. A run without the word did not ask: a
    resume, or a stop at the gazette page."""
    word = (r.get("polls") or {}).get("p168")
    return word is not None and word not in cycle.P168_GOOD


def p168_health(records: list[dict], state: dict | None) -> tuple[str, int]:
    """(the last good poll of the 168 list in local time or "", how many runs failed to poll it since)."""
    def when(text):
        try:
            return _parse_time(str(text)).astimezone()
        except (ValueError, OverflowError):
            return None
    last = when(state.get("checked_at")) if isinstance(state, dict) else None
    if last is None:
        good = [when(r.get("time")) for r in records if (r.get("polls") or {}).get("p168") in cycle.P168_GOOD]
        last = max((t for t in good if t), default=None)
    failed = [when(r.get("time")) for r in records if _p168_failed(r)]
    return (last.isoformat(timespec="seconds") if last else "",
            sum(1 for t in failed if t and (last is None or t > last)))


def _render_p168(records: list[dict], state: dict | None) -> str:
    """The last good poll of the 168 list, and a warning when a run failed to poll it since."""
    last, failed = p168_health(records, state)
    since = "自 %s 起沒有成功的輪詢，其後" % last if last else "沒有成功輪詢的紀錄，已有"
    warning = "" if not failed else (
        '<div id="p168-stale" class="warn show">168 清單%s %d 次執行輪詢失敗。'
        '這項失敗本身不會使週期停止；覆蓋度報告使用最後一次成功的快照。</div>\n' % (since, failed))
    return warning + '<p id="p168-good" class="newest">168 清單最後一次成功輪詢：%s</p>' % (last or "沒有紀錄")


def _p168_mark(r: dict) -> str:
    """The failed 168 poll of one run, for the last cell of its row. The row keeps the style of its outcome."""
    if not _p168_failed(r):
        return ""
    cause = str((r.get("poll_causes") or {}).get("p168") or "")
    return '<span class="p168-failed">168 輪詢失敗 <code>%s</code>%s</span>' % (
        _html.escape(str(r["polls"]["p168"])), "：" + _html.escape(cause) if cause else "")


#: The two renewals: the field of the record, the class on the page, and the word for a reader.
_RENEWED_FILES = (("permit_files", "permits", "使照"), ("licence_files", "licences", "建照"))

#: The authority updates the current-year file each month, up to the end of the month before. So its newest entry is about nine
#: weeks old at most (building-licence-numbers D8).
OLD_FILE_DAYS = 100


def _renewal_marks(r: dict) -> str:
    """The renewals of one run, for the last cell of its row (openspec permit-files-renewed, building-licence-numbers). The
    row keeps the style of its outcome, and a run that did not reach a renewal shows nothing about it."""
    out = ""
    for field, klass, word in _RENEWED_FILES:
        found = r.get(field)
        if not isinstance(found, dict) or not found.get("status"):
            continue
        if found["status"] not in cycle.PERMITS_GOOD:
            out += '<span class="%s-failed">%s檔案未更新 <code>%s</code>：%s</span>' % (
                klass, word, _html.escape(str(found["status"])), _html.escape(str(found.get("cause") or "")))
            continue
        what = "新增 %s 件%s" % (found["new"], word) if found.get("new") else "沒有新的" + word
        out += '<span class="%s">%s檔案：%s（最新 %s）</span>' % (klass, word, _html.escape(what), _html.escape(str(found.get("newest") or "")))
    return out


def _render_old_files(records: list[dict]) -> str:
    """A warning for each pair whose dataset is not updated any more. The title of the current dataset names the year, so 2027 can get
    a dataset of its own, and the old one then says `unchanged` for ever.

    The day of the run counts and not the day of the page, because the held files change on gazette nights only. A `refused`
    night says nothing here: the file did start again."""
    out = ""
    for field, klass, word in _RENEWED_FILES:
        good = [r for r in records if isinstance(r.get(field), dict) and r[field].get("status") in cycle.PERMITS_GOOD]
        if not good:
            continue
        last = max(good, key=lambda r: _parse_time(str(r["time"])))
        run, newest = str(last["time"])[:10], last[field].get("newest")
        try:
            age = (date.fromisoformat(run) - date.fromisoformat(str(newest))).days
        except ValueError:
            continue
        if age > OLD_FILE_DAYS:
            out += ('<div id="files-old-%s" class="warn show">%s檔案可能不再更新：%s 的執行中，最新一件%s是 %s。'
                    '請到 data.taipei 確認新的一年是否另有資料集。</div>\n' % (klass, word, run, word, newest))
    return out


def read_ledger_record(path: Path | str) -> dict | None:
    """What the ledger did at the last PDF ingest, or None when no such record can be read. READ ONLY."""
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(record, dict) and isinstance(record.get("ledger_applied"), bool) and isinstance(record.get("unmatched"), list):
        return record
    return None


def read_ledger_faults(path: Path | str) -> list:
    """The lines of the correction ledger that cannot be read, as (number, reason). READ ONLY."""
    try:
        return ledger.read_ledger(path)[1]
    except OSError as exc:
        return [(0, "%s: %s" % (type(exc).__name__, exc))]


def _render_ledger_faults(faults) -> str:
    """Nothing when every line can be read."""
    if not faults:
        return ""
    lines = "；".join("%s（<code>%s</code>）" % ("第 %d 行" % n if n else "整個檔案", _html.escape(cycle.one_line(why))) for n, why in faults)
    return ('<div id="ledger-lines" class="warn show">人工修正帳本無法讀取：%s。修好之前不會匯入新公報。請直接改正原檔；'
            '若有公報因此停止，修好後執行 <code>run_cycle.py --resume</code>。</div>\n' % lines)


def _ledger_entry(entry) -> str:
    """One correction that was not applied. A damaged entry is shown too: without it the list would be short."""
    esc = _html.escape
    entry = entry if isinstance(entry, dict) else {}
    keys = [k for k in entry["keys"] if isinstance(k, dict)] if isinstance(entry.get("keys"), list) else []
    what = "確認合併" if entry.get("kind") == "confirm_merge" else "更正 <code>%s</code> 為 <code>%s</code>" % (
        esc(str(entry.get("field", ""))), esc(str(entry.get("to", ""))))
    rows = "；".join('<code class="land">%s</code>（核定日 %s，對應 %s 列）' % tuple(
        esc(str(k.get(f, "?"))) for f in ("land", "iso_date", "rows")) for k in keys)
    return '<li class="ledger-entry">%s：%s。原因：%s</li>' % (what, rows or "無法讀取", esc(str(entry.get("why", ""))))


def _render_ledger(record: dict | None) -> str:
    """The corrections that matched no row at the last PDF ingest. Its time stands in the text, because a corrected
    entry changes nothing in the payload, and so nothing here, before the next ingest."""
    esc = _html.escape
    warns, more = False, ""
    if record is None:
        text = "人工修正帳本：沒有匯入紀錄。下一次匯入公報後才會有。"
    else:
        ingest = "%s 公報的匯入（%s）" % (esc(str(record.get("gazette_id", ""))), esc(str(record.get("generated_at", ""))))
        lost = record["unmatched"]
        if not record["ledger_applied"]:
            warns, text = True, "%s沒有套用人工修正帳本，資料集不含任何人工修正。" % ingest
        elif lost:
            warns, text = True, "人工修正帳本有 %d 筆在%s沒有生效，因為地號與核定日沒有對應到唯一一列：" % (len(lost), ingest)
            more = "<ul>%s</ul>之後才附加的修正，要到下一次匯入公報才會生效，本段也到那時才更新。" % "".join(map(_ledger_entry, lost))
        else:
            text = "人工修正帳本：%s套用了全部 %s 筆。" % (ingest, esc(str(record.get("applied", ""))))
    return '<div id="ledger" class="%s">%s%s</div>' % ("warn show" if warns else "newest", text, more)


def compare_units(payload: Path | str, identities: Path | str | None = None) -> dict:
    """Does the payload keep the units of the identity ledger together? READ ONLY (split-unit-on-the-status-page).

    `{"projects", "generated_at", "split": {uid: projects}, "joined": {project: uids}}`, or `{"ledger_fault": why}`, or
    `{"not_compared": why}`. A uid on no project is a unit under review and no split. Never raises: this check must cost the
    page one line at most. The import stands here, because `urtpe.identity` loads the network adapters."""
    try:
        from urtpe import identity, identity_store
        store = identity_store.IdentityLedger(identities)
        try:
            state = store.state()
        except (identity.IdentityError, OSError, UnicodeError) as exc:
            return {"ledger_fault": "%s: %s" % (type(exc).__name__, exc)}
        if not state.units:
            return {"not_compared": "沒有身分帳本"}
        doc = _read_payload(Path(payload))
        if doc is None:
            return {"not_compared": "無法讀取資料集"}
        report = identity.compare(doc["projects"], state)
        return {"projects": len(doc["projects"]), "generated_at": str(doc.get("generated_at", "")),
                "split": report.spread, "joined": report.conflicts}
    except Exception as exc:                               # best effort: the page must still render
        return {"not_compared": "%s: %s" % (type(exc).__name__, exc)}


def _render_units(units: dict | None) -> str:
    """The units that the payload splits or joins. A good result has a line of its own, so that no warning and no check differ."""
    esc = _html.escape
    units = units or {"not_compared": "沒有讀取"}
    if "ledger_fault" in units:
        warns, text = True, "身分帳本無法讀取：<code>%s</code>。因此沒有核對更新單元。" % esc(cycle.one_line(units["ledger_fault"]))
    elif "not_compared" in units:
        warns, text = False, "更新單元與身分帳本：沒有核對（%s）。" % esc(cycle.one_line(units["not_compared"]))
    else:
        split, joined = units["split"], units["joined"]
        warns, made = bool(split or joined), "資料集 %s" % esc(units["generated_at"])
        names = lambda found: "<ul>%s</ul>" % "".join("<li><code>%s</code>：%s</li>" % (     # noqa: E731
            esc(k), "、".join("<code>%s</code>" % esc(v) for v in vs)) for k, vs in sorted(found.items()))
        text = "" if warns else "更新單元與身分帳本：已核對 %d 個專案（%s），沒有更新單元被拆開。" % (units["projects"], made)
        if split:
            text += ("%d 個更新單元被拆成兩個以上的專案（%s）：%s若仍是同一單元，請在人工修正帳本追加確認合併，再重新匯入公報；"
                     "若確實已分成兩個單元，請在身分帳本追加 <code>split</code>。" % (len(split), made, names(split)))
        if joined:
            text += ("%d 個專案含有不同更新單元的核定（%s）：%s若是同一單元，請在身分帳本追加 <code>merge</code>；否則請檢查合併的原因。"
                     % (len(joined), made, names(joined)))
    return '<div id="units" class="%s">%s</div>\n' % ("warn show" if warns else "newest", text)


def check_values(payload: Path | str) -> dict:
    """Does each value of the payload belong to a case of its project? READ ONLY (rejected-case-leaves-every-layer).

    `{"projects", "generated_at", "found": [(project, field, case)]}`, or `{"not_checked": why}`. Never raises."""
    try:
        from urtpe.emission import foreign_values
        doc = _read_payload(Path(payload))
        if doc is None:
            return {"not_checked": "無法讀取資料集"}
        return {"projects": len(doc["projects"]), "generated_at": str(doc.get("generated_at", "")), "found": foreign_values(doc["projects"])}
    except Exception as exc:                               # best effort: the page must still render
        return {"not_checked": "%s: %s" % (type(exc).__name__, exc)}


def _render_values(values: dict | None) -> str:
    """The values that belong to a case of another project. A good result has a line of its own."""
    esc = _html.escape
    values = values or {"not_checked": "沒有讀取"}
    warns = False
    if "not_checked" in values:
        text = "各專案的資料與案件：沒有核對（%s）。" % esc(cycle.one_line(values["not_checked"]))
    elif not values["found"]:
        text = "各專案的資料與案件：已核對 %d 個專案（資料集 %s），沒有顯示他案的資料。" % (values["projects"], esc(values["generated_at"]))
    else:
        warns, by_project = True, {}
        for project, field, case in values["found"]:
            by_project.setdefault(project, []).append("<code>%s</code>（<code>%s</code>）" % (esc(case), esc(field)))
        text = ("%d 個專案顯示不屬於該專案的案件資料（資料集 %s）：<ul>%s</ul>請先執行 <code>python scripts/remove_foreign_cases.py</code> 檢視，"
                "確認後加上 <code>--apply</code>，再重建並發布。" % (len(by_project), esc(values["generated_at"]), "".join(
                    "<li><code>%s</code>：%s</li>" % (esc(p), "、".join(vs)) for p, vs in sorted(by_project.items()))))
    return '<div id="values" class="%s">%s</div>\n' % ("warn show" if warns else "newest", text)


def _parse_time(text: str) -> datetime:
    """An ISO time as an aware datetime. A time with no offset is the machine's LOCAL time: the
    sweep writes `datetime.now().isoformat()`, and reading it as UTC would shift it by the offset."""
    when = datetime.fromisoformat(text)
    return when.astimezone() if when.tzinfo is None else when


def _newest_good_sweep(sweep_records: list[dict]) -> str:
    """The start of the newest GOOD sweep as its record holds it, or "". A run that found a lock
    held, that failed or that reached nothing writes a record too, and must not clear the
    warning: with one run a week it would hide the loss of a week (board U13 c)."""
    good = []
    for r in sweep_records:
        try:
            when = _parse_time(str(r.get("started_at", "")))
        except ValueError:
            continue
        if _sweep_style(r) in SWEEP_GOOD:
            good.append((when, str(r["started_at"])))
    return max(good)[1] if good else ""


def _reached_nothing(r: dict) -> bool:
    """A run that had projects to ask and asked none (its stop time had passed), or whose every
    search ended in an error (the portal was down). Both write `ok` with no update, like a quiet
    night. A record from before `errors` counts as one with none."""
    def number(key):
        return r[key] if isinstance(r.get(key), int) else 0
    if "processed" not in r:
        return False
    if number("processed") == 0:
        return number("candidates") > number("skipped")
    return number("errors") >= number("processed")


def _sweep_style(r: dict) -> str:
    """finished / quiet / stopped / waiting. An unknown status word is `stopped`, so a state the
    page does not know is never hidden. A record with no `publish` field (written before A9) is
    not stopped for that reason."""
    status = r.get("status")
    if status == "lock_held":
        return "waiting"
    if status == "rebuild_failed" or r.get("rebuild") == "failed" or r.get("publish") == "failed":
        return "stopped"
    if status not in ("ok", "no_candidates"):
        return "stopped"
    if status == "ok" and _reached_nothing(r):
        return "stopped"
    if status == "no_candidates" or not r.get("updated"):
        return "quiet"
    return "finished"


def _slug(project_id: str) -> str:
    """The cache directory name of a project: the rule of `urtpe.links._project_cache_dir`, copied
    because importing `urtpe.links` from here would load the network adapters (a test pins the two)."""
    return re.sub(r"[^\w\-]", "_", project_id)


def _read_payload(payload: Path) -> dict | None:
    """The emitted payload (`window.X = {...};`), or None when it cannot be read."""
    try:
        text = Path(payload).read_text(encoding="utf-8").strip()
        return json.loads(text[text.index("{"):].rstrip().rstrip(";"))
    except (OSError, ValueError):
        return None


def _read_payload_ids(payload: Path) -> list[str] | None:
    """The project ids of the emitted payload, or None when it cannot be read."""
    try:
        return [str(p["project_id"]) for p in _read_payload(payload)["projects"]]
    except (KeyError, TypeError):
        return None


def _summary(ages_ns: list[int]) -> dict:
    """oldest / median in whole days, and how many are CACHE_STALE_DAYS or more (an integer compare,
    so exactly 30 days is not at the mercy of float rounding)."""
    if not ages_ns:
        return {"oldest": None, "median": None, "stale": 0}
    return {"oldest": int(max(ages_ns) / _DAY_NS),
            "median": int(statistics.median(ages_ns) / _DAY_NS),
            "stale": sum(1 for a in ages_ns if a >= CACHE_STALE_DAYS * _DAY_NS)}


def cache_freshness(cache_dir: Path | str, payload: Path | str, now_iso: str) -> dict:
    """When the portals last answered, for the projects in the emitted payload. READ ONLY.

    An age is the time since the recorded answer (`urtpe/answers.py`), never the time of a file. For each source:
    the projects that it applies to, those with a record, those without one, and the ages. A cache directory whose
    project is not in the payload is counted as stranded and kept out of the figures, because nobody sees those
    projects. A cache kept under an alias directory name would read as stranded, not as live.

    `city` is the age that the nightly refresh works with: the projects that the city was not asked about for more than
    28 days, or never, and the oldest answer in days.

    Never raises: a missing directory, an unreadable payload or a damaged file gives
    `{"available": False}` or a skipped project, so the page always renders."""
    try:
        cache = Path(cache_dir)
        ids = _read_payload_ids(Path(payload))
        if ids is None or not cache.is_dir():
            return {"available": False}
        now_ns = int(_parse_time(now_iso).timestamp()) * 10 ** 9
        live = {_slug(i) for i in ids}
        projects = dict.fromkeys(answers.SOURCES, 0)
        ages: dict[str, list[int]] = {s: [] for s in answers.SOURCES}
        stranded, city, never = 0, [], 0
        for d in cache.iterdir():
            rf = d / "result.json"
            if not (d.is_dir() and rf.is_file()):
                continue
            if d.name not in live:
                stranded += 1
                continue
            record = answers.read(d)
            try:
                result = json.loads(rf.read_text(encoding="utf-8"))
                sources, asked = answers.applies(result), refresh_rules.last_asked(record, result)
            except (OSError, ValueError, AttributeError):
                continue                                  # a damaged result is skipped, not counted
            if asked:
                city.append(now_ns - int(asked.timestamp()) * 10 ** 9)
            else:
                never += 1
            for s in sources:
                projects[s] += 1
                if s in record:
                    ages[s].append(now_ns - int(_parse_time(record[s]).timestamp()) * 10 ** 9)
        late = never + sum(a > refresh_rules.ROUND_DAYS * _DAY_NS for a in city)
        return {"available": True, "projects": len(ids), "stranded": stranded,
                "city": {"late": late, "oldest": int(max(city) / _DAY_NS) if city else None},
                "sources": {s: {"projects": projects[s], "recorded": len(ages[s]), "missing": projects[s] - len(ages[s]),
                                **_summary(ages[s])} for s in answers.SOURCES}}
    except Exception:                                      # best effort: the page must still render
        return {"available": False}


_CSS = """
:root{--bg:#fff8f4;--panel:#ffffff;--ink:#211d1d;--muted:#686362;--line:#f3d9bf;--accent:#ad4d2a;
      --tint:#fff1e8;--sun:#fde272;--ok:#3fae74;--ok-bg:#f0fdf4;--gate:#8e2626;--gate-bg:#fdf0ef;
      --mrg:#8a5a00;--mrg-bg:#fdf3dc}
*{box-sizing:border-box}
body{margin:0;padding:24px 16px 64px;background:var(--bg);color:var(--ink);
     font:15px/1.6 "Instrument Sans","Microsoft JhengHei","PingFang TC",system-ui,sans-serif}
main{max-width:1100px;margin:0 auto}
h1{font-size:20px;margin:0 0 4px}
.sub{color:var(--muted);font-size:13px;margin:0 0 16px}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;background:var(--tint);
     padding:1px 5px;border-radius:4px}
.warn{display:none;border:1px solid var(--gate);background:var(--gate-bg);color:var(--gate);
      border-radius:10px;padding:10px 14px;margin:0 0 14px;font-weight:600}
.warn.show{display:block}
.newest{margin:0 0 12px;font-size:14px}
table{width:100%;border-collapse:collapse;font-size:13.5px;background:var(--panel);
      border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;font-size:12.5px;background:var(--tint);white-space:nowrap}
td.nowrap{white-space:nowrap}
td.num{text-align:right;font-variant-numeric:tabular-nums}
tr.run.finished td.out,tr.sweep.finished td.out,tr.pending.finished td.out,tr.nightly.finished td.out{color:var(--ok);font-weight:700}
tr.run.quiet td.out,tr.sweep.quiet td.out,tr.pending.quiet td.out,tr.nightly.quiet td.out{color:var(--muted)}
tr.run.stopped,tr.sweep.stopped,tr.pending.stopped,tr.nightly.stopped{background:var(--gate-bg)}
tr.run.stopped td.out,tr.sweep.stopped td.out,tr.pending.stopped td.out,tr.nightly.stopped td.out{color:var(--gate);font-weight:700}
tr.run.waiting,tr.sweep.waiting,tr.pending.waiting,tr.nightly.waiting{background:var(--mrg-bg)}
tr.run.waiting td.out,tr.sweep.waiting td.out,tr.pending.waiting td.out,tr.nightly.waiting td.out{color:var(--mrg);font-weight:700}
.p168-failed,.permits-failed,.licences-failed{display:block;color:var(--gate)}
.permits,.licences{display:block}
h2{font-size:17px;margin:28px 0 4px}
.wrap{overflow-x:auto}
.pager{display:flex;gap:10px;align-items:center;margin:8px 0 0;font-size:13px;color:var(--muted)}
.pager button{font:inherit;color:var(--accent);background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:3px 12px;cursor:pointer}
.pager button:disabled{color:var(--muted);opacity:.55;cursor:default}
"""

#: Four checks, run when the page is OPENED: the cycle's, the sweep's, the pending lane's and the nightly refresh's. Then the pages of the tables. `Date.parse` reads a time
#: with no offset as local time, which is how the sweep wrote it.
_SCRIPT = """
(function () {
  [['newest', 'stale', %d], ['newest-sweep', 'stale-sweep', %d], ['newest-pending', 'stale-pending', %d],
   ['newest-nightly', 'stale-nightly', %d]].forEach(function (p) {
    var n = document.getElementById(p[0]);
    var s = document.getElementById(p[1]);
    if (!n || !s) return;
    var t = Date.parse(n.getAttribute('data-newest'));
    if (isNaN(t) || (Date.now() - t) / 3600000 > p[2]) s.classList.add('show');
  });
  var size = %d;
  document.querySelectorAll('table.paged').forEach(function (table) {
    var rows = Array.prototype.slice.call(table.tBodies[0].rows);
    var pages = Math.ceil(rows.length / size), at = 0;
    if (pages < 2) return;
    var bar = document.createElement('div'), text = document.createElement('span');
    function button(label, step) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = label;
      b.addEventListener('click', function () { at += step; show(); });
      return b;
    }
    var prev = button('上一頁', -1), next = button('下一頁', 1);
    function show() {
      rows.forEach(function (r, i) { r.hidden = Math.floor(i / size) !== at; });
      text.textContent = '第 ' + (at + 1) + ' / ' + pages + ' 頁（共 ' + rows.length + ' 筆）';
      prev.disabled = at === 0;
      next.disabled = at === pages - 1;
    }
    bar.className = 'pager';
    text.setAttribute('aria-live', 'polite');
    bar.append(prev, text, next);
    table.parentNode.insertAdjacentElement('afterend', bar);
    show();
  });
})();
""" % (STALE_HOURS, SWEEP_STALE_HOURS, STALE_HOURS, NIGHTLY_STALE_HOURS, PAGE_SIZE)


def _script(pending: list[dict]) -> str:
    """The script of the page, with the check of the publication only while publication is in use."""
    lane = "['newest-pending', 'stale-pending', %d]" % STALE_HOURS
    return _SCRIPT.replace(lane, lane + ", ['newest-publish', 'stale-publish', %d]" % STALE_HOURS) if _publishing(pending) else _SCRIPT


def _render_sweep(sweep_records: list[dict], now_iso: str) -> str:
    """The sweep section: heading, its own warning, its newest good run, and the newest runs."""
    esc = _html.escape
    ordered = sorted(sweep_records, key=lambda r: str(r.get("started_at", "")), reverse=True)
    newest = _newest_good_sweep(sweep_records)
    age = _hours(newest, now_iso)
    stale_now = age is None or age > SWEEP_STALE_HOURS
    rows = []
    for r in ordered[:SHOW_RUNS]:
        klass = _sweep_style(r)
        status = str(r.get("status", ""))
        rows.append(
            '<tr class="sweep %s" data-status="%s">'
            '<td class="nowrap">%s</td><td class="nowrap">%s</td><td class="out">%s <code>%s</code></td>'
            '<td class="num">%s</td><td>%s</td><td>%s</td><td class="num">%s</td></tr>' % (
                klass, esc(status), esc(str(r.get("started_at", ""))), esc(str(r.get("finished_at", ""))),
                esc(SWEEP_LABEL[klass]), esc(status), esc(str(r.get("updated", ""))),
                esc(str(r.get("rebuild", ""))), esc(str(r.get("publish", ""))),
                esc(str(r.get("publish_exit", "")))))
    body = "\n".join(rows) if rows else '<tr class="sweep-empty"><td colspan="7">沒有任何掃描執行紀錄。</td></tr>'
    return """<h2 id="sweep">全國入口掃描</h2>
<p class="sub">national-portal sweep 的最近執行紀錄（每週三 03:30）。資料來自 <code>data/.link_cache/sweep_runs.jsonl</code>；本頁只讀取，不寫入。</p>
<div id="stale-sweep" class="warn%(show)s">超過 %(days)d 天沒有成功的掃描，每週掃描可能已停止或一直沒有輪到。</div>
<p class="newest">最新成功掃描：<span id="newest-sweep" data-newest="%(newest)s">%(newest_text)s</span></p>
<div class="wrap">
<table class="sweep-table paged">
<thead><tr><th>開始</th><th>結束</th><th>結果</th><th>更新數</th><th>重建</th><th>發布</th><th>發布結束碼</th></tr></thead>
<tbody>
%(rows)s
</tbody>
</table>
</div>
""" % {"show": " show" if stale_now else "", "days": SWEEP_STALE_HOURS // 24, "newest": esc(newest),
       "newest_text": esc(newest) or "沒有成功的掃描", "rows": body}


def _hours(since, now_iso: str) -> float | None:
    try:
        return (_parse_time(now_iso) - _parse_time(str(since))).total_seconds() / 3600.0
    except ValueError:
        return None


def _set_aside(run: dict) -> str:
    """The rows of the city's pages that this run did not use (wrong-case-number-row). A damaged value says nothing."""
    apart = run.get("set_aside")
    named = [f"{r.get('district', '')} {r['case_id']} {r.get('case_name', '')}" for r in apart
             if isinstance(r, dict) and "case_id" in r] if isinstance(apart, list) else []
    return f"未採用 {len(named)} 列，案件編號有誤：{'；'.join(named)}" if named else ""


def _render_pending(records: list[dict], now_iso: str) -> str:
    """The pending lane: its warning, the age of its data and its newest runs. The warning counts from the newest GOOD
    run: a lane that fails every day writes a new record every day."""
    esc = _html.escape
    ordered = sorted(records, key=lambda r: str(r.get("time", "")), reverse=True)
    newest = next((str(r["time"]) for r in ordered if r.get("result") in PENDING_GOOD and _hours(r.get("time"), now_iso) is not None), "")
    age = _hours(newest, now_iso)
    known = next((r for r in ordered if _hours(r.get("data_confirmed_at"), now_iso) is not None), None)
    if known:
        hours = int(_hours(known["data_confirmed_at"], now_iso))
        data = '<p id="pending-data" class="newest" data-age-hours="%d">資料最後確認：%s（本頁產生時 %d 小時前）；該次讀取首次出現：%s</p>' % (
            hours, esc(str(known["data_confirmed_at"])), hours, esc(str(known.get("data_observed_at", ""))))
    else:
        data = '<p id="pending-data" class="newest">沒有可用的資料時間。</p>'
    shown = ordered[:SHOW_RUNS]
    column = any(r.get("publish") for r in shown)           # with publication off, the section says nothing about it
    rows = []
    for r in shown:
        result = str(r.get("result", ""))
        klass, label = PENDING_STYLE.get(result, ("stopped", result))
        word, reasons = str(r.get("publish") or ""), [str(r.get("reason", "")), _set_aside(r)]
        if word:                                            # a good reading that was not published is no quiet row
            style, published = PUBLISH_STYLE.get(word, ("stopped", word))
            klass = style or klass
            reasons.append(str(r.get("publish_reason", "")))
        found = r.get("changes") if isinstance(r.get("changes"), dict) else {}
        numbers = "".join('<td class="num">%s</td>' % esc(str(v)) for v in (
            r.get("exit_code", ""), *(found.get(k, "") for k in ("new", "gone", "changed"))))
        rows.append('<tr class="pending %s" data-result="%s"><td class="nowrap">%s</td><td class="out">%s <code>%s</code></td>'
                    '%s<td>%s</td>%s<td>%s</td></tr>' % (
                        klass, esc(result), esc(str(r.get("time", ""))), esc(label), esc(result), numbers,
                        "已建立" if r.get("dataset") == "built" else "",
                        '<td class="publish">%s</td>' % (esc(published) if word else "") if column else "", esc(" ".join(filter(None, reasons)))))
    body = "\n".join(rows) or '<tr class="pending-empty"><td colspan="8">沒有任何執行紀錄。</td></tr>'
    return """<h2 id="pending">審議中案件</h2>
<p class="sub">每日讀取 12 個行政區案件頁的執行紀錄。資料來自 <code>pending/runs.jsonl</code>；本頁只讀取，不寫入。</p>
<div id="stale-pending" class="warn%(show)s">超過 %(hours)d 小時沒有成功的執行，資料可能已過時。</div>
<p class="newest">最新成功執行：<span id="newest-pending" data-newest="%(newest)s">%(newest_text)s</span></p>
%(data)s%(publication)s
<div class="wrap">
<table class="pending-table paged">
<thead><tr><th>時間</th><th>結果</th><th>結束碼</th><th>新增</th><th>消失</th><th>變更</th><th>資料集</th>%(column)s<th>說明</th></tr></thead>
<tbody>
%(rows)s
</tbody>
</table>
</div>
""" % {"show": " show" if age is None or age > STALE_HOURS else "", "hours": STALE_HOURS, "newest": esc(newest),
       "newest_text": esc(newest) or "沒有成功的執行", "data": data, "rows": body,
       "publication": _render_publication(ordered, now_iso), "column": "<th>發布</th>" if column else ""}


def _publishing(records: list[dict]) -> bool:
    """Is publication in use? The newest good run says it: a failed reading was never asked, and a task from which
    `--publish` was taken away must not warn for ever."""
    good = [r for r in records if r.get("result") in PENDING_GOOD]
    return bool(good) and bool(max(good, key=lambda r: str(r.get("time", ""))).get("publish"))


def _render_publication(ordered: list[dict], now_iso: str) -> str:
    """The newest publication and its own warning: the lane can be good for days and still give way to the cycle."""
    esc = _html.escape
    if not any(r.get("publish") for r in ordered):
        return ""
    newest = next((str(r["time"]) for r in ordered if r.get("publish") == "published" and _hours(r.get("time"), now_iso) is not None), "")
    age = _hours(newest, now_iso)
    line = '\n<p class="newest">最近一次由排程發布：<span id="newest-publish" data-newest="%s">%s</span></p>' % (esc(newest), esc(newest) or "沒有")
    if not _publishing(ordered):
        return line
    return line + '\n<div id="stale-publish" class="warn%s">超過 %d 小時沒有發布申請資料，公開頁面上的申請可能已過時。</div>' % (
        " show" if age is None or age > STALE_HOURS else "", STALE_HOURS)


def _render_nightly(records: list[dict], now_iso: str, city: dict | None) -> str:
    """The nightly city refresh: its two warnings, the projects that wait for a person, and its newest runs. The first
    warning counts from the newest GOOD run, as for the pending lane."""
    esc = _html.escape
    ordered = sorted(records, key=lambda r: str(r.get("started_at", "")), reverse=True)
    newest = next((str(r["started_at"]) for r in ordered
                   if r.get("result") in refresh_rules.GOOD and _hours(r.get("started_at"), now_iso) is not None), "")
    age = _hours(newest, now_iso)

    def count(value):
        return len(value) if isinstance(value, list) else ""

    rows = []
    for r in ordered[:SHOW_RUNS]:
        result = str(r.get("result", ""))
        klass, label = NIGHTLY_STYLE.get(result, ("stopped", result))
        why = [str(r.get("cause") or "")]
        if isinstance(r.get("failed"), dict) and r["failed"]:
            why.append("%d 個專案沒有完整回應" % len(r["failed"]))
        numbers = "".join('<td class="num">%s</td>' % esc(str(v)) for v in (
            r.get("asked", ""), count(r.get("changed")), count(r.get("held_back"))))
        rows.append('<tr class="nightly %s" data-result="%s"><td class="nowrap">%s</td><td class="out">%s <code>%s</code></td>%s<td>%s</td></tr>' % (
            klass, esc(result), esc(str(r.get("started_at", ""))), esc(label), esc(result), numbers, esc(" ".join(filter(None, why)))))

    notes = ""
    if city and city.get("oldest") is not None:
        notes += '<p id="nightly-oldest" class="newest" data-oldest-days="%d">最久未查詢的專案：%d 天前。</p>\n' % (city["oldest"], city["oldest"])
    if city and city.get("late"):
        notes += '<div id="late-nightly" class="warn show">有 %d 個專案超過 %d 天沒有向市府查詢。</div>\n' % (city["late"], refresh_rules.ROUND_DAYS)
    held = refresh_rules.held_back(records)
    if held:
        notes += '<div id="nightly-held" class="warn show">等待人工檢視（資料未更新）：%s</div>\n' % "；".join(
            "%s（%s）" % (esc(p), esc(why)) for p, why in held.items())
    silent = next((r.get("silent") for r in ordered if r.get("asked")), None)
    if isinstance(silent, list) and silent:
        notes += '<p id="nightly-silent" class="newest">連續 %d 個晚上沒有完整回應：%s</p>\n' % (
            refresh_rules.SILENT_NIGHTS, "、".join(esc(str(p)) for p in silent))
    return """<h2 id="nightly">每夜市府資料更新</h2>
<p class="sub">每夜（週三除外）向市府查詢部分專案的執行紀錄。資料來自 <code>data/.link_cache/nightly_runs.jsonl</code>；本頁只讀取，不寫入。</p>
<div id="stale-nightly" class="warn%(show)s">超過 %(hours)d 小時沒有成功的更新，每夜更新可能已停止或一直沒有輪到。</div>
<p class="newest">最新成功更新：<span id="newest-nightly" data-newest="%(newest)s">%(newest_text)s</span></p>
%(notes)s<div class="wrap">
<table class="nightly-table paged">
<thead><tr><th>開始</th><th>結果</th><th>已查詢</th><th>有變動</th><th>保留</th><th>說明</th></tr></thead>
<tbody>
%(rows)s
</tbody>
</table>
</div>
""" % {"show": " show" if age is None or age > NIGHTLY_STALE_HOURS else "", "hours": NIGHTLY_STALE_HOURS, "newest": esc(newest),
       "newest_text": esc(newest) or "沒有成功的更新", "notes": notes,
       "rows": "\n".join(rows) or '<tr class="nightly-empty"><td colspan="6">沒有任何執行紀錄。</td></tr>'}


def read_new_cases(path: Path | str) -> dict | None:
    """The record of `scripts/find_new_cases.py`, or None when there is no run to show."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        runs, review = data.get("runs"), data.get("review")
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(runs, list) or not runs or not isinstance(runs[-1], dict):
        return None
    return {"run": runs[-1], "review": [e for e in review if isinstance(e, dict)]
            if isinstance(review, list) else []}


def _render_new_cases(found: dict | None) -> str:
    """The newest search for new cases, what passed a limit, and the cases a person must decide."""
    esc = _html.escape
    head = ('<h2 id="new-cases">新案搜尋</h2>\n<p class="sub">新公報入庫後，向市府查詢沒有專案持有的案件。'
            '資料來自 <code>data/.link_cache/new_cases.json</code>；本頁只讀取，不寫入。</p>\n')
    if not found:
        return head + '<p id="new-cases-none" class="newest">沒有任何搜尋紀錄。</p>\n'
    run, review = found["run"], found["review"]

    def line(key, text):
        return '<p id="new-cases-%s" class="newest">%s</p>\n' % (key, text)

    out = head + line("run", "最新搜尋：%s，已查詢 %s / %s 個專案。" % (
        esc(str(run.get("time", ""))), esc(str(run.get("asked", ""))), esc(str(run.get("projects", "")))))
    if run.get("ended_by"):
        out += line("ended", "提前結束：%s。下次從尚未查詢的專案開始。" % esc(str(run["ended_by"])))
    if run.get("page_problem"):
        out += line("page", "行政區案件頁未採用：%s。" % esc(str(run["page_problem"])))
    for key, field, text in (("joins", "joins_over_limit", "可加入的案件有 %s 件，超過單次上限，全部未加入，請人工檢視。"),
                             ("foreign", "foreign_over_limit", "疑似他案誤掛有 %s 件，超過單次上限，全部未移除，請人工檢視。")):
        if run.get(field):
            out += '<div id="new-cases-%s" class="warn show">%s</div>\n' % (key, text % esc(str(run[field])))
    joined = ["%s（%s）" % (esc(str(c.get("case_id", ""))), esc(str(c.get("project_id", ""))))
              for c in run.get("joined") or [] if isinstance(c, dict)]
    out += line("joined", "本次加入 %d 件%s" % (len(joined), "：" + "、".join(joined) if joined else "。"))
    rows = "\n".join('<tr><td class="nowrap"><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td>'
                     '<td class="nowrap">%s</td></tr>' % tuple(
                         esc(str(e.get(k, ""))) for k in ("case_id", "name", "project_id", "reason", "first_seen"))
                     for e in review) or '<tr><td colspan="5">沒有待檢視的案件。</td></tr>'
    return out + """<div class="wrap">
<table class="review-table paged">
<thead><tr><th>案號</th><th>案名</th><th>相符專案</th><th>待檢視原因</th><th>首次出現</th></tr></thead>
<tbody>
%s
</tbody>
</table>
</div>
""" % rows


#: What each source of the record (`urtpe/answers.py`) is on the page.
SOURCE_NAMES = {"search": "臺北市：地號查詢", "dates": "臺北市：案件審議日期", "headers": "臺北市：案件辦理情形",
                "permits": "臺北市：開工與使照（仍可能變動的案件）", "national_page": "全國入口：已連結的頁面",
                "national_search": "全國入口：尚未連結的專案查詢"}


def _render_freshness(freshness: dict | None) -> str:
    """When the portals last answered. Figures only, no warning banner: the state is known and would show on
    every night until a full refresh ran. Each row carries its figures as `data-*` attributes."""
    head = ('<h2 id="freshness">各入口最後答覆</h2>\n'
            '<p class="sub">各專案的資料來源最後一次完整答覆的時間，只計入 payload 內的專案。'
            '年齡從入口答覆起算，不是檔案時間；沒有紀錄的專案另外計數。</p>\n')
    if not freshness or not freshness.get("available"):
        return head + '<p id="fresh-unavailable" class="newest">目前無法讀取快取。</p>\n'
    figures = ("projects", "recorded", "missing", "oldest", "median", "stale")
    rows = []
    for source, name in SOURCE_NAMES.items():
        shown = {k: "" if freshness["sources"][source][k] is None else freshness["sources"][source][k] for k in figures}
        rows.append('<tr id="fresh-%s" %s><td>%s</td>%s</tr>' % (
            source, " ".join('data-%s="%s"' % kv for kv in shown.items()), name,
            "".join('<td class="num">%s</td>' % v for v in shown.values())))
    return head + """<div class="wrap">
<table class="fresh-table">
<thead><tr><th>來源</th><th>適用專案</th><th>有紀錄</th><th>沒有紀錄</th><th>最舊（天）</th><th>中位數（天）</th><th>%d 天以上</th></tr></thead>
<tbody>
%s
</tbody>
</table>
</div>
<p id="fresh-stranded" class="newest" data-count="%s">不在 payload 的快取目錄：%s 個（不計入上列數字）。</p>
""" % (CACHE_STALE_DAYS, "\n".join(rows), freshness["stranded"], freshness["stranded"])


def render(records: list[dict], now_iso: str, sweep_records: list[dict] | None = None,
           freshness: dict | None = None, new_cases: dict | None = None, pending: list[dict] | None = None,
           p168_state: dict | None = None, ledger_record: dict | None = None,
           ledger_faults=(), nightly: list[dict] | None = None, units: dict | None = None,
           values: dict | None = None) -> str:
    """The page as one HTML string. Pure: records, the sweep's records, the cache ages and a clock
    in, text out. Without `sweep_records` the sweep table is empty and its warning is on. Without
    `freshness` the cache section says no reading is available."""
    esc = _html.escape
    ordered = sorted(records, key=lambda r: r.get("time", ""), reverse=True)
    newest = ordered[0]["time"] if ordered else ""
    age = cycle.newest_record_age_hours(records, now_iso)
    stale_now = age is None or age > STALE_HOURS

    rows = []
    for r in ordered[:SHOW_RUNS]:
        outcome = str(r.get("outcome", ""))
        klass, label = STYLE.get(outcome, ("stopped", outcome))
        rows.append(
            '<tr class="run %s" data-outcome="%s">'
            '<td class="nowrap">%s</td><td class="out">%s <code>%s</code></td><td>%s</td><td>%s</td>'
            '<td class="num">%s</td><td class="nowrap">%s</td><td>%s</td></tr>' % (
                klass, esc(outcome), esc(str(r.get("time", ""))), esc(label), esc(outcome),
                esc(str(r.get("last_stage", ""))), esc(str(r.get("failed_stage", ""))),
                esc(str(r.get("exit_code", ""))), esc(str(r.get("gazette_id", ""))),
                esc(str(r.get("reason", ""))) + _p168_mark(r) + _renewal_marks(r)))
    body_rows = "\n".join(rows) if rows else '<tr><td colspan="7">沒有任何執行紀錄。</td></tr>'
    newest_text = esc(newest) if newest else "沒有任何執行紀錄"
    return """<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>週期執行狀態</title>
<style>%(css)s</style>
</head>
<body>
<main>
<h1>週期執行狀態</h1>
<p class="sub">PDF cycle 的最近執行紀錄。資料來自 <code>cycle_log.jsonl</code>；本頁唯讀、只在本機，不發布。</p>
<div id="stale" class="warn%(show)s">超過 %(hours)d 小時沒有新的執行紀錄，排程可能已停止。</div>
<p class="newest">最新紀錄：<span id="newest" data-newest="%(newest)s">%(newest_text)s</span></p>
%(p168)s
%(old_files)s%(ledger_faults)s%(ledger)s
%(units)s%(values)s<div class="wrap">
<table class="run-table paged">
<thead><tr><th>時間</th><th>結果</th><th>最後階段</th><th>失敗階段</th><th>結束碼</th><th>公報</th><th>說明</th></tr></thead>
<tbody>
%(rows)s
</tbody>
</table>
</div>
%(new)s%(pending)s%(nightly)s%(sweep)s%(fresh)s<script>%(script)s</script>
</main>
</body>
</html>
""" % {"css": _CSS, "show": " show" if stale_now else "", "hours": STALE_HOURS,
       "newest": esc(newest), "newest_text": newest_text, "rows": body_rows, "script": _script(pending or []),
       "p168": _render_p168(records, p168_state), "old_files": _render_old_files(records), "ledger": _render_ledger(ledger_record),
       "ledger_faults": _render_ledger_faults(ledger_faults), "units": _render_units(units), "values": _render_values(values),
       "sweep": _render_sweep(sweep_records or [], now_iso), "fresh": _render_freshness(freshness),
       "new": _render_new_cases(new_cases), "pending": _render_pending(pending or [], now_iso),
       "nightly": _render_nightly(nightly or [], now_iso, (freshness or {}).get("city"))}


def write_page(archive_root: Path | str, now_iso: str | None = None,
               out: Path | str | None = None, sweep_log: Path | str | None = None,
               cache_dir: Path | str | None = None, payload: Path | str | None = None,
               new_cases: Path | str | None = None, pending_log: Path | str | None = None,
               ledger_record: Path | str | None = None, ledger_path: Path | str | None = None,
               nightly_log: Path | str | None = None, identities: Path | str | None = None) -> Path:
    """Read the records, write the page. The only file written is the page itself: the cycle record, the
    sweep record, the pending record, the nightly record, the two ledgers, the ledger's record, the link caches and the payload are read, never written."""
    root = Path(archive_root)
    target = Path(out) if out else default_output_path(root)
    assert_outside_repo(target)
    now_iso = now_iso or datetime.now().astimezone().isoformat(timespec="seconds")
    page = render(_read_records(root), now_iso,
                  _read_sweep_records(Path(sweep_log) if sweep_log else SWEEP_LOG),
                  cache_freshness(cache_dir or CACHE_DIR, payload or PAYLOAD, now_iso),
                  read_new_cases(new_cases or NEW_CASES),
                  _read_pending_records(pending_log or PENDING_LOG),
                  _read_p168_state(root),
                  read_ledger_record(ledger_record or LEDGER_RECORD),
                  read_ledger_faults(ledger_path or LEDGER),
                  _read_pending_records(nightly_log or NIGHTLY_LOG),
                  units=compare_units(payload or PAYLOAD, identities),
                  values=check_values(payload or PAYLOAD))
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(page, encoding="utf-8")
    os.replace(tmp, target)
    return target


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archive-root", default=None,
                    help="archive directory (default: the configured archive root)")
    ap.add_argument("--out", default=None, help="page path (default: beside the record)")
    args = ap.parse_args(argv)
    if args.archive_root:
        root = Path(args.archive_root)
    else:
        from urtpe.archive import DEFAULT_ARCHIVE_ROOT
        root = Path(DEFAULT_ARCHIVE_ROOT)
    try:
        path = write_page(root, out=args.out)
    except ValueError as exc:
        print("[ERROR] %s" % exc, file=sys.stderr)
        return 2
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
