from provekit import *  # noqa: F401,F403
from provebasekit import LoadGraphStatusTruthTestsBase  # noqa: E402,F401


def _git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


class LoadGraphCarriedSetTests(LoadGraphStatusTruthTestsBase):
    """GR #3037: load-graph's doc enumerations read the
    files the repository carries — a design surface
    standing in the checkout but not carried by it is a
    render (the code map renders into design/), owed no
    route and no index row as a hand doc; its authored
    source is judged in its place. (A tree git cannot
    list keeps the disk-walk form: the standing
    load-graph suites.)"""

    def test_an_ignored_design_render_is_owed_no_route_or_row(self):
        _git(self.root, "init", "-q")
        _git(self.root, "config", "user.email", "specimen@example.invalid")
        _git(self.root, "config", "user.name", "Specimen")
        write(self.root, ".gitignore", "design/code-map.md\n")
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "-m", "specimen")
        write(self.root, "design/code-map.md", "# Code map (render)\n")
        found = load_graph(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertFalse(
            any(
                "design/code-map.md" in line
                for line in self._fails(found)
            ),
            found.lines,
        )
