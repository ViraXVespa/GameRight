"""The status packet's tool section (issue #566): the running
``gameright`` names itself, and its distance from current.

GameRight's consumers run pinned or published installs that
routinely stand one or more releases behind the tree, and until
now no surface named the lag where the consumer's output is
read: the status packet carried each watched repo's provenance
(``main@<sha>``) but never the running package's own version, so
lag surfaced only when someone went looking for a missing
command — or never, when the older behaviour silently differed
instead of failing. This section extends the packet's existing
provenance discipline to the tool itself: every packet carries
a top-level ``tool`` section naming the version that produced
it and — where the current published figure is honestly
knowable — its distance from current, as a named lag rather
than a silent one.

The published figure is read from PyPI's JSON for the dist
that produces the packet (``gameright-core``, whose version is
the suite's unified line). The read is a seam
(:func:`_pypi_read`): any failure — no network, a timeout, an
unreadable answer — degrades the section to the ``unknown``
state, which names the running version and states plainly that
the distance is unknown, never a fabricated zero and never a
silence. The up-to-date case is a stated zero for the same
reason: ``current``, with ``releases_behind`` 0, printed on
both surfaces. A running build newer than the published line
(a tree build of the next release) is ``ahead`` — the lag is
zero and the fact is stated, not rounded down to ``current``.

The packet's summary lines and the report render print the
section through :func:`section_line`, so the wording lives in
exactly one place and both surfaces say the same sentence.

When the published read fails because the network is
unreachable, the section carries the offline posture
(``posture: offline``, issue #948; reachability.py is the
posture's home): the ``unknown`` state's sentence then names
the posture as the cause, so the packet — the run's opening
surface — states the posture once, where its other
degradations can point back to it. A read that fails for
another reason names no posture: the posture is stated when
it is the cause, not as a guess at one.

MCP classification rides the packet's: the section is computed
inside the packet build, so a packet run stays a **write** and
a ``--dry-run`` stays a read, exactly as
``gameright.core.statuspacket`` classifies them.
"""
from __future__ import annotations

import json
import re
import urllib.request

from . import __version__, reachability

# The dist whose code produces the packet. Its published
# version is the suite's current line: every GameRight dist
# publishes in lockstep on the unified version line.
DIST = "gameright-core"
PYPI_JSON_URL = "https://pypi.org/pypi/{dist}/json"
_READ_TIMEOUT_SECONDS = 5
_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def _version_key(text: object) -> tuple[int, int, int] | None:
    """A strict ``major.minor.patch`` as a comparable key, or
    None for anything else — a version this module cannot
    order is a version it will not pretend to measure."""
    if not isinstance(text, str):
        return None
    match = _VERSION_RE.match(text.strip())
    if match is None:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def _pypi_read(dist: str) -> dict | None:
    """PyPI's published state for ``dist``: ``{"latest": str,
    "versions": [str, ...]}`` — the latest version and every
    published version that carries at least one file, in the
    answer's own order — or None on any failure. The seam the
    tests patch; production reads the network, tests never do.
    A version this module cannot order is left out of the
    list: an unorderable release is not one the distance can
    honestly count."""
    try:
        request = urllib.request.Request(
            PYPI_JSON_URL.format(dist=dist),
            headers={"User-Agent": f"gameright {__version__} status packet"},
        )
        with urllib.request.urlopen(
            request, timeout=_READ_TIMEOUT_SECONDS
        ) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    info = data.get("info")
    releases = data.get("releases")
    if not isinstance(info, dict) or not isinstance(releases, dict):
        return None
    latest = info.get("version")
    if _version_key(latest) is None:
        return None
    versions = [
        version
        for version, files in releases.items()
        if _version_key(version) is not None
        and isinstance(files, list)
        and files
    ]
    if latest not in versions:
        return None
    return {"latest": latest, "versions": versions}


def section_for_packet(running: str | None = None) -> dict:
    """The packet's ``tool`` section: the running version, the
    current published version where it was read, the count of
    published releases the running build stands behind, and
    the state the three figures stand in — ``current`` (the
    running version is the published one; the distance is a
    stated zero), ``behind`` (the count is the lag), ``ahead``
    (a build newer than the published line; the lag is zero
    and the build is not a published release), or ``unknown``
    (the published figure was not read, or the running version
    cannot be ordered — the distance is named as unknown,
    never fabricated). ``running`` defaults to this build's
    own ``__version__``; a caller (a test) may name another."""
    version = __version__ if running is None else running
    section = {
        "package": DIST,
        "version": version,
        "published": None,
        "releases_behind": None,
        "state": "unknown",
    }
    running_key = _version_key(version)
    if running_key is None:
        return section
    read = _pypi_read(DIST)
    if read is None:
        if reachability.offline():
            section["posture"] = reachability.OFFLINE
        return section
    latest = read["latest"]
    latest_key = _version_key(latest)
    section["published"] = latest
    if running_key == latest_key:
        section["state"] = "current"
        section["releases_behind"] = 0
    elif running_key < latest_key:
        section["state"] = "behind"
        section["releases_behind"] = sum(
            1
            for candidate in read["versions"]
            if running_key < _version_key(candidate) <= latest_key
        )
    else:
        section["state"] = "ahead"
        section["releases_behind"] = 0
    return section


def section_line(section: dict) -> str:
    """The section in one plain-words sentence — the lag
    stated as a fact with its numbers, not a warning costume —
    printed by the packet run's summary and by the report
    render, so both surfaces say the same sentence."""
    version = section.get("version", "")
    state = section.get("state")
    published = section.get("published")
    if state == "current":
        return (
            f"gameright {version} — the current published "
            "release; no lag."
        )
    if state == "behind":
        behind = section.get("releases_behind")
        noun = "release" if behind == 1 else "releases"
        return (
            f"gameright {version} — {behind} published {noun} "
            f"behind current ({published})."
        )
    if state == "ahead":
        return (
            f"gameright {version} — ahead of the current "
            f"published release ({published}); this build is "
            "not a published release."
        )
    if section.get("posture") == reachability.OFFLINE:
        return (
            f"gameright {version} — the current published release "
            f"was not read this run — {reachability.posture_line()}, "
            "so the distance from current is unknown, not zero."
        )
    return (
        f"gameright {version} — the current published release "
        "was not read this run, so the distance from current "
        "is unknown, not zero."
    )
