from __future__ import annotations
import importlib
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname
from ..registry import GROUP_PROVIDERS


#: The shared about handler: a listing judges nothing; never gated.
ABOUT_HANDLER = "gameright.core.definitions:about"


_NAME_NORM = re.compile(r"[-_.]+")


def _norm(name: str) -> str:
    return _NAME_NORM.sub("-", name).lower()


def candidate_names() -> frozenset[str]:
    """The distributions a judge can be: the metapackage, core, and
    every group provider the federation declares."""
    names = {"gameright", "gameright-core"}
    for providers in GROUP_PROVIDERS.values():
        names.update(providers)
    return frozenset(_norm(name) for name in names)


@dataclass(frozen=True)
class Judge:
    """One verdict's judging install, as the metadata names it."""

    dist: str
    version: str
    via: str  # "installed" | "editable"
    where: Path  # the file the handler module was imported from
    source: Path | None = None  # the source dir the install records, if any


@dataclass(frozen=True)
class DistRecord:
    """One installed distribution, reduced to what the derivation reads."""

    name: str  # normalized
    version: str
    files: frozenset[str]  # the distribution's recorded file paths
    editable_root: Path | None  # direct_url's source dir, when editable
    source_root: Path | None = None  # direct_url's source dir, editable or not


def _direct_url_root(dist) -> Path | None:
    """The source dir a distribution's direct_url names, or None:
    the dir a direct install was built from, whether or not the
    install is editable. An install from an index records no
    direct_url at all, and a non-file URL names no local dir."""
    try:
        raw = dist.read_text("direct_url.json")
    except (OSError, UnicodeDecodeError):
        return None
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    url = str(data.get("url") or "")
    parsed = urlparse(url)
    if parsed.scheme != "file":
        return None
    # The platform's own URL-to-path conversion: a Windows file URL's
    # path is /C:/... — the drive's path only once the conversion
    # strips the leading slash and spells the separators — while the
    # bare parsed path never equals the checkout it names, so no
    # editable claim could match on Windows (issue #946's W1 witness).
    return Path(url2pathname(parsed.path))


def _editable_root(dist) -> Path | None:
    """A distribution's editable source dir from its direct_url, or None."""
    try:
        raw = dist.read_text("direct_url.json")
    except (OSError, UnicodeDecodeError):
        return None
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not (data.get("dir_info") or {}).get("editable"):
        return None
    return _direct_url_root(dist)


def dist_records() -> list[DistRecord]:
    """Every candidate distribution installed for this interpreter.

    The real metadata read (the seam's default): importlib.metadata
    over the installed distributions, reduced to DistRecords in name
    order. Sightings of one distribution MERGE — files unioned, the
    editable root the first sighting that names one: a build's
    egg-info left in its source tree (no file list, no direct_url)
    can be sighted ahead of the installed dist-info, and
    first-sighting-wins would let that ghost shadow the real
    install and name no judge over a healthy host (CI's tests job
    runs exactly that shape).
    """
    from importlib import metadata

    candidates = candidate_names()
    merged: dict[str, DistRecord] = {}
    for dist in metadata.distributions():
        name = _norm(str(dist.metadata.get("Name") or ""))
        if name not in candidates:
            continue
        files = frozenset(str(entry) for entry in (dist.files or ()))
        root = _editable_root(dist)
        source = _direct_url_root(dist)
        if name in merged:
            prior = merged[name]
            merged[name] = DistRecord(
                name=name,
                version=prior.version,
                files=prior.files | files,
                editable_root=prior.editable_root or root,
                source_root=prior.source_root or source,
            )
        else:
            merged[name] = DistRecord(
                name=name,
                version=str(dist.version or ""),
                files=files,
                editable_root=root,
                source_root=source,
            )
    return [merged[name] for name in sorted(merged)]


def _module_relpath(module) -> str:
    """A module's in-package path, posix-style — the shape a
    distribution's recorded file list carries."""
    dotted = module.__name__.replace(".", "/")
    if Path(str(module.__file__)).name == "__init__.py":
        return f"{dotted}/__init__.py"
    return f"{dotted}.py"


