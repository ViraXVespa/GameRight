"""``gameright setup ci`` tests: the affected-tests job's
provisioning (issue #907).

The derivation's witnesses (the tree's deps aggregate ->
the spec, the refusals in plain words), the render's
witnesses in each form (the steps' placement, their
conditions, the step-ordering classification), and the
behavioural witnesses: the emitted provisioning scripts,
run under bash against stub commands, doing what their
faces say — the carry suite's discipline, applied to the
steps this issue adds.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.ciform import CoupledForm, HomeForm
from gameright.core import platformfact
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
from gameright.core.cideviations import DECLARATIONS_REL
from gameright.core.cisetup import (
    WORKFLOW_REL,
    build_ci,
    regenerate_workflows,
    render_workflow,
)
from test_cisetup import ALL_SURFACES, make_tree
from test_cisetup_home import home_step_kind
from test_cisetup_steps import WORK_STEP_CLASSES, job_steps, step_kind

SURFACES = [*ALL_SURFACES, "affected-tests"]
SPEC = Provisioning(
    ("ffmpeg", "fontconfig", "tesseract-ocr", "xvfb"),
    GODOT_VERSION,
    ("viewer",),
)
CARRIED_IF = "if: steps.affected_tests_carry.outputs.carried == 'true'"
# The classify form's conditions (issue #1734): the gated
# job's steps stand down on the change set's
# classification, and its closing step reports the
# stood-down sentence on the classification's other side.
CLASSIFY_IF = "if: needs.changes.outputs.tests == 'true'"
CLASSIFY_DOWN_IF = "if: needs.changes.outputs.tests != 'true'"
CLASSIFY_CARRIED_IF = (
    "if: needs.changes.outputs.tests == 'true' && "
    "steps.affected_tests_carry.outputs.carried == 'true'"
)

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


def manifest(*deps: tuple[str, str, bool, str]) -> str:
    """deps.toml text for (name, kind, required, find) rows:
    the fields parse_manifest validates, filled honestly."""
    lines = []
    for name, kind, required, find in deps:
        lines.append(f"[{name}]")
        lines.append(f'kind = "{kind}"')
        lines.append(f"required = {'true' if required else 'false'}")
        if find:
            lines.append(f"find = [{find}]")
        if kind == "python-module":
            lines.append(f'module = "{name}"')
        lines.append(f'needed_by = "the tests of {name}"')
        lines.append(f'get = "Install {name}."')
        lines.append("")
    return "\n".join(lines)


def step_script(step: str) -> str:
    """A step's run script, extracted from its rendered
    text — the carry suite's extraction, shared shape."""
    lines = step.splitlines()
    return "\n".join(lines[lines.index("run: |") + 1 :]) + "\n"


def work_classes(steps: list[str], kind_of) -> list[int]:
    """Every work step's duration class, in order — the
    step-ordering pin's read (issue #259): each work step
    classified exactly once."""
    classes = []
    for step in steps:
        if kind_of(step) != "work":
            continue
        matched = [
            seconds
            for needle, seconds in WORK_STEP_CLASSES.items()
            if needle in step
        ]
        assert len(matched) == 1, step
        classes += matched
    return classes


