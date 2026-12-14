"""The dispatch records (issue #531; programme #526,
design §2.2): the entry parse (the changelog-shaped
grammar, the own-direction form, the carried fields),
citation parsing and quote resolution (verbatim,
against GitHub bodies through the gh seam and files
in the tree), the check's verdicts (sound, defective
with its named classes, unverified over an unread
store or source, the declared-empty store sound at
zero), the gates half (a claimed release the registry
does not record; a release since dispatch as a note),
and the render (quote first, gloss labelled; refusal
before any brief exists; the own-direction label on
the brief's face).

No test touches the live coordination tree, the live
registry, or the network: GitHub reads go through the
module's ``_gh_json`` seam, patched here, and every
store and registry is a temporary tree."""
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, statusdispatch
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusdispatch import (
    parse_citation,
    parse_entry,
    resolve_entry,
    run_dispatch_check,
    run_dispatch_render,
)

NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=timezone.utc)

QUOTE = "Use new verbs. The campaign is inconsequential."
COMMENT_URL = (
    "https://github.com/ViraXVespa/GameRight/issues/524"
    "#issuecomment-7682283269"
)
COMMENT_PATH = "repos/ViraXVespa/GameRight/issues/comments/7682283269"
COMMENT_BODY = (
    "## The Author's verdict\n\n"
    f'Verbatim: "{QUOTE}"\n\nSettled by her words.\n'
)

REGISTRY = """\
# Approval Gates — fixture

## G-1 · The standing gate
- **Held work:** the held thing.
- **Gate:** the Author's certification.
- **State:** WAITING.

## G-2 · The released gate
- **Held work:** the sent thing.
- **Gate:** the Author's word.
- **State:** RELEASED — her ruling, 2026-12-13, on #524.
"""


def entry_text(
    *,
    authority=COMMENT_URL,
    quote=QUOTE,
    target="GameRight desk",
    date="2026-12-13",
    gates="none",
    scope="Build the thing the verdict names.",
    title="Dispatch — the build",
):
    lines = [f"# {title}", ""]
    if authority is not None:
        lines.append(f"- **Authority:** {authority}")
    if quote is not None:
        lines.append(f"> {quote}")
    if target is not None:
        lines.append(f"- **Target:** {target}")
    if date is not None:
        lines.append(f"- **Date:** {date}")
    if gates is not None:
        lines.append(f"- **Gates:** {gates}")
    lines.append("")
    if scope is not None:
        lines.append("## Scope — main's gloss (not her words)")
        lines.append("")
        lines.append(scope)
    return "\n".join(lines) + "\n"


def fake_gh(bodies):
    def _fake(*args):
        # args: ("api", "repos/owner/repo/issues/comments/1")
        return bodies.get(args[-1])

    return _fake


SOUND_GH = fake_gh({COMMENT_PATH: {"body": COMMENT_BODY}})


def write_store(root: Path, entries: dict[str, str], *, readme=True):
    store = root / "dispatch.d"
    store.mkdir(parents=True, exist_ok=True)
    if readme:
        (store / "README.md").write_text(
            "# The dispatch store\n\nOne entry per dispatch.\n",
            encoding="utf-8",
        )
    for name, text in entries.items():
        (store / f"{name}.md").write_text(text, encoding="utf-8")
    return store


def write_registry(root: Path, text=REGISTRY):
    path = root / "gates.md"
    path.write_text(text, encoding="utf-8")
    return path


