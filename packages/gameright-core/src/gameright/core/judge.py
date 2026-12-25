"""The judging install: which installed distribution produced a verdict.

Local verdicts come from whichever install a wrapper locates,
standing on different versions and registries (the incorporation
proposal's judging-installs exhibit, adoption item 5). A verdict
that does not name the install that produced it cannot be weighed:
a PASS from an install too old to carry the surface it judged is
the vacuous pass in install shape, the #64 doctrine's twin. This
module is the floor the proposal names — not a minimum version
(the house installs latest-always and pins nothing; an older
install that names itself and carries the surface judges
legitimately), but nameability plus coverage:

- ``judge_for`` derives the judging install at run time from the
  running interpreter's installed distribution metadata — never a
  string the caller supplies. No distribution carries a handler
  module → no judge (``None``).
- The gate (``dispatch``, the one handler-invocation layer both
  dispatch paths — CLI and MCP server — pass through) refuses in
  plain words, before the handler runs, when there is no judge; a
  gated verdict that runs carries the judge on its RESULT line —
  ``judged_by``, ``judge_version``, ``judge_via``. (The doc roadmap
  handler gates its own ``check`` in-handler; the dispatch gate
  binds only the prove group, so no verdict is stamped twice.)
- A judge also carries its provenance: the source an install
  records for itself (its ``direct_url`` — the checkout a
  land-and-review install was built from, editable or not).
  ``judge_currency`` weighs that source's head against the tree
  under judgment: a judge standing behind the tree it judges
  reads the tree's declarations with yesterday's readers, and
  its verdicts are the instrument's findings, not the tree's
  (issue #1761). A consumer that weighs a verdict reads the
  currency with it; a judge that cannot establish its
  provenance stands ``unknown``, never silently current.
"""
from __future__ import annotations

import importlib
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

from . import readonly
from .found import Found, RootRefusal
from .registry import GROUP_PROVIDERS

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
    recs = dist_records() if records is None else records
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


def _git(path: Path, *args: str) -> tuple[int, str]:
    """(returncode, stdout) for one git read at path; (-1, "")
    when git itself cannot be run."""
    try:
        result = subprocess.run(
            ["git", "-C", str(path), *args],
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.SubprocessError):
        return -1, ""
    return result.returncode, result.stdout


def source_head(judge: Judge) -> str | None:
    """The head commit of the checkout the judge's install
    records as its source, or None when the install records
    no source or the source's head cannot be read (no git
    tree stands there, or git cannot run)."""
    if judge.source is None:
        return None
    code, out = _git(judge.source, "rev-parse", "--verify", "--quiet", "HEAD")
    if code != 0:
        return None
    return out.strip() or None


def judge_currency(
    judge: Judge, root: Path
) -> tuple[str, str | None, str | None]:
    """(currency, source_head, tree_head) — the judging
    install's standing against the tree under judgment at
    root, weighed in the tree's own history:

    - ``current`` — the source head is the tree's head, or
      stands ahead of it (the judge's readers are the newer
      form; the readers read older declarations by design,
      so an ahead judge judges an older tree soundly);
    - ``stale`` — the source head stands behind the tree's
      head on the tree's own line: landings the tree carries
      changed — or may have changed — the readers this judge
      reads the tree's declarations with, so its verdicts are
      the instrument's findings, not the tree's;
    - ``unknown`` — either head cannot be read, or the two
      stand on lines neither contains (a diverged checkout,
      another repo's tree): provenance the read cannot
      establish is named, never silently weighed as current.
    """
    code, out = _git(root, "rev-parse", "--verify", "--quiet", "HEAD")
    tree_head = out.strip() if code == 0 and out.strip() else None
    head = source_head(judge)
    if head is None or tree_head is None:
        return "unknown", head, tree_head
    if head == tree_head:
        return "current", head, tree_head
    behind, _ = _git(root, "merge-base", "--is-ancestor", head, tree_head)
    if behind == 0:
        return "stale", head, tree_head
    ahead, _ = _git(root, "merge-base", "--is-ancestor", tree_head, head)
    if ahead == 0:
        return "current", head, tree_head
    return "unknown", head, tree_head


def is_verdict_command(command) -> bool:
    """Whether a command's dispatch is gated: the prove group's
    commands, the shared about listing exempt."""
    return command.group == "prove" and command.handler != ABOUT_HANDLER


def verdict_fields(judge: Judge) -> dict:
    """The RESULT fields a gated verdict carries: its judge, named."""
    return {
        "judged_by": judge.dist,
        "judge_version": judge.version,
        "judge_via": judge.via,
    }


def dispatch(command, handler, ctx) -> tuple[str, dict]:
    """Invoke one command's handler under the dispatch gates.

    The shared handler-invocation layer: the CLI and the MCP server
    both call the handler through here, so a verdict is gated and
    stamped identically by either door (issue #533). A gated command
    whose judge cannot be named refuses in plain words before the
    handler runs; a gated verdict that runs carries its judge in
    its fields; a handler's no-root refusal (``RootRefusal``)
    answers the same way. Ungated commands pass through untouched,
    and a handler that gates itself (the doc roadmap ``check``) is
    never stamped twice — the gate binds only the prove group.

    Ahead of it stands the read-only posture's gate
    (``readonly.gate``, issue #1123): on a tree whose scenario
    block records ``read_only: true``, an acting call takes its
    stated read form (the gate forces the form's arguments
    and says so) or stands down by name, before any handler
    runs — so no acting surface writes on a read-only tree by
    accident of never having been asked, by either door.
    """
    posture = readonly.gate(command, ctx)
    if posture is not None:
        ctx.out.extend(posture.lines)
        return posture.status, posture.fields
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
        # The no-root refusal (issue #137), same words by either door.
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-root"}
    if gated:
        fields = {**fields, **verdict_fields(identity)}
    # #1942: sizes, by the surface.
    if command.id in ("prove file-cap", "prove docs-size", "prove script-cap", "prove baselines"):
        try:
            from gameright.prove.surfacegate import quiet_for_surface
        except ImportError:
            quiet_for_surface = None
        if quiet_for_surface is not None:
            root = Path(getattr(ctx.args, "root", None) or ".")
            status, kept, fields = quiet_for_surface(root, status, list(getattr(ctx.out, "_lines", [])), fields)
            if hasattr(ctx.out, "_lines"):
                ctx.out._lines[:] = kept
    return status, fields


def unnamed_refusal(command, module_name: str) -> Found:
    """The gate's refusal, in plain words, before any handler runs:
    no PASS can be minted by code nobody can name."""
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
