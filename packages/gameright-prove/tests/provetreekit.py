from provekit import *  # noqa: F401,F403


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job).

    The catalogs tests below assert that references to other
    groups' commands are checked — and can fail. With only this
    package installed those groups do not exist for the check to
    see, so the tests skip there (the step-7 independence legs)
    and run in the full-install job.
    """
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


REPO_ROOT = Path(__file__).resolve().parents[2]


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


def make_git_repo(root: Path) -> Path:
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, ".gitignore", "__pycache__/\n")
    return root


def stub_godot_toolset(testcase, *, script_cap=None, gd_load=None) -> None:
    """Install a fake ``gameright.godot`` toolset in sys.modules.

    The umbrella's optional-import seam is exercised by standing in
    for the real toolset (gameright-godot, landed in step 5) so the
    umbrella's routing is tested without a Godot binary. The stubs
    are removed again when the test ends."""
    pkg = types.ModuleType("gameright.godot")
    pkg.__path__ = []
    prove_mod = types.ModuleType("gameright.godot.prove")
    if script_cap is not None:
        prove_mod.script_cap = script_cap
    gates_mod = types.ModuleType("gameright.godot.gates")
    if gd_load is not None:
        gates_mod.gd_load = gd_load
    names = ("gameright.godot", "gameright.godot.prove", "gameright.godot.gates")
    saved = {name: sys.modules.get(name) for name in names}
    sys.modules["gameright.godot"] = pkg
    sys.modules["gameright.godot.prove"] = prove_mod
    sys.modules["gameright.godot.gates"] = gates_mod

    def restore() -> None:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    testcase.addCleanup(restore)


def block_godot_toolset(testcase) -> None:
    """Simulate a gameright-prove install without gameright-godot.

    Since step 5 the real toolset is installed alongside in the full
    test environment, so absence is simulated by shadowing its
    modules with None (an import then raises ImportError, exactly
    what the umbrella's seam treats as "not installed"). Restored
    when the test ends."""
    names = ("gameright.godot", "gameright.godot.prove", "gameright.godot.gates")
    saved = {name: sys.modules.get(name) for name in names}
    for name in names:
        sys.modules[name] = None

    def restore() -> None:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    testcase.addCleanup(restore)


ROUTES = (
    "version: 1\n"
    "gates:\n"
    "  tunables:\n"
    "    file: design/tunables.md\n"
    "    when: numbers_change\n"
    "doors:\n"
    "  combat:\n"
    "    file: design/combat.md\n"
    '    read_when: "strikes"\n'
    "    jobs:\n"
    "      melee: design/combat-melee.md\n"
    "  ui:\n"
    "    file: design/ui.md\n"
    '    read_when: "menus"\n'
    "    jobs:\n"
    "      pause: design/ui-pause.md\n"
)


ROUTED_DOCS = (
    "design/tunables.md",
    "design/combat.md",
    "design/combat-melee.md",
    "design/ui.md",
    "design/ui-pause.md",
)


BUCKET_ROUTES = (
    "version: 1\n"
    "boot:\n"
    "  agents: AGENTS.md\n"
    "  paths:\n"
    "    default: protocol/work-cycle.md\n"
    "requires:\n"
    "  default:\n"
    "    - design/constraints.md\n"
    "doors:\n"
    "  combat:\n"
    "    file: design/combat.md\n"
    '    read_when: "strikes, melee weapons, damage"\n'
    "    jobs:\n"
    "      melee: design/combat-melee.md\n"
    "  ui:\n"
    "    file: design/ui.md\n"
    '    read_when: "menus, pause screens"\n'
    "    jobs: {}\n"
    "gates:\n"
    "  tunables:\n"
    "    file: design/tunables.md\n"
    "    when: numbers_change\n"
    "conflicts_with:\n"
    "  combat:\n"
    "    - ui\n"
    "boot_max:\n"
    "  default:\n"
    "    - AGENTS.md\n"
    "    - protocol/work-cycle.md\n"
    "    - design/constraints.md\n"
    "boot_budgets:\n"
    "  files:\n"
    "    AGENTS.md: 100\n"
    "    protocol/work-cycle.md: 500\n"
    "    design/constraints.md: 500\n"
    "fetch_ban:\n"
    "  design/combat.md:\n"
    "    - reopen the agents file\n"
)


BUCKET_DOCS = (
    "design/constraints.md",
    "design/combat.md",
    "design/combat-melee.md",
    "design/ui.md",
    "design/tunables.md",
)


TRUTH_ROUTES = (
    "version: 1\n"
    "indexes:\n"
    "  design: design/README.md\n"
    "doors:\n"
    "  combat:\n"
    "    file: design/combat.md\n"
    '    read_when: "strikes"\n'
    "    jobs: {}\n"
)


# The starter's Status key shape (gameright.core.starter): the
# closed lifecycle vocabulary, declared in the index.
TRUTH_DESIGN_INDEX = (
    "# Design index\n"
    "\n"
    "Status: index\n"
    "\n"
    "## Status key\n"
    "\n"
    "Kinds (the `Status:` header in a design doc): `current plan`,\n"
    "`index`, `record`.\n"
    "\n"
    "Lifecycle (the Status column in this index's tables):\n"
    "`settled` (decided and in force), `in build` (decided, being\n"
    "built), `open` (questions still the owner's to answer).\n"
    "\n"
    "## Topics\n"
    "\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| design/combat.md | Melee and damage | open |\n"
)


TRUTH_PROTOCOL_INDEX = (
    "# Agent protocol\n"
    "\n"
    "## Status key\n"
    "\n"
    "A protocol doc's Status line carries its *lifecycle*, one of\n"
    "a closed set: `settled` (decided and in force), `in build`\n"
    "(decided, being built), `open` (questions still the owner's\n"
    "to answer).\n"
    "\n"
    "| Doc | Covers | Status |\n"
    "|---|---|---|\n"
    "| protocol/work-cycle.md | The work cycle | open |\n"
)


# The starter's protocol template, unfilled (starter._protocol_doc):
# Status open over the placeholder Decided entry.
TRUTH_PROTOCOL_PLACEHOLDER = (
    "# Work cycle\n"
    "\n"
    "Status: open — decided by <the project owner>, <YYYY-MM-DD>\n"
    "Read when: doing the work\n"
    "\n"
    "The cycle, in plain words.\n"
    "\n"
    "## Decided\n"
    "\n"
    "- <YYYY-MM-DD> — <the decision this doc rests on, and who "
    "made it. Delete this section if the doc rests on no dated "
    "owner decision.>\n"
)


TRUTH_RULING = "- 2026-12-09 — The cycle is survey, then build, then prove. Decided by the owner.\n"


SELFTEST_OK = (
    "import sys\n"
    "\n"
    "if '--selftest' in sys.argv:\n"
    "    print('RESULT PASS')\n"
    "    raise SystemExit(0)\n"
    "\n"
    "if __name__ == '__main__':\n"
    "    pass\n"
)


SELFTEST_BAD = SELFTEST_OK.replace("RESULT PASS", "RESULT FAIL").replace(
    "SystemExit(0)", "SystemExit(1)"
)


SELFTEST_MISSING_MODULE = (
    "import argparse\n"
    "import no_such_module_wdb\n"
    "\n"
    "if __name__ == '__main__':\n"
    "    parser = argparse.ArgumentParser()\n"
    "    parser.add_argument('--selftest', action='store_true')\n"
    "    parser.parse_args()\n"
)
