from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.found import Found  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402




R = "ViraXVespa/GameRight"


def merged_event(pr: int, seq_note: str = "") -> object:
    return make_event(
        "pr.merged", occurred_at=1000.0, observed_at=1000.0,
        provenance="observed",
        source_key=f"github:{R}:pr:{pr}:merged@2026-12-20{seq_note}",
        ingress="github-poll", repo=R, refs={"pr": pr},
        summary=f"{R}#{pr} PR merged")


def _outcome(kind: str, detail: str = "the reading"):
    from gameright.signal.mergeregen import RegenOutcome

    return RegenOutcome(kind, detail, branch="main",
                        merge_sha="abc123")


class FixtureGit:
    """A git runner with a scrubbed environment: no global
    or system identity leaks into the fixture, so the
    identity the act reads is the fixture's own."""

    def __init__(self, home: Path):
        self.env = {**os.environ, "HOME": str(home),
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_CONFIG_GLOBAL": str(home / "gitconfig")}

    def __call__(self, argv):
        proc = subprocess.run(argv, capture_output=True,
                              text=True, env=self.env)
        return proc.returncode, proc.stdout, proc.stderr

    def run(self, root: Path, *args: str) -> str:
        code, out, err = self(["git", "-C", str(root), *args])
        assert code == 0, f"git {' '.join(args)} failed: {err}"
        return out.strip()


def deriving_render(root: Path) -> Found:
    """The standing act's contract in miniature: derive
    generated.txt from source.txt, stage what changed,
    and report the staged set as generate_all_run does."""
    source = (root / "source.txt").read_text(encoding="utf-8")
    derived = f"generated:{source}"
    target = root / "generated.txt"
    if target.exists() and target.read_text(encoding="utf-8") == derived:
        return Found(lines=["Fresh: the registry surface."],
                     status="PASS",
                     fields={"files": "", "remade": ""})
    target.write_text(derived, encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "--",
                    "generated.txt"], check=True)
    return Found(lines=["Remade: the registry surface."],
                 status="PASS",
                 fields={"files": "generated.txt",
                         "remade": "registry"})


def refusing_render(root: Path) -> Found:
    return Found(lines=["The baselines render did not settle."],
                 status="FAIL", fields={"error": "render-not-idempotent"})
