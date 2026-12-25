# -*- coding: utf-8 -*-
"""Unattended detection of a newly published gazette.

The publisher re-uploads the same PDF and advances its timestamp, so detection is by
content hash and a timestamp is provenance only. Measured against the live page on
2026-10-05: the page advertised 資料更新 115-09-29 while the newest gazette held is
2026-09-24, and the served PDF was byte-identical to the archived copy.

Design D1: hash decides, timestamp never does.
Design D2: compare page bytes first; download the 1.9 MB PDF only when they differ.
Design D3: a check that finds nothing writes a dated record, so a missed publication is
           distinguishable from a quiet week.
Design D4: acquisition is separate from ingestion. Nothing here reads or writes the
           emitted dataset, and no code path in this module ingests.

A check asks again before it fails (openspec gazette-poll-retry, 2026-12-25). 2 of 34 polls had
failed, on a host name that was not found and on a closed connection, and each one ended the cycle
of its day. One try is the page, its link and the PDF. All tries share `POLL_LIMIT`, and one check
stays one record, with `tries` and `failed_tries`.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import threading
import time
import urllib.request
from dataclasses import dataclass, field, asdict
from pathlib import Path

PAGE_URL = "https://uro.gov.taipei/cp.aspx?n=963B15B39CADB94E"
STATE_NAME = "poll_state.json"
RECORD_NAME = "poll_log.jsonl"
CADENCE_DAYS = 7

#: The pauses between the tries of one check, in seconds: three tries at most. A pause of a second or
#: two would meet the same fault, and both measured ones were faults of the connection.
PAUSES = (15, 45)
#: All tries and pauses of one check, in seconds. The cycle kills the poll after 300, and a killed poll
#: writes no record; the rest is for the start of Python, the reading of the PDF and the archive.
POLL_LIMIT = 240
#: A new try needs this much time after its pause, or the check ends without it.
LEAST_TRY = 10

# 資料更新：115-09-29 13:55 — the publisher's own stamp, kept as provenance.
_STAMP_RE = re.compile(r"資料更新[：:]\s*</?[^>]*>?\s*([0-9]{2,4}-[0-9]{1,2}-[0-9]{1,2}[^<]*)")
_PDF_HREF_RE = re.compile(r'href="([^"]*\.pdf)"', re.IGNORECASE)

# Bytes that change without a publication. The live page carries a view counter
# (`id="hitcount"`, measured 153284 -> 153285 between two checks minutes apart) and a
# timestamped AJAX endpoint, neither of which says anything about whether a gazette was
# published. Comparing raw page bytes therefore reports a change almost every check and
# spends the 1.9 MB download to learn nothing. Masked before hashing, not ignored: a real
# publication still moves the stamp or the link, and both are compared.
_VOLATILE_RE = re.compile(
    r'(<[^>]*\bid="hitcount"[^>]*>)[^<]*(</)'          # view counter
    r'|(GetCPHitcount\.ashx[^"\']*)'                  # per-request nonce
    r'|([?&](?:_|t|cachebust|timestamp)=[^"\'&\s]*)'  # cache-busting query
    , re.IGNORECASE)


def _page_fingerprint(page: bytes) -> str:
    """Hash the page with volatile spans masked out."""
    text = page.decode("utf-8", "replace")

    def _mask(m: re.Match) -> str:
        if m.group(1):
            return m.group(1) + m.group(2)
        return ""

    masked = _VOLATILE_RE.sub(_mask, text)
    return hashlib.sha256(masked.encode("utf-8")).hexdigest()


class PollerError(RuntimeError):
    """The publisher could not be reached, or served something unusable."""


@dataclass
class PollOutcome:
    status: str                      # new_gazette | reuploaded | unchanged | failed
    gazette_id: str = ""
    publisher_stamp: str = ""
    sha256: str = ""
    detail: str = ""
    ingested: bool = False           # always False; acquisition is not ingestion (D4)
    pending_gazette_id: str = ""      # what a later, explicit ingestion would take
    dry_run: bool = False
    # The URL the document was served from. The publisher serves one PDF link
    # at a time and repoints it on every publication, so the live link names
    # "whatever is newest" rather than "this document". A version-specific URL
    # stays a durable address for that document afterwards (measured
    # 2026-11-06: the URL that served the 2026-10-15 gazette still serves the
    # 2026-10-15 document, a different digest from the current one, while a
    # fabricated path answers 404). It is recorded on every retrieval,
    # including one that found the content already held, because the city
    # repointing its link without changing the document is exactly the event
    # that would otherwise lose the association.
    publisher_url: str = ""
    # How often the check asked, and why each failed try failed. A good check after a failed try has
    # both: no other sign says that asking again helped (gazette-poll-retry D7).
    tries: int = 0
    failed_tries: list = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return self.status == "new_gazette"


@dataclass
class _State:
    """What the previous check saw. Enough to skip a download, nothing more."""

    page_sha256: str = ""
    page_bytes: int = 0
    last_checked: str = ""
    last_gazette_id: str = ""
    known_hashes: dict = field(default_factory=dict)


def classify_offer(*, hash_matches_archive: bool) -> PollOutcome:
    """Decide an offered PDF on its hash alone.

    Deliberately takes no timestamp argument: the re-upload case is exactly one where a
    newer stamp accompanies unchanged content, and a parameter here would invite its use.
    """
    if hash_matches_archive:
        return PollOutcome(status="reuploaded", detail="content already archived")
    return PollOutcome(status="new_gazette", detail="content not previously archived")


@dataclass
class _Offer:
    """What one try read. A field stays empty when the try ended before it."""

    page: bytes = b""
    page_hash: str = ""
    stamp: str = ""
    href: str = ""
    body: bytes = b""
    unchanged: bool = False


def _in_time(seconds: float, call, url: str) -> bytes:
    """`call(url)`, waited for no longer than `seconds`.

    `urlopen(timeout=60)` limits one wait on the socket and not the request: the search for the name, a
    second address of the host and an answer in small pieces can each take longer. The thread is a
    daemon, so a request that hangs does not keep the program open. An answer read in pieces against the
    clock would not do: a read with a size does not report an answer that was cut, and a cut PDF would
    be archived as a new gazette (gazette-poll-retry D6).
    """
    result = {}

    def work():
        try:
            result["body"] = call(url)
        except BaseException as exc:  # noqa: BLE001 - raised again below, in the thread that asked
            result["error"] = exc

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    thread.join(max(seconds, 0))
    if thread.is_alive():
        raise PollerError("no complete answer within the %g s of the whole check" % POLL_LIMIT)
    if "error" in result:
        raise result["error"]
    return result["body"]


class _Net:
    """Default network. Injectable so a check can be exercised without the publisher."""

    def fetch_page(self, url: str) -> bytes:
        return self._get(url)

    def fetch_pdf(self, url: str) -> bytes:
        return self._get(url)

    @staticmethod
    def _get(url: str) -> bytes:
        req = urllib.request.Request(url, headers={"User-Agent": "urTPE-gazette-poller"})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001 - any transport failure is one condition
            raise PollerError("%s: %s" % (type(exc).__name__, exc)) from exc


class Poller:
    """Checks whether a new gazette exists. Never ingests one (design D4)."""

    def __init__(self, archive, *, page_url: str = PAGE_URL, net: _Net | None = None,
                 state_path: Path | str | None = None, log_path: Path | str | None = None,
                 cadence_days: int = CADENCE_DAYS, dry_run: bool = False,
                 emitted_dir: Path | str | None = None,
                 sleep=time.sleep, clock=time.monotonic):
        self.archive = archive
        self.page_url = page_url
        self.net = net or _Net()
        self.state_path = Path(state_path) if state_path else archive.root / STATE_NAME
        self.log_path = Path(log_path) if log_path else archive.root / RECORD_NAME
        self.cadence_days = cadence_days
        self.dry_run = dry_run
        self._sleep, self._clock = sleep, clock
        self._tries = 0
        self._failed_tries: list[str] = []
        # Recorded only so a caller can assert the emitted tree was untouched.
        self.emitted_dir = Path(emitted_dir) if emitted_dir else None

    # --- state -------------------------------------------------------------

    def _read_state(self) -> _State:
        if not self.state_path.exists():
            return _State()
        try:
            return _State(**json.loads(self.state_path.read_text(encoding="utf-8")))
        except (ValueError, TypeError):
            return _State()

    def _write_state(self, state: _State) -> None:
        if self.dry_run:
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(
            json.dumps(asdict(state), ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def read_records(archive) -> list[dict]:
        """Every check ever performed, oldest first. A check that found nothing counts."""
        path = archive.root / RECORD_NAME
        if not path.exists():
            return []
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
        return out

    @staticmethod
    def max_gap_days(records: list[dict], *, cadence_days: int = CADENCE_DAYS,
                     now: str | dt.datetime | None = None) -> float | None:
        """Longest interval between checks, and since the last one.

        ``None`` when there is no history at all — missing history is not a gap in
        existing history, and conflating them hides a poller that never ran.
        """
        times = []
        for r in records:
            try:
                times.append(dt.datetime.fromisoformat(r["checked_at"]))
            except (KeyError, ValueError):
                continue
        if not times:
            return None
        times.sort()
        gaps = [(b - a).total_seconds() / 86400.0 for a, b in zip(times, times[1:])]
        end = now if isinstance(now, dt.datetime) else (
            dt.datetime.fromisoformat(now) if now else dt.datetime.now(times[-1].tzinfo))
        gaps.append((end - times[-1]).total_seconds() / 86400.0)
        return max(gaps)

    # --- the check ---------------------------------------------------------

    def _try(self, offer: _Offer, known_page: str, deadline: float) -> None:
        """One try: the page, its link, the PDF. Fills `offer`, decides nothing and writes nothing.

        An answer that cannot be used raises like no answer: a maintenance page comes with status 200.
        """
        offer.page = _in_time(deadline - self._clock(), self.net.fetch_page, self.page_url)
        offer.page_hash = _page_fingerprint(offer.page)
        offer.stamp = self._extract_stamp(offer.page)
        # Design D2: page bytes first. The PDF costs 1.9 MB; the page costs 86 KB.
        if known_page and known_page == offer.page_hash:
            offer.unchanged = True
            return
        offer.href = self._extract_pdf_href(offer.page)
        if not offer.href:
            raise PollerError("page carried no PDF link")
        if self.dry_run:
            return
        offer.body = _in_time(deadline - self._clock(), self.net.fetch_pdf, offer.href)
        if b"%PDF-" not in offer.body[:1024]:
            raise PollerError("the document at the link is not a PDF: %s" % offer.href)

    def poll(self) -> PollOutcome:
        now = dt.datetime.now().astimezone().isoformat()
        state = self._read_state()
        deadline = self._clock() + POLL_LIMIT
        self._tries, self._failed_tries = 0, []
        while True:
            self._tries += 1
            offer = _Offer()
            try:
                self._try(offer, state.page_sha256, deadline)
                break
            except PollerError as exc:
                self._failed_tries.append(str(exc))
                pause = PAUSES[self._tries - 1] if self._tries <= len(PAUSES) else None
                if pause is None or self._clock() + pause + LEAST_TRY > deadline:
                    outcome = PollOutcome(status="failed", publisher_stamp=offer.stamp,
                                          detail=str(exc), dry_run=self.dry_run)
                    self._record(outcome, now)
                    return outcome
                self._sleep(pause)

        # Everything below runs once: it decides and writes, and a second download changes nothing
        # about a document that cannot be dated or an archive that cannot be written (D4 of the change).
        page, page_hash, stamp, href, body = (offer.page, offer.page_hash, offer.stamp, offer.href,
                                              offer.body)
        if offer.unchanged:
            outcome = PollOutcome(status="unchanged", gazette_id=state.last_gazette_id,
                                  publisher_stamp=stamp, dry_run=self.dry_run,
                                  detail="page bytes unchanged since the last check")
            state.last_checked = now
            self._write_state(state)
            self._record(outcome, now)
            return outcome

        if self.dry_run:
            # A dry run answers "would this download?", not "what is in the document",
            # so it stops before the 1.9 MB transfer. It reports the page as changed
            # without claiming to have classified content it never retrieved.
            outcome = PollOutcome(
                status="would_download", publisher_stamp=stamp, dry_run=True,
                detail="page bytes changed since the last check; PDF not retrieved",
            )
            self._record(outcome, now)
            return outcome

        digest = hashlib.sha256(body).hexdigest()
        held = self.archive.has_hash(digest)
        outcome = classify_offer(hash_matches_archive=held)
        outcome.publisher_stamp = stamp
        outcome.sha256 = digest
        # The URL the document came from, recorded on every retrieval that
        # reached one — including the re-upload, where the city has repointed
        # its link without changing the document.
        outcome.publisher_url = href

        if outcome.status == "reuploaded":
            outcome.gazette_id = state.known_hashes.get(digest, "")
            if not outcome.gazette_id:
                found = self.archive.gazette_id_for_hash(digest)
                outcome.gazette_id = found or ""
            outcome.detail = (
                "publisher re-uploaded identical content%s"
                % (" (gazette %s)" % outcome.gazette_id if outcome.gazette_id else "")
            )
            outcome.pending_gazette_id = outcome.gazette_id
        else:
            if self.dry_run:
                outcome.gazette_id = "dry-run"
                outcome.detail = "new content; not archived because this was a dry run"
            else:
                gazette_id = self._gazette_id_for(body, stamp)
                self._archive(body, gazette_id, digest, stamp, href)
                outcome.gazette_id = gazette_id
                outcome.detail = "archived as a new gazette; awaiting explicit ingestion"
                state.known_hashes[digest] = gazette_id
            outcome.pending_gazette_id = outcome.gazette_id

        state.page_sha256 = page_hash
        state.page_bytes = len(page)
        state.last_checked = now
        state.last_gazette_id = outcome.gazette_id or state.last_gazette_id
        self._write_state(state)
        self._record(outcome, now)
        return outcome

    def record_failure(self, detail: str) -> PollOutcome:
        """Log a check that died before it could classify anything, and return it.

        `poll()` records the failures it expects (`PollerError`). An exception it does not
        catch used to escape as a traceback with no row in `poll_log.jsonl`, so "the check
        failed" and "the check never ran" looked the same afterwards (optimization board,
        A3). A caller that catches such an exception records it here. A failing log write is
        swallowed: it must never hide the failure it was recording.
        """
        outcome = PollOutcome(status="failed", detail=detail, dry_run=self.dry_run)
        try:
            self._record(outcome, dt.datetime.now().astimezone().isoformat())
        except OSError:
            pass
        return outcome

    # --- helpers -----------------------------------------------------------

    def _record(self, outcome: PollOutcome, now: str) -> None:
        """Write the outcome of every check, including the ones that find nothing."""
        outcome.tries, outcome.failed_tries = self._tries, list(self._failed_tries)
        if self.dry_run:
            return
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        row = asdict(outcome)
        row["checked_at"] = now
        # `error` is what a consumer reads to tell a failed check from a quiet week;
        # `detail` is prose for a human. Both exist so the two never get conflated.
        if outcome.status == "failed":
            row["error"] = outcome.detail or "check failed with no reason recorded"
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    @staticmethod
    def _extract_stamp(page: bytes) -> str:
        text = page.decode("utf-8", "replace")
        m = _STAMP_RE.search(text)
        if m:
            return re.sub(r"\s+", " ", m.group(1)).strip()
        m = re.search(r"資料更新[：:][^<]*?([0-9]{3}-[0-9]{1,2}-[0-9]{1,2}[^<]*)", text)
        return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""

    @staticmethod
    def _extract_pdf_href(page: bytes) -> str:
        text = page.decode("utf-8", "replace")
        m = _PDF_HREF_RE.search(text)
        return m.group(1) if m else ""

    @staticmethod
    def _gazette_id_for(body: bytes, stamp: str) -> str:
        """Prefer the PDF's own 統計至 line; fall back to the page's stamp.

        The stamp is a publication *timestamp*, not a gazette id, so it is the last
        resort — using it first would file a re-upload under a new date.
        """
        import io

        import pymupdf

        with pymupdf.open(stream=body, filetype="pdf") as doc:
            first = doc[0].get_text()
        m = re.search(r"([0-9]{2,4})\s*年\s*([0-9]{1,2})\s*月\s*([0-9]{1,2})\s*日", first)
        if m:
            y, mo, d = (int(x) for x in m.groups())
            y = y + 1911 if y < 1911 else y
            try:
                return dt.date(y, mo, d).isoformat()
            except ValueError:
                pass
        m = re.search(r"([0-9]{3})-([0-9]{1,2})-([0-9]{1,2})", stamp)
        if m:
            y, mo, d = (int(x) for x in m.groups())
            return dt.date(y + 1911, mo, d).isoformat()
        raise PollerError("could not determine a gazette id from the document or stamp")

    def _archive(self, body: bytes, gazette_id: str, digest: str, stamp: str,
                 publisher_url: str = "") -> None:
        """Retain the document and index it as fetched.

        Archive only. Nothing here reads or writes the emitted dataset: an unattended run
        that could ingest is one that could overwrite a good dataset with a bad one
        (design D4).

        The URL is indexed with the document: the publisher repoints its one
        link on every publication, so the address that served this document is
        provenance that is lost unless it is written down now.
        """
        self.archive.record_ingest_bytes(
            body, gazette_id, published_date=gazette_id,
            acquisition="fetched", publisher_stamp=stamp, sha256=digest,
            publisher_url=publisher_url)