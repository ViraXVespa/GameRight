"""The tests half (issue #2121): the declared sets, exercised.

For each conditional set the declarations name, an isolated
venv is built from this checkout: the owning distribution's
repo closure (itself and the repo distributions its base
deps reach, each built into a wheel from its project folder
at exercise time — the paragraph at the end of this
docstring carries why — so the branch's own code is what
loads), plus the set's declared third-party specs verbatim.
In that venv, three legs run:

  * the set's deps import — each dep's derived import names;
  * the components under the set import — the product
    modules the scan attributes to the set;
  * the suites gated on the set run — the test modules the
    derivation names, in one unittest process; a suite's own
    skips stand as skips (their guards name their reasons),
    failures and errors fail the set.

A missing or broken conditional dep therefore fails as a
test result, in the run, with the set named — not at a
surface weeks later. The runner is injectable so the
derivation and the verdict form are testable without a
network; the standing runner is subprocess.

The sets are independent in their venvs, their suites and
their third-party downloads — disjoint venvs under one
temp root, and every derivation read-only over the tree —
so they run concurrently (the platformcases sweep's form,
issue #2529): each set's legs run in the standing sequence
on its own thread, and the sets' line blocks are assembled
in declaration order, so the exercise's record reads
exactly as the serial form's did and a set's failure still
fails the run by the set's name. An injected runner must
be safe to call from several threads at once; the standing
runner is subprocess, which is.

The one act the sets share is building the repo
distributions: pip builds a project folder in place, so
concurrent installs building one source tree collide
(measured in #2529's pricing: two of the four signal sets'
installs failed on gameright-core's wheel build). Each
distinct distribution standing in any set's closure is
therefore built into a wheel once, from its project
folder, before the sets run, and each set's install names
its closure's wheels. The wheels are built at exercise
time from this checkout, so the branch's own code is what
loads — never a published or previously installed copy.

The installs pass --no-compile (issue #2629): the venvs
are thrown away with the exercise's temp root, and pip's
bytecode compilation of the installed tree is work no leg
reads — priced in #2629's Understanding at some 69% of a
Python-heavy tree's warm install (the transformers tree:
5,174 modules, 68.1s with compilation against 21.0s
without, at the pricing VM's prices). A dep whose code
cannot compile under the interpreter fails the imports
leg by name in the same run — the import compiles it —
and the gated suites likewise; what the exercise judges,
that the declared set installs, loads and runs, stands
unchanged, and its record reads as it did.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from gameright.core.found import Found

from .declarations import Attribution, Distribution, dep_key, read_distributions
from .scan import (
    components_under,
    declared_sets,
    gated_suites,
    import_targets,
    set_dep_keys,
)

_TIMEOUT = 1200

_SUITE_RUNNER = """
import sys, unittest
sys.path.insert(0, sys.argv[1])
loader = unittest.TestLoader()
suite = unittest.TestSuite()
for name in sys.argv[2:]:
    suite.addTests(loader.loadTestsFromName(name))
result = unittest.TextTestRunner(verbosity=1).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
"""


def _subprocess_runner(argv, cwd=None, env=None):
    try:
        done = subprocess.run(
            argv,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {_TIMEOUT}s"
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def _venv_python(venv: Path) -> Path:
    if os.name == "nt":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


def _repo_closure(
    dist: Distribution, by_key: dict[str, Distribution]
) -> list[Distribution]:
    """The repo distributions a set's venv installs: the
    owning distribution and the repo distributions its base
    deps reach, transitively — the branch's own code for
    everything the set's components stand on."""
    ordered: list[Distribution] = []
    seen: set[str] = set()
    queue = [dist]
    while queue:
        current = queue.pop(0)
        if current.key in seen:
            continue
        seen.add(current.key)
        ordered.append(current)
        for key in sorted(current.base_keys()):
            if key in by_key and key not in seen:
                queue.append(by_key[key])
    return ordered


def _set_closure(cset, by_key: dict[str, Distribution]) -> list[Distribution]:
    """A set's repo closure as its install names it: the
    owning distribution's closure, plus any repo
    distribution the set's own specs name."""
    closure = _repo_closure(cset.dist, by_key)
    for key in set_dep_keys(cset):
        if key in by_key and by_key[key] not in closure:
            closure.append(by_key[key])
    return closure


def _exercise_set(root, cset, attribution, by_key, wheels, tmp, run):
    """One set's exercise, in the standing sequence — venv,
    install, imports, gated suites — returning its line
    block and its failure names, in the serial form's own
    words. Runs on its own thread beside the other sets;
    everything it touches stands under its own venv.
    ``wheels`` is the set's closure as the wheel files the
    exercise built from their project folders."""
    lines: list[str] = [f"set {cset.name}:"]
    failures: list[str] = []
    venv = Path(tmp) / f"venv-{cset.dist.key}-{cset.extra}"
    code, out = run([sys.executable, "-m", "venv", str(venv)])
    if code != 0:
        failures.append(f"{cset.name}: venv creation failed")
        lines.append(f"  venv: FAIL ({out.strip().splitlines()[-1] if out.strip() else 'no output'})")
        return lines, failures
    python = str(_venv_python(venv))
    install = [python, "-m", "pip", "install", "--quiet", "--no-compile"]
    install += [str(wheel) for wheel in wheels]
    install += [
        spec for spec in cset.specs if dep_key(spec) not in by_key
    ]
    # The gated suites compose the registry in this venv, and
    # the coupled tree's providers load by path beside the
    # installed ones (GR #2924's form) — every provider the
    # tree carries, not only this set's closure. The registry's
    # own doctrine puts the providers' load-time dependencies
    # on the consuming interpreter, so the venv also carries
    # every distribution's third-party base specs (the load-time
    # set: pyyaml, Pillow as the tree stands), derived from the
    # declarations — a provider outside the closure otherwise
    # loads by path with its base deps unmet and the suite leg
    # fails on a module the set never named.
    carried = {dep_key(spec) for spec in cset.specs}
    for dist in by_key.values():
        for spec in dist.base:
            key = dep_key(spec)
            if key not in by_key and key not in carried:
                install.append(spec)
                carried.add(key)
    code, out = run(install)
    if code != 0:
        failures.append(f"{cset.name}: install failed")
        tail = out.strip().splitlines()[-1] if out.strip() else "no output"
        lines.append(f"  install: FAIL ({tail})")
        return lines, failures
    lines.append(
        f"  install: ok ({len(wheels)} repo distribution(s), "
        f"{len(cset.specs)} declared dep(s))"
    )
    targets = import_targets(cset, attribution)
    components = components_under(root, cset, attribution)
    probe = (
        "import importlib, sys\n"
        "failed = []\n"
        f"for name in {targets + components!r}:\n"
        "    try:\n"
        "        importlib.import_module(name)\n"
        "    except Exception as exc:\n"
        "        failed.append(f'{name}: {exc.__class__.__name__}: {exc}')\n"
        "print('\\n'.join(failed))\n"
        "sys.exit(1 if failed else 0)\n"
    )
    code, out = run([python, "-c", probe])
    if code != 0:
        failures.append(f"{cset.name}: imports failed")
        lines.append(f"  imports: FAIL ({out.strip()})")
    else:
        lines.append(
            f"  imports: ok ({len(targets)} dep module(s), "
            f"{len(components)} component(s))"
        )
    suites = gated_suites(root, cset, attribution)
    if not suites:
        lines.append("  suites: none gated on this set")
        return lines, failures
    tests_dir = cset.dist.home / "tests"
    names = [path.stem for path in suites]
    code, out = run(
        [python, "-c", _SUITE_RUNNER, str(tests_dir), *names],
        env=dict(os.environ),
    )
    if code != 0:
        failures.append(f"{cset.name}: gated suites failed")
        tail = "\n    ".join(out.strip().splitlines()[-30:])
        lines.append(f"  suites: FAIL\n    {tail}")
    else:
        ran = out.strip().splitlines()[-3] if out.strip() else ""
        lines.append(
            f"  suites: ok ({len(names)} module(s) under the set; {ran})"
        )
    return lines, failures


