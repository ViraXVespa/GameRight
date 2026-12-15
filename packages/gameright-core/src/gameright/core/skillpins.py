"""The suites' version pins, read where they stand
(issue #778).

Half of ``gameright.core.skillregistry``'s check: every
standing version pin on a bundled skill, gathered from
its site and resolved against the store's declared
versions by the registry. Pins stand in denominated
forms, each read where it lives:

- the flowstore table — the flowstore suite's
  ``EXPECTED_VERSIONS``, data, imported by the registry
  suite and handed to the check with its site name (it
  does not pass through this extractor);
- the lookup assert — a suite asserting ``.version``
  equal to an integer on a name bound by a store lookup
  (``next(... for s in load_skills() if s.name == ...)``,
  directly or through a module helper returning one);
- the handler echo — a suite asserting
  ``fields["version"]`` on a ``doc skills`` run whose
  context names the skill (a ``_ctx("name", ...)``
  call, or ``SimpleNamespace(name="name")``);
- the listing denomination — a suite asserting a
  listing line of the handler's own shape,
  ``name (vN) — ...``, stands in the output.

The extractor reads a suite's source under exactly
those forms and no others: a version assert on a name
bound any other way (a ``parse_skill`` fixture, say) is
not a pin on the store and is not gathered. A pin
naming a skill the store does not carry, or a version
the skill does not stand at, is the registry's failure
to name — this module only gathers.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass

_LOADERS = ("load_skills",)
_LISTING_PIN = re.compile(r"^([a-z][a-z0-9-]*) \(v(\d+)\) — ")


@dataclass(frozen=True)
class Pin:
    """One standing version pin, read at its site."""

    skill: str
    version: int
    site: str


def _lookup_skill_name(node: ast.AST) -> str | None:
    """The skill a store-lookup expression names, or None.

    The shape: ``next(<gen> for VAR in load_skills() if
    VAR.name == "NAME")`` — the suites' one way of pulling
    a named skill out of the store.
    """
    if not isinstance(node, ast.Call):
        return None
    if not (isinstance(node.func, ast.Name) and node.func.id == "next"):
        return None
    if not node.args or not isinstance(node.args[0], ast.GeneratorExp):
        return None
    gen = node.args[0]
    if len(gen.generators) != 1:
        return None
    clause = gen.generators[0]
    if not (
        isinstance(clause.iter, ast.Call)
        and isinstance(clause.iter.func, ast.Name)
        and clause.iter.func.id in _LOADERS
    ):
        return None
    if not isinstance(clause.target, ast.Name):
        return None
    var = clause.target.id
    for condition in clause.ifs:
        if (
            isinstance(condition, ast.Compare)
            and isinstance(condition.left, ast.Attribute)
            and condition.left.attr == "name"
            and isinstance(condition.left.value, ast.Name)
            and condition.left.value.id == var
            and len(condition.ops) == 1
            and isinstance(condition.ops[0], ast.Eq)
            and len(condition.comparators) == 1
            and isinstance(condition.comparators[0], ast.Constant)
            and isinstance(condition.comparators[0].value, str)
        ):
            return condition.comparators[0].value
    return None


def _int_constant(node: ast.AST) -> int | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return node.value
    return None


def _is_assert_call(node: ast.Call, method: str) -> bool:
    return (
        isinstance(node.func, ast.Attribute)
        and node.func.attr == method
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "self"
    )


def extract_pins(source: str, site: str) -> list[Pin]:
    """Every standing version pin in one suite's source.

    ``site`` denominates the file (its module name); each
    pin's site names the file and the function it stands
    in. The forms are the module docstring's: the lookup
    assert, the handler echo, and the listing
    denomination. A version assert on a name bound any
    other way is not a pin on the store and is not
    gathered.
    """
    tree = ast.parse(source)
    helpers: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return) and sub.value is not None:
                    name = _lookup_skill_name(sub.value)
                    if name:
                        helpers[node.name] = name
    pins: list[Pin] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        bindings: dict[str, str] = {}
        subjects: list[str] = []
        for sub in ast.walk(node):
            if isinstance(sub, ast.Assign) and len(sub.targets) == 1:
                target = sub.targets[0]
                named = _lookup_skill_name(sub.value)
                if named and isinstance(target, ast.Name):
                    bindings[target.id] = named
                elif (
                    isinstance(sub.value, ast.Call)
                    and isinstance(sub.value.func, ast.Name)
                    and sub.value.func.id in helpers
                    and isinstance(target, ast.Name)
                ):
                    bindings[target.id] = helpers[sub.value.func.id]
            if isinstance(sub, ast.Call):
                if (
                    isinstance(sub.func, ast.Name)
                    and sub.func.id == "_ctx"
                    and sub.args
                    and isinstance(sub.args[0], ast.Constant)
                    and isinstance(sub.args[0].value, str)
                ):
                    subjects.append(sub.args[0].value)
                for keyword in sub.keywords:
                    if (
                        keyword.arg == "name"
                        and isinstance(keyword.value, ast.Constant)
                        and isinstance(keyword.value.value, str)
                        and isinstance(sub.func, ast.Name)
                        and sub.func.id == "SimpleNamespace"
                    ):
                        subjects.append(keyword.value.value)
        for sub in ast.walk(node):
            if not isinstance(sub, ast.Call) or len(sub.args) != 2:
                continue
            pin_site = f"{site}.{node.name}"
            if _is_assert_call(sub, "assertEqual"):
                first, second = sub.args
                version = _int_constant(second)
                if version is None:
                    continue
                if (
                    isinstance(first, ast.Attribute)
                    and first.attr == "version"
                    and isinstance(first.value, ast.Name)
                    and first.value.id in bindings
                ):
                    pins.append(
                        Pin(bindings[first.value.id], version, pin_site)
                    )
                elif (
                    isinstance(first, ast.Subscript)
                    and isinstance(first.value, ast.Name)
                    and first.value.id == "fields"
                    and isinstance(first.slice, ast.Constant)
                    and first.slice.value == "version"
                ):
                    for subject in subjects:
                        pins.append(Pin(subject, version, pin_site))
            elif _is_assert_call(sub, "assertIn"):
                first = sub.args[0]
                if isinstance(first, ast.Constant) and isinstance(
                    first.value, str
                ):
                    match = _LISTING_PIN.match(first.value)
                    if match:
                        pins.append(
                            Pin(match.group(1), int(match.group(2)), pin_site)
                        )
    return pins
