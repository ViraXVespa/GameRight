from __future__ import annotations
import importlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname
from ..registry import GROUP_PROVIDERS


#: The shared about handler: a listing judges nothing; never gated.
ABOUT_HANDLER = "gameright.core.definitions:about"


try:
    from importlib.metadata import MetadataNotFound as _MetadataNotFound
except ImportError:
    # Python before 3.15: importlib.metadata carries no
    # MetadataNotFound — its metadata read returns an empty
    # message for a metadata-less sighting instead of raising,
    # so this stand-in is never raised there (issue #2727).

    class _MetadataNotFound(Exception):
        """The metadata-less sighting's failure, before 3.15."""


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
        try:
            name = _norm(str(dist.metadata.get("Name") or ""))
        except _MetadataNotFound:
            # A sighting whose metadata cannot be read names no
            # candidate and is skipped: Python 3.15's
            # importlib.metadata raises MetadataNotFound for a
            # metadata-less dist-info where earlier versions
            # return an empty message, and one broken sighting
            # must not break the census whole (issue #2727).
            continue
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


def _default_records() -> list[DistRecord]:
    """The census a dispatch judges against, derived once per
    landscape (the landscape module carries the form and its
    ground, issue #2639). The derivation itself is looked up on
    the facade, where tests patch it — the patched function is
    what keys the landscape's cache, so a fixtured landscape is
    always read fresh through the patch.
    """
    from gameright.core import judge
    from .landscape import cached_census

    return cached_census(judge.dist_records)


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
    # The default census is derived once per landscape (the
    # landscape module carries the form); its derivation is
    # looked up on the facade, where tests patch dist_records.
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
