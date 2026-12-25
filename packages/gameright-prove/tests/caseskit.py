import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))







def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


CODE_MAP = """# Code map

| System | Live files |
| --- | --- |
| combat — the fighting | `src/combat/` |
| boot — the startup | `src/boot/` |
| ui — the screens | `src/ui/` |
"""


FULL_DECLARATION = """cases:
  guard-action-lands:
    covers: [combat]
    when: ["src/combat/*"]
    run: "python3 tools/check_guard.py"
    judge: result
    why: "the guard action's wiring is registered and loads"
  boot-clean:
    covers: [boot]
    when: ["*"]
    run: "python3 tools/boot_probe.py"
    judge: expect
    expect_absent: ["SCRIPT ERROR"]
  stale-refs:
    covers: [ui, combat]
    when: ["*.md"]
    when_status: [D, R]
    run: catalogs
    judge: exit
    classes: [stale]
"""


def make_tree(case_text: str | None = FULL_DECLARATION, code_map: str | None = CODE_MAP) -> Path:
    root = Path(tempfile.mkdtemp())
    write(root, "src/combat/guard.gd", "extends Node\n")
    write(root, "src/boot/main.gd", "extends Node\n")
    write(root, "src/ui/panel.gd", "extends Node\n")
    write(root, "README.md", "# fixture\n")
    if code_map is not None:
        write(root, "design/code-map.md", code_map)
    if case_text is not None:
        write(root, "design/prove_cases.yaml", case_text)
    return root
