from __future__ import annotations
import tomllib
from pathlib import Path
from .forms import AFFECTED_REL, COUPLING_REL, COUPLING_TOOL_REL, CiForm, CoupledForm, DEFAULT_PYTHON, GUARD_TOOL_REL, HomeForm, _GUARD_BLOCK_RE, _GUARD_KEY_RE, _PYTHON_RE, _package_dist, _repository_slug
from ..found import _subset_scan_problem, parse_routes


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


def _declared_guards(root: Path) -> tuple[frozenset[str] | None, str]:
    """(guard names, problem) — the registry a tree's
    affected declaration names (issue #2112): the ``guards:``
    mapping of ``design/affected.yaml``, read in the form
    the prove judge takes it (the subset grammar
    ``parse_routes`` reads, the scan naming a line it
    cannot use). None names when the declaration does not
    stand, or stands without a guards mapping — the
    registry then stands wherever it stood before, in the
    guard tool's own text. A declaration that stands but
    cannot be read is the problem, in plain words."""
    path = root / AFFECTED_REL
    if not path.is_file():
        return None, ""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return None, (
            f"{AFFECTED_REL} could not be read ({exc}), so "
            "the guards it declares cannot be told."
        )
    problem = _subset_scan_problem(text, "affected", lambda line: line[:80])
    if problem:
        return None, f"{AFFECTED_REL} is not readable: {problem}."
    guards = parse_routes(text).get("guards")
    if not isinstance(guards, dict) or not guards:
        return None, ""
    return frozenset(str(name) for name in guards), ""


def _read_guards(root: Path) -> tuple[frozenset[str], list[str]]:
    """The guard names a tree's guard registry declares.

    The registry's home is the tree's affected declaration
    where the tree carries one (issue #2112): its
    ``guards:`` mapping names each guard, in the form the
    prove judge reads. A tree that has not adopted the
    declaration declares its registry in the guard tool's
    text, read as it always was: the generator never
    imports the tree's code. A tree with no guard tool
    declares no guards; a guard tool whose registry no
    read can find is a broken declaration.
    """
    declared, problem = _declared_guards(root)
    if problem:
        return frozenset(), [problem]
    if declared is not None:
        return declared, []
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
