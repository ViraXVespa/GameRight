"""Scenario profiles (issue #556): the usage scenario a setup serves, as data.

The Author's direction (#539, comment 7697299597): a setup
carries only what its scenario needs — a repo several people
and agents work in at once carries the coordination
machinery; a solo operator's repo carries the working core
and records the coordination layer as deliberate skips.
docs/setup.md states the two profiles' shapes; this module
is their machine home: the one definition the starter,
``setup proof`` and ``setup ci`` all read.

The profile a tree serves is recorded in ``SETUP_NOTES.md``
as data — a machine-kept block between the
``gameright-scenario`` markers, the way ``setup proof``
keeps its block in the same file — not prose alone. The
starter writes it when a run names ``--scenario``; the
tools read it back:

- the **starter**: a recorded profile supplies the run's
  defaults (its module set) until a run names another;
  naming another is the profile change — the module set
  changes with it, so the change takes the deliberate
  path every set change takes in the starter (the
  differing files are refused over; ``--force`` replaces
  them), and the block is rewritten in the run that
  lands the change.
- **``setup proof``**: the closing set follows the
  profile. The shared profile's set adds the coordination
  verification steps (``status claims-check``,
  ``status decisions-check``, ``status gates-check``) as
  EXCLUDED steps — their subject is the coordination
  state as it stands when they run (the live board, the
  registers, citations that resolve outward), not a fixed
  tree input set, so no fingerprint can stand for them
  and they are re-run every session, like ``prove deps``.
  A solo tree's set is the working core's alone: it never
  carries the coordination steps, in any state.
- **``setup ci``**: a shared tree's generated workflow
  wires the same three checks as jobs, so simultaneous
  work is checked the same way whoever lands it.

Changing the profile re-opens exactly the affected steps:
the fingerprinted steps' inputs do not include the
profile, so their verdicts stand; the steps the new
profile's set adds stand owed (EXCLUDED steps are owed
every session by construction), and the steps it drops
take no part from that run on.

A tree with no block has no profile: every reader behaves
exactly as it did before profiles existed.

The block also carries the tree's **posture** (issue
#944): two keys beside the profile, stated in the
same record because they are the same species of fact —
the usage scenario a setup serves, along the axes the
profile does not state.

- ``source_control``: ``github`` (the default — board
  surfaces read and write GitHub as they always have),
  ``local-git`` (git works; the board lives outside
  GitHub, so GitHub surfaces stand down by name), or
  ``none`` (source control is off; git-purpose surfaces
  stand down by name and git plumbing degrades as it
  does on an unversioned tree).
- ``read_only``: ``true`` or ``false`` (the default).
  Under ``true``, acting surfaces take their read form
  or stand down by name (#945's read-only posture,
  sharing this home by the census's direction).

The block also carries the tree's **settings** (issue
#1439): named behaviour toggles, the same species of
fact again — a value the tree records once, with a
stated default, that the governed texts' renders read
back. The first is ``understand_web_search``: ``true``
or ``false`` (the default). Under ``true``, an
Understand facing ground it is uncertain of — a
mechanism or failure class not yet solved, a cause not
established, an approach with no named precedent —
runs a web prior-art search as part of the step, before
any design hardens; the search's returns form a packet
that joins the step's inputs as collection, and the
weighing stays in the Understand. The setting does not
stand in the Understand's text as a branch: the texts
it governs are re-rendered from the recorded value at
every serve (``gameright.core.skillsettings``), so the
text an agent reads is the one unconditional form its
tree's value shapes.

A tree with no posture keys stands at the defaults:
every reader behaves exactly as it did before the keys
existed. A block naming a value outside the states is
a problem in plain words, never a silent default — the
profile's own discipline, extended to the new keys.
"""
from __future__ import annotations
from .notes_rel import (
    DEFAULT_SOURCE_CONTROL,  # noqa: F401
    MARK_END,  # noqa: F401
    MARK_START,  # noqa: F401
    NOTES_REL,  # noqa: F401
    PROFILES,  # noqa: F401
    Profile,  # noqa: F401
    SOURCE_CONTROL_STATES,  # noqa: F401
    Setting,  # noqa: F401
    parse_scenario,  # noqa: F401
    profile_names,  # noqa: F401
    recorded_scenario,  # noqa: F401
    render_block,  # noqa: F401
    unknown_problem,  # noqa: F401
    write_block,  # noqa: F401
)
from .settings_problems import (
    DEFAULT_POSTURE,  # noqa: F401
    Posture,  # noqa: F401
    SETTINGS,  # noqa: F401
    parse_posture,  # noqa: F401
    read_only_problem,  # noqa: F401
    recorded_posture,  # noqa: F401
    recorded_settings,  # noqa: F401
    setting_reads,  # noqa: F401
    source_control_problem,  # noqa: F401
    understand_web_search_problem,  # noqa: F401
)
