from __future__ import annotations
from ..found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from ..skillplace import PlacementError
from ..skills import SkillError
from ..doclayout import canonical_rel, relocate_rel, relocate_text, tree_path
from .constants import AGENTS_REL, CHANGELOG_README_REL, README_REL, SETUP_NOTES_REL, _is_starter_path
from .run import _Run
from .checks import _agents_plan, _existing_corpus
from .plan import _agents_section
from .design_files import _core_files, _route_files
from .module_files_early import _module_files
from .protocol_index import _protocol_index
from .indexes import _state_index


def _starter_author(s: _Run) -> Found | None:
    """One stage of ``build_starter``; returns a refusal, or
    None to go on to the next stage."""

    s.authored = _core_files(s.plan)
    s.authored.update(_module_files(s.plan))
    try:
        s.route_files = _route_files(s.plan)
    except (SkillError, PlacementError) as exc:
        s.exc = exc
        return s.fail(
            "skills-placement",
            f"The bundled skills cannot be placed for the "
            f"declared profiles: {s.exc} Nothing was written.",
        )
    s.managed = {AGENTS_REL, README_REL, CHANGELOG_README_REL, SETUP_NOTES_REL}
    s.collisions = sorted(
        s.rel for s.rel in s.route_files if s.rel in s.authored or s.rel in s.managed
    )
    if s.collisions:
        return s.fail(
            "route-file-collision",
            "A profile declares an incorporation file at "
            + ", ".join(s.collisions)
            + " — a path the starter manages for its own system "
            "(the router file, the records, a core doc). An "
            "incorporation file lives at the agent's own path; "
            "rename it in the profile declaration. Nothing was "
            "written.",
        )
    s.authored.update(s.route_files)

    # Route-family files already standing in the tree that this
    # declaration does not render: the protocol index is
    # re-rendered naming them as left standing, so the tree's
    # own load graph stays truthful about what stands in it
    # (the post-write accounting below reports the same set).
    # The layout: every canonical design/ and protocol/ path the
    # starter renders is placed where this tree keeps its folders.
    s.authored.setdefault("state/README.md", _state_index())
    s.authored = {
        relocate_rel(s.root_path, s.rel): relocate_text(s.root_path, s.text)
        for s.rel, s.text in s.authored.items()
    }
    s.standing: set[str] = set()
    s.protocol_dir = tree_path(s.root_path, 'protocol')
    if s.protocol_dir.is_dir():
        for s.pattern in ("route-*.md", "agent-*-setup.md", "operator-*.md"):
            for s.path in sorted(s.protocol_dir.glob(s.pattern)):
                s.rel = _rel(s.root_path, s.path)
                if s.rel not in s.authored:
                    s.standing.add(s.rel)
        if not s.plan.cloud and (s.protocol_dir / "maintenance.md").is_file():
            s.standing.add(relocate_rel(s.root_path, "protocol/maintenance.md"))
        # Module docs an earlier selection laid down that this
        # plan does not render — a module deselected, or (issue
        # #556) a scenario change to a profile that does not
        # carry it: the same left-standing treatment, so a
        # changed tree's index stays truthful about the docs
        # that stand in it instead of failing its own routing
        # check over rows it dropped.
        for s.path in sorted(s.protocol_dir.glob("*.md")):
            s.rel = _rel(s.root_path, s.path)
            if s.rel not in s.authored and _is_starter_path(canonical_rel(s.root_path, s.rel)):
                s.standing.add(s.rel)
    for s.profile in s.declared_in_tree[1]:
        for s.path, s._what in s.profile.files:
            if (s.path.startswith("protocol/") and s.path.endswith(".md")
                    and s.path not in s.authored
                    and (s.root_path / s.path).is_file()):
                s.standing.add(s.path)
    if s.standing:
        s.plan.standing = tuple(sorted(s.standing))
        s.authored[relocate_rel(s.root_path, "protocol/README.md")] = relocate_text(s.root_path, _protocol_index(s.plan))
    s.section = relocate_text(s.root_path, _agents_section(s.plan))

    # An existing corpus the starter did not write: classify
    # first (the #139 migration rule). The starter's own files
    # are exempt — a re-run over its own lay-down is the
    # idempotence path below, not a migration.
    s.corpus = _existing_corpus(s.root_path, s.authored)
    if s.corpus:
        return s.fail(
            "existing-corpus",
            "This tree already has design/protocol docs the starter "
            f"did not write ({len(s.corpus)} of them, e.g. "
            f"{s.corpus[0]}). Laying the starter over a living corpus "
            "is a migration, and a migration starts from the "
            "classification worksheet, not from a lay-down: run "
            "`gameright setup starter --classify` to print it, "
            "decide each doc's destination with it in view, and "
            "move files by hand. Nothing was written.",
            unclassified=len(s.corpus),
        )

    # Compare before writing: every authored file, the AGENTS.md
    # section, and the README markers.
    s.conflicts: list[str] = []
    s.to_write: dict[str, str] = {}
    s.skipped = 0
    for s.rel, s.text in sorted(s.authored.items()):
        s.path = s.root_path / s.rel
        if s.path.is_file():
            if s.path.read_bytes() == s.text.encode("utf-8"):
                s.skipped += 1
                continue
            if not s.force:
                s.conflicts.append(s.rel)
                continue
        s.to_write[s.rel] = s.text
    s.agents_action, s.agents_problem = _agents_plan(s.root_path, s.section, s.force)
    if s.agents_problem:
        return s.fail("agents-markers-broken", s.agents_problem)
    if s.agents_action == "conflict":
        s.conflicts.append(f"{AGENTS_REL} (the starter section)")
    if s.conflicts:
        return s.fail(
            "files-differ",
            "These files already exist with different content; the "
            "starter never overwrites silently: "
            + ", ".join(s.conflicts)
            + ". Merge by hand, or re-run with --force to replace "
            "them deliberately. Nothing was written.",
            conflicts=len(s.conflicts),
        )
