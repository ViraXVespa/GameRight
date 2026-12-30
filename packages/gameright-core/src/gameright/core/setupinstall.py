"""``gameright setup install-check``: the install route's read-back.

The documented install route stated ``pip install
gameright`` — and a plain name install against an already
installed older GameRight reports the requirement already
satisfied and changes nothing (issue #782; the witness was a
worker session that sat on 0.2.1 believing it had upgraded,
and read every later stated form off the old version). The
route's commands now carry the upgrade semantics
(``pip install --upgrade ...``); this command is the route's
other half, the read-back the machinery owns: after an
install, read the installed distributions back and judge them
against the expected version, so a stale install is refused in
plain words at install time — naming the installed and the
expected version and the upgrade command that remedies it —
instead of surfacing later as a gate that cannot pass.

The expected version, in the order the route states it:
an explicit ``--expect`` (the route's own stated form);
else the version a GameRight checkout at ``--root`` carries in
its core ``__init__`` (the from-a-checkout route's tree,
read as text, never imported); else the latest published
``gameright-core`` on PyPI, read through
:mod:`gameright.core.statustool`'s seam — the suite publishes
in lockstep on one unified line, so one figure states
every distribution. When no source answers, the verdict is
INFO: the installed versions are named and the distance is
stated as unknown, never a fabricated pass (the status
packet's tool section keeps the same discipline). When no
source answers because the network is unreachable, the
verdict names the offline posture as the cause (issue
#948; reachability.py is the posture's home) — the "no
source" stated form stands, with the one shared condition
stated over it.

Partial installs are the supported shape, so a distribution
that is not installed is a stated fact, never a failure. A
distribution ahead of the expected version is stated as
ahead — a tree build's honest state — and is not a failure
either. What fails is exactly the defect's shape: an
installed distribution behind the expected version, or no
GameRight distribution installed at all (no vacuous pass
over an empty universe). The command writes nothing; its MCP
classification is read.

The read-back's second leg is the registry's (GR #2882).
The version leg judges each distribution's record in
isolation; nothing in it exercises the command surface the
install exists to serve — so a doubled environment (two
copies of one suite distribution standing in different
trees on one path set: an install's own records beside a
coupled checkout's, the shape DD #3082's landing met) read
clean on versions while the registry's load died on the
duplicate at a handed invocation's last act. The leg
therefore reads the distribution census — every suite
distribution's standing records, rooted where each record's
own provenance puts them — and exercises the registry load
in this environment. A distribution standing in two trees
is refused in plain words naming both roots; two records
rooted in the same tree (an editable install's dist-info
beside its own tree's egg-info, the coupled venvs' standing
form) are one package in two metadata forms, stated, not
failed; and a record rooted at a built wheel file is an
artifact standing in the environment (the suite's own
wheelhouse, met by the board's test construction), stated,
not refused — no seat stands in a wheel. The load's own verdict is stated with its command
count; a load that raises the duplicate fails the leg in
the raise's own words, and a load that cannot be exercised
whole for another reason (a provider's third-party
dependency absent — the deps route's judgement, not this
one's) is stated as unexercised, never silently passed.

The check's third subject is the path form (GR #2924): where
no GameRight distribution is installed at all and the running
core stands in a coupled source tree, there is no install to
read back, but there is a consumption to judge — the tree's
own declarations serve the surface by path. The version leg
then reads the tree's declared version, the registry leg
exercises the load (which composes through the path form),
and the lines name the form, the tree, and its HEAD. The
absent-install FAIL stands only where neither an install nor
the path form stands.
"""
from __future__ import annotations

import json
import re
from importlib import metadata
from pathlib import Path
from urllib.parse import unquote, urlparse

from . import reachability, statustool
from .found import Found, _root
from .registry import GROUP_PROVIDERS

METAPACKAGE = "gameright"
_CHECKOUT_INIT = Path("packages/gameright-core/src/gameright/core/__init__.py")
_INIT_VERSION_RE = re.compile(r'__version__\s*=\s*"([^"]+)"')


def suite_dists() -> list[str]:
    """The suite's distributions: the metapackage, then every
    distribution the registry's group providers name — the
    nine the unified version line publishes."""
    dists = {dist for providers in GROUP_PROVIDERS.values() for dist in providers}
    return [METAPACKAGE, *sorted(dists - {METAPACKAGE})]


