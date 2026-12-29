import importlib
import unittest
from pathlib import Path
from gameright.core.registry import Registry
from gameright.prove import definitions
from gameright.prove.facadegraph import facade_graph
from test_facadegraph_FacadeUnitTests import ROUTES, SCRIPT, make_tree, unit_line


class ShapeReadTests(unittest.TestCase):
    def test_repeated_blocks_and_a_parallel_family_are_measured(self):
        shared_body = "\n".join(
            [
                "    total = 0",
                "    total = total + values[0]",
                "    total = total * 2",
                "    total = total - values[1]",
                "    total = abs(total)",
                "    total = total + values[2]",
                "    total = total // 3",
                "    total = total + values[3]",
                "    total = total % 7",
                "    total = total + values[4]",
                "    total = total * 5",
                "    total = total - values[5]",
                "    return total",
            ]
        )
        report = (
            "def {name}(rows):\n"
            "    out = []\n"
            "    for row in rows:\n"
            "        out.append(row * {factor})\n"
            "    out.append('marker-{name}')\n"
            "    out.sort()\n"
            "    total = len(out)\n"
            "    if total > 9:\n"
            "        total = 9\n"
            "    return total\n"
        )
        text = (
            "def alpha(values):\n"
            + shared_body
            + "\n\n\n"
            "def beta(values):\n"
            + shared_body
            + "\n\n\n"
            + report.format(name="size_report_lines", factor=2)
            + "\n"
            + report.format(name="cap_report_lines", factor=3)
            + "\n"
            + report.format(name="comp_report_lines", factor=5)
            + "\n\nif __name__ == '__main__':\n    pass\n"
        )
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "src/pkg/__init__.py": "",
                "src/pkg/report.py": text,
            }
        )
        with tree:
            found = facade_graph(Path(tree.name), show_all=True)
        self.assertGreater(found.fields["duplicated_lines"], 0)
        self.assertGreater(found.fields["parallel_excess_lines"], 0)
        self.assertTrue(
            any("duplicated" in row for row in found.lines), found.lines
        )
        self.assertTrue(
            any(
                row.startswith("SHAPE\tpkg.report\tparallel\t_report_lines x3")
                for row in found.lines
            ),
            found.lines,
        )


class VerdictTests(unittest.TestCase):
    def test_a_test_only_unit_is_reported_not_failed(self):
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "pyproject.toml": SCRIPT.format("pkg"),
                "src/pkg/__init__.py": "",
                "src/pkg/tool.py": "def work():\n    return 1\n",
                "src/pkg/tests/test_tool.py": (
                    "from pkg.tool import work\n\n\n"
                    "def test_work():\n    assert work() == 1\n"
                ),
            }
        )
        with tree:
            found = facade_graph(Path(tree.name), show_all=True)
        self.assertEqual(found.status, "PASS")
        self.assertIn("verdict=test-only", unit_line(found, "pkg.tool"))
        self.assertEqual(found.fields["test_only"], 1)

    def test_a_bare_sibling_import_resolves(self):
        tree = make_tree(
            {
                "design/routes.yaml": ROUTES,
                "src/runner.py": (
                    "import helper\n\n\n"
                    "if __name__ == '__main__':\n    helper.go()\n"
                ),
                "src/helper.py": "def go():\n    return 1\n",
            }
        )
        with tree:
            found = facade_graph(Path(tree.name), show_all=True)
        self.assertEqual(found.status, "PASS")
        line = unit_line(found, "runner")
        self.assertIn("pieces=1", line)
        self.assertIn("verdict=live", line)
        self.assertTrue(
            any(
                row.startswith("PIECE\trunner\thelper\t") for row in found.lines
            )
        )

    def test_no_python_under_the_code_roots_is_info(self):
        tree = make_tree({"design/routes.yaml": ROUTES, "src/.keep": ""})
        with tree:
            found = facade_graph(Path(tree.name))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checked"], 0)


class RegistrationTests(unittest.TestCase):
    def test_the_command_is_registered_and_its_handler_resolves(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("prove", "facade-graph")
        module_name, func_name = command.handler.split(":")
        handler = getattr(importlib.import_module(module_name), func_name)
        self.assertTrue(callable(handler))


if __name__ == "__main__":
    unittest.main()
