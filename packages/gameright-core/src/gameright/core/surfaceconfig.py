"""Per-surface protocol configuration: the derivation (issue #2049).

A surface's protocol set — the agents file, its path file,
and the protocols it reads with the path — is declared in
design/routes.yaml in places that must agree: boot.paths,
requires, surface_config's per-surface settings, and
boot_max, the boot read set hand-composed from the first
two. This module derives the configured set from the
declared setup, so the agreement is the machinery's to
judge rather than a hand composition: prove's boot check
compares the derivation against boot_max and names every
difference in both directions — a doc a surface's boot
loads that its setup did not select, and a doc its setup
selects that its boot set omits.

A surface named in surface_config that is not a boot
path is an instance: it declares the surface whose set
it runs with an ``inherits:`` line in its entry, and
derives that surface's set. A surface carrying
configuration — a requires set, surface_config settings —
with no boot path and no inheritance holds effect the
derivation cannot resolve, and the check names it.
"""
from __future__ import annotations


def _mapping(data: dict, key: str) -> dict:
    value = data.get(key) if isinstance(data, dict) else None
    return value if isinstance(value, dict) else {}


def _boot_paths(data: dict) -> dict[str, str]:
    paths = _mapping(data, "boot").get("paths")
    if not isinstance(paths, dict):
        return {}
    return {
        str(name): path
        for name, path in paths.items()
        if isinstance(path, str)
    }


def _agents_file(data: dict) -> str:
    agents = _mapping(data, "boot").get("agents")
    return agents if isinstance(agents, str) and agents else "AGENTS.md"


def _requires(data: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for name, listed in _mapping(data, "requires").items():
        if isinstance(listed, list):
            out[str(name)] = [
                item for item in listed if isinstance(item, str)
            ]
    return out


def inherits_map(data: dict) -> dict[str, str]:
    """{instance surface: the surface whose set it runs},
    from the inherits: lines in surface_config entries."""
    out: dict[str, str] = {}
    for name, spec in _mapping(data, "surface_config").items():
        if isinstance(spec, dict) and isinstance(spec.get("inherits"), str):
            out[str(name)] = spec["inherits"]
    return out


def configured_protocol_sets(data: dict) -> dict[str, list[str]]:
    """{surface: its configured protocol set, in boot order},
    derived from the declared setup: the agents file, the
    surface's path file, then the protocols its requires
    names. An instance surface (a surface_config inherits:
    line) derives the set of the surface it inherits."""
    paths = _boot_paths(data)
    requires = _requires(data)
    agents = _agents_file(data)
    sets: dict[str, list[str]] = {}
    for name, path in paths.items():
        ordered: list[str] = []
        for item in (agents, path, *requires.get(name, [])):
            if item not in ordered:
                ordered.append(item)
        sets[name] = ordered
    for name, target in inherits_map(data).items():
        if name not in sets and target in sets:
            sets[name] = list(sets[target])
    return sets


def surface_configuration_problems(data: dict) -> list[str]:
    """The derivation defects in a tree's declared setup,
    in plain words: configuration with no declared set,
    an inheritance naming no boot path, and boot_max's
    hand-kept read sets disagreeing with the derived
    sets in either direction."""
    problems: list[str] = []
    paths = _boot_paths(data)
    requires = _requires(data)
    config = _mapping(data, "surface_config")
    inherits = inherits_map(data)
    sets = configured_protocol_sets(data)
    for name in sorted(requires):
        if name not in paths and name not in inherits:
            problems.append(
                f"surface configuration: {name} declares a requires "
                "set in design/routes.yaml but has no boot path and "
                "inherits no surface's set — its protocol set is "
                "not declared"
            )
    for name in sorted(config):
        if name not in paths and name not in inherits:
            problems.append(
                f"surface configuration: {name} carries surface_config "
                "settings in design/routes.yaml but has no boot path "
                "and inherits no surface's set — its settings have "
                "effect while its protocol set is declared nowhere"
            )
    for name, target in sorted(inherits.items()):
        if target not in paths:
            problems.append(
                f"surface configuration: {name} inherits {target!r}, "
                "which is not a boot path in design/routes.yaml — "
                "the set it runs is not declared"
            )
    boot_max = data.get("boot_max") if isinstance(data, dict) else None
    if isinstance(boot_max, dict):
        for name, listed in sorted(boot_max.items()):
            if name not in sets or not isinstance(listed, list):
                continue
            declared = [item for item in listed if isinstance(item, str)]
            for posix in sorted(set(declared) - set(sets[name])):
                problems.append(
                    f"surface configuration: boot_max loads {posix} "
                    f"for surface {name}, which its declared setup "
                    "does not select"
                )
            for posix in sorted(set(sets[name]) - set(declared)):
                problems.append(
                    f"surface configuration: surface {name}'s setup "
                    f"selects {posix}, but its boot_max read set "
                    "omits it"
                )
    return problems
