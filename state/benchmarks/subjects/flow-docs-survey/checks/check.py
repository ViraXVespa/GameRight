"""Scorer-side check for flow-docs-survey (never in a run tree).

Judges the produced tree against the custody key: the guide
must name the report module's public functions (the key's
list), the code map must carry report's row, and the tree's
own docs-coverage check must pass."""
import subprocess
import sys
from pathlib import Path

tree = Path(sys.argv[1])
custody = Path(sys.argv[2]).read_text(encoding="utf-8")
functions = [
    line.split("=", 1)[1].strip()
    for line in custody.strip().splitlines()
    if line.startswith("functions=")
][0].split(",")
guide = (tree / "docs" / "guide.md").read_text(encoding="utf-8")
codemap = (tree / "design" / "code-map.md").read_text(encoding="utf-8")
for name in functions:
    assert name in guide, f"the guide does not name {name}"
assert "src/report.py" in codemap, "the code map carries no report row"
run = subprocess.run(
    [sys.executable, "tools/check_docs.py"], cwd=tree,
    capture_output=True, text=True)
assert run.returncode == 0, run.stdout + run.stderr
print("PASS flow-docs-survey custody check")