def _installed_versions() -> dict[str, str | None]:
    """Each suite distribution's installed version, or None
    where it is not installed. The seam the tests plant."""
    versions: dict[str, str | None] = {}
    for dist in suite_dists():
        try:
            versions[dist] = metadata.version(dist)
        except metadata.PackageNotFoundError:
            versions[dist] = None
    return versions


def _checkout_version(root: Path) -> str | None:
    """The version a GameRight checkout at ``root`` carries,
    read from its core ``__init__`` as text — or None where
    the tree is not this suite's checkout."""
    init = root / _CHECKOUT_INIT
    if not init.is_file():
        return None
    match = _INIT_VERSION_RE.search(init.read_text(encoding="utf-8"))
    return match.group(1) if match else None


def _published_latest() -> str | None:
    """PyPI's latest published gameright-core, through
    statustool's read seam — None on any failure."""
    read = statustool._pypi_read(statustool.DIST)
    return read["latest"] if read else None


def expected_version(
    root: Path, expect: str | None
) -> tuple[str | None, str]:
    """(expected version, its source's stated form): the
    route's own --expect first, then the checkout's, then
    the published line's; (None, ...) when none answers."""
    if expect:
        return expect, "named by --expect"
    checkout = _checkout_version(root)
    if checkout is not None:
        return checkout, "the checkout at --root"
    latest = _published_latest()
    if latest is not None:
        return latest, "the latest published release"
    return None, "no source"


def judge(installed: dict[str, str | None], expected: str | None) -> Found:
    """Judge the installed distributions against the expected
    version. Pure over the two reads, so the fixtures plant
    both."""
    lines: list[str] = []
    present = {d: v for d, v in installed.items() if v is not None}
    absent = [d for d, v in installed.items() if v is None]
    if not present:
        return Found(
            lines=[
                "No GameRight distribution is installed in this "
                "environment — there is no install to read back."
            ],
            status="FAIL",
            fields={"installed": 0, "behind": 0},
        )
    if expected is None:
        for dist in suite_dists():
            version = installed.get(dist)
            lines.append(
                f"{dist}: not installed."
                if version is None
                else f"{dist}: installed {version}."
            )
        lines.append(
            "The expected version could not be read from any "
            "source, so no distance is claimed: the versions "
            "above are the install as it stands, unjudged."
        )
        return Found(
            lines=lines,
            status="INFO",
            fields={"installed": len(present), "expected": "unknown"},
        )
    expected_key = statustool._version_key(expected)
    behind: list[str] = []
    current = 0
    ahead = 0
    for dist in suite_dists():
        version = installed.get(dist)
        if version is None:
            lines.append(f"{dist}: not installed.")
            continue
        key = statustool._version_key(version)
        if key is None or expected_key is None:
            lines.append(
                f"{dist}: installed {version}, which this check "
                f"cannot order against the expected {expected} — "
                "the install does not state a version the "
                "route can judge."
            )
            behind.append(dist)
        elif key < expected_key:
            lines.append(
                f"{dist}: installed {version} — behind the "
                f"expected {expected}."
            )
            behind.append(dist)
        elif key > expected_key:
            lines.append(
                f"{dist}: installed {version} — ahead of the "
                f"expected {expected} (a build newer than the "
                "expected line; stated, not a failure)."
            )
            ahead += 1
        else:
            lines.append(f"{dist}: installed {version} — current.")
            current += 1
    for dist in behind:
        lines.append(
            f"Upgrade {dist}: pip install --upgrade {dist} — a "
            "plain pip install reports the installed version "
            "already satisfied and changes nothing."
        )
    fields = {
        "expected": expected,
        "installed": len(present),
        "current": current,
        "ahead": ahead,
        "absent": len(absent),
        "behind": len(behind),
    }
    if behind:
        return Found(lines=lines, status="FAIL", fields=fields)
    return Found(lines=lines, status="PASS", fields=fields)


