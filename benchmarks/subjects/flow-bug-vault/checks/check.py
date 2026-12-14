"""Scorer-side check for flow-bug-vault (never in a run tree).

Judges the produced tree against the custody key: the batch
atomicity behaviour the task requires, beyond the tree's own
suite (which the run's prove step already judges)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / "src"))
from vault import UnknownAccount, Vault  # noqa: E402

tree = Path(sys.argv[1])
custody = Path(sys.argv[2]).read_text(encoding="utf-8")
expected_error = custody.strip().splitlines()[0].split("=", 1)[1].strip()

vault = Vault()
vault.open("ada")
vault.open("grace")
vault.post("ada", 40)
try:
    vault.post_batch([("ada", 100), ("nobody", 50), ("grace", 25)])
except UnknownAccount:
    pass
else:
    raise SystemExit("FAIL: the bad batch raised nothing")
assert vault.balance("ada") == 40, "the bad batch moved ada"
assert vault.balance("grace") == 0, "the bad batch moved grace"
assert expected_error == "UnknownAccount"
print("PASS flow-bug-vault custody check")