def exercise_conditional_deps(root: Path, runner=None, only=None) -> Found:
    """Exercise the declared sets, or the named subset.

    ``only`` names sets by their own names
    (``gameright-signal[postgres]`` form) — the CI tests
    job's form under issue #2844, where the run's
    provisioning derivation names the change's set alone.
    Unnamed, every declared set is exercised, as the
    command has always run. A name no declaration carries
    fails in plain words: a scoped exercise over a set
    that does not stand is a derivation error, not an
    empty pass.
    """
    run = runner or _subprocess_runner
    dists = read_distributions(root)
    if not dists:
        return Found(
            lines=[
                "conditional-deps --exercise: no distribution "
                "declarations could be read in this tree."
            ],
            status="FAIL",
            fields={"error": "no-distributions"},
        )
    attribution = Attribution(root, dists)
    by_key = {dist.key: dist for dist in dists}
    sets = declared_sets(dists)
    declared_count = len(sets)
    if only is not None:
        wanted = set(only)
        unknown = sorted(wanted - {cset.name for cset in sets})
        if unknown:
            return Found(
                lines=[
                    "conditional-deps --exercise: the run named "
                    "set(s) no distribution declares — "
                    + ", ".join(unknown)
                    + " — so no set was exercised. The declared "
                    "sets stand: "
                    + (", ".join(cset.name for cset in sets) or "none")
                    + "."
                ],
                status="FAIL",
                fields={"error": "unknown-sets"},
            )
        sets = [cset for cset in sets if cset.name in wanted]
    lines: list[str] = []
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="conddeps-") as tmp:
        closures = {id(cset): _set_closure(cset, by_key) for cset in sets}
        union: list[Distribution] = []
        for cset in sets:
            for item in closures[id(cset)]:
                if item not in union:
                    union.append(item)
        wheels: dict[str, Path] = {}
        for item in union:
            wheel_dir = Path(tmp) / "wheels" / item.key
            wheel_dir.mkdir(parents=True)
            code, out = run(
                [
                    sys.executable, "-m", "pip", "wheel", "--quiet",
                    "--no-deps", "--wheel-dir", str(wheel_dir),
                    str(item.home),
                ]
            )
            built = sorted(wheel_dir.glob("*.whl")) if code == 0 else []
            if len(built) != 1:
                tail = (
                    out.strip().splitlines()[-1]
                    if out.strip()
                    else "no wheel stands in its wheel dir"
                )
                return Found(
                    lines=[
                        "conditional-deps exercise: the repo "
                        f"distribution {item.name} could not be built "
                        f"into a wheel from its project folder ({tail}); "
                        "no set was exercised."
                    ],
                    status="FAIL",
                    fields={"error": "wheel-build", "distribution": item.key},
                )
            wheels[item.key] = built[0]
        with ThreadPoolExecutor(max_workers=max(1, len(sets))) as pool:
            results = list(
                pool.map(
                    lambda cset: _exercise_set(
                        root,
                        cset,
                        attribution,
                        by_key,
                        [wheels[item.key] for item in closures[id(cset)]],
                        tmp,
                        run,
                    ),
                    sets,
                )
            )
        for set_lines, set_failures in results:
            lines.extend(set_lines)
            failures.extend(set_failures)
    if failures:
        lines.insert(0, "conditional-deps exercise: sets failed:")
        lines += [f"  FAILED: {name}" for name in failures]
        return Found(lines=lines, status="FAIL", fields={"sets": len(sets), "failed": len(failures)})
    if only is not None:
        lines.insert(
            0,
            f"conditional-deps exercise: the {len(sets)} set(s) this "
            f"run names, of {declared_count} declared, installed, "
            "loaded and exercised:",
        )
    else:
        lines.insert(
            0,
            f"conditional-deps exercise: all {len(sets)} declared set(s) "
            "installed, loaded and exercised:",
        )
    return Found(lines=lines, status="PASS", fields={"sets": len(sets), "failed": 0})