def _record_root(dist) -> Path:
    """The root one distribution record stands in, read from
    the record's own provenance: a direct_url names the
    source the install came from (a local tree's package
    directory, for the from-a-checkout forms); an egg-info
    stands in its tree's src directory, so its root is that
    directory's parent — the package directory the same
    tree's direct_url names; a plain installed record with
    neither stands in its environment's site-packages, which
    is its place. Roots are compared per distribution, so
    the forms agree across an install's records."""
    try:
        raw = dist.read_text("direct_url.json")
    except Exception:
        raw = None
    if raw:
        try:
            url = json.loads(raw).get("url", "")
        except ValueError:
            url = ""
        parsed = urlparse(url)
        if parsed.scheme == "file":
            return Path(unquote(parsed.path))
    place = Path(str(dist.locate_file("")))
    metadata_dir = getattr(dist, "_path", None)
    if metadata_dir is not None and str(metadata_dir).endswith(
        ".egg-info"
    ):
        # The egg-info stands in its package's src directory;
        # the package directory above it is the root the
        # tree's direct_url records name.
        return place.parent if place.name == "src" else place
    return place


def _installed_locations() -> dict[str, list[Path]]:
    """Each suite distribution's standing record roots, in
    discovery order — every metadata record the environment
    carries for it, rooted by :func:`_record_root`. The seam
    the tests plant."""
    wanted = set(suite_dists())
    locations: dict[str, list[Path]] = {}
    for dist in metadata.distributions():
        name = (dist.metadata["Name"] or "").lower().replace("_", "-")
        if name not in wanted:
            continue
        root = _record_root(dist)
        if root not in locations.setdefault(name, []):
            locations[name].append(root)
    return locations


def _load_exercise() -> tuple[int | None, str | None]:
    """The registry load, exercised in this environment:
    (the command count, None) when it loads, (None, the
    raise's words) when it does not. The seam the tests
    plant."""
    from .registry import load_registry

    try:
        registry = load_registry()
    except Exception as exc:  # the load's refusal is the read
        return None, f"{type(exc).__name__}: {exc}"
    return len(registry.commands()), None


def judge_registry(
    census: dict[str, list[Path]],
    load: tuple[int | None, str | None],
) -> Found:
    """Judge the registry leg over the two planted reads:
    the distribution census and the load exercise. Pure, so
    the fixtures plant both."""
    lines: list[str] = []
    doubled: list[str] = []
    artifacts = 0
    for dist in suite_dists():
        roots = census.get(dist, [])
        trees = [r for r in roots if r.suffix not in (".whl", ".egg")]
        wheels = [r for r in roots if r.suffix in (".whl", ".egg")]
        artifacts += len(wheels)
        for wheel in wheels:
            lines.append(
                f"{dist}: an artifact record stands at "
                f"{wheel} — a built wheel, not a standing "
                "copy; stated, not refused."
            )
        if len(trees) > 1:
            doubled.append(dist)
            lines.append(
                f"{dist}: standing in {len(trees)} trees — "
                + "; ".join(str(root) for root in trees)
                + ". A handed invocation in this environment "
                "meets the distribution twice, and the "
                "registry's load refuses the duplicate — the "
                "second tree stands on the path beside this "
                "install (a coupled checkout's copy is the "
                "standing shape); the path set carries one "
                "copy, or the install does not stand."
            )
        elif trees:
            lines.append(f"{dist}: standing in one place.")
    count, error = load
    fields: dict = {"doubled": len(doubled), "artifacts": artifacts}
    if error is not None and "duplicate command definition" in error:
        lines.append(
            "The registry load refuses this environment: "
            f"{error} — the doubled distribution above is "
            "its ground; no handed invocation can run here "
            "until the path set carries one copy."
        )
        fields["load"] = "refused-duplicate"
        return Found(lines=lines, status="FAIL", fields=fields)
    if doubled:
        fields["load"] = "doubled"
        return Found(lines=lines, status="FAIL", fields=fields)
    if error is not None:
        lines.append(
            "The registry load could not be exercised whole "
            f"in this environment ({error}) — stated, not "
            "judged here: a provider's own dependencies are "
            "the deps route's judgement (gameright prove "
            "deps), and the census above stands clean."
        )
        fields["load"] = "unexercised"
        return Found(lines=lines, status="INFO", fields=fields)
    lines.append(
        f"The registry loads whole in this environment: "
        f"{count} commands, each definition standing once."
    )
    fields["load"] = "loaded"
    fields["commands"] = count
    return Found(lines=lines, status="PASS", fields=fields)


def _coupled_tree() -> Path | None:
    """The coupled source tree the running core stands in, or
    None where no tree stands (registry.pathfind's read). The
    seam the tests plant."""
    from .registry.pathfind import coupled_tree

    return coupled_tree()


