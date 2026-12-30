from filecapkit import *  # noqa: F401,F403


class FileCapChangeBaseTestsBase(unittest.TestCase):
    """Issue #873: the change judgement. The change is judged
    against the baseline as it stands at the base ref — the
    base's baselines — with the working baseline file read
    only as claims: an upward claim applies where its raise
    records chain from the base value to the claimed value.
    The movement against that anchor — new, grown and
    stale alike — is measurement, never the head's failure
    (issue #2841); the run fails only on the claims' form,
    the problems in the records the change itself carries."""
    BASELINE = "design/file-cap-baseline.json"
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)
    def _write_baseline(self, records: list) -> None:
        write(self.root, self.BASELINE, json.dumps(records, indent=2) + "\n")
    def _base_with_debt(self) -> None:
        sized(self.root, "src/big.py", 150)
        self._write_baseline([{"path": "src/big.py", "bytes": 150}])
        self._commit_all("standing debt, baselined")


class FileCapMovedBaseTestsBase(unittest.TestCase):
    """Issue #1243: the change judgement scoped to the change's
    own moves. The base ref moves while a change stands open:
    a sibling landing banks its own declared raise on the same
    entry, and the strict claim rule then read the change's
    honest claim as uncovered — the chain no longer started at
    the base's moved value, and the append-only leg taxed the
    claim for records the base gained after the claim was
    written. The scoped rule judges the claim against the
    merge base: a chain from any waypoint of the entry's own
    recorded history covers, records gained by the base after
    the merge base are not the claim's debt, and a record that
    stood at the merge base and is missing from the claim is
    still the pardon problem."""
    BASELINE = "design/file-cap-baseline.json"
    R0 = {
        "from": 100,
        "to": 150,
        "reason": "the standing record",
        "issue": "#873",
    }
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        write(self.root, "design/routes.yaml", PY_ROUTES)
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
    def _commit_all(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", message)
    def _head(self) -> str:
        return subprocess.run(
            ["git", "-C", str(self.root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    def _write_baseline(self, records: list) -> None:
        write(self.root, self.BASELINE, json.dumps(records, indent=2) + "\n")
    def _diverged_base(self) -> None:
        """The merge base stands at 150 under R0; the base ref
        then moves to 200 under a sibling's own declared raise
        (R1), and HEAD returns to the divergence point, where
        the change is built."""
        sized(self.root, "src/big.py", 150)
        self._write_baseline(
            [{"path": "src/big.py", "bytes": 150, "raises": [self.R0]}]
        )
        self._commit_all("the divergence point")
        divergence = self._head()
        sized(self.root, "src/big.py", 200)
        self._write_baseline(
            [
                {
                    "path": "src/big.py",
                    "bytes": 200,
                    "raises": [
                        self.R0,
                        {
                            "from": 150,
                            "to": 200,
                            "reason": "a sibling landing's growth",
                            "issue": "#999",
                        },
                    ],
                }
            ]
        )
        self._commit_all("the base moves under a sibling landing")
        git(self.root, "branch", "moved-base")
        git(self.root, "checkout", "-q", divergence)
    def _claim(self, size: int, raises: list) -> None:
        sized(self.root, "src/big.py", size)
        self._write_baseline(
            [{"path": "src/big.py", "bytes": size, "raises": raises}]
        )
        self._commit_all("the change")


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.core.contract import format_result
from gameright.core.found import FILE_CAP_BYTES, file_types
from gameright.prove.prove import file_cap, prove_diff


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


def filesystem_is_case_sensitive() -> bool:
    """True when two names differing only by case can stand
    side by side on this host's filesystem — probed from the
    filesystem itself, not inferred from the platform's name
    (the property is the filesystem's, not the OS's)."""
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "CaseProbe.txt").write_text("x", encoding="utf-8")
        return not Path(tmp, "caseprobe.txt").exists()


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


PY_ROUTES = (
    "code_roots: [src]\n"
    "file_types:\n"
    "  python:\n"
    "    extensions: [.py]\n"
    "    limit: 100\n"
)
