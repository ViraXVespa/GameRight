from ciprovisionkit import *  # noqa: F401,F403
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core.ciform import CoupledForm, HomeForm
from gameright.core.ciprovision import (
    EMPTY_PROVISIONING,
    GODOT_VERSION,
    Provisioning,
    provisioning_field,
    provisioning_head,
    provisioning_note,
    provisioning_steps,
    read_provisioning,
)
from gameright.core.cisetup import (
    WORKFLOW_REL,
    build_ci,
    regenerate_workflows,
    render_workflow,
)
from test_cisetup_steps import WORK_STEP_CLASSES, job_steps, step_kind
from ciprovisionkit import SPEC, SURFACES, step_script


class EmittedScriptTests(unittest.TestCase):
    """The behavioural witnesses: the emitted provisioning
    scripts run under bash against stub commands, and the
    calls they make are the ones their faces name."""

    def home_steps(self) -> list[str]:
        text = render_workflow(
            SURFACES, "9.9.9", HomeForm(), provisioning=SPEC
        )
        return job_steps(text)["affected-tests"]

    def run_script(self, script: str, stubs: dict[str, str],
                   tmp: Path,
                   env_extra: dict[str, str]) -> subprocess.CompletedProcess:
        bin_dir = tmp / "bin"
        bin_dir.mkdir()
        for name, body in stubs.items():
            path = bin_dir / name
            path.write_text(body, encoding="utf-8")
            path.chmod(0o755)
        script_path = tmp / "step.sh"
        script_path.write_text(script, encoding="utf-8")
        return subprocess.run(
            ["bash", str(script_path)],
            env={
                **os.environ,
                **env_extra,
                "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"],
                "HOME": str(tmp),
            },
            capture_output=True,
            text=True,
        )

    def test_the_apt_step_installs_the_derived_set(self):
        steps = self.home_steps()
        apt = next(s for s in steps if "apt-get install" in s)
        log = "calls.log"
        stubs = {
            # sudo logs its argv and runs nothing: the calls
            # the step makes are the witness.
            "sudo": "#!/bin/sh\n"
                    f'echo "sudo $@" >> "$HOME/{log}"\n',
        }
        tmp = Path(tempfile.mkdtemp())
        proc = self.run_script(
            step_script(apt),
            stubs,
            tmp,
            {"GITHUB_WORKSPACE": str(tmp)},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        calls = (tmp / log).read_text(encoding="utf-8")
        self.assertIn("sudo apt-get update", calls)
        self.assertIn(
            "sudo apt-get install -y -o "
            f"Dir::Cache::Archives={tmp}/.apt-cache "
            "ffmpeg fontconfig tesseract-ocr xvfb",
            calls,
        )

    # The step's witness executes the binary it installs:
    # the pinned Linux executable, run for its version line.
    # That execution stands only on a POSIX host; the Windows
    # provisioning form's execution is witnessed by the setup
    # flow on its own host (issue #946, the W3 joint).
    @unittest.skipUnless(
        os.name == "posix",
        "the witness executes the pinned Linux binary; the "
        "Windows form's execution is the setup flow's witness",
    )
    def test_the_godot_step_fetches_verifies_and_installs_the_pin(self):
        steps = self.home_steps()
        godot = next(
            s for s in steps if "godotengine/godot/releases" in s
        )
        archive = f"Godot_v{GODOT_VERSION}-stable_linux.x86_64.zip"
        binary = f"Godot_v{GODOT_VERSION}-stable_linux.x86_64"
        stubs = {
            # curl materializes what it is asked for: the
            # archive (a fixed payload) and a checksums file
            # whose line genuinely hashes that payload, so
            # the step's own sha512sum -c judges it for real.
            "curl": (
                "#!/bin/sh\n"
                "out=\"\"\n"
                "url=\"\"\n"
                "prev=\"\"\n"
                "for a in \"$@\"; do\n"
                "  if [ \"$prev\" = \"-o\" ]; then out=\"$a\"; fi\n"
                "  case \"$a\" in http*) url=\"$a\";; esac\n"
                "  prev=\"$a\"\n"
                "done\n"
                f"archive=\"{archive}\"\n"
                "if [ -n \"$out\" ]; then\n"
                "  printf 'payload' > \"$out\"\n"
                "elif [ \"$url\" = \"${url%SHA512-SUMS.txt}SHA512-SUMS.txt\" ]; then\n"
                "  sum=$(printf 'payload' | sha512sum | cut -d' ' -f1)\n"
                "  printf '%s  %s\\n' \"$sum\" \"$archive\" > SHA512-SUMS.txt\n"
                "fi\n"
                "exit 0\n"
            ),
            # unzip materializes the binary the archive
            # names: a script that answers --version.
            "unzip": (
                "#!/bin/sh\n"
                f"printf '#!/bin/sh\\necho \"{GODOT_VERSION}.stable.official.stub\"\\n' > \"{binary}\"\n"
                f"chmod +x \"{binary}\"\n"
            ),
        }
        env_file = "github_env"
        tmp = Path(tempfile.mkdtemp())
        proc = self.run_script(
            step_script(godot),
            stubs,
            tmp,
            {
                "RUNNER_TEMP": str(tmp / "runner"),
                "GITHUB_ENV": str(tmp / env_file),
            },
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        installed = (
            tmp / ".local" / "share" / "godot" / binary
        )
        self.assertTrue(installed.is_file())
        self.assertIn(
            f"GODOT_BIN={installed}",
            (tmp / env_file).read_text(encoding="utf-8"),
        )
        self.assertIn(
            f"{GODOT_VERSION}.stable.official.stub", proc.stdout
        )


    def test_the_requirements_step_installs_the_declared_file(self):
        # Issue #1435's behavioural witness: the emitted
        # step, run under bash against a stub python3,
        # makes the one call its face names — the pip
        # install of the tree's declared file.
        req_only = Provisioning((), None, (), requirements="requirements.txt")
        text = render_workflow(
            SURFACES, "9.9.9", HomeForm(), provisioning=req_only
        )
        steps = job_steps(text)["affected-tests"]
        step = next(s for s in steps if "pip install -r" in s)
        log = "calls.log"
        stubs = {
            "python3": "#!/bin/sh\n"
                       f'echo "python3 $@" >> "$HOME/{log}"\n',
        }
        tmp = Path(tempfile.mkdtemp())
        proc = self.run_script(step_script(step), stubs, tmp, {})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        calls = (tmp / log).read_text(encoding="utf-8")
        self.assertIn(
            "python3 -m pip install -r requirements.txt", calls
        )
