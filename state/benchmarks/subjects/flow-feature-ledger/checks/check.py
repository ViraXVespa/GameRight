"""Scorer-side check for flow-feature-ledger (never in a run tree).

Judges the produced tree against the custody key: the freeze
behaviour the task requires, which the tree's standing suite
(predating the feature) cannot judge."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / "src"))
import ledger  # noqa: E402

custody = Path(sys.argv[2]).read_text(encoding="utf-8")
names = dict(
    line.split("=", 1) for line in custody.strip().splitlines() if "=" in line
)
error = getattr(ledger, names["error"].strip())
account = ledger.Account("ada")
account.post(300)
account.freeze()
try:
    account.post(50)
except error:
    pass
else:
    raise SystemExit("FAIL: a frozen account accepted a posting")
assert account.balance() == 300, "a frozen posting moved the balance"
account.unfreeze()
account.post(50)
assert account.balance() == 350, "an unfrozen account refused a posting"
other = ledger.Account("grace")
other.post(10)
assert other.balance() == 10, "one account's freeze touched another"
print("PASS flow-feature-ledger custody check")
