from ciformkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core.ciform import (
    CoupledForm,
    HomeForm,
    detect_ci_form,
    guard_name,
)
from gameright.core.cisetup import (
    WORKFLOW_REL,
    build_ci,
    job_surfaces,
    regenerate_workflows,
    render_workflow,
)
from gameright.core.commitrender import verify_generated
from gameright.core.ciworkflow import (
    SURFACE_TOOLSETS,
    gated_surfaces,
    surface_command,
    unwired_surfaces,
)
from test_cisetup import ALL_SURFACES, FULL_TREE_FILES, job_names, make_tree, run_values
from ciformkit import ALL_TOOLSETS, COUPLED_FILES, DD_COUPLING_TOML, DD_FILES, FORM, GUARDS, GitTree, form_with, job_block


class ToolsetEarningTests(unittest.TestCase):
    """Issue #826: in coupled form a surface is earned only
    when the install that must run its command is consumed."""

    def test_detection_carries_the_declared_packages(self):
        with make_tree(COUPLED_FILES) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form.packages, FORM.packages)

    def test_every_job_surface_stands_on_its_toolset(self):
        # The audit, pinned whole: for every job surface, a
        # form consuming every toolset wires its job, and a
        # form missing only the surface's own toolset leaves
        # it unwired — no surface's command is carried by an
        # install that does not consume its owner.
        for key, owner in SURFACE_TOOLSETS.items():
            with self.subTest(surface=key):
                wired = render_workflow([key], "9.9.9", form_with(ALL_TOOLSETS))
                self.assertIn(key, job_names(wired))
                lacking = form_with(ALL_TOOLSETS - {owner})
                self.assertEqual(unwired_surfaces([key], lacking), [key])
                text = render_workflow([key], "9.9.9", lacking)
                self.assertNotIn(key, job_names(text))
                self.assertIn(f"# No {key} job, deliberately (issue #826)", text)
                self.assertIn(surface_command(key), text)
                self.assertIn(owner, text)

    def test_the_published_form_wires_every_surface(self):
        # No form, no earning rule: the umbrella install
        # carries every toolset, so every surface wires.
        self.assertEqual(unwired_surfaces(ALL_SURFACES, None), [])
        self.assertEqual(
            job_surfaces(ALL_SURFACES),
            [key for key in ALL_SURFACES if key != "deps"],
        )

    def test_dd_shape_build_leaves_script_cap_unwired(self):
        with make_tree(DD_FILES) as root:
            found = build_ci(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unwired"], "script-cap")
        self.assertNotIn("script-cap", job_names(written))
        self.assertIn("# No script-cap job, deliberately (issue #826)", written)
        self.assertIn("gameright-godot", written)
        # The jobs field counts the per-surface jobs; the
        # workflow carries one more — the generated-surfaces
        # job (issue #1307), which no surface owns.
        self.assertIn("generated", job_names(written))
        self.assertEqual(
            found.fields["jobs"], len(job_names(written)) - 1
        )
        report = "\n".join(found.lines)
        self.assertIn("script-cap: the tree carries the surface", report)
        self.assertIn("gameright-godot", report)
        # The consumed toolsets' surfaces all stand wired.
        for job in ("changelog", "roadmap", "code-map", "contracts",
                    "load-graph", "file-cap", "prove"):
            self.assertIn(job, job_names(written))

    def test_consuming_godot_wires_script_cap(self):
        files = {
            **DD_FILES,
            "coupling.toml": DD_COUPLING_TOML.replace(
                '"packages/gameright-img"]',
                '"packages/gameright-img", "packages/gameright-godot"]',
            ),
        }
        with make_tree(files) as root:
            found = build_ci(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unwired"], "")
        self.assertIn("script-cap", job_names(written))
        block = job_block(written, "script-cap")
        self.assertIn("gameright prove script-cap", block)

    def test_an_unwired_surface_is_never_gated(self):
        lacking = form_with({"gameright-core", "gameright-doc"})
        self.assertEqual(
            gated_surfaces(ALL_SURFACES, GUARDS, lacking),
            ["roadmap", "code-map"],
        )
        text = render_workflow(ALL_SURFACES, "9.9.9", lacking, GUARDS)
        self.assertNotIn("file-cap", job_names(text))
        prove_only = form_with({"gameright-prove"})
        self.assertEqual(
            gated_surfaces(ALL_SURFACES, GUARDS, prove_only), ["file-cap"]
        )
        godot_only = form_with({"gameright-godot"})
        self.assertEqual(gated_surfaces(ALL_SURFACES, GUARDS, godot_only), [])
        text = render_workflow(ALL_SURFACES, "9.9.9", godot_only, GUARDS)
        self.assertNotIn("concurrency:", text)
        self.assertNotIn("This tree declares its guards", text)

    def test_no_wired_job_at_all_is_a_word_not_a_workflow(self):
        # A coupled tree whose earned surfaces (file-cap and
        # script-cap, from the one .gd file) belong entirely
        # to unconsumed toolsets: generation names the state
        # and writes nothing, like the deps-only tree.
        files = {
            "scripts/game.gd": "extends Node\n",
            "coupling.toml": (
                "[[partner]]\n"
                'name = "gameright"\n'
                'url = "https://github.com/ViraXVespa/GameRight.git"\n'
                'dir = "GameRight"\n'
                'branch = "main"\n'
                'packages = ["packages/gameright-core", '
                '"packages/gameright-look"]\n'
            ),
            "tools/coupling.py": "# the tree's coupling tool\n",
        }
        with make_tree(files) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-surfaces")
        report = "\n".join(found.lines)
        self.assertIn("none of them wires a job", report)
        self.assertIn("gameright-godot", report)
        self.assertIn("gameright-prove", report)

    def test_check_read_names_the_unwired_surface(self):
        with make_tree(DD_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            checked = build_ci(Path(root), check=True)
        self.assertEqual(checked.status, "PASS")
        self.assertIn(
            "script-cap: the tree carries the surface",
            "\n".join(checked.lines),
        )

    def test_the_verify_read_skips_an_unconsumed_render(self):
        # Issue #826, carried to the verify read (issue
        # #1307): a coupled tree carrying the baselines but
        # consuming no gameright-prove — the render's command
        # is not in the coupled install, so the read names
        # the surface not verified instead of failing it,
        # and the judged tree stands exactly as committed.
        # (The specimen was the roadmap before GR #2027; the
        # roadmap renders at the merge now and stands outside
        # this read entirely, so the baselines — the
        # branch-rendered surface another toolset owns —
        # carry the rule.)
        files = {
            "design/routes.yaml": (
                "code_roots: [src]\n"
                "file_types:\n"
                "  python:\n"
                "    extensions: [.py]\n"
                "    limit: 100\n"
                "    dupes: off\n"
            ),
            "src/big.py": "# " + "x" * 147 + "\n",
            "design/file-cap-baseline.json": (
                "[\n"
                "  {\n"
                '    "path": "src/big.py",\n'
                '    "bytes": 150,\n'
                '    "raises": [\n'
                "      {\n"
                '        "from": null,\n'
                '        "to": 150,\n'
                '        "reason": "fixture start",\n'
                '        "issue": "#1"\n'
                "      }\n"
                "    ]\n"
                "  }\n"
                "]\n"
            ),
            "coupling.toml": DD_COUPLING_TOML.replace(
                '"packages/gameright-prove", ', ""
            ),
            "tools/coupling.py": "# the tree's coupling tool\n",
        }
        tree = GitTree(files)
        try:
            found = verify_generated(tree.work)
            baseline = (
                tree.work / "design" / "file-cap-baseline.json"
            ).read_text(encoding="utf-8")
            commits = tree.remote_count()
        finally:
            tree.close()
        self.assertEqual(found.status, "PASS")
        self.assertEqual(commits, 1)
        self.assertIn('"bytes": 150', baseline)
        report = "\n".join(found.lines)
        self.assertIn("not verified: the baselines surface", report)
        self.assertIn("gameright-prove", report)


if __name__ == "__main__":
    unittest.main()
