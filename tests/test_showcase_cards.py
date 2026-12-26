from __future__ import annotations
from showcasekit import *  # noqa: F401,F403
import re
import unittest
from showcasekit import ROOT, _load_generator, _site_text


class ShowcaseCompletenessTests(unittest.TestCase):
    def test_every_catalog_command_has_exactly_one_card(self):
        showcase = _load_generator()
        groups, _framing, _examples, _version = showcase.load_inputs(ROOT)
        catalog_ids = [c["id"] for g in groups for c in g["commands"]]
        card_ids = re.findall(r'data-command="([^"]+)"', _site_text())
        self.assertEqual(
            sorted(card_ids),
            sorted(catalog_ids),
            "the site's cards and the catalog's commands must be the same set",
        )
        self.assertEqual(
            len(card_ids),
            len(set(card_ids)),
            "a command appears on more than one card",
        )

    def test_generator_validation_catches_an_unframed_command(self):
        showcase = _load_generator()
        groups, framing, examples, _version = showcase.load_inputs(ROOT)
        framing["commands"] = dict(framing["commands"])
        framing["commands"].pop("look about")
        problems = showcase.validate(groups, framing, examples)
        self.assertTrue(
            any("look about" in problem for problem in problems),
            f"validation did not name the unframed command: {problems}",
        )


class ShowcaseInstallLineTests(unittest.TestCase):
    """Every card's Try-it names the distribution that actually ships
    the command (issue #198). The generator's mapping is declared in
    framing.json (a department default plus per-command overrides)
    because the generator also runs where no toolset is installed —
    the Pages workflow regenerates the site with a bare python3 —
    so, exactly like core's GROUP_PROVIDERS, the declared
    mapping is pinned here against entry-point discovery: core's own
    definitions plus each provider loaded alone into its own
    registry, attributed by its entry point's distribution."""

    def _declared_mapping(self):
        showcase = _load_generator()
        groups, framing, _examples, _version = showcase.load_inputs(ROOT)
        departments = framing["departments"]
        mapping = {}
        for group in groups:
            dept = departments[group["group"]]
            for command in group["commands"]:
                mapping[command["id"]] = showcase.command_package(
                    dept, framing["commands"][command["id"]]
                )
        return showcase, groups, mapping

    def _discovered_mapping(self):
        from importlib.metadata import entry_points

        from gameright.core import definitions
        from gameright.core.registry import ENTRY_POINT_GROUP, Registry

        mapping = {}
        core_registry = Registry()
        definitions.register(core_registry)
        for command in core_registry.commands():
            mapping[command.id] = "gameright-core"
        dists = set()
        for ep in entry_points(group=ENTRY_POINT_GROUP):
            dist = ep.dist.name if ep.dist is not None else ep.name
            dists.add(dist)
            provider_registry = Registry()
            ep.load()(provider_registry)
            for command in provider_registry.commands():
                mapping[command.id] = dist
        return mapping, dists

    def test_declared_packages_match_discovery(self):
        _showcase, _groups, declared = self._declared_mapping()
        discovered, dists = self._discovered_mapping()
        named = set(declared.values())
        if not (named - {"gameright-core"}) <= dists:
            self.skipTest("needs every toolset installed (full-install job)")
        for command_id, package in declared.items():
            self.assertIn(
                command_id,
                discovered,
                f"{command_id} is in the catalog but no provider registers it",
            )
            self.assertEqual(
                package,
                discovered[command_id],
                f"the {command_id} card says `pip install {package}` but "
                f"the command ships in {discovered[command_id]}",
            )

    def test_rendered_cards_carry_the_declared_package(self):
        showcase, _groups, declared = self._declared_mapping()
        files, problems = showcase.build(ROOT)
        self.assertEqual(problems, [])
        try_lines = {}
        for rel, content in files.items():
            if not rel.endswith(".html"):
                continue
            for match in re.finditer(
                r'data-command="([^"]+)".*?'
                r'<p class="try"><code>pip install (\S+)</code>',
                content,
                re.S,
            ):
                try_lines[match.group(1)] = match.group(2)
        self.assertEqual(sorted(try_lines), sorted(declared))
        for command_id, package in declared.items():
            self.assertEqual(try_lines[command_id], package)


class ShowcaseFreshInstallFramingTests(unittest.TestCase):
    """Issue #886: the framing set is read against the installed
    registry's own enumeration, not against the committed catalog.
    The catalog is derived content, regenerated at landing, so a
    command that lands without its framing entry is invisible to
    the catalog-reading tests above until a later regeneration —
    five commands stood unframed that way, and the gap surfaced
    only on a release PR, whose fresh install enumerated
    152 commands against the local read's stale 147. This witness
    builds the registry the way the CLI does — core's definitions
    plus every installed provider's entry point — and requires
    every enumerated command to stand framed, so the next command
    landing without its framing fails its own PR. An install can
    only be judged on what it carries: a partial install
    enumerates a subset and is judged on that subset, and the
    full-install job is where the whole surface stands."""

    def test_every_installed_command_is_framed(self):
        from gameright.core.registry import load_registry

        showcase = _load_generator()
        _groups, framing, _examples, _version = showcase.load_inputs(ROOT)
        framed = framing["commands"]
        registry = load_registry()
        enumerated = [command.id for command in registry.commands()]
        self.assertTrue(enumerated, "the installed registry enumerated nothing")
        for command_id in enumerated:
            self.assertIn(
                command_id,
                framed,
                f"{command_id} is registered by this install but has "
                "no showcase framing entry — a command lands with "
                "its framing, not after it",
            )
            entry = framed[command_id]
            self.assertTrue(
                entry.get("examples") or entry.get("produces"),
                f"{command_id} is framed with neither an example "
                "nor a produces line",
            )


if __name__ == "__main__":
    unittest.main()
