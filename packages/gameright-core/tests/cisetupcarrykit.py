import os
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.ciform import CoupledForm






# Stub `gameright` builds for the carry-probe witnesses: the
# two shapes mirror the two real builds' verified answers —
# a build carrying the command answers its --help with exit
# 0, and the published 0.3.2 (which predates the commands
# the probe guards) answers with argparse's invalid-choice
# exit 2. Both were read live against the real installs when
# the probe was built; the stub keeps the suite hermetic.
def stub_without_the_command(subcommand: str) -> str:
    return f"""#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "gameright 0.3.2"
  exit 0
fi
echo "gameright prove: error: argument command: invalid choice: '{subcommand}'" >&2
exit 2
"""


def stub_with_the_command(subcommand: str) -> str:
    return f"""#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "gameright 9.9.9"
  exit 0
fi
if [ "$1 $2 $3" = "prove {subcommand} --help" ]; then
  echo "usage: gameright prove {subcommand}"
  exit 0
fi
exit 0
"""


def run_probe_script(
    steps: list[str], step_id: str, stub: str
) -> tuple[subprocess.CompletedProcess, str, str]:
    """Run the probe script the generator emitted (the step
    carrying ``step_id``) under bash against a stub build:
    the outputs file, the summary file, and the process."""
    probe = next(s for s in steps if step_id in s)
    lines = probe.splitlines()
    script = "\n".join(lines[lines.index("run: |") + 1 :]) + "\n"
    with tempfile.TemporaryDirectory() as tmp:
        stub_path = Path(tmp) / "gameright"
        stub_path.write_text(stub, encoding="utf-8")
        stub_path.chmod(0o755)
        script_path = Path(tmp) / "probe.sh"
        script_path.write_text(script, encoding="utf-8")
        out_path = Path(tmp) / "outputs"
        summary_path = Path(tmp) / "summary"
        proc = subprocess.run(
            ["bash", str(script_path)],
            env={
                **os.environ,
                "PATH": tmp + os.pathsep + os.environ["PATH"],
                "GITHUB_OUTPUT": str(out_path),
                "GITHUB_STEP_SUMMARY": str(summary_path),
            },
            capture_output=True,
            text=True,
        )
        outputs = out_path.read_text(encoding="utf-8") if out_path.exists() else ""
        summary = (
            summary_path.read_text(encoding="utf-8")
            if summary_path.exists()
            else ""
        )
    return proc, outputs, summary


COUPLED_FORM = CoupledForm(
    repository="ViraXVespa/GameRight",
    branch="main",
    checkout_path=".coupling/GameRight",
    version_dist="gameright-core",
    python="3.12",
    packages=frozenset(
        {"gameright-core", "gameright-doc", "gameright-prove"}
    ),
    partner_name="gameright",
)
