"""The judging install: which installed distribution produced a verdict.

Local verdicts come from whichever install a wrapper locates — the
prescribed venv, a working install, the status packet's venv, CI's
latest-always — and those installs stand on different versions and
different registries (the incorporation proposal's judging-installs
exhibit, adoption item 5). A verdict that does not name the install
that produced it cannot be weighed: a PASS from an install too old
to carry the surface it judged is the vacuous pass in install shape,
the #64 doctrine's twin. This module is the floor the proposal
names — not a minimum version (the house installs latest-always and
pins nothing; an older install that names itself and carries the
surface judges legitimately), but nameability plus coverage:

- ``judge_for`` derives the judging install at run time from the
  running interpreter's installed distribution metadata
  (``importlib.metadata``) — never a string the caller supplies. It
  answers the distribution that provides a handler module: its name
  and version from the metadata, and how it was located — ``via``
  is ``editable`` when the distribution's ``direct_url`` names the
  source checkout the module was imported from, ``installed`` when
  the distribution's recorded files carry the module. No installed
  distribution carries the module → no judge (``None``).
- The gate (``dispatch``, the one handler-invocation layer both
  dispatch paths — the CLI and the MCP server — pass through, so a
  verdict means the same thing by either door) refuses in plain
  words, before the handler runs, when there is no judge: a check
  whose code no installed distribution names issues no verdict. A
  gated verdict that does run carries the judge on its RESULT
  line — ``judged_by``, ``judge_version``, ``judge_via`` — so the
  wrapper or reader holding the verdict can weigh it against the
  install that made it. (The doc roadmap handler gates its own
  ``check`` action in-handler; the dispatch gate binds only the
  prove group, so no verdict is stamped twice.)

The metadata reads sit behind a seam (``records``) so the tests can
fixture a host, in the deps module's style.
"""
from __future__ import annotations

import importlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

from .found import Found, RootRefusal
from .registry import GROUP_PROVIDERS

#: The handler every group's ``about`` listing shares. An about
#: listing judges nothing — it is the federation's map, not a
#: verdict — so the gate never binds it, whatever group it lists.
ABOUT_HANDLER = "gameright.core.definitions:about"

_NAME_NORM = re.compile(r"[-_.]+")


def _norm(name: str) -> str:
    return _NAME_NORM.sub("-", name).lower()


def candidate_names() -> frozenset[str]:
    """The distributions a judge can be: the metapackage, core, and
    every distribution the federation declares as a group provider."""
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


@dataclass(frozen=True)
class DistRecord:
    """One installed distribution, reduced to what the derivation reads."""

    name: str  # normalized
    version: str
    files: frozenset[str]  # the distribution's recorded file paths
    editable_root: Path | None  # direct_url's source dir, when editable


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
    url = str(data.get("url") or "")
    parsed = urlparse(url)
    if parsed.scheme != "file":
        return None
    return Path(unquote(parsed.path))


def dist_records() -> list[DistRecord]:
    """Every candidate distribution installed for this interpreter.

    The real metadata read (the seam's default): importlib.metadata
    over the installed distributions, reduced to DistRecords in name
    order, so the derivation is deterministic. Sightings of one
    distribution MERGE — files unioned, the editable root the first
    sighting that names one: a build leaves an egg-info in its
    source tree, and a run whose path reaches that tree sights the
    egg-info (a record with no file list and no direct_url) ahead
    of the installed dist-info; first-sighting-wins would let that
    ghost shadow the real install and name no judge over a healthy
    host (CI's tests job runs exactly that shape).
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
        if name in merged:
            prior = merged[name]
            merged[name] = DistRecord(
                name=name,
                version=prior.version,
                files=prior.files | files,
                editable_root=prior.editable_root or root,
            )
        else:
            merged[name] = DistRecord(
                name=name,
                version=str(dist.version or ""),
                files=files,
                editable_root=root,
            )
    return [merged[name] for name in sorted(merged)]


def _module_relpath(module) -> str:
    """A module's path inside its package, posix-style: the shape a
    distribution's recorded file list carries (``gameright/prove/prove.py``)."""
    dotted = module.__name__.replace(".", "/")
    if Path(str(module.__file__)).name == "__init__.py":
        return f"{dotted}/__init__.py"
    return f"{dotted}.py"


def _is_under(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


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
    carry the module's in-package path (the match is on the recorded
    path, so a checkout's ``src`` tree shadowing the installed copy
    in a test run still names the distribution the metadata
    installed). Editable claims are read first: an editable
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
    recs = dist_records() if records is None else records
    # Editable claims compete by root depth: a whole-tree editable
    # install (the metapackage at a checkout's root) contains every
    # module in the tree, but the distribution that provides the
    # module is the one whose own package dir roots it — the
    # deepest claim is the provider's.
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
        return Judge(record.name, record.version, "editable", where)
    for record in recs:
        if relpath in record.files:
            return Judge(record.name, record.version, "installed", where)
    return None


def is_verdict_command(command) -> bool:
    """Whether a command's dispatch is gated: the prove group's
    commands issue the house's check verdicts; the group's about
    listing (the shared about handler) judges nothing."""
    return command.group == "prove" and command.handler != ABOUT_HANDLER


def verdict_fields(judge: Judge) -> dict:
    """The RESULT fields a gated verdict carries: its judge, named."""
    return {
        "judged_by": judge.dist,
        "judge_version": judge.version,
        "judge_via": judge.via,
    }


def dispatch(command, handler, ctx) -> tuple[str, dict]:
    """Invoke one command's handler under the judging-installs gate.

    The shared handler-invocation layer: the CLI's dispatch and the
    MCP server's dispatch both call the handler through here, so a
    verdict is gated and stamped identically by either door (issue
    #533 — the MCP path used to serve prove verdicts bare). A gated
    command (``is_verdict_command``) whose judge cannot be named
    refuses in plain words before the handler runs; a gated verdict
    that runs carries its judge in its fields. A handler's no-root
    refusal (``RootRefusal``) answers the same way by either door.
    Commands the gate does not bind pass through untouched — and a
    handler that gates itself (the doc roadmap ``check``) is never
    stamped a second time, because the gate binds only the prove
    group.
    """
    gated = is_verdict_command(command)
    identity = None
    if gated:
        module_name = command.handler.partition(":")[0]
        identity = judge_for(module_name)
        if identity is None:
            refusal = unnamed_refusal(command, module_name)
            ctx.out.extend(refusal.lines)
            return refusal.status, refusal.fields
    try:
        status, fields = handler(ctx)
    except RootRefusal as exc:
        # No --root and no project tree under the working
        # directory: the handler refused before reading or
        # writing anything (issue #137). A plain-words FAIL,
        # never an invented root.
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-root"}
    if gated:
        fields = {**fields, **verdict_fields(identity)}
    return status, fields


def unnamed_refusal(command, module_name: str) -> Found:
    """The gate's refusal, in plain words, before any handler runs:
    a check whose code no installed distribution carries issues no
    verdict — the handler never runs, so no PASS can be minted by
    code nobody can name."""
    return Found(
        lines=[
            f"{command.id}: this check cannot run here — no installed "
            f"GameRight distribution carries its handler module "
            f"({module_name}), so a verdict from this code would name "
            "no install.",
            "A verdict that cannot name the install that produced it "
            "is not a verdict (the judging-installs gate, incorporation "
            "item 5): run the check from an installed distribution — a "
            "pip install of the toolsets — not from a bare source tree.",
        ],
        status="FAIL",
        fields={"error": "judge-unnamed", "handler": module_name},
    )
