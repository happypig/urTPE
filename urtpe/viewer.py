"""Static viewer data emission: projects.data.js for a file:// page.

The viewer is a static HTML/JS page; a data file is generated into its
directory so it can be opened directly without a local web server (script
tags with relative paths bypass file:// CORS restrictions).

The page loads six files — index.html, app.css, ui.js, applications.js, app.js
and projects.data.js — and only this module writes the last one. It also loads the two
files of the applications when they are there (scripts/publish_applications.py writes
them); index.html builds their addresses itself, and nothing here touches those. The file of the
patched values (`write_patched_values_js`) is written here too, and has a version of its own. Two things then
have to hold for the page to show the truth: the data file must be rewritten
whenever the dataset changes, and index.html's asset version must name the
publication that data carries. Both used to depend on a human remembering an
optional flag and a hand-edited literal, so both are handled here.

    python -m urtpe.viewer [viewer]

writes the version of the scripts and styles into the pages without a pipeline run.
A commit that changes one of them needs it: `tests/test_viewer_consistency.py`
compares the two.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys

# ?v=... on a <script src> or a stylesheet. Only the version is rewritten; the paths are
# left alone. The payload and the patched values have versions of their own (group 1 tells them from the rest).
_ASSET_VERSION_RE = re.compile(r"(projects\.data\.js|patched_values\.data\.js)?\?v=([0-9a-zA-Z]+)")
# A reference to one of the page's own cacheable assets that carries NO version.
# Stylesheets are the §41 hole (sync-specs-to-s41-fixes): app.css loaded with no
# ?v=, the rewrite below had nothing to match, and browsers paired a re-fetched
# app.js with a stale cached app.css — the CSS fix shipped only to viewers whose
# cache happened to be empty. The version-rewriting regex cannot see this shape,
# so it is matched separately and reported.
_UNVERSIONED_ASSET_RE = re.compile(
    r'(?:src|href)="(app\.css|ui\.js|applications\.js|app\.js|projects\.data\.js|patched_values\.data\.js|dashboard\.css|dashboard\.js)"')
# The pages that carry their own asset references. The viewer has one; the
# policy dashboard (dashboard.html) is a second, and it loads dashboard.css
# and dashboard.js. Both are rewritten, so both get the same cache-bust and
# neither can pair a fresh script with a stale stylesheet.
_INDEX_PAGES = ("index.html", "dashboard.html")
# The scripts and styles of both pages. Their content gives one version for all of them.
_SITE_ASSETS = ("app.css", "ui.js", "applications.js", "app.js", "dashboard.css", "dashboard.js")
PATCHED_VALUES_FILE = "patched_values.data.js"


def _asset_version(doc: dict) -> str:
    """The cache-bust of the payload, derived from the dataset itself. A changed script does
    not move it: the payload is 10 MB, and a reader must not load it again for that.

    The publication date leads, so the version is readable, and a short digest of
    the date and the counts follows so that two datasets sharing a date — or a
    re-emit with a new generated_at — still separate. Identical data yields an
    identical version, so an unchanged re-run does not churn index.html.
    """
    published = str(doc.get("published_date") or "")[:10].replace("-", "")
    counts = doc.get("counts") or {}
    fingerprint = f"{published}|{counts.get('projects')}|{counts.get('records')}"
    return f"{published}{hashlib.sha256(fingerprint.encode('utf-8')).hexdigest()[:4]}"


def _scripts_version(dirpath: str, payload_version: str) -> str:
    """The cache-bust of the scripts and styles: the publication date of the payload, then a digest
    of their content. Until 2026-12-25 they carried the payload's version, so `app.js` changed several
    times in one day under one `?v=`, and a browser could pair an old file with a new one.

    One version for all, so `dashboard.html` and `index.html` agree (policy-dashboard). Line endings do
    not count: Git gives a Windows checkout CRLF and the site LF.
    """
    digest, found = hashlib.sha256(), False
    for name in _SITE_ASSETS:
        path = f"{dirpath}/{name}"
        if os.path.exists(path):
            with open(path, "rb") as fh:
                digest.update(name.encode() + b"\n" + fh.read().replace(b"\r\n", b"\n") + b"\n")
            found = True
    date = re.match(r"\d{8}", payload_version)
    return (date.group() if date else "") + digest.hexdigest()[:8] if found else payload_version


def _patched_version(dirpath: str, payload_version: str) -> str | None:
    """The cache-bust of the patched values: the publication date, then a digest of their content. The payload's one follows the date and the counts, and a
    new correction changes neither, so a browser could keep the old file. Without the file its version stays."""
    try:
        with open(f"{dirpath}/{PATCHED_VALUES_FILE}", "rb") as fh:
            digest = hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()[:8]
    except FileNotFoundError:
        return None
    date = re.match(r"\d{8}", payload_version)
    return (date.group() if date else "") + digest


def _stamp_pages(dirpath: str, payload_version: str) -> bool:
    """Write the versions into the pages. Returns whether a page changed."""
    scripts_version, changed = _scripts_version(dirpath, payload_version), False
    own = {"projects.data.js": payload_version, PATCHED_VALUES_FILE: _patched_version(dirpath, payload_version)}
    for name in _INDEX_PAGES:
        page = f"{dirpath}/{name}"
        if not os.path.exists(page):
            continue
        with open(page, "r", encoding="utf-8") as fh:
            html = fh.read()
        unversioned = _UNVERSIONED_ASSET_RE.findall(html)
        if unversioned:
            # Report, do not fix: the page's HTML is hand-maintained, and
            # inventing a version attribute the author never wrote would mask
            # the drift the report exists to surface.
            print("[WARN] %s references without the derived cache-bust: " % name
                  + ", ".join(sorted(set(unversioned)))
                  + " — a changed asset would serve stale to cached browsers",
                  file=sys.stderr)
        stamped = _ASSET_VERSION_RE.sub(
            lambda m: f"{m[1]}?v={own[m[1]] or m[2]}" if m[1] else f"?v={scripts_version}", html)
        if stamped != html:
            with open(page, "w", encoding="utf-8") as fh:
                fh.write(stamped)
            changed = True
    return changed


def stamp_assets(dirpath: str) -> bool:
    """Write the versions of the scripts, the styles and the patched values as they are now, and leave the payload's alone."""
    with open(f"{dirpath}/index.html", encoding="utf-8") as fh:
        payload = re.search(r"projects\.data\.js\?v=([0-9a-zA-Z]+)", fh.read())
    if not payload:
        raise ValueError(f"{dirpath}/index.html names no version of projects.data.js")
    return _stamp_pages(dirpath, payload.group(1))


