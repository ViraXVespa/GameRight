from filecapkit import *  # noqa: F401,F403

class FileTypesConfigTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _types(self, routes_text: str | None):
        if routes_text is not None:
            write(self.root, "design/routes.yaml", routes_text)
        return file_types(self.root)

    def test_defaults_when_no_routes_file(self):
        types, problem = self._types(None)
        self.assertEqual(problem, "")
        self.assertEqual(
            types,
            [("python", (".py",), FILE_CAP_BYTES, "package", (), None),
             ("gdscript", (".gd",), FILE_CAP_BYTES, "roots", (), None)],
        )

    def test_defaults_when_routes_declare_no_file_types(self):
        types, problem = self._types("code_roots: [src]\n")
        self.assertEqual(problem, "")
        self.assertEqual([entry.name for entry in types], ["python", "gdscript"])

    def test_declared_set_replaces_defaults_wholesale(self):
        types, problem = self._types(PY_ROUTES)
        self.assertEqual(problem, "")
        self.assertEqual(types, [("python", (".py",), 100, "package", (), None)])

    def test_declared_type_without_limit_gets_the_default(self):
        types, problem = self._types(
            "file_types:\n  rust:\n    extensions: [.rs]\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            types, [("rust", (".rs",), FILE_CAP_BYTES, "roots", (), None)]
        )

    def test_unknown_key_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    owner: bot\n"
        )
        self.assertIn("unknown key", problem)
        self.assertIn("owner", problem)

    def test_non_numeric_limit_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    limit: lots\n"
        )
        self.assertIn("not a number of bytes", problem)

    def test_declared_band_parses(self):
        types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 1000\n"
            "    band: 250\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(types[0].band, 250)

    def test_undeclared_band_is_none(self):
        # None is the undeclared marker: the band floor derives
        # from the limit at check time (half of it).
        types, problem = self._types(PY_ROUTES)
        self.assertEqual(problem, "")
        self.assertIsNone(types[0].band)

    def test_non_numeric_band_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    band: lots\n"
        )
        self.assertIn("not a number of bytes", problem)

    def test_negative_band_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    band: -5\n"
        )
        self.assertIn("negative", problem)

    def test_band_at_or_over_the_limit_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "    band: 100\n"
        )
        self.assertIn("at or over its limit", problem)

    def test_negative_limit_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [.py]\n    limit: -5\n"
        )
        self.assertIn("negative", problem)

    def test_extension_without_a_dot_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: [py]\n"
        )
        self.assertIn("does not start with a dot", problem)

    def test_duplicate_type_names_refused(self):
        # parse_routes builds a mapping, so the second python would
        # silently replace the first; the declaration is refused
        # instead of the cap running over half of it.
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 5\n"
        )
        self.assertIn("more than once", problem)
        self.assertIn("python", problem)

    def test_scalar_extensions_refused(self):
        _types, problem = self._types(
            "file_types:\n  python:\n    extensions: .py\n"
        )
        self.assertIn("must declare extensions as a list", problem)

    def test_type_that_is_not_a_mapping_refused(self):
        _types, problem = self._types("file_types:\n  python: [.py]\n")
        self.assertIn("must be a mapping", problem)

    def test_unreadable_routes_are_a_problem_not_defaults(self):
        _types, problem = self._types("file_types: [python\n")
        self.assertNotEqual(problem, "")

    def test_default_dupe_scope_follows_the_extensions(self):
        # Issue #165: the scope is a fact about name resolution —
        # .py package, .gd roots, anything else roots, and a mixed
        # type carrying .gd takes roots (the name-global language
        # governs the default).
        cases = {
            "python": ([".py"], "package"),
            "gdscript": ([".gd"], "roots"),
            "rust": ([".rs"], "roots"),
            "mixed": ([".py", ".gd"], "roots"),
        }
        for name, (exts, scope) in cases.items():
            with self.subTest(type=name):
                types, problem = self._types(
                    "file_types:\n"
                    f"  {name}:\n"
                    f"    extensions: [{', '.join(exts)}]\n"
                )
                self.assertEqual(problem, "")
                self.assertEqual(types[0].dupes, scope)

    def test_declared_dupe_scopes_parse(self):
        for word in ("roots", "package", "off"):
            with self.subTest(dupes=word):
                types, problem = self._types(
                    "file_types:\n"
                    "  python:\n"
                    "    extensions: [.py]\n"
                    f"    dupes: {word}\n"
                )
                self.assertEqual(problem, "")
                self.assertEqual(types[0].dupes, word)

    def test_dupes_false_spells_off_and_true_spells_the_default(self):
        types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupes: false\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(types[0].dupes, "off")
        types, problem = self._types(
            "file_types:\n"
            "  gdscript:\n"
            "    extensions: [.gd]\n"
            "    dupes: true\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(types[0].dupes, "roots")

    def test_unknown_dupe_scope_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupes: everywhere\n"
        )
        self.assertIn("not a scope", problem)
        self.assertIn("everywhere", problem)

    def test_dupe_scope_that_is_not_a_word_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupes: [roots]\n"
        )
        self.assertIn("must be one word", problem)

    def test_dupe_allow_parses_lowercased_and_deduped(self):
        types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupe_allow: [Converters.py, util.py, converters.py]\n"
        )
        self.assertEqual(problem, "")
        self.assertEqual(types[0].dupe_allow, ("converters.py", "util.py"))

    def test_dupe_allow_that_is_not_a_list_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupe_allow: converters.py\n"
        )
        self.assertIn("dupe_allow as a list", problem)

    def test_dupe_allow_entry_with_a_path_refused(self):
        _types, problem = self._types(
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    dupe_allow: [src/converters.py]\n"
        )
        self.assertIn("not a plain file name", problem)