class ParseEntryTests(unittest.TestCase):
    def test_a_sound_entry_parses(self):
        entry = parse_entry("the-build", entry_text(gates="G-1 WAITING"))
        self.assertEqual(entry["defects"], [])
        self.assertEqual(entry["title"], "Dispatch — the build")
        self.assertEqual(entry["authority"], COMMENT_URL)
        self.assertEqual(entry["quote"], QUOTE)
        self.assertEqual(entry["target"], "GameRight desk")
        self.assertEqual(entry["date"], "2026-12-13")
        self.assertEqual(entry["gates"], [{"id": "G-1", "state": "WAITING"}])
        self.assertIn("Build the thing", entry["scope"])

    def test_the_own_direction_form_parses(self):
        entry = parse_entry(
            "own",
            entry_text(authority="none — main's own direction", quote=None),
        )
        self.assertEqual(entry["defects"], [])
        self.assertTrue(entry["own_direction"])
        self.assertIsNone(entry["quote"])

    def test_a_quote_under_an_authority_of_none_is_malformed(self):
        entry = parse_entry(
            "own",
            entry_text(authority="none — main's own direction"),
        )
        kinds = [d["detail"] for d in entry["defects"]]
        self.assertTrue(any("Authority of none" in d for d in kinds))

    def test_missing_fields_are_malformed_and_named(self):
        entry = parse_entry(
            "bare", entry_text(target=None, date=None, scope=None)
        )
        details = " ".join(d["detail"] for d in entry["defects"])
        self.assertIn("no Target field", details)
        self.assertIn("no Date field", details)
        self.assertIn("no Scope section", details)

    def test_a_bad_date_is_malformed(self):
        entry = parse_entry("d", entry_text(date="last Tuesday"))
        self.assertTrue(
            any("YYYY-MM-DD" in d["detail"] for d in entry["defects"])
        )

    def test_a_gate_in_an_unknown_state_word_is_malformed(self):
        entry = parse_entry("g", entry_text(gates="G-1 OPEN"))
        self.assertTrue(
            any("vocabulary" in d["detail"] for d in entry["defects"])
        )


class CitationTests(unittest.TestCase):
    def test_the_comment_url_form(self):
        citation = parse_citation(COMMENT_URL)
        self.assertEqual(citation["kind"], "comment")
        self.assertEqual(citation["comment"], "7682283269")

    def test_the_issue_and_pull_url_forms(self):
        self.assertEqual(
            parse_citation(
                "https://github.com/ViraXVespa/GameRight/issues/524"
            )["kind"],
            "issue",
        )
        self.assertEqual(
            parse_citation(
                "https://github.com/ViraXVespa/GameRight/pull/527"
            )["kind"],
            "pull",
        )

    def test_the_file_form_with_and_without_a_span(self):
        plain = parse_citation("file:open-decisions.md")
        self.assertEqual(plain["kind"], "file")
        self.assertIsNone(plain["span"])
        spanned = parse_citation("file:MEMORY.md#L12-L15")
        self.assertEqual(spanned["span"], (12, 15))

    def test_an_unresolvable_form_is_none(self):
        self.assertIsNone(parse_citation("the main chat, yesterday"))
        self.assertIsNone(parse_citation(""))


class ResolveTests(unittest.TestCase):
    def resolve(self, text, gh=SOUND_GH, root=None):
        entry = parse_entry("x", text)
        with mock.patch.object(statusdispatch, "_gh_json", gh):
            resolve_entry(entry, root or Path("/nonexistent-tree"))
        return entry

    def test_a_quote_resolves_verbatim(self):
        entry = self.resolve(entry_text())
        self.assertEqual(entry["defects"], [])
        self.assertNotIn("unverifiable", entry)

    def test_one_changed_word_does_not_resolve(self):
        entry = self.resolve(entry_text(quote=QUOTE.replace("new", "old")))
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertIn("unresolved-quote", kinds)

    def test_a_citation_with_no_quote_is_missing_quote(self):
        entry = self.resolve(entry_text(quote=None))
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertIn("missing-quote", kinds)

    def test_a_quote_with_no_resolvable_citation_is_uncited(self):
        entry = self.resolve(entry_text(authority="the main chat"))
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertIn("uncited-quote", kinds)

    def test_an_unreadable_source_is_unverifiable_not_defective(self):
        entry = self.resolve(entry_text(), gh=fake_gh({}))
        self.assertEqual(entry["defects"], [])
        self.assertIn("unverifiable", entry)

    def test_a_file_citation_resolves_against_the_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "record.md").write_text(
                f"Some prose.\n\n{QUOTE}\n", encoding="utf-8"
            )
            entry = self.resolve(
                entry_text(authority="file:record.md"), root=root
            )
        self.assertEqual(entry["defects"], [])

    def test_a_file_span_that_excludes_the_quote_does_not_resolve(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "record.md").write_text(
                f"first line\n{QUOTE}\n", encoding="utf-8"
            )
            entry = self.resolve(
                entry_text(authority="file:record.md#L1-L1"), root=root
            )
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertIn("unresolved-quote", kinds)


