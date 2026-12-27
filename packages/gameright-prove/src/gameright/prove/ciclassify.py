"""The CI classify derivation (issues #1399, #1734, #1966):
one derivation, invoked by every workflow that gates on it.

Both of the harness tree's workflows once carried this
classification as copied inline scripts — and the copies
drifted: ci.yml's mirror held the no-tests class as it stood
before GR #1952 cured it, so the two boards classified the
same change differently. The derivation now stands here, in
the tool, reading the tree's own declaration
(``design/affected.yaml`` over the derivation's defaults,
through :func:`gameright.prove.affected.load_declaration`),
and both workflows invoke ``gameright prove classify``.
No copied class lists stand in YAML.

The verdict, over a pull request's changed paths:

- ``tests`` — the change stands outside the declaration's
  no-tests class (words and generated surfaces), so the
  suites judge it. A change confined to the class still
  runs the tests when it removes a surface with standing
  readers (issue #2123): the readers judge the removal,
  derived by the selection's own consumer graph.
- ``wheels`` / ``wheelhouse`` — the change touches package
  code, so the wheels are built and the wheelhouse reads
  them.
- ``indep`` — per package: the change touches the package
  or a package it transitively depends on, the declared
  dependencies read from the packages' own pyprojects.

Every doubt stands the full run: a non-pull-request event,
an underivable or empty change set, or a change to the
gating's own inputs (the declaration's full triggers — the
workflows, the root build declaration, the declaration
itself) reports every output on. The classification scopes
pull requests only; the push full run is the backstop.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from gameright.core.found import Found
from gameright.prove.affected import load_declaration


def _matches(path: str, pattern: str) -> bool:
    if pattern.endswith("/"):
        return path.startswith(pattern)
    if "*" in pattern:
        return fnmatch.fnmatch(path, pattern)
    return path == pattern


@dataclass
class Classification:
    tests: bool = True
    wheels: bool = True
    indep: dict[str, bool] = field(default_factory=dict)
    full: bool = False
    reason: str = ""
    tests_note: str = ""
    changed: list[str] = field(default_factory=list)

    @property
    def wheelhouse(self) -> bool:
        return self.wheels

    def outputs(self) -> dict[str, str]:
        return {
            "tests": "true" if self.tests else "false",
            "wheels": "true" if self.wheels else "false",
            "wheelhouse": "true" if self.wheelhouse else "false",
            "indep": json.dumps(self.indep),
        }

    def lines(self, base_ref: str) -> list[str]:
        if self.full:
            return [
                "## Change set: the full run stands",
                "",
                self.reason,
                "",
                "Every gated output stands on (issues #1399, "
                "#1734: the classification scopes pull "
                "requests only; the push full run is the "
                "standing backstop).",
            ]

        def verdict(flag: bool) -> str:
            return "runs" if flag else "STOOD DOWN"

        lines = [
            "## Change set: classification (issues #1399, #1734)",
            "",
            f"{len(self.changed)} changed path(s) against "
            f"`origin/{base_ref}`.",
            "",
            f"- tests: **{verdict(self.tests)}** — the change "
            + (
                self.tests_note
                if self.tests_note
                else "carries paths outside the no-tests class, so "
                "the suites judge it."
                if self.tests
                else "stands entirely in the no-tests class "
                "(words and generated surfaces), so no suite "
                "judges it and the gated steps stand down."
            ),
            f"- build-wheels: **{verdict(self.wheels)}** — "
            + (
                "the change touches package code."
                if self.wheels
                else "the change touches no package path."
            ),
            f"- wheelhouse: **{verdict(self.wheelhouse)}** — "
            "it consumes the wheels build-wheels produces.",
            "- package-independence legs: "
            + ", ".join(
                f"{name} {verdict(flag)}"
                for name, flag in sorted(self.indep.items())
            )
            + " — a leg stands when the change touches its "
            "package or a package it depends on.",
        ]
        return lines


def _packages(root: Path) -> list[str]:
    packages_dir = root / "packages"
    if not packages_dir.is_dir():
        return []
    return sorted(p.name for p in packages_dir.iterdir() if p.is_dir())


def _indep(root: Path, packages: list[str], changed: list[str],
           full: bool) -> dict[str, bool]:
    def dep_name(spec: str) -> str:
        match = re.match(r"[A-Za-z0-9_.-]+", spec.strip())
        return match.group(0) if match else spec.strip()

    dist_to_dir: dict[str, str] = {}
    declared: dict[str, list[str]] = {}
    for name in packages:
        try:
            data = tomllib.loads(
                (root / "packages" / name / "pyproject.toml")
                .read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        project = data.get("project", {})
        if project.get("name"):
            dist_to_dir[project["name"]] = name
        declared[name] = project.get("dependencies", [])
    deps = {
        name: {dist_to_dir[d] for d in (dep_name(s) for s in specs)
               if d in dist_to_dir}
        for name, specs in declared.items()
    }
    touched = {
        name for name in packages
        if any(p.startswith(f"packages/{name}/") for p in changed)
    }
    affected = set(touched)
    queue = list(touched)
    while queue:
        current = queue.pop()
        for name, own in deps.items():
            if current in own and name not in affected:
                affected.add(name)
                queue.append(name)
    return {name: bool(full or name in affected) for name in packages}


def classify(root: Path, *, event: str, base_ref: str,
             changed: list[str] | None) -> Classification:
    packages = _packages(root)
    if event != "pull_request" or not base_ref:
        return Classification(
            indep={name: True for name in packages}, full=True,
            reason=f"The event is {event or 'unnamed'}, not a "
                   "pull request: there is no base to scope "
                   "against.")
    if changed is None:
        proc = subprocess.run(
            ["git", "diff", "--name-only",
             f"origin/{base_ref}...HEAD"],
            capture_output=True, text=True, cwd=root)
        changed = [ln for ln in proc.stdout.splitlines() if ln]
        if proc.returncode != 0:
            changed = []
    if not changed:
        return Classification(
            indep={name: True for name in packages}, full=True,
            reason="The change set could not be derived, or "
                   "names nothing: the run stands full rather "
                   "than scoped on a guess.")
    decl, _problem = load_declaration(root)
    full = any(
        _matches(p, pattern)
        for p in changed for pattern in decl.full_triggers)
    if full:
        return Classification(
            indep={name: True for name in packages}, full=True,
            changed=changed,
            reason="A full trigger stands among the changed "
                   "paths: the gating's own inputs changed, "
                   "and the derivation does not judge its own "
                   "change.")
    tests = not all(
        any(_matches(p, pattern) for pattern in decl.no_tests)
        for p in changed)
    tests_note = ""
    if not tests:
        # The removal leg (issue #2123): a change confined to
        # the no-tests class can still remove a surface whose
        # readers stand in the suites — the class's promise is
        # that no suite judges these paths, and a deletion
        # with standing readers breaks it. The selection's
        # own derivation answers here, so the job the verdict
        # gates runs the suites that read what was removed.
        removed = [p for p in changed if not (root / p).exists()]
        if removed:
            from gameright.prove.affected import removed_surface_tests

            derived, _answered = removed_surface_tests(root, decl, removed)
            if derived:
                tests = True
                tests_note = (
                    "stands in the no-tests class, but removes "
                    "a surface with standing readers: the "
                    "suites that read it judge its removal "
                    "(issue #2123)."
                )
    wheels = any(
        p.startswith("packages/") or p == "pyproject.toml"
        for p in changed)
    return Classification(
        tests=tests, wheels=wheels, tests_note=tests_note,
        indep=_indep(root, packages, changed, full=False),
        changed=changed)


def classify_found(root: Path, *, event: str | None,
                   base_ref: str | None,
                   files_arg: str | None) -> Found:
    event = event if event is not None else os.environ.get(
        "EVENT_NAME", "")
    base_ref = base_ref if base_ref is not None else os.environ.get(
        "BASE_REF", "")
    changed = None
    if files_arg:
        changed = [p.strip() for p in files_arg.split(",") if p.strip()]
    result = classify(root, event=event, base_ref=base_ref,
                      changed=changed)
    lines = result.lines(base_ref)
    out_path = os.environ.get("GITHUB_OUTPUT")
    if out_path:
        with open(out_path, "a", encoding="utf-8") as fh:
            for name, value in result.outputs().items():
                fh.write(f"{name}={value}\n")
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    fields = dict(result.outputs())
    fields["full"] = "true" if result.full else "false"
    fields["changed"] = str(len(result.changed))
    return Found(lines=lines, status="PASS", fields=fields)
