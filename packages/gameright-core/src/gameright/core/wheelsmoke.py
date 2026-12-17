"""The wheelhouse smoke's expectation, derived from the registry itself.

The wheelhouse CI job installs the metapackage from the built wheels
and must find the full federated registry. What "full" means is not a
number or a group list written into the workflow: the count and the
groups are derived here from the loaded registry's own records — its
per-group command lists, cross-checked against its total, and the
federation's declared shape (``GROUP_PROVIDERS``). A registry that
grows needs no hand-edit in CI, and a provider missing from the
install fails loudly instead of silently shrinking the surface the
smoke exercises (issue #335: a check that passes by absence is false
proof).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from . import platformfact
from .registry import GROUP_NAMES, GROUP_PROVIDERS, Registry


def derive_expectation(registry: Registry) -> tuple[int, tuple[str, ...]]:
    """The (command count, groups to exercise) a full install must yield.

    The count is the registry's own total, cross-checked against the
    sum of its per-group records. The groups are every group with at
    least one installed command, in display order. A group the
    federation declares (``GROUP_PROVIDERS``) but no installed command
    serves means a provider distribution is missing from the install —
    that fails here in plain words rather than shortening the list.
    """
    commands = registry.commands()
    if not commands:
        raise AssertionError(
            "the installed registry holds no commands at all — "
            "the wheelhouse install is broken, not merely small"
        )
    per_group = {name: registry.commands(name) for name in GROUP_NAMES}
    by_group_total = sum(len(group_commands) for group_commands in per_group.values())
    if by_group_total != len(commands):
        raise AssertionError(
            f"the registry's records disagree: {len(commands)} commands "
            f"in total but {by_group_total} across its groups"
        )
    unserved = [name for name in GROUP_PROVIDERS if not per_group[name]]
    if unserved:
        raise AssertionError(
            "groups the federation declares but no installed command "
            "serves: "
            + ", ".join(unserved)
            + " — a provider distribution is missing from this install "
            "(see GROUP_PROVIDERS in gameright.core.registry)"
        )
    groups = tuple(name for name in GROUP_NAMES if per_group[name])
    return len(commands), groups


def exercise_groups(groups: tuple[str, ...]) -> None:
    """Run ``gameright <group> about`` for each group, as the old loop did."""
    executable = platformfact.sibling_program("gameright")
    for group in groups:
        result = subprocess.run(
            [str(executable), group, "about"],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise AssertionError(
                f"'gameright {group} about' failed with exit code "
                f"{result.returncode}: {result.stderr.strip()}"
            )
        print(f"group OK: {group}")


def main() -> int:
    from .registry import load_registry

    count, groups = derive_expectation(load_registry())
    print(f"registry OK: {count} commands")
    exercise_groups(groups)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
