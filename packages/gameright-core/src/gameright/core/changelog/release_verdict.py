from __future__ import annotations
from ..changelogpool import (
    BUMPS,
    ENTRY_RE,
    KINDS,
    Entry,
    EntryError,
    Version,
    apply_bump,
    declared_reset,
    declared_version,
    is_working_name,
    largest_bump,
    load_entries,
    next_version,
    parse_entry,
    parse_mode_declaration,
    parse_version,
    read_entries_toggle,
    read_mode,
)
from .changeset import ChangeSet, Verdict
from .assignment import _pool_assignment_verdict
from .landingrenames import _landing_head_renames
from .pooledcorrection import _pooled_correction_verdict
from .standingcorrection import _standing_correction_renames
from .weeklyreform import _weekly_reform_verdict
from .weeklyrenumber import _weekly_targeted_renumber_verdict
from .release_scope import _release_pending_scope


def _release_verdict(cs: ChangeSet, problems: list[str]) -> Verdict:
    """The release branch of ``check_changeset``: entries removed
    together with a CHANGELOG.md change."""
    mode = "release"
    if cs.touched:
        problems.append("a release adds no new entry, but this change adds one")
    for entry in cs.removed:
        if entry.unlabelled:
            problems.append(
                f"{entry.name}: a release consumes numbered entries — "
                "a versionless working entry has no number to release "
                "as; its landing step (doc changelog land) assigns "
                "one before it merges"
            )
    # The release's version is the name its releaser stated —
    # the newest heading the change set's CHANGELOG carries
    # (the Author's ruling, 2026-12-18 — issue #1192). The
    # pool's derivation is never consulted here: it stands as
    # the `next` suggestion, advice beside the name. The check
    # judges the name's internal consistency — the heading and
    # the package stamp agree, the name is new to the record,
    # and a restart declaration among the consumed entries,
    # the pool-carried form of the same name, agrees with it.
    named = cs.new_versions[0] if cs.new_versions else None
    declared = declared_reset(cs.removed)
    restart: Version | None = None
    if declared is not None:
        restart = declared
        if named is not None and declared != named:
            problems.append(
                f"a consumed entry declares a restart to {declared}, "
                f"but the release is named {named} — the release's "
                "name is stated once: name the declared target, or "
                "remove the declaration"
            )
    if (
        restart is None
        and named is not None
        and (named.major, named.minor, named.patch)
        < (cs.base.major, cs.base.minor, cs.base.patch)
    ):
        # A new top version below the base cannot come from any
        # bump, so the release is a version-line restart whose
        # declaring entry was created and consumed by this same
        # change — invisible among the consumed entries, which are
        # read from the base. The check validates the restart's
        # internal consistency instead (top heading against the
        # version file below; the whole pool consumed, in
        # _release_pending_scope).
        restart = named
    expected = named
    tolerated, held_names = _release_pending_scope(
        cs, expected, restart, problems
    )
    if expected is None:
        problems.append(
            "the release names no version: CHANGELOG.md gains no "
            "new version heading — a release is assembled under "
            "the version its releaser names (doc changelog "
            "assemble --version)"
        )
    else:
        # A restart restarts the version line, so its target may
        # already head a section of the superseded lineage's record
        # below the new one; any other name must be new.
        if restart is None and expected in cs.base_versions:
            problems.append(f"version {expected} is already in CHANGELOG.md")
        if cs.version_file is not None and cs.version_file != expected:
            problems.append(
                f"package version is {cs.version_file}; the release is named {expected}"
            )
    ships = any(entry.ship for entry in cs.removed)
    return Verdict(
        not problems, mode, problems, expected, ships,
        len(cs.migrated), tolerated,
        held=len(held_names), held_names=held_names,
    )


def _removed_renames(cs: ChangeSet, problems: list[str]):
    """Renames for entries a change removed, or the Verdict that
    refuses the removal."""
    renames: dict[str, Entry] = {}
    if cs.removed:
        if cs.derivation == "weekly":
            # The targeted renumber (issue #2069) is tried first:
            # its claim is an outline the re-form never carries
            # (renames plus a Corrections entry), so a change set
            # that claims it is judged on its own terms and one
            # that does not falls through to the re-form
            # untouched.
            renumber = _weekly_targeted_renumber_verdict(cs)
            if renumber is not None:
                return renumber
            # The pool assignment's distinguishing mark (issue
            # #2120): every removed entry unlabelled. The
            # re-form's subjects are labelled entries renamed
            # to derived names, so a set carrying the mark is
            # the assignment's to judge — the re-form stands
            # down for it and the assignment verdict below
            # speaks. A set with any labelled removal is the
            # re-form's as before.
            if any(not entry.unlabelled for entry in cs.removed):
                reform = _weekly_reform_verdict(cs)
                if reform is not None:
                    return reform
        assignment = _pool_assignment_verdict(cs)
        if assignment is not None:
            return assignment
        # The landing-head claim (GR #2325): at the change's
        # landing head the merge act numbers the standing pool
        # beside the change's own entry, so a standing working
        # entry's rename stands in the set as a removal no form
        # above claims. The claim is tried here — after the
        # pool assignment, whose whole-set outline stands as it
        # stood — and speaks for the unlabelled removals alone;
        # what it claims stands in the renames, and the slug
        # pairing below judges the removals it did not claim.
        claimed = _landing_head_renames(cs, problems)
        if isinstance(claimed, Verdict):
            return claimed
        if claimed:
            renames = claimed
        from ..changelogland import labelled_slug_renames

        claimed_names = {entry.name for entry in renames.values()}
        unclaimed = [
            e for e in cs.removed if e.name not in claimed_names
        ]
        if not unclaimed:
            return renames
        added = [
            e for e in cs.touched
            if e.name in cs.added_names and e.name not in renames
        ]
        found = labelled_slug_renames(unclaimed, added)
        if found is None:
            # The two correction claims (GR #2328) stand behind
            # every standing claim, on sets that reach here —
            # sets no standing verdict claims: the pool
            # correction, which renames the pooled standing
            # entries the derivation had not computed, and the
            # standing-label correction, the one rename the
            # standing judge itself prescribes. Each stands
            # down on any set outside its outline, and the
            # invalid verdict below keeps every set it always
            # judged.
            correction = _pooled_correction_verdict(cs)
            if correction is not None:
                return correction
            found = _standing_correction_renames(cs)
        if found is None:
            problems.append(
                "entries were deleted but CHANGELOG.md did not change — "
                "that is neither a change nor a release"
            )
            return Verdict(False, "invalid", problems)
        renames.update(found)
    return renames
