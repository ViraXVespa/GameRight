from skillplacekit import *  # noqa: F401,F403
import unittest
from gameright.core import skillplace
from gameright.core.agentroutes import RouteError
from gameright.core.routedecl import Profile, SkillsPlacement, declared_routes
from gameright.core.routegen import boot_decl_lines, example_profile
from gameright.core.skills import load_skills, load_store, load_variants
from skillplacekit import _profile


class DeclarationTests(unittest.TestCase):
    def test_skills_fact_parses_with_defaults(self):
        profile = _profile(
            {"route": "local", "skills": {"dir": ".claude/skills"}}
        )
        self.assertEqual(
            profile.skills, SkillsPlacement(".claude/skills", "folder", None)
        )

    def test_skills_fact_parses_form_and_route(self):
        profile = _profile(
            {
                "route": "local",
                "skills": {
                    "dir": ".agents/skills",
                    "form": "folder",
                    "route": "web",
                },
            }
        )
        self.assertEqual(profile.skills.dir, ".agents/skills")
        self.assertEqual(profile.skills.route, "web")

    def test_no_skills_fact_means_no_placement(self):
        profile = _profile({"route": "local"})
        self.assertIsNone(profile.skills)

    def test_skills_fact_refusals(self):
        bad = [
            {"skills": {"form": "folder"}},  # no dir
            {"skills": {"dir": "../skills"}},  # climbs out
            {"skills": {"dir": ".claude/skills/"}},  # trailing slash
            {"skills": {"dir": "/abs/skills"}},  # absolute
            {"skills": {"dir": ".x/skills", "form": "scroll"}},  # form
            {"skills": {"dir": ".x/skills", "route": "sideways"}},  # route
            {"skills": {"dir": ".x/skills", "depth": "2"}},  # unknown key
            {"skills": ".claude/skills"},  # not a mapping
        ]
        for entry in bad:
            with self.subTest(entry=entry):
                with self.assertRaises(RouteError):
                    _profile({"route": "local", **entry})

    def test_declaration_writer_round_trips_the_skills_fact(self):
        profile = _profile(
            {
                "route": "local",
                "skills": {"dir": ".claude/skills", "route": "web"},
            }
        )
        lines = boot_decl_lines([], [profile])
        text = "\n".join(lines)
        self.assertIn("      skills:", text)
        self.assertIn("        dir: .claude/skills", text)
        self.assertIn("        form: folder", text)
        self.assertIn("        route: web", text)
        again = _profile(
            {
                "route": "local",
                "skills": {
                    "dir": ".claude/skills",
                    "form": "folder",
                    "route": "web",
                },
            }
        )
        self.assertEqual(again.skills, profile.skills)

    def test_shipped_examples_carry_placements(self):
        expected = {
            "grok-build": ".grok/skills",
            "grok-bot": ".agents/skills",
            "opencode": ".opencode/skills",
            "claude": ".claude/skills",
        }
        for name, directory in expected.items():
            with self.subTest(name=name):
                profile = example_profile(name)
                self.assertIsNotNone(profile)
                self.assertIsNotNone(profile.skills)
                self.assertEqual(profile.skills.dir, directory)


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skills, cls.variants = load_store()

    def _profile(self, route, skills_route=None, directory=".x/skills",
                 name="p"):
        skills = SkillsPlacement(directory, "folder", skills_route)
        vector = {"reach": "local", "code": "write",
                  "execution": "full", "persistence": "workspace"}
        return Profile(name, route, vector, skills=skills)

    def test_placement_shape(self):
        placed = skillplace.placements_for(
            self._profile("local"), self.skills, self.variants
        )
        text = placed[".x/skills/oversized-files/SKILL.md"]
        lines = text.splitlines()
        self.assertEqual(lines[0], "---")
        self.assertEqual(lines[1], "name: oversized-files")
        self.assertTrue(lines[2].startswith("description: "))
        self.assertIn("Bring an over-cap file under its floor", lines[2])
        self.assertIn("Applies when: a file-cap check names", lines[2])
        self.assertEqual(lines[3], "---")
        # The provenance comment names skill, version, form, profile.
        self.assertIn(
            "Placed by `gameright setup starter` from the bundled "
            "skill `oversized-files` (v4, the base form) for the "
            "`p` profile",
            text,
        )
        # The body is the source's title and procedure — its own
        # header block does not ride into the placement.
        self.assertIn("# Handling an oversized file", text)
        self.assertIn("1. Inventory first.", text)
        self.assertNotIn("\nSkill: oversized-files", text)
        self.assertNotIn("\nVersion: 2", text)

    def test_a_placement_renders_under_the_settings(self):
        # Issue #1439: a placement is a serve — the text
        # laid down is the render under the tree's recorded
        # settings, never the stored form with its markers.
        placed = skillplace.placements_for(
            self._profile("local"), self.skills, self.variants,
            values={"understand_web_search": True})
        text = placed[".x/skills/flow-understand/SKILL.md"]
        self.assertIn("run a web search for prior art", text)
        self.assertNotIn("gameright-setting", text)
        placed = skillplace.placements_for(
            self._profile("local"), self.skills, self.variants,
            values={"understand_web_search": False})
        text = placed[".x/skills/flow-understand/SKILL.md"]
        self.assertNotIn("prior art", text)
        self.assertNotIn("gameright-setting", text)

    def test_local_placement_covers_every_bundled_skill(self):
        placed = skillplace.placements_for(
            self._profile("local"), self.skills, self.variants
        )
        self.assertEqual(len(placed), len(load_skills()))

    def test_web_placement_takes_web_forms_and_web_skills_only(self):
        placed = skillplace.placements_for(
            self._profile("web"), self.skills, self.variants
        )
        names = {rel.split("/")[-2] for rel in placed}
        # Only the skills serving web: oversized-files (in its
        # web form) and the route-unrestricted skills.
        self.assertIn("oversized-files", names)
        self.assertNotIn("resolve-dupes", names)
        text = placed[".x/skills/oversized-files/SKILL.md"]
        self.assertIn("the web form", text)
        self.assertIn("You cannot run a command or touch a file", text)

    def test_route_override_places_the_overrides_forms(self):
        placed = skillplace.placements_for(
            self._profile("local", skills_route="web"),
            self.skills,
            self.variants,
        )
        text = placed[".x/skills/oversized-files/SKILL.md"]
        self.assertIn("the web form", text)
        self.assertNotIn(".x/skills/resolve-dupes/SKILL.md", placed)

    def test_profile_without_the_fact_places_nothing(self):
        vector = {"reach": "local", "code": "write",
                  "execution": "full", "persistence": "workspace"}
        profile = Profile("p", "local", vector)
        self.assertEqual(
            skillplace.placements_for(profile, self.skills, self.variants),
            {},
        )

    def test_conflicting_profiles_at_one_path_are_refused(self):
        local = self._profile("local", directory=".shared/skills")
        web = self._profile("web", directory=".shared/skills", name="q")
        with self.assertRaises(skillplace.PlacementError):
            skillplace.all_placements([local, web])

    def test_aligned_profiles_at_distinct_paths_merge(self):
        one = self._profile("local", directory=".a/skills")
        two = self._profile("local", directory=".b/skills", name="q")
        merged = skillplace.all_placements([one, two])
        self.assertEqual(
            len(merged),
            len(skillplace.all_placements([one]))
            + len(skillplace.all_placements([two])),
        )

    def test_two_profiles_never_share_one_skills_directory(self):
        # A placement's provenance names its profile, so one
        # path carries one profile's placement; two profiles
        # at one directory are refused, aligned routes or not.
        one = self._profile("local", directory=".shared/skills")
        two = self._profile("local", directory=".shared/skills", name="q")
        with self.assertRaises(skillplace.PlacementError):
            skillplace.all_placements([one, two])
