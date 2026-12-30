from __future__ import annotations
import re
from dataclasses import dataclass


COUPLING_REL = "coupling.toml"


COUPLING_TOOL_REL = "tools/coupling.py"


GUARD_TOOL_REL = "tools/affected_tests.py"


AFFECTED_REL = "design/affected.yaml"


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
    name the path step binds its checkout path to, so
    a coupling pass runs against the one partner it names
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
    partner's declared name. The root entry stated by
    its path alone would name ``.`` — a distribution no
    tree carries under that name, so a version report standing on it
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
