from __future__ import annotations
from datetime import date
from .. import (
    cisetup,
    enginefact,
    memberplace,
    platformfact,
    routegen,
    scenarioprofile,
    skillplace,
)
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
from ..doclayout import canonical_rel, relocate_rel, relocate_text, tree_path
from .constants import SETUP_NOTES_REL, _is_starter_path
from .run import _Run


def _starter_record(s: _Run) -> Found | None:
    """One stage of ``build_starter``; returns a refusal, or
    None to go on to the next stage."""

    # Set by the platform record's act below when this run
    # records the tree's platform for the first time; the CI
    # act reads it to classify the standing workflows against
    # the previously-effective stated form (issue #946).
    s.platform_first_recording = False

    # The scenario record (issue #556): a run that names a
    # profile keeps the block in SETUP_NOTES.md current —
    # the one part of a create-once file the starter still
    # maintains, between its markers only, the way `setup
    # proof` maintains its block in the same file. A fresh
    # lay-down's frame already carries the block (the plan
    # rendered it), so this writes only when the file on
    # disk disagrees with the named profile: the first
    # recording on an existing tree, and every change.
    # The posture keys (issue #944) ride the same act: a
    # run naming either key keeps the block's posture
    # current on the same terms.
    if s.scenario is not None or s.posture_named:
        s.notes_path = s.root_path / SETUP_NOTES_REL
        s.notes_text = s.notes_path.read_text(
            encoding="utf-8", errors="replace")
        s.on_disk = scenarioprofile.parse_scenario(s.notes_text)
        s.on_disk_posture, s._ = scenarioprofile.parse_posture(s.notes_text)
        if s.on_disk != s.eff_scenario or s.on_disk_posture != s.eff_posture:
            s.carry_posture = (
                s.posture_named
                or s.on_disk_posture != scenarioprofile.DEFAULT_POSTURE
                or s.eff_posture != scenarioprofile.DEFAULT_POSTURE
            )
            scenarioprofile.write_block(
                s.notes_path, s.eff_scenario, date.today().isoformat(),
                s.eff_posture if s.carry_posture else None,
            )
            if s.scenario is not None and s.on_disk != s.eff_scenario:
                if s.recorded_scenario is None:
                    s.lines.append(
                        f"scenario: the {s.scenario} profile is recorded "
                        "in SETUP_NOTES.md (the gameright-scenario "
                        "block) — the starter's defaults, `setup "
                        "proof`'s closing set and `setup ci`'s check "
                        "set read it back from there."
                    )
                else:
                    s.lines.append(
                        f"scenario: changed from {s.recorded_scenario} "
                        f"to {s.scenario} — the block in SETUP_NOTES.md "
                        "is rewritten. In `setup proof`, the steps "
                        f"the {s.scenario} profile's closing set adds "
                        "stand owed and the steps it drops take no "
                        "part; the fingerprinted steps' verdicts are "
                        "untouched — the profile is not among their "
                        "inputs."
                    )
            if s.posture_named and s.on_disk_posture != s.eff_posture:
                s.lines.append(
                    "posture: source control "
                    f"{s.eff_posture.source_control}, read-only "
                    f"{'on' if s.eff_posture.read_only else 'off'}, "
                    "understand-web-search "
                    f"{'on' if s.eff_posture.understand_web_search else 'off'} "
                    "is recorded in SETUP_NOTES.md (the "
                    "gameright-scenario block) — the governed "
                    "surfaces read it back from there."
                )
        # The platform record (issue #946) rides the same
        # block-keeping act: a run that maintains the
        # scenario block also records the platform it
        # detects on a tree carrying no platform block —
        # the first recording on an existing tree. A plain
        # re-run writes nothing in the create-once file,
        # the create-once discipline; a block already
        # standing is the tree's declared fact and is left
        # exactly as it stands.
        if platformfact.parse_platform(
            s.notes_path.read_text(encoding="utf-8", errors="replace")
        ) is None:
            s.detected = platformfact.detect_platform()
            platformfact.write_block(
                s.notes_path, s.detected, date.today().isoformat()
            )
            s.platform_first_recording = True
            s.lines.append(
                f"platform: the {s.detected} platform is recorded "
                "in SETUP_NOTES.md (the gameright-platform "
                "block) — the platform this setup serves, "
                "detected by the starter; the generated CI's "
                "runner form reads it back from there."
            )

    # The engine record (issue #949): the same discipline
    # as the scenario record — a run that names an engine
    # keeps the block in SETUP_NOTES.md current, between
    # its markers only. A fresh lay-down's frame already
    # carries the block, so this writes only when the file
    # on disk disagrees with the named engine.
    if s.engine is not None:
        s.notes_path = s.root_path / SETUP_NOTES_REL
        s.on_disk = enginefact.parse_engine(
            s.notes_path.read_text(encoding="utf-8", errors="replace")
        )
        if s.on_disk != s.engine:
            enginefact.write_block(
                s.notes_path, s.engine, date.today().isoformat()
            )
            if s.recorded_engine is None:
                s.lines.append(
                    f"engine: the {s.engine} engine fact is "
                    "recorded in SETUP_NOTES.md (the "
                    "gameright-engine block) — the surfaces "
                    "whose behaviour differs by engine read "
                    "it back from there to say which engine "
                    "they took."
                )
            else:
                s.lines.append(
                    f"engine: changed from {s.recorded_engine} "
                    f"to {s.engine} — the block in SETUP_NOTES.md "
                    "is rewritten."
                )

    # Route-family files an earlier lay-down wrote that this
    # declaration no longer renders (issue #557 S2): they stay
    # starter-owned by their path family and are reported by
    # name — never silently orphaned, and never removed by the
    # starter. (The declaration-vs-files audit is slice S3's
    # drift check; this is the lay-down's own accounting.)
    s.leftovers: set[str] = set()
    s.protocol_dir = tree_path(s.root_path, 'protocol')
    if s.protocol_dir.is_dir():
        for s.pattern in ("route-*.md", "agent-*-setup.md", "operator-*.md"):
            for s.path in sorted(s.protocol_dir.glob(s.pattern)):
                s.rel = _rel(s.root_path, s.path)
                if s.rel not in s.authored:
                    s.leftovers.add(s.rel)
        if not s.plan.cloud and (s.protocol_dir / "maintenance.md").is_file():
            s.leftovers.add(relocate_rel(s.root_path, "protocol/maintenance.md"))
        for s.path in sorted(s.protocol_dir.glob("*.md")):
            s.rel = _rel(s.root_path, s.path)
            if s.rel not in s.authored and _is_starter_path(canonical_rel(s.root_path, s.rel)):
                s.leftovers.add(s.rel)
    for s.profile in s.declared_in_tree[1]:
        for s.path, s._what in s.profile.files:
            if s.path not in s.authored and (s.root_path / s.path).is_file():
                s.leftovers.add(s.path)
    for s.rel in sorted(s.leftovers):
        s.lines.append(
            f"left standing: {s.rel} — a starter-owned file this "
            "run does not render; it is not compared or "
            "removed (delete it by hand, or declare the route, "
            "profile or module selection that renders it)"
        )
    s.fields["left_standing"] = len(s.leftovers)