def _is_under(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


# ---------------------------------------------------------------------------
# the dispatch's census, derived once per landscape (issue #2639)
# ---------------------------------------------------------------------------

#: The last default census and the landscape it was derived
#: against: (facade function, sys.path, metadata fingerprint).
_LANDSCAPE_CACHE: tuple[tuple, list[DistRecord]] | None = None


def _landscape_key(derive) -> tuple:
    """The landscape a census is derived against, in one key.

    The derivation reads the installed distributions sighted on
    ``sys.path`` — every sighting stands as a ``.dist-info`` or
    ``.egg-info`` entry at the top level of a path directory (the
    venv's site-packages, the source trees' ``src`` dirs the
    suites put on the path, the tree root's own). The fingerprint
    names each such entry with its mtime, beside the path itself
    and the facade function the derivation is looked up through:
    a patched facade is a different function object, a moved
    path moves the tuple, and an install landing under a running
    process creates, removes, or rewrites a metadata entry — each
    moves the key, so the census derives fresh, exactly as an
    uncached read would. Listing the path directories costs a
    few dozen stats against the census's thousands.
    """
    marks: list[tuple[str, int]] = []
    for entry in sys.path:
        base = entry or os.getcwd()
        try:
            with os.scandir(base) as it:
                entries = list(it)
        except OSError:
            marks.append((base, -1))
            continue
        for item in entries:
            if item.name.endswith((".dist-info", ".egg-info")):
                try:
                    marks.append(
                        (item.path, item.stat(follow_symlinks=False).st_mtime_ns)
                    )
                except OSError:
                    marks.append((item.path, -1))
    return (derive, tuple(sys.path), tuple(sorted(marks)))


def _default_records() -> list[DistRecord]:
    """The census a dispatch judges against, derived once per
    landscape. The census is a pure function of the installed
    tree a process stands against — no act inside the process
    moves it — so re-deriving it on every gated dispatch (the
    finish checks, the starter's finish sequence, every
    in-process repeat dispatch) re-bought an identical result at
    the metadata walk's full price. The records are frozen
    dataclasses over frozensets: shared, never mutated. The
    derivation itself is looked up on the facade, where tests
    patch it — a patched facade keys the cache to the patch, so
    a fixtured landscape is always read fresh through it.
    """
    global _LANDSCAPE_CACHE
    from gameright.core import judge

    derive = judge.dist_records
    key = _landscape_key(derive)
    cached = _LANDSCAPE_CACHE
    if cached is not None and cached[0] == key:
        return cached[1]
    recs = derive()
    _LANDSCAPE_CACHE = (key, recs)
    return recs


def judge_for(
    module_name: str,
    *,
    records: list[DistRecord] | None = None,
    import_module=None,
) -> Judge | None:
    """The install that provides ``module_name``, or None when no
    installed distribution carries it.

    An editable distribution claims the module when the file it was
    imported from stands under the checkout its direct_url names;
    an installed distribution claims it when its recorded files
    carry the module's in-package path (matched on the recorded
    path, so a shadowing ``src`` tree still names the installed
    distribution). Editable claims are read first: an editable
    install's recorded files name its finder machinery, never its
    sources, so the file list cannot speak for it.
    """
    importer = import_module or importlib.import_module
    module = importer(module_name)
    file = getattr(module, "__file__", None)
    if not file:
        return None
    where = Path(str(file)).resolve()
    relpath = _module_relpath(module)
    # The default census is derived once per landscape (above);
    # its derivation is looked up on the facade, where tests
    # patch dist_records.
    recs = _default_records() if records is None else records
    # Editable claims compete by root depth: a whole-tree editable
    # install contains every module in the tree, but the provider
    # is the distribution whose own package dir roots the module —
    # the deepest claim wins.
    claims = [
        record
        for record in recs
        if record.editable_root is not None
        and _is_under(where, record.editable_root.resolve())
    ]
    if claims:
        claims.sort(
            key=lambda record: (
                -len(record.editable_root.resolve().parts),
                record.name,
            )
        )
        record = claims[0]
        return Judge(
            record.name,
            record.version,
            "editable",
            where,
            source=record.source_root or record.editable_root,
        )
    for record in recs:
        if relpath in record.files:
            return Judge(
                record.name,
                record.version,
                "installed",
                where,
                source=record.source_root or record.editable_root,
            )
    return None
