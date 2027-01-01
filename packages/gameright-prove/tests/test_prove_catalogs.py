from provekit import *  # noqa: F401,F403

class ContractsTests(unittest.TestCase):
    def test_the_real_registry_passes(self):
        found = contracts_check(load_registry())
        self.assertEqual(found.status, "PASS", found.lines)

    def test_unresolvable_handler_fails(self):
        registry = Registry()
        registry.register(
            Command(
                name="bogus",
                group="prove",
                help="A command whose handler does not exist.",
                handler="wdbtools.nope:nope",
            )
        )
        found = contracts_check(registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("does not import" in line for line in found.lines))

    def test_non_callable_handler_fails(self):
        registry = Registry()
        registry.register(
            Command(
                name="bogus",
                group="prove",
                help="A command whose handler is data, not a function.",
                handler="gameright.core.contract:STATUSES",
            )
        )
        found = contracts_check(registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("not callable" in line for line in found.lines))

    def test_missing_help_fails(self):
        registry = Registry()
        registry.register(
            Command(
                name="bogus",
                group="prove",
                help="",
                handler="gameright.core.definitions:about",
                args=(Arg("verbose", kind="flag"),),
            )
        )
        found = contracts_check(registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("missing help" in line for line in found.lines))


class CatalogsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.registry = load_registry()
        generate.write_all(self.root, self.registry)

    def test_current_surfaces_and_good_refs_pass(self):
        write(self.root, "README.md", "Run `gameright look route` for a card.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertGreaterEqual(found.fields["refs"], 1)

    def test_stale_generated_surface_is_a_regeneration_note(self):
        # Issue #732: the surfaces are derived content, so a
        # stale one earns the regeneration note — the landing
        # regeneration's office — and the check still passes;
        # only authored defects (a dead reference) fail it.
        catalog = self.root / "generated" / "catalog.md"
        catalog.write_text(catalog.read_text(encoding="utf-8") + "tampered\n", encoding="utf-8")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["stale"], 1)
        self.assertEqual(found.fields["problems"], 0)
        self.assertTrue(
            any(
                "catalog.md is stale" in line
                and "no regeneration is owed in this change" in line
                for line in found.lines
            ),
            found.lines,
        )
        self.assertFalse(
            any(line.startswith("FAIL") for line in found.lines),
            found.lines,
        )

    def test_absent_jobs_index_is_a_publish_render_note(self):
        # GR #2027: the index renders at the publish, so its
        # absence in a change is a note naming the publish act
        # — never a failure, and never a per-command cascade.
        (self.root / "generated" / generate.JOBS_FILE).unlink()
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        absent = [
            line for line in found.lines if "jobs index is absent" in line
        ]
        self.assertEqual(len(absent), 1, found.lines)
        self.assertIn("the publish act renders it at the publish", absent[0])
        self.assertFalse(
            any("carries no row" in line for line in found.lines),
            found.lines,
        )
        self.assertFalse(
            any(line.startswith("FAIL") for line in found.lines),
            found.lines,
        )

    def test_row_naming_no_command_notes_the_index(self):
        # The index's disagreement with the registry is the
        # publish act's read-back to settle, so it stands as a
        # note; the failure that stands here is the authored
        # one — the bogus row's own backticked reference names
        # no registered command, and the reference scan reads
        # the index as a document like any other.
        path = self.root / "generated" / generate.JOBS_FILE
        path.write_text(
            path.read_text(encoding="utf-8")
            + "| `gameright look nosuch` | Nothing. | look |\n",
            encoding="utf-8",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("disagrees with the registry" in line
                and "renders at the publish" in line
                for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any("`gameright look nosuch` is not a registered command" in line
                for line in found.lines),
            found.lines,
        )
        self.assertFalse(
            any("names no command:" in line for line in found.lines),
            found.lines,
        )

    def test_command_with_no_index_row_is_a_publish_render_note(self):
        path = self.root / "generated" / generate.JOBS_FILE
        kept = "\n".join(
            line for line in path.read_text(encoding="utf-8").splitlines()
            if "gameright setup about" not in line
        ) + "\n"
        path.write_text(kept, encoding="utf-8")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("disagrees with the registry" in line
                and "renders at the publish" in line
                for line in found.lines),
            found.lines,
        )
        self.assertFalse(
            any(line.startswith("FAIL") for line in found.lines),
            found.lines,
        )

    def test_stale_job_prose_stays_a_note(self):
        path = self.root / "generated" / generate.JOBS_FILE
        path.write_text(
            path.read_text(encoding="utf-8") + "\n<!-- edited -->\n",
            encoding="utf-8",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertGreaterEqual(found.fields["stale"], 1)
        self.assertEqual(found.fields["problems"], 0)

    @requires_full_surface
    def test_dead_command_reference_fails(self):
        write(self.root, "guide.md", "Then run `gameright look nosuch` to see it.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("nosuch" in line for line in found.lines))

    @requires_full_surface
    def test_previously_unchecked_groups_are_checked(self):
        # The reference pattern's group set comes from the registry:
        # media / lint / img references count — and can fail — like
        # any other group's. (The hardcoded list this replaces never
        # saw them.)
        write(
            self.root,
            "guide.md",
            "Cut with `gameright media clip`, tidy with `gameright lint "
            "blanks`, inspect with `gameright img info`.\n",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertGreaterEqual(found.fields["refs"], 3)
        write(self.root, "guide2.md", "Then run `gameright media nosuch`.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("nosuch" in line for line in found.lines))

    @requires_full_surface
    def test_retired_command_in_release_history_passes(self):
        # Round-13 audit F2: CHANGELOG.md's assembled release
        # sections are history, not current state — a command named
        # there because its retirement was recorded must not fail
        # the check (GameRight's own tree failed on exactly this).
        write(
            self.root,
            "CHANGELOG.md",
            "# Changelog\n\n"
            "## [0.1.1] - 2026-12-01\n\n"
            "- Retired `gameright ship hash`; use `gameright prove contracts`.\n",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)

    @requires_full_surface
    def test_retired_command_in_a_live_doc_still_fails(self):
        # The F2 fix keeps its teeth: the same dead reference in a
        # current doc is genuinely stale and still fails.
        write(self.root, "guide.md", "Run `gameright ship hash` first.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("ship hash" in line for line in found.lines))

    @requires_full_surface
    def test_retired_command_in_an_unreleased_entry_still_fails(self):
        # Unreleased changelog entries are current material being
        # written now, so they are scanned in full like live docs.
        write(
            self.root,
            "changelog/unreleased/0.1.2-note.md",
            "bump: patch\nship: no\n\nMentions `gameright ship hash`.\n",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("ship hash" in line for line in found.lines))

    def test_tree_without_generated_dir_passes_with_a_note(self):
        bare = self.root / "bare"
        bare.mkdir()
        write(bare, "README.md", "No commands mentioned here.\n")
        found = catalogs_check(bare, self.registry)
        self.assertEqual(found.status, "PASS")
        self.assertTrue(any("does not apply" in line for line in found.lines))

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(catalogs_check(self.root / "gone", self.registry).status, "INFO")

    @requires_full_surface
    def test_gameright_own_tree_passes_catalogs(self):
        # Round-13 audit F2's acceptance shape: the check run on
        # GameRight's own tree — whose CHANGELOG.md records retired
        # commands in its release history — passes.
        repo = Path(__file__).resolve().parents[3]
        if not (repo / "CHANGELOG.md").is_file():
            self.skipTest("not running inside the GameRight tree")
        found = catalogs_check(repo, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True
    )


class CatalogsCarriedSetTests(unittest.TestCase):
    """GR #3037: in a repository the reference scan reads
    the documents the repository carries — a standing
    render is derived content, so a reference inside it
    never fails this check (its agreement with the
    registry is the publish render's read-back, stated by
    the index note); a reference in carried text fails as
    before. (A tree git cannot list keeps the whole-walk
    form: the CatalogsTests above.)"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.registry = load_registry()
        _git(self.root, "init", "-q")
        _git(self.root, "config", "user.email", "specimen@example.invalid")
        _git(self.root, "config", "user.name", "Specimen")

    def commit(self, *rels: str) -> None:
        _git(self.root, "add", *rels)
        _git(self.root, "commit", "-q", "-m", "specimen")

    def test_a_reference_in_ignored_residue_is_not_scanned(self):
        write(self.root, ".gitignore", "generated/\n")
        write(self.root, "guide.md", "Run `gameright look route` for a card.\n")
        self.commit(".gitignore", "guide.md")
        write(
            self.root,
            "generated/catalog.md",
            "See `gameright look nosuch` for details.\n",
        )
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["problems"], 0)
        self.assertEqual(found.fields["refs"], 1)

    def test_a_reference_in_carried_text_fails(self):
        write(self.root, "guide.md", "Then run `gameright look nosuch`.\n")
        found = catalogs_check(self.root, self.registry)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any(
                "`gameright look nosuch` is not a registered command" in line
                for line in found.lines
            ),
            found.lines,
        )




