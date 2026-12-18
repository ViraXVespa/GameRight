"""The coupled-tree form a tree declares for its generated CI.

Detection for :mod:`gameright.core.cisetup`'s generation
(issue #806): the shapes a coupled consumer's standing
workflow carries that the published-install generation did
not emit — the coupling installs, and the guard-gated job
shape — read from the declarations the tree itself commits,
so generation can carry the tree's form instead of silently
reverting it at a regeneration.

Two declarations, both the tree's own:

- **The coupling declaration** (``coupling.toml`` at the
  tree's root, the house coupling pattern): a partner the
  tree *consumes* — a partner entry carrying ``packages`` —
  whose name or URL names gameright makes the tree a coupled
  consumer of the harness. The generated jobs then check the
  partner out beside the tree and install its toolsets
  editable from that checkout through the tree's own
  coupling tool (``tools/coupling.py``, which the pattern
  has every coupled tree carry), so CI judges with the
  partner's live main — the same tree a coupled workstation
  judges with — and no job keeps a published-copy route.
  The entry's ``packages`` name the toolsets the tree
  consumes, and generation stands each job surface on
  that list (issue #826): a surface whose check a toolset
  the declaration does not consume registers is not
  wired. The install itself no longer stands on that
  list: the coupling setup derives what it installs from
  the partner tree's own declaration (issue #1004), so a
  distribution joining the partner enters every coupled
  install with no consumer's list changing by hand — the
  declared list remains the tree's statement of what it
  consumes, which is what the surface wiring reads.
  The declaration's optional ``[ci]`` table carries the one
  CI fact no other declaration names: ``python``, the
  interpreter version the tree's jobs run (the version its
  suite tests). Absent, the generator's standing default
  stands.
- **The guard registry** (``tools/affected_tests.py``): a
  tree carrying the guard tool declares, in its registry,
  which surfaces a change can stale. A plain job whose
  surface the registry names is gated on the change
  touching that surface's inputs, and a not-touched job
  reports a skip verdict, so its green reads as a skip
  rather than a pass. The registry's keys are read from the
  file's text — the generator emits text and never imports
  the tree's code — under the surface key's own spelling
  rule (``code-map`` is guarded as ``code_map``).

The home form is no declaration at all: a tree carrying
the harness source (``packages/gameright-*/pyproject.toml``)
is the harness's own tree — the partner every coupling
names — and its generated jobs install gameright from the
checkout itself (issue #902), so the tree is judged by its
own build. The read stands ahead of the coupling read:
such a tree is never a consumer of itself.

A declaration that stands but cannot be read — an
unparseable coupling file, a consuming partner missing
its URL, branch or directory, a coupling tool the tree
does not carry, a guard tool with no readable registry —
is a problem in plain words, and generation refuses on
it: a broken declaration is reported, never silently
defaulted past, the rule every ``setup ci`` detection
keeps.
"""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

COUPLING_REL = "coupling.toml"
COUPLING_TOOL_REL = "tools/coupling.py"
GUARD_TOOL_REL = "tools/affected_tests.py"

# The interpreter the generated jobs run when the tree
# declares no version of its own: the standing default the
# published form has always emitted.
DEFAULT_PYTHON = "3.12"

_PYTHON_RE = re.compile(r"^\d+\.\d+$")
_GUARD_BLOCK_RE = re.compile(
    r"GUARD_INPUTS[^=]*=\s*\{(.*?)\n\}", re.DOTALL
)
_GUARD_KEY_RE = re.compile(r'^\s*"([A-Za-z0-9_]+)"\s*:', re.MULTILINE)


@dataclass(frozen=True)
class CoupledForm:
    """One tree's coupled-consumer form, as declared.

    ``repository`` is the partner's GitHub slug (owner/name),
    read from the declared URL; ``branch`` the partner branch
    the jobs check out; ``checkout_path`` where the partner
    stands beside the tree in CI (``.coupling/<dir>``);
    ``version_dist`` the distribution whose version the
    report step names — the first declared package's
    distribution name (see :func:`_package_dist`: a package
    path's last component, or, for the root entry, the
    partner's declared name), the partner's core dist,
    whose version is the tree's because the partner's
    packages release together;
    ``packages`` the declared packages' distribution
    names — the toolsets the tree declares it consumes,
    the list generation stands each job surface on
    (issue #826);
    ``python`` the interpreter version the jobs run;
    ``partner_name`` the partner's declared name — the
    name the install step binds its checkout path to, so
    a setup pass runs against the one partner it names
    and speaks only about that tree (issue #1004).
    """

    repository: str
    branch: str
    checkout_path: str
    version_dist: str
    python: str
    packages: frozenset[str] = frozenset()
    partner_name: str = ""