def write_projects_js(dirpath: str, doc: dict) -> str:
    """Write viewer/projects.data.js and return the output path.

    When the directory holds a page that references the site's own assets, its
    asset versions are rewritten from the dataset and from the scripts. Without
    that, a browser keeps serving the previous file however many times the data
    is regenerated.
    """
    js = "window.PROJECTS = " + json.dumps(doc, ensure_ascii=False) + ";"
    os.makedirs(dirpath, exist_ok=True)
    path = f"{dirpath}/projects.data.js"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(js)

    _stamp_pages(dirpath, _asset_version(doc))
    return path


def write_patched_values_js(dirpath: str, doc: dict) -> str:
    """Write the patched values that the page may show (`patched_values.for_page`) and return the path.

    A script and no JSON file, because a page on file:// cannot fetch. One entry on each line, so a commit
    shows which value changed, and LF, as Git and the site hold it.
    """
    entries = ",\n".join(json.dumps(e, ensure_ascii=False) for e in doc["entries"])
    head = json.dumps({k: v for k, v in doc.items() if k != "entries"}, ensure_ascii=False)
    os.makedirs(dirpath, exist_ok=True)
    path = f"{dirpath}/{PATCHED_VALUES_FILE}"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f'window.PATCHED_VALUES = {head[:-1]}, "entries": [\n{entries}\n]}};\n')
    return path


def consistency_faults(doc: dict, js_path: str) -> list[str]:
    """Report a viewer whose data file disagrees with the dataset just emitted.

    The viewer is a separate file from projects.json, so a run that refreshed one
    and not the other leaves the page showing a dataset nobody emitted — and
    nothing else in the pipeline notices. Both values are named so the fault can
    be acted on without re-running anything.
    """
    if not os.path.exists(js_path):
        return [f"viewer data missing: {js_path} was never emitted"]
    try:
        with open(js_path, encoding="utf-8") as fh:
            text = fh.read()
        emitted = json.loads(text[len("window.PROJECTS = "):].rstrip().rstrip(";"))
    except (OSError, ValueError) as exc:
        return [f"viewer data unreadable: {js_path}: {exc}"]

    faults: list[str] = []
    for field in ("published_date", "counts"):
        want, have = doc.get(field), emitted.get(field)
        if want != have:
            faults.append(
                f"viewer out of step with the dataset: {js_path} has {field}="
                f"{have!r} but this run emitted {want!r}; the page would show a "
                f"dataset the run did not produce")
    return faults


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "viewer"
    print("[OK] %s: %s" % (target, "the pages name the scripts as they are now" if stamp_assets(target)
                           else "nothing to change"))