class DerivationTests(unittest.TestCase):
    def test_the_home_trees_aggregate_derives_the_reference_set(self):
        # The standing tree's own shape, trimmed to the
        # programs: media's ffmpeg/ffprobe, godot-shot's
        # tesseract and viewer, the godot toolsets' godot
        # and xvfb-run, media's fc-match — the derivation
        # reads the apt set the provisioned tests job
        # installs, the Godot pin, and viewer unprovisioned.
        files = {
            "deps.toml": manifest(
                ("git", "program", True, '"git"'),
                ("godot", "program", False, '"godot"'),
            ),
            "packages/gameright-media/src/gameright/media/data/deps.toml": manifest(
                ("ffmpeg", "program", True, '"ffmpeg"'),
                ("ffprobe", "program", True, '"ffprobe"'),
                ("fc-match", "program", False, '"fc-match"'),
                ("pillow", "python-module", False, ""),
            ),
            "packages/gameright-godot-shot/src/gameright/godot_shot/data/deps.toml": manifest(
                ("godot", "program", True, '"godot"'),
                ("tesseract", "program", True, '"tesseract"'),
                ("xvfb-run", "program", False, '"xvfb-run"'),
                ("viewer", "program", False, '"xdg-open", "open"'),
            ),
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec, SPEC)

    def test_a_tree_declaring_nothing_provisions_nothing(self):
        with make_tree({}) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec, EMPTY_PROVISIONING)
        self.assertFalse(spec.steps_stand)

    def test_stock_and_module_deps_earn_no_steps(self):
        files = {
            "deps.toml": manifest(
                ("git", "program", True, '"git"'),
                ("gh", "program", False, '"gh"'),
                ("pillow", "python-module", False, ""),
            )
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec, EMPTY_PROVISIONING)

    def test_a_tree_carrying_requirements_derives_their_install(self):
        # Issue #1435: the requirements file's standing
        # at the root is the declaration — a tree with
        # no deps manifest at all still derives the
        # install, because the gap is the file's, not
        # the aggregate's.
        with make_tree({"requirements.txt": "PyYAML>=6\n"}) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec.requirements, "requirements.txt")
        self.assertTrue(spec.steps_stand)
        self.assertEqual(spec.apt_packages, ())
        self.assertIsNone(spec.godot_version)

    def test_requirements_derive_beside_the_aggregate(self):
        files = {
            "deps.toml": manifest(
                ("ffmpeg", "program", True, '"ffmpeg"'),
            ),
            "requirements.txt": "PyYAML>=6\nPillow>=10\n",
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(spec.apt_packages, ("ffmpeg",))
        self.assertEqual(spec.requirements, "requirements.txt")

    def test_a_required_program_without_a_recipe_refuses(self):
        files = {
            "deps.toml": manifest(
                ("frobnicate", "program", True, '"frobnicate"'),
            )
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertIsNone(spec)
        self.assertEqual(len(problems), 1)
        self.assertIn("frobnicate", problems[0])
        self.assertIn("no provisioning recipe", problems[0])

    def test_a_disagreeing_aggregate_refuses_in_plain_words(self):
        files = {
            "deps.toml": manifest(
                ("git", "program", True, '"git"'),
            ),
            "packages/gameright-x/src/gameright/x/data/deps.toml": manifest(
                ("git", "program", True, '"git", "git-alias"'),
            ),
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertIsNone(spec)
        self.assertEqual(len(problems), 1)
        self.assertIn("git", problems[0])

    def test_an_unreadable_manifest_is_a_problem(self):
        with make_tree({"deps.toml": "not [valid toml"}) as root:
            spec, problems = read_provisioning(Path(root))
        self.assertIsNone(spec)
        self.assertEqual(len(problems), 1)

    def test_the_derivation_carries_the_trees_recorded_platform(self):
        # Issue #946: the provisioning's platform is the
        # tree's recorded fact — a tree whose SETUP_NOTES
        # carries a windows platform block derives a
        # windows provisioning; no block, the linux form.
        files = {
            "deps.toml": manifest(
                ("ffmpeg", "program", True, '"ffmpeg"'),
            ),
        }
        with make_tree(files) as root:
            spec, problems = read_provisioning(Path(root))
            self.assertEqual(problems, [])
            self.assertEqual(spec.platform, "linux")
            platformfact.write_block(
                Path(root) / "SETUP_NOTES.md", "windows", "2026-12-17")
            spec, problems = read_provisioning(Path(root))
            self.assertEqual(problems, [])
            self.assertEqual(spec.platform, "windows")


class WindowsProvisioningTests(unittest.TestCase):
    """Issue #946: the provisioning steps' windows form —
    the Godot fetch names the win64 archive, the apt
    install becomes a verification naming the declared
    programs, and no apt cache head stands."""

    WIN_SPEC = Provisioning(
        ("ffmpeg", "tesseract-ocr"), GODOT_VERSION, (), platform="windows"
    )

    def test_the_steps_take_the_windows_form(self):
        steps = "\n".join(provisioning_steps(self.WIN_SPEC))
        self.assertIn(f"Godot_v{GODOT_VERSION}-stable_win64.exe.zip", steps)
        self.assertIn(f"Godot_v{GODOT_VERSION}-stable_win64.exe", steps)
        self.assertNotIn("apt-get", steps)
        self.assertNotIn("linux.x86_64", steps)
        self.assertIn(
            "Verify the declared external deps stand on the runner",
            steps,
        )
        self.assertIn("ffmpeg ffprobe tesseract", steps)
        self.assertEqual(provisioning_head(self.WIN_SPEC), [])

    def test_the_linux_form_stands_as_before(self):
        steps = "\n".join(provisioning_steps(SPEC))
        self.assertIn(f"Godot_v{GODOT_VERSION}-stable_linux.x86_64.zip", steps)
        self.assertIn("apt-get", steps)
        self.assertNotIn("Verify the declared external deps", steps)
        self.assertNotEqual(provisioning_head(SPEC), [])


    def test_the_field_and_note_name_the_spec(self):
        self.assertEqual(
            provisioning_field(SPEC),
            "apt=ffmpeg,fontconfig,tesseract-ocr,xvfb;"
            f"godot={GODOT_VERSION};unprovisioned=viewer",
        )
        note = provisioning_note(SPEC)
        self.assertIn("ffmpeg, fontconfig, tesseract-ocr, xvfb", note)
        self.assertIn(f"Godot {GODOT_VERSION}", note)
        self.assertIn("viewer", note)
        self.assertIsNone(provisioning_note(EMPTY_PROVISIONING))
        self.assertEqual(provisioning_field(EMPTY_PROVISIONING), "")

    def test_the_field_and_note_name_the_requirements(self):
        # Issue #1435: the requirements install stands
        # in the spec's field in its own part, and the
        # note names it — alone, and beside the programs.
        req_only = Provisioning((), None, (), requirements="requirements.txt")
        self.assertEqual(
            provisioning_field(req_only), "requirements=requirements.txt"
        )
        note = provisioning_note(req_only)
        self.assertIsNotNone(note)
        self.assertIn("requirements.txt", note)
        full = Provisioning(
            ("ffmpeg",), GODOT_VERSION, ("viewer",),
            requirements="requirements.txt",
        )
        self.assertEqual(
            provisioning_field(full),
            f"apt=ffmpeg;godot={GODOT_VERSION};"
            "requirements=requirements.txt;unprovisioned=viewer",
        )
        note = provisioning_note(full)
        self.assertIn("ffmpeg", note)
        self.assertIn("requirements.txt", note)
        self.assertIn("viewer", note)


class PlatformGenerationTests(unittest.TestCase):
    """Issue #946: generation follows the tree's recorded
    platform — a windows tree's workflow stands its jobs
    on the windows runner with the bash stated form, and
    a platform with no stated runner form refuses
    generation in plain words, writing nothing."""

    def test_a_windows_tree_generates_the_windows_form(self):
        with make_tree({"CHANGELOG.md": "# Changelog\n"}) as root:
            platformfact.write_block(
                Path(root) / "SETUP_NOTES.md", "windows", "2026-12-17")
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            text = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertIn("runs-on: windows-latest", text)
        self.assertNotIn("ubuntu-latest", text)
        self.assertIn("shell: bash", text)

    def test_an_unnamed_platform_refuses_generation(self):
        with make_tree({}) as root:
            platformfact.write_block(
                Path(root) / "SETUP_NOTES.md", "macos", "2026-12-17")
            found = build_ci(Path(root))
            self.assertEqual(found.status, "FAIL")
            self.assertIn("macos", "\n".join(found.lines))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())


class RenderTests(unittest.TestCase):
    def affected_steps(self, form=None, provisioning=SPEC) -> list[str]:
        text = render_workflow(
            SURFACES, "9.9.9", form, provisioning=provisioning
        )
        return job_steps(text)["affected-tests"]

    def names(self, steps: list[str]) -> list[str]:
        return [
            step.splitlines()[0].removeprefix("- name: ")
            for step in steps
        ]

    def test_the_home_job_provisions_between_report_and_run(self):
        steps = self.affected_steps(HomeForm())
        names = self.names(steps)
        self.assertEqual(
            names,
            [
                "- uses: actions/checkout@v4",
                "- uses: actions/setup-python@v5",
                "Restore the pip download cache",
                "Install gameright (this checkout)",
                "Report the installed gameright version",
                "Name the runner image (for the apt cache key)",
                "Fetch the base ref for the diff",
                "Restore the Godot archive cache",
                "Install Godot (deps.toml)",
                "Restore the apt package archive cache",
                "Install the declared external deps (deps.toml)",
                "Run the affected tests",
                "Report the stood-down selection",
            ],
        )
        # Conditioned on the classification, like the home
        # fetch and run (issue #1734): every step stands
        # down inside the job when the change stands in
        # the no-tests class, and the closing step reports
        # the stood-down sentence on the other side of the
        # same condition. Before the classify form this
        # loop asserted the steps unconditional; the home
        # form's no-probe doctrine stands — no condition
        # here names a probe's output.
        for step in steps[:-1]:
            self.assertIn(CLASSIFY_IF, step)
            self.assertNotIn("outputs.carried", step)
        self.assertIn(CLASSIFY_DOWN_IF, steps[-1])
        # The step-ordering pin over this job (issue #259).
        classes = work_classes(steps, home_step_kind)
        self.assertEqual(classes, sorted(classes))
        # The apt step installs exactly the derived set,
        # and the Godot step fetches the pin, verified.
        apt = next(s for s in steps if "apt-get install" in s)
        self.assertIn(
            "ffmpeg fontconfig tesseract-ocr xvfb", apt
        )
        godot = next(
            s for s in steps if "godotengine/godot/releases" in s
        )
        self.assertIn(f"{GODOT_VERSION}-stable", godot)
        self.assertIn("sha512sum -c", godot)
        self.assertIn("GODOT_BIN", godot)

    def test_the_published_job_stands_the_provisioning_down(self):
        steps = self.affected_steps()
        names = self.names(steps)
        probe = next(
            i for i, n in enumerate(names) if "Ask the installed" in n
        )
        head = next(
            i for i, n in enumerate(names) if "runner image" in n
        )
        fetch = next(
            i for i, n in enumerate(names) if "Fetch the base" in n
        )
        run = next(
            i for i, n in enumerate(names) if "Run the affected" in n
        )
        self.assertLess(probe, head)
        self.assertLess(head, fetch)
        self.assertLess(fetch, run)
        # Every provisioning step stands down on the probe —
        # since issue #1734 under the combined condition:
        # the classification releases the step too, so the
        # probe's verdict stands as the condition's second
        # conjunct. The closing stood-down step is the one
        # step past the run, on the classification's other
        # side.
        for step in steps[head:-1]:
            if "actions/checkout@" in step:
                continue
            self.assertIn(CLASSIFY_CARRIED_IF, step, step)
        self.assertIn("Report the stood-down selection", names[-1])
        self.assertIn(CLASSIFY_DOWN_IF, steps[-1])
        classes = work_classes(steps, step_kind)
        self.assertEqual(classes, sorted(classes))

    def test_the_coupled_job_provisions_on_the_classification(self):
        # This test stood as ..._provisions_unconditional
        # until issue #1734: the coupled job's steps carried
        # no condition because the coupled form has no carry
        # probe. The classify form conditions them on the
        # classification instead — the no-probe doctrine
        # this test guards stands (no step names a probe's
        # output), and the run carries the classify
        # condition like every step of the job.
        steps = self.affected_steps(COUPLED_FORM)
        text = "\n".join(steps)
        self.assertIn("apt-get install", text)
        self.assertIn("godotengine/godot/releases", text)
        self.assertNotIn("outputs.carried", text)
        run = next(s for s in steps if "Run the affected" in s)
        self.assertIn(CLASSIFY_IF, run)

    def test_no_provisioning_no_steps(self):
        for provisioning in (None, EMPTY_PROVISIONING):
            with self.subTest(provisioning=provisioning):
                text = render_workflow(
                    SURFACES, "9.9.9", provisioning=provisioning
                )
                self.assertNotIn("apt-get install", text)
                self.assertNotIn("godotengine/godot/releases", text)
                self.assertNotIn("runner-image", text)

    def test_partial_specs_emit_partial_blocks(self):
        godot_only = Provisioning((), GODOT_VERSION, ())
        steps = self.affected_steps(HomeForm(), godot_only)
        text = "\n".join(steps)
        self.assertIn("Install Godot (deps.toml)", text)
        self.assertNotIn("apt-get install", text)
        self.assertNotIn("runner-image", text)
        apt_only = Provisioning(("ffmpeg",), None, ())
        steps = self.affected_steps(HomeForm(), apt_only)
        text = "\n".join(steps)
        self.assertIn("runner-image", text)
        self.assertIn("apt-get install", text)
        self.assertNotIn("Install Godot (deps.toml)", text)

    # Issue #1435: the requirements step in the full
    # spec's home job — its place in the pinned name
    # order, last among the provisioning steps,
    # immediately before the run, and the ordering pin
    # over the job with the step standing.
    REQ_SPEC = Provisioning(
        SPEC.apt_packages, SPEC.godot_version, SPEC.unprovisioned,
        requirements="requirements.txt",
    )

    def test_the_home_job_installs_requirements_before_the_run(self):
        steps = self.affected_steps(HomeForm(), self.REQ_SPEC)
        names = self.names(steps)
        self.assertEqual(
            names,
            [
                "- uses: actions/checkout@v4",
                "- uses: actions/setup-python@v5",
                "Restore the pip download cache",
                "Install gameright (this checkout)",
                "Report the installed gameright version",
                "Name the runner image (for the apt cache key)",
                "Fetch the base ref for the diff",
                "Restore the Godot archive cache",
                "Install Godot (deps.toml)",
                "Restore the apt package archive cache",
                "Install the declared external deps (deps.toml)",
                "Install the tree's declared Python requirements "
                "(requirements.txt)",
                "Run the affected tests",
                "Report the stood-down selection",
            ],
        )
        step = next(s for s in steps if "pip install -r" in s)
        self.assertIn(CLASSIFY_IF, step)
        self.assertIn(
            "python3 -m pip install -r requirements.txt", step
        )
        classes = work_classes(steps, home_step_kind)
        self.assertEqual(classes, sorted(classes))

    def test_the_requirements_step_carries_each_forms_condition(self):
        # The published form stands the step down on the
        # carry probe with the fetch and the run; the
        # coupled form conditions it on the classification
        # alone, like every step of that job.
        req_only = Provisioning((), None, (), requirements="requirements.txt")
        published = self.affected_steps(None, req_only)
        step = next(s for s in published if "pip install -r" in s)
        self.assertIn(CLASSIFY_CARRIED_IF, step)
        run = next(s for s in published if "Run the affected" in s)
        self.assertLess(published.index(step), published.index(run))
        coupled = self.affected_steps(COUPLED_FORM, req_only)
        step = next(s for s in coupled if "pip install -r" in s)
        self.assertIn(CLASSIFY_IF, step)
        self.assertNotIn("outputs.carried", step)
        run = next(s for s in coupled if "Run the affected" in s)
        self.assertLess(coupled.index(step), coupled.index(run))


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


class BuildCiTests(unittest.TestCase):
    def test_build_ci_wires_the_provisioning_and_names_it(self):
        files = {
            "CHANGELOG.md": "# Changelog\n",
            "changelog/unreleased/.gitkeep": "",
            "tests/test_sample.py": "import unittest\n",
            "deps.toml": manifest(
                ("ffmpeg", "program", True, '"ffmpeg"'),
                ("godot", "program", True, '"godot"'),
                ("viewer", "program", False, '"xdg-open", "open"'),
            ),
        }
        with make_tree(files) as root:
            found = build_ci(Path(root))
            text = (Path(root) / WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            found.fields["provisioning"],
            f"apt=ffmpeg;godot={GODOT_VERSION};unprovisioned=viewer",
        )
        self.assertIn("apt-get install", text)
        self.assertIn("godotengine/godot/releases", text)
        self.assertTrue(
            any(
                "affected-tests: the job provisions" in line
                for line in found.lines
            ),
            found.lines,
        )

    # Issue #1435's consumer shape, DepthDriver's: a
    # suite that imports its declared requirements, the
    # requirements file at the root, and no deps
    # manifest at all — the tree the generated job
    # could not run at the adoption (DD #2478).
    CONSUMER_FILES = {
        "CHANGELOG.md": "# Changelog\n",
        "changelog/unreleased/.gitkeep": "",
        "design/roadmap.yaml": "milestones: []\n",
        "design/code-map.md": "# Code map\n",
        "tests/test_sample.py": "import unittest\n",
        "requirements.txt": "PyYAML>=6\nPillow>=10\n",
    }

    # The declaration DepthDriver carries under GR
    # #846, in its shape: the job removed, its reason
    # the missing requirements install.
    CONSUMER_DECLARATION = (
        "[[deviation]]\n"
        'job = "affected-tests"\n'
        'action = "removed"\n'
        'reason = "the generated job runs the tree\'s affected '
        "unit tests but never installs the tree's declared "
        'Python requirements (requirements.txt)"\n'
    )

    def test_build_ci_installs_a_consumers_declared_requirements(self):
        with make_tree(self.CONSUMER_FILES) as root:
            found = build_ci(Path(root))
            text = (Path(root) / WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(
            found.fields["provisioning"], "requirements=requirements.txt"
        )
        self.assertIn(
            "Install the tree's declared Python requirements "
            "(requirements.txt)",
            text,
        )
        self.assertIn("python3 -m pip install -r requirements.txt", text)
        self.assertTrue(
            any(
                "requirements.txt" in line
                and "affected-tests: the job provisions" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_the_cured_job_reads_clean_under_the_check(self):
        # The check judges the result: the generated
        # file carrying the step is what the tree and
        # the generator agree on.
        with make_tree(self.CONSUMER_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_a_standing_removal_over_the_cured_job_reads_stale(self):
        # The acceptance's retirement: the consumer
        # takes the cured job back — it stands in the
        # installed file, carrying the requirements
        # install — and the declaration that removed it
        # reads as the stale declaration it then is, in
        # the mechanism's own named form (GR #846).
        files = {
            **self.CONSUMER_FILES,
            DECLARATIONS_REL: self.CONSUMER_DECLARATION,
        }
        with make_tree(files) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "deviation-stale")
        self.assertTrue(
            any(
                "not in effect" in line and "affected-tests" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_the_same_declaration_with_the_job_removed_reads_clean(self):
        # The state before the retirement: the job
        # stands removed under its declaration — the
        # regeneration's deviated render (issue #1412)
        # is the act that removes it — and the read
        # names the declaration in effect: the cure
        # does not break a standing consumer's read
        # before they retire the declaration.
        with make_tree(self.CONSUMER_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            (Path(root) / DECLARATIONS_REL).write_text(
                self.CONSUMER_DECLARATION, encoding="utf-8"
            )
            self.assertEqual(
                regenerate_workflows(Path(root)).status, "PASS"
            )
            text = (Path(root) / WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
            self.assertNotIn("\n  affected-tests:", text)
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("declared:" in line for line in found.lines),
            found.lines,
        )


if __name__ == "__main__":
    unittest.main()
