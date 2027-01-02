"""The signaling demo suite (its notes stand in tests/signalingdemonotes_a.py and tests/signalingdemonotes_b.py)."""
from signalingdemokit import *  # noqa: F401,F403
from signalingdemokit import SignalingPageFixture


class SignalingDemoOrderTests(SignalingPageFixture):
    def test_the_page_order_is_the_ruled_order(self):
        # The floor first — its words, its clock, its
        # counts, its key — then the scene, then the
        # bottom panel with Completed, then the panels,
        # and the dock along the bottom.
        page = self._page()
        floor = page.index('<header id="floor">')
        stage = page.index('<main id="stage"')
        bottom = page.index('<section id="bottompanel"')
        panels = page.index('<div id="panels">')
        dock = page.index('<nav id="dock"')
        self.assertLess(floor, stage)
        self.assertLess(stage, bottom)
        self.assertLess(bottom, panels)
        self.assertLess(panels, dock)

    def test_the_floor_carries_its_words_before_any_data(self):
        # The cold-visitor cure (GR #3030): one visible
        # plain-words paragraph stands on the floor
        # itself — a first-time reader meets the
        # explanation before any mark or count.
        page = self._page()
        self.assertIn('<p class="floor-words">', page)
        self.assertIn("This page watches a team of AI workers", page)
        self.assertIn("Nothing here is\n    staged", page)
        floor = page.split('<p class="floor-words">')[0]
        self.assertNotIn('id="counts"', floor)

    def test_the_boot_shell_stands_before_the_scene(self):
        # The stated first-paint shell stands in the
        # page's own order between the floor and the
        # scene — the reader never meets a blank dark.
        page = self._page()
        self.assertLess(page.index('<div id="boot"'),
                        page.index('<main id="stage"'))

    def test_the_site_root_carries_the_way_in(self):
        # The surroundings cure (GR #3214): the generated
        # site's root carries the live page's way in at
        # its head, named in plain words.
        import importlib.util
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location(
            "showcase", root / "tools" / "showcase.py")
        showcase = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(showcase)
        files, problems = showcase.build(root)
        self.assertEqual(problems, [])
        self.assertIn('<a href="signaling/">the live signal page</a>',
                      files["index.html"])