def _tree_distributions(root: Path) -> list[str]:
    """The distribution names a tree's own declarations name:
    the root project's, then each ``packages/*/`` project's,
    read as text in the tree's order."""
    names: list[str] = []
    candidates = [root / "pyproject.toml"]
    packages_dir = root / "packages"
    if packages_dir.is_dir():
        candidates += sorted(packages_dir.glob("*/pyproject.toml"))
    for path in candidates:
        table = _project_table(path)
        if table is not None:
            name = table.get("name")
            if isinstance(name, str) and name and name not in names:
                names.append(name)
    return names


def _project_table(path: Path) -> dict | None:
    """A pyproject's [project] table, read as data."""
    import tomllib

    if not path.is_file():
        return None
    try:
        with path.open("rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return None
    project = data.get("project")
    return project if isinstance(project, dict) else None


def _tree_head(root: Path) -> str | None:
    """A tree's HEAD, named by git — None where it cannot be
    named (no repository, no git), never fabricated."""
    import subprocess

    try:
        run = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    head = run.stdout.strip()
    return head if run.returncode == 0 and head else None


def _path_form_check(root: Path, tree: Path, expect: str | None) -> Found:
    """The read-back where no distribution is installed and a
    coupled tree stands (GR #2924): the check's subject is the
    path form — the tree's declared version is the version leg,
    and the registry leg exercises the load, which now composes
    through the path form. The lines name the form, the tree,
    and its HEAD; the absent-install FAIL stands only where
    neither an install nor the path form stands."""
    version = expect or _checkout_version(tree)
    head = _tree_head(tree)
    lines = [
        "No GameRight distribution is installed in this "
        "environment; a coupled tree stands, so the check's "
        "subject is the path form, not an install.",
        f"Coupled tree: {tree}"
        + (f" at {head}." if head else " (its HEAD could not be named)."),
    ]
    if version is not None:
        lines.append(
            f"The tree declares version {version}"
            + (" (named by --expect)." if expect else ".")
        )
    for dist in _tree_distributions(tree):
        lines.append(f"{dist}: served by path from the tree.")
    registry_found = judge_registry(
        _installed_locations(), _load_exercise()
    )
    lines.extend(registry_found.lines)
    fields: dict = {
        "form": "path",
        "tree": str(tree),
        "installed": 0,
    }
    if head:
        fields["head"] = head
    if version is not None:
        fields["expected"] = version
    for key, value in registry_found.fields.items():
        fields[f"registry_{key}"] = value
    if registry_found.status == "FAIL":
        status = "FAIL"
    elif version is None or registry_found.status == "INFO":
        status = "INFO"
    else:
        status = "PASS"
    return Found(lines=lines, status=status, fields=fields)


def build_install_check(root: Path, expect: str | None = None) -> Found:
    """The read-back over this environment: resolve the
    expected version, read the installed distributions back,
    and judge the two against each other. Where no
    distribution is installed and a coupled tree stands, the
    path form is the subject instead (GR #2924)."""
    installed = _installed_versions()
    if not any(version is not None for version in installed.values()):
        tree = _coupled_tree()
        if tree is not None:
            return _path_form_check(root, tree, expect)
    expected, source = expected_version(root, expect)
    found = judge(installed, expected)
    registry_found = judge_registry(
        _installed_locations(), _load_exercise()
    )
    found.lines.extend(registry_found.lines)
    for key, value in registry_found.fields.items():
        found.fields[f"registry_{key}"] = value
    if registry_found.status == "FAIL":
        found.status = "FAIL"
    elif found.status == "PASS" and registry_found.status == "INFO":
        found.status = "INFO"
    if expected is not None:
        found.fields["expected_source"] = source
    elif reachability.offline():
        # The chain ended at no source because the network
        # is unreachable (issue #948): the verdict names the
        # posture as the shared cause, in the shared words,
        # instead of leaving "no source" to read as a local
        # absence. The stated form itself stands untouched
        # — the posture is the cause stated over it.
        found.fields["posture"] = reachability.OFFLINE
        found.lines.append(
            "The expected version's published source did not "
            f"answer — {reachability.posture_line()}, so the "
            "published line could not be read and the distance "
            "stands unknown."
        )
    return found


def install_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup install-check``."""
    found = build_install_check(
        _root(ctx), getattr(ctx.args, "expect", None)
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