@dataclass(frozen=True)
class HomeForm:
    """The harness's own tree's form (issue #902).

    Not a declaration: a tree carrying the harness source
    (``packages/gameright-*/pyproject.toml``) is the tree
    every coupling names as its partner, so its generated
    jobs install gameright from the checkout itself — the
    judge and the judged are the same product, and the
    judge's source is the checkout. No fields: the form
    carries no tree-specific fact the renders need (the
    install is the tree's own layout, and the version
    report names the checkout's own version and head).
    """


# The form a tree's generated CI takes: a coupled
# consumer's declared form, the harness's own tree's home
# form, or neither — the published form, which is the
# absence of a form object.
CiForm = CoupledForm | HomeForm | None


def guard_name(surface: str) -> str:
    """A surface key's spelling in a guard registry."""
    return surface.replace("-", "_")


def _package_dist(entry: object, partner_name: str) -> str:
    """One declared package's distribution name.

    A package path's last component — the partner's package
    trees are named for their distributions — except the
    root entry (``.``): the package at the partner's root is
    the partner itself, and its distribution carries the
    partner's declared name. The root entry denominated by
    its path alone would name ``.`` — a distribution no
    install carries, so a version report standing on it
    names nothing (issue #849).
    """
    path = str(entry).rstrip("/")
    if path == ".":
        return partner_name
    return path.split("/")[-1]


def _repository_slug(url: str) -> str | None:
    """The GitHub slug (owner/name) a partner URL names."""
    text = url.strip().rstrip("/")
    if text.endswith(".git"):
        text = text[: -len(".git")]
    if "://" in text:
        parts = text.split("://", 1)[1].split("/")
        if len(parts) < 3:
            return None
        return "/".join(parts[-2:])
    if "@" in text and ":" in text:
        tail = text.split(":", 1)[1].split("/")
        if len(tail) < 2:
            return None
        return "/".join(tail[-2:])
    return None


def _read_coupling(root: Path) -> tuple[CoupledForm | None, list[str]]:
    """The coupled form a tree's coupling declaration names.

    (form, problems): the form stands only where a partner
    the tree consumes names gameright — a partner entry
    carrying ``packages``. A tree whose partners are
    advancement-only (it consumes no partner code) declares
    no coupled form, and neither does a tree with no
    coupling file at all.
    """
    path = root / COUPLING_REL
    if not path.is_file():
        return None, []
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        return None, [
            f"{COUPLING_REL} could not be read as a coupling "
            f"declaration ({exc}), so the tree's CI form cannot "
            "be told from it."
        ]
    partners = data.get("partner")
    if partners is None:
        partners = []
    if not isinstance(partners, list):
        return None, [
            f"{COUPLING_REL} declares its partners in a shape "
            "the coupling pattern does not carry (partner is "
            "not a list of tables), so the tree's CI form "
            "cannot be told from it."
        ]
    consumer = None
    for entry in partners:
        if not isinstance(entry, dict):
            continue
        packages = entry.get("packages")
        if not isinstance(packages, list) or not packages:
            continue
        name = str(entry.get("name", ""))
        url = str(entry.get("url", ""))
        if "gameright" in name.lower() or "gameright" in url.lower():
            consumer = entry
            break
    if consumer is None:
        return None, []
    problems: list[str] = []
    url = consumer.get("url")
    branch = consumer.get("branch")
    directory = consumer.get("dir")
    for key, value in (("url", url), ("branch", branch), ("dir", directory)):
        if not isinstance(value, str) or not value.strip():
            problems.append(
                f"{COUPLING_REL}'s gameright partner declares no "
                f"{key}, so the coupled CI form cannot name what "
                "its jobs check out."
            )
    partner_name = str(consumer.get("name", "")).strip()
    if not partner_name and any(
        str(entry).rstrip("/") == "." for entry in consumer["packages"]
    ):
        problems.append(
            f"{COUPLING_REL}'s gameright partner declares its "
            "root package ('.') but no name, so the coupled CI "
            "form cannot name the partner's own distribution — "
            "the one its version report stands on."
        )
    elif not partner_name:
        problems.append(
            f"{COUPLING_REL}'s gameright partner declares no "
            "name, so the coupled CI form cannot name the "
            "partner its install step binds the checkout path "
            "to (issue #1004)."
        )
    slug = _repository_slug(url) if isinstance(url, str) else None
    if isinstance(url, str) and url.strip() and slug is None:
        problems.append(
            f"{COUPLING_REL}'s gameright partner URL ({url}) "
            "names no repository the coupled CI form can check "
            "out (an owner/name GitHub URL is the shape the "
            "coupling's CI form reads)."
        )
    if not (root / COUPLING_TOOL_REL).is_file():
        problems.append(
            f"{COUPLING_REL} declares a consumed gameright "
            f"partner, but the tree carries no {COUPLING_TOOL_REL} "
            "— the coupling pattern has every coupled tree "
            "carry its coupling tool, and the coupled CI form "
            "installs through it."
        )
    python = DEFAULT_PYTHON
    ci_table = data.get("ci")
    if ci_table is not None:
        if not isinstance(ci_table, dict):
            problems.append(
                f"{COUPLING_REL}'s [ci] table is not a table, "
                "so the CI form it declares cannot be read."
            )
        else:
            declared = ci_table.get("python")
            if declared is not None:
                if not isinstance(declared, str) or not _PYTHON_RE.match(
                    declared.strip()
                ):
                    problems.append(
                        f"{COUPLING_REL}'s [ci] python "
                        f"({declared!r}) is not a version the "
                        "generated jobs can run (the shape is "
                        "a major.minor version, as a string)."
                    )
                else:
                    python = declared.strip()
    if problems:
        return None, problems
    packages = consumer["packages"]
    declared = frozenset(
        _package_dist(entry, partner_name) for entry in packages
    )
    version_dist = _package_dist(packages[0], partner_name)
    return (
        CoupledForm(
            repository=slug,
            branch=str(branch),
            checkout_path=f".coupling/{str(directory).strip('/')}",
            version_dist=version_dist,
            python=python,
            packages=declared,
            partner_name=partner_name,
        ),
        [],
    )


