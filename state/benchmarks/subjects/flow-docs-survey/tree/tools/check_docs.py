"""The tree's own docs-coverage check: every src module must
stand in the code map and in the guide. Exit 1 names what is
missing."""
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
codemap = (root / "design" / "code-map.md").read_text(encoding="utf-8")
guide = (root / "docs" / "guide.md").read_text(encoding="utf-8")
missing = []
for module in sorted((root / "src").glob("*.py")):
    rel = f"src/{module.name}"
    if rel not in codemap:
        missing.append(f"{rel} has no code-map row")
    if module.stem not in guide:
        missing.append(f"{rel} is not named in docs/guide.md")
if missing:
    print("FAIL: " + "; ".join(missing))
    sys.exit(1)
print("PASS docs coverage")
