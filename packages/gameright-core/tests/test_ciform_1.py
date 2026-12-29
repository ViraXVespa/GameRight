from ciformkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core.ciform import (
    CoupledForm,
    HomeForm,
    detect_ci_form,
    guard_name,
)
from test_cisetup import ALL_SURFACES, FULL_TREE_FILES, job_names, make_tree, run_values
from ciformkit import COUPLED_FILES, COUPLING_TOML, FORM, GUARDS, ROOT_FIRST_COUPLING_TOML, ROOT_FIRST_FILES, ROOT_FIRST_FORM


class DetectionTests(unittest.TestCase):
    def test_coupled_consumer_reads_from_its_declaration(self):
        with make_tree(COUPLED_FILES) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form, FORM)
        self.assertEqual(guards, GUARDS)

    def test_root_package_names_the_partner_itself(self):
        # Issue #849: a declaration whose first package is
        # the partner's root (".") states the partner's
        # own distribution — the one its root install
        # carries — never the path's ".".
        with make_tree(ROOT_FIRST_FILES) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form, ROOT_FIRST_FORM)
        self.assertNotIn(".", form.packages)

    def test_root_package_without_a_partner_name_refuses(self):
        files = {
            **ROOT_FIRST_FILES,
            "coupling.toml": ROOT_FIRST_COUPLING_TOML.replace(
                'name = "gameright"\n', ""
            ),
        }
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("root package", problems[0])

    def test_consuming_partner_without_a_name_refuses(self):
        # Issue #1004: the install step binds its checkout
        # path to the partner by name, so a consuming partner
        # that declares no name leaves the generated pass
        # speaking about whatever tree the path happens to
        # hold — the form refuses instead of emitting it.
        files = {
            **COUPLED_FILES,
            "coupling.toml": COUPLING_TOML.replace(
                'name = "gameright"\n', ""
            ),
        }
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("no name", problems[0])

    def test_ci_python_comes_from_the_declaration(self):
        files = {**COUPLED_FILES, "coupling.toml": COUPLING_TOML + '\n[ci]\npython = "3.13"\n'}
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form.python, "3.13")

    def test_harness_source_earns_the_home_form(self):
        # Issue #902: a tree carrying the harness source is
        # the harness's own tree — its form is the home form,
        # read from the tree itself; no declaration is needed
        # and none is consulted for it.
        files = {
            **FULL_TREE_FILES,
            "packages/gameright-core/pyproject.toml": "[project]\n",
        }
        with make_tree(files) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form, HomeForm())
        self.assertEqual(guards, frozenset())

    def test_the_home_form_stands_ahead_of_a_coupling_declaration(self):
        # A tree carrying the harness source is the partner
        # every coupling names, never a consumer of itself:
        # even a consuming declaration does not make it a
        # coupled consumer. The declaration's guards still
        # read — the forms are independent on that axis.
        files = {
            **COUPLED_FILES,
            "packages/gameright-core/pyproject.toml": "[project]\n",
        }
        with make_tree(files) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form, HomeForm())
        self.assertEqual(guards, GUARDS)

    def test_advancement_only_partners_declare_no_form(self):
        # GameRight's own coupling shape: partners it consumes
        # no code from earn no coupled form. This fixture
        # carries no harness source, so no home form stands
        # either (issue #902), and its generation stands in
        # the published form as it always has.
        files = {
            **FULL_TREE_FILES,
            "coupling.toml": (
                "[[partner]]\n"
                'name = "depthdriver"\n'
                'url = "https://github.com/ViraXVespa/DepthDriver.git"\n'
                'dir = "DepthDriver"\n'
                'branch = "main"\n'
            ),
        }
        with make_tree(files) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertIsNone(form)
        self.assertEqual(guards, frozenset())

    def test_no_declarations_no_form(self):
        with make_tree(FULL_TREE_FILES) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual((form, guards, problems), (None, frozenset(), []))

    def test_ssh_url_names_the_same_repository(self):
        files = {
            **COUPLED_FILES,
            "coupling.toml": COUPLING_TOML.replace(
                "https://github.com/ViraXVespa/GameRight.git",
                "git@github.com:ViraXVespa/GameRight.git",
            ),
        }
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form.repository, "ViraXVespa/GameRight")

    def test_consuming_partner_without_the_coupling_tool_refuses(self):
        files = {k: v for k, v in COUPLED_FILES.items() if k != "tools/coupling.py"}
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("tools/coupling.py", problems[0])

    def test_unreadable_coupling_declaration_refuses(self):
        files = {**COUPLED_FILES, "coupling.toml": "[[partner]\nname = "}
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("coupling.toml", problems[0])

    def test_misshapen_ci_python_refuses(self):
        files = {
            **COUPLED_FILES,
            "coupling.toml": COUPLING_TOML + '\n[ci]\npython = "3"\n',
        }
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("python", problems[0])

    def test_guard_tool_without_a_registry_refuses(self):
        files = {**COUPLED_FILES, "tools/affected_tests.py": "# no registry\n"}
        with make_tree(files) as root:
            _form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(guards, frozenset())
        self.assertEqual(len(problems), 1)
        self.assertIn("GUARD_INPUTS", problems[0])

    def test_guard_name_spelling(self):
        self.assertEqual(guard_name("code-map"), "code_map")
        self.assertEqual(guard_name("roadmap"), "roadmap")

    def test_guards_read_from_the_affected_declaration(self):
        # Issue #2112: a tree that moved its registry into
        # design/affected.yaml — the form the prove judge
        # takes — reads its guards from the declaration,
        # though the guard tool's own text names none.
        files = {
            **COUPLED_FILES,
            "tools/affected_tests.py": "# the registry stands declared\n",
            "design/affected.yaml": (
                "guards:\n"
                "  roadmap: [design/roadmap.yaml]\n"
                "  code_map: [design/code-map.md]\n"
                "  file_cap: [scripts/]\n"
            ),
        }
        with make_tree(files) as root:
            _form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(guards, GUARDS)

    def test_declaration_wins_over_the_source_literal(self):
        # Issue #2112: where both stand, the declaration
        # is the registry's home — the literal is the
        # fallback for trees that have not adopted it.
        files = {
            **COUPLED_FILES,
            "design/affected.yaml": (
                "guards:\n"
                "  roadmap: [design/roadmap.yaml]\n"
            ),
        }
        with make_tree(files) as root:
            _form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(guards, frozenset({"roadmap"}))

    def test_declaration_without_guards_leaves_the_literal_standing(self):
        # Issue #2112: an affected declaration carrying no
        # guards mapping declares no registry — the guard
        # tool's literal stands as it always did.
        files = {
            **COUPLED_FILES,
            "design/affected.yaml": "test_roots: [tests]\n",
        }
        with make_tree(files) as root:
            _form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(guards, GUARDS)
