from starterkit import *  # noqa: F401,F403
from gameright.core.found import parse_routes, read_routes
from gameright.core.starter import build_starter, classify_tree
from starterkit import snapshot


class LayDown_part2:
    def test_rerun_is_idempotent(self):
        build_starter(self.root)
        before = snapshot(self.root)
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["written"], 0)
        self.assertEqual(snapshot(self.root), before)

    def test_constitution_carries_a_parseable_job_table(self):
        # Issue #274: the constitution's job table must be
        # machine-findable — a data block in the subset shape
        # parse_routes reads, with stable job ids, a goal
        # statement per job, and its serving tools. The prose
        # table and the block are one table in two renderings:
        # every goal in the block stands in the prose too.
        # The constitution is laid down under the cloud route
        # (issue #557 S2: it is the Cloud route's charter).
        build_starter(self.root, routes=["cloud"])
        text = (self.root / "documentation/protocol/maintenance.md").read_text(encoding="utf-8")
        self.assertIn("## The job table", text)
        self.assertIn("Builders never measure", text)
        blocks = [
            part.split("```", 1)[0]
            for part in text.split("```yaml\n")[1:]
        ]
        tables = [parse_routes(block) for block in blocks]
        tables = [table for table in tables if "jobs" in table]
        self.assertEqual(len(tables), 1, text)
        jobs = tables[0]["jobs"]
        self.assertEqual(
            sorted(jobs),
            ["docs-sweep", "extract", "relocate", "size-sweep", "warnscan"],
        )
        for job_id, entry in jobs.items():
            self.assertIsInstance(entry, dict, job_id)
            goal = entry["goal"]
            self.assertTrue(goal.endswith("."), (job_id, goal))
            self.assertIn(goal, text, job_id)
            tools = entry["tools"]
            self.assertIsInstance(tools, list, job_id)
            self.assertTrue(tools, job_id)
            for tool in tools:
                self.assertTrue(tool.startswith("gameright "), (job_id, tool))

    def test_refactor_recipe_carries_the_rule_level(self):
        # Issue #548: the starter's split-and-move recipe
        # stands at the rule level of the demo recipe it
        # replaces — the no-new-code enumeration with its
        # wiring list, the placement and naming rules, and
        # proof by line-multiset compare — generalized for
        # adopters, with the Godot-specific rules marked as
        # Godot's.
        build_starter(self.root, modules=["refactor"])
        text = (self.root / "documentation/protocol/refactor.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())
        for phrase in (
            "## No new code",
            "No features, tunables, comments, renames, reformats or drive-by cleanups",
            "near-identical existing bodies",
            "Wiring is not new behaviour",
            "stays beside its folder",
            "Basenames are unique repo-wide",
            "Keep a qualifier",
            "helpers never load the facade",
            "line-multiset compare",
            "Godot:",
        ):
            self.assertIn(phrase, flat, phrase)

    def test_prove_rules_laid_down_with_the_default_selection(self):
        # Issue #277 rides the starter (issue #274): a new
        # adoption receives documentation/design/prove_rules.yaml declaring
        # the default selection in full — the class mapping
        # and the docs-size limit the umbrella would otherwise
        # keep as built-in habits.
        build_starter(self.root)
        data, problem = read_routes(self.root / "documentation/design/prove_rules.yaml")
        self.assertEqual(problem, "")
        checks = data["checks"]
        self.assertEqual(checks["contracts"]["classes"], ["drift"])
        self.assertEqual(checks["catalogs"]["classes"], ["drift"])
        self.assertEqual(checks["load-graph"]["classes"], ["claim", "drift"])
        self.assertEqual(checks["docs-size"]["limit"], "8000")
        for name in ("file-cap", "script-cap", "gd-load", "selftests"):
            self.assertEqual(checks[name], {}, name)

    def test_constitution_and_ruleset_follow_the_authored_discipline(self):
        # Scope 4 of issue #274: the two new files are
        # starter-managed authored files, not create-once —
        # an adopter's edit is never silently rewritten: the
        # re-run refuses in plain words naming the file, and
        # --force replaces it deliberately. (The constitution
        # rides the cloud route since issue #557 S2.)
        build_starter(self.root, routes=["cloud"])
        for rel in ("documentation/protocol/maintenance.md", "documentation/design/prove_rules.yaml"):
            target = self.root / rel
            original = target.read_text(encoding="utf-8")
            target.write_text(original + "\nThe adopter's own line.\n", encoding="utf-8")
            found = build_starter(self.root)
            self.assertEqual(found.status, "FAIL", rel)
            self.assertEqual(found.fields["error"], "files-differ", rel)
            self.assertIn(rel, "\n".join(found.lines), rel)
            self.assertIn("The adopter's own line.", target.read_text(encoding="utf-8"), rel)
            found = build_starter(self.root, force=True)
            self.assertEqual(found.status, "PASS", (rel, found.lines))
            self.assertEqual(target.read_text(encoding="utf-8"), original, rel)

    def test_create_once_files_carry_the_record(self):
        # Issue #234: the changelog scheme's local record and
        # the setup record are laid down with the starter.
        found = build_starter(self.root, modules=["graph"], code_roots=["src"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["create_once_written"], 2)
        self.assertEqual(found.fields["create_once_present"], 0)
        record = (self.root / "changelog/README.md").read_text(encoding="utf-8")
        self.assertIn("changelog/unreleased/", record)
        self.assertIn("bump:", record)
        self.assertIn("ship:", record)
        self.assertIn("**0.1.0**", record)
        self.assertIn("reset: 0.1.0", record)
        notes = (self.root / "SETUP_NOTES.md").read_text(encoding="utf-8")
        self.assertIn("## What was configured", notes)
        self.assertIn("## What was deliberately skipped, and why", notes)
        self.assertIn("## Layout seams found", notes)
        # The configured section is pre-filled from the run's
        # own facts: the module and code root it was given.
        self.assertIn("Opt-in modules: `graph`", notes)
        self.assertIn("Code roots: `src`", notes)
        self.assertIn("Actor surfaces: `default`", notes)
        for rel in ("changelog/README.md", "SETUP_NOTES.md"):
            self.assertTrue(
                any(line.startswith(f"create-once: {rel} written") for line in found.lines),
                found.lines,
            )