class CheckTests(unittest.TestCase):
    def run_check(self, root, gh=SOUND_GH):
        store = root / "dispatch.d"
        registry = root / "gates.md"
        with mock.patch.object(statusdispatch, "_gh_json", gh):
            return run_dispatch_check(store, registry, root, now=NOW)

    def test_a_sound_store_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(root, {"the-build": entry_text(gates="G-1 WAITING")})
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")
        self.assertEqual(found.fields["resolved"], 1)

    def test_a_claimed_release_the_registry_denies_is_a_defect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(
                root, {"the-build": entry_text(gates="G-1 RELEASED")}
            )
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")
        kinds = [
            d["kind"]
            for e in section["entries"]
            for d in e["defects"]
        ]
        self.assertIn("gate-state-conflict", kinds)

    def test_a_gate_released_since_dispatch_is_a_note_not_a_defect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(
                root, {"the-build": entry_text(gates="G-2 WAITING")}
            )
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "PASS")
        notes = [
            n["kind"]
            for e in section["entries"]
            for n in e.get("notes", [])
        ]
        self.assertIn("gate-released-since", notes)

    def test_an_unknown_gate_is_a_defect(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(
                root, {"the-build": entry_text(gates="G-9 WAITING")}
            )
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(section["state"], "defective")
        kinds = [
            d["kind"]
            for e in section["entries"]
            for d in e["defects"]
        ]
        self.assertIn("gate-unknown", kinds)

    def test_a_missing_store_is_unverified_never_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            found, section = run_dispatch_check(
                root / "dispatch.d", root / "gates.md", root, now=NOW
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")

    def test_an_unreadable_registry_leaves_the_gates_half_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(root, {"the-build": entry_text()})
            found, section = self.run_check(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "unverified")
        self.assertIsNotNone(section["registry_problem"])

    def test_a_declared_empty_store_is_sound_at_zero_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(root, {})
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["counts"]["entries"], 0)
        self.assertTrue(section["declared_empty"])
        self.assertTrue(
            any("no entries yet" in line for line in found.lines)
        )

    def test_an_undeclared_empty_store_is_drift_not_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(root, {}, readme=False)
            write_registry(root)
            found, section = self.run_check(root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "defective")


class ScopeTests(unittest.TestCase):
    """The verdict's scope call (design §8.3, settled):
    records cover direction-carrying dispatches only.
    The check therefore demands a quote only where an
    entry claims one — an own-direction record passes
    on its label, and nothing in the check reaches for
    records of dispatches outside the store."""

    def test_an_own_direction_record_passes_on_its_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_store(
                root,
                {
                    "own": entry_text(
                        authority="none — main's own direction",
                        quote=None,
                    )
                },
            )
            write_registry(root)
            with mock.patch.object(statusdispatch, "_gh_json", SOUND_GH):
                found, section = run_dispatch_check(
                    root / "dispatch.d", root / "gates.md", root, now=NOW
                )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["own_direction"], 1)
        self.assertTrue(
            any("main's own direction" in line for line in found.lines)
        )

    def test_no_quote_is_demanded_where_none_is_claimed(self):
        # The own-direction entry above carries no
        # blockquote and no citation; a missing-quote
        # defect against it would be the check demanding
        # a record's quote outside the record's scope.
        entry = parse_entry(
            "own",
            entry_text(authority="none — main's own direction", quote=None),
        )
        with mock.patch.object(statusdispatch, "_gh_json", SOUND_GH):
            resolve_entry(entry, Path("/nonexistent-tree"))
        kinds = [d["kind"] for d in entry["defects"]]
        self.assertNotIn("missing-quote", kinds)
        self.assertNotIn("unresolved-quote", kinds)


