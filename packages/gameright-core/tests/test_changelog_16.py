from changelogkit import *  # noqa: F401,F403
import unittest
from gameright.core import changelog as cl
from changelogkit import entry


class KeepAChangelogRenderTests(unittest.TestCase):
    """The assembled form (issue #850): bracketed dated headings,
    entries grouped under the six categories, compare links."""

    def test_render_section_groups_under_the_categories_in_order(self):
        entries = [
            entry(
                "0.5.0-z-fix.md",
                "bump: patch\nship: yes\nkind: fixed\n\nA repair.\n",
            ),
            entry(
                "0.5.0-a-feature.md",
                "bump: minor\nship: yes\nkind: added\n\nA new surface.\n",
            ),
            entry(
                "0.5.0-m-change.md",
                "bump: patch\nship: yes\nkind: changed\n\nA behaviour moves.\n",
            ),
        ]
        section = cl.render_section(cl.Version(0, 5, 0), entries, "2026-12-16")
        self.assertTrue(section.startswith("## [0.5.0] - 2026-12-16\n"))
        self.assertLess(section.index("### Added"), section.index("### Changed"))
        self.assertLess(section.index("### Changed"), section.index("### Fixed"))
        self.assertLess(
            section.index("### Added"), section.index("- A new surface.")
        )
        self.assertLess(section.index("### Fixed"), section.index("- A repair."))
        self.assertNotIn("### Removed", section)

    def test_render_section_refuses_an_unclassified_entry(self):
        standing = cl.parse_entry(
            "0.5.0-x.md",
            "bump: patch\nship: no\n\nWritten before the category.\n",
            require_kind=False,
        )
        with self.assertRaises(cl.EntryError):
            cl.render_section(cl.Version(0, 5, 0), [standing], "2026-12-16")

    def test_ensure_unreleased_inserts_above_the_newest_heading(self):
        text = "# Changelog\n\n## 0.1.0 — 2026-12-07\n\nFoundation.\n"
        out = cl.ensure_unreleased(text)
        self.assertLess(
            out.index("## [Unreleased]"), out.index("## 0.1.0")
        )
        self.assertEqual(cl.ensure_unreleased(out), out)

    def test_ensure_unreleased_appends_to_a_headingless_changelog(self):
        out = cl.ensure_unreleased("# Changelog\n")
        self.assertIn("## [Unreleased]", out)

    def test_link_block_compares_each_version_to_its_predecessor(self):
        block = cl.render_link_block(
            [cl.Version(0, 3, 2), cl.Version(0, 3, 1), cl.Version(0, 3, 0)],
            "ViraXVespa/GameRight",
            unreleased=True,
        )
        lines = block.splitlines()
        self.assertEqual(
            lines[0],
            "[Unreleased]: https://github.com/ViraXVespa/GameRight"
            "/compare/v0.3.2...HEAD",
        )
        self.assertIn(
            "[0.3.2]: https://github.com/ViraXVespa/GameRight"
            "/compare/v0.3.1...v0.3.2",
            lines,
        )
        # The oldest recorded release links to its own tag page:
        # there is no earlier tag to compare against.
        self.assertIn(
            "[0.3.0]: https://github.com/ViraXVespa/GameRight"
            "/releases/tag/v0.3.0",
            lines,
        )

    def test_link_block_defines_a_restarted_version_once(self):
        block = cl.render_link_block(
            [cl.Version(0, 2, 0), cl.Version(0, 1, 0), cl.Version(0, 1, 0)],
            "ViraXVespa/GameRight",
        )
        self.assertEqual(block.count("[0.1.0]:"), 1)