def _read_guards(root: Path) -> tuple[frozenset[str], list[str]]:
    """The guard names a tree's guard registry declares.

    The registry is read from the guard tool's text: the
    generator never imports the tree's code. A tree with no
    guard tool declares no guards; a guard tool whose
    registry no read can find is a broken declaration.
    """
    path = root / GUARD_TOOL_REL
    if not path.is_file():
        return frozenset(), []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return frozenset(), [
            f"{GUARD_TOOL_REL} could not be read ({exc}), so "
            "the guards it declares cannot be told."
        ]
    block = _GUARD_BLOCK_RE.search(text)
    keys = (
        frozenset(_GUARD_KEY_RE.findall(block.group(1))) if block else frozenset()
    )
    if not keys:
        return frozenset(), [
            f"{GUARD_TOOL_REL} declares no readable guard "
            "registry (a GUARD_INPUTS mapping naming each "
            "guard), so the guards the tree declares cannot "
            "be told from it."
        ]
    return keys, []


def _carries_harness_source(root: Path) -> bool:
    """Whether the tree carries the harness source: any
    ``packages/gameright-*/pyproject.toml`` standing in it
    — the same test the prove job's fallback applies at
    run time (issue #502), read here at generation time.
    """
    packages = root / "packages"
    if not packages.is_dir():
        return False
    return any(
        (path / "pyproject.toml").is_file()
        for path in packages.glob("gameright-*")
    )


def detect_ci_form(
    root: Path,
) -> tuple[CiForm, frozenset[str], list[str]]:
    """(form, guard names, problems) for a tree.

    The two declarations are independent: a tree may carry
    either, both, or neither. The home read is not a
    declaration but the tree's identity, and it stands
    ahead of the coupling read: a tree carrying the
    harness source is the partner every coupling names,
    never a consumer of itself, so its form is the home
    form whatever its coupling file says — the file's
    problems are still reported below. Problems from
    either read are the caller's to refuse on —
    generation stands on the declarations it emits, so a
    broken one is reported rather than defaulted past.
    """
    form, coupling_problems = _read_coupling(root)
    guards, guard_problems = _read_guards(root)
    if _carries_harness_source(root):
        return HomeForm(), guards, coupling_problems + guard_problems
    return form, guards, coupling_problems + guard_problems