class RenderTests(unittest.TestCase):
    def render(self, root, name, text, gh=SOUND_GH):
        path = root / f"{name}.md"
        path.write_text(text, encoding="utf-8")
        with mock.patch.object(statusdispatch, "_gh_json", gh):
            return run_dispatch_render(path, root, now=NOW)

    def test_a_resolving_entry_renders_quote_first_gloss_labelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, brief = self.render(
                Path(tmp), "the-build", entry_text()
            )
        self.assertEqual(found.status, "PASS")
        self.assertIsNotNone(brief)
        lines = found.lines
        self.assertTrue(lines[0].startswith("“"))
        self.assertIn(QUOTE, lines[0])
        gloss_at = lines.index("Main's gloss — not her words:")
        self.assertLess(0, gloss_at)
        self.assertIn("Build the thing", lines[gloss_at + 1])

    def test_an_unresolved_quote_refuses_before_any_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, brief = self.render(
                Path(tmp),
                "mutated",
                entry_text(quote=QUOTE.replace("new", "old")),
            )
        self.assertEqual(found.status, "FAIL")
        self.assertIsNone(brief)
        self.assertTrue(
            any("render refused" in line for line in found.lines)
        )
        self.assertFalse(
            any("Main's gloss" in line for line in found.lines)
        )

    def test_an_own_direction_entry_renders_labelled_on_its_face(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, brief = self.render(
                Path(tmp),
                "own",
                entry_text(
                    authority="none — main's own direction", quote=None
                ),
            )
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            found.lines[0].startswith(
                "This dispatch carries no ruling of the Author's"
            )
        )

    def test_a_missing_entry_file_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, brief = run_dispatch_render(
                Path(tmp) / "nope.md", Path(tmp), now=NOW
            )
        self.assertEqual(found.status, "FAIL")
        self.assertIsNone(brief)


class HandlerTests(unittest.TestCase):
    def dispatch(self, command_name, handler, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", command_name)
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = handler(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(
            root="", requester="", store="", registry="", entry=""
        )
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_the_store_override_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = write_store(root, {"the-build": entry_text()})
            write_registry(root)
            with mock.patch.object(statusdispatch, "_gh_json", SOUND_GH):
                status, fields, _lines = self.dispatch(
                    "dispatch-check",
                    statusdispatch.dispatch_check,
                    self.base_args(store=str(store)),
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")

    def test_the_configured_dispatch_path_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "design").mkdir()
            (root / "design" / "status.yaml").write_text(
                "dispatch: the-store\n", encoding="utf-8"
            )
            store = root / "the-store"
            store.mkdir()
            (store / "README.md").write_text(
                "# The dispatch store\n", encoding="utf-8"
            )
            (store / "the-build.md").write_text(
                entry_text(), encoding="utf-8"
            )
            write_registry(root)
            with mock.patch.object(statusdispatch, "_gh_json", SOUND_GH):
                status, fields, _lines = self.dispatch(
                    "dispatch-check",
                    statusdispatch.dispatch_check,
                    self.base_args(root=str(root)),
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["entries"], 1)

    def test_the_render_handler_renders_from_a_store_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = write_store(root, {"the-build": entry_text()})
            entry_path = store / "the-build.md"
            with mock.patch.object(statusdispatch, "_gh_json", SOUND_GH):
                status, fields, lines = self.dispatch(
                    "dispatch",
                    statusdispatch.dispatch_render,
                    self.base_args(entry=str(entry_path)),
                )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["authority"], "citation")
        self.assertTrue(any(QUOTE in line for line in lines))


if __name__ == "__main__":
    unittest.main()
