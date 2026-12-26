"""``gameright setup proof``: the setup proof record (issue #539).

The Author's rule: GameRight must not churn extra tokens
re-running setup steps that are already proved. The closing
checks (docs/adopting.md, "Check your adoption") are
deterministic functions of what they read, so a verdict can
stand while its inputs stand. This command keeps that
standing in the setup record itself — a machine-kept block
inside ``SETUP_NOTES.md``, between the
``gameright-proof`` markers, the way the starter keeps its
own section of ``AGENTS.md``.

Each recorded step carries its verdict (the check's own
RESULT line and exit code), the instant it ran, and an
**input fingerprint**: a SHA-256 over a canonical
serialisation of exactly what that check reads, grouped so
a stale step names the group that changed. The installed
gameright version is an input to every step — a version
change invalidates the whole record. ``--check`` recomputes
the fingerprints *without running any check* and renders
per step:

- **PROVED** — fingerprint unchanged and the recorded
  verdict was healthy (RESULT PASS or INFO): skip it.
- **STALE** — an input group changed; the render names it.
- **FAILED** — the recorded verdict was a failure: a
  failure is never skipped, however fresh.
- **UNRECORDED** — no verdict stands for the step.
- **EXCLUDED** — the step is never skipped, by name:
  ``prove deps`` (its subject is this machine's installed
  program set — no tree fingerprint can stand for it) and
  the step-2 lookups ``look xref`` / ``look context``
  (their argument is the session's own choice each time).
- **ABSENT** — the step's command is not in this install.

``--record`` runs only the STALE, FAILED and UNRECORDED
steps (through the CLI itself, the starter's ``_run_cli``
path) and rewrites the block; PROVED steps are never
re-run. The per-step input sets are defined once, in
``STEP_INPUTS`` below, and docs/adopting.md's closing
section states the same table — the two are the one
definition in its two homes (code and prose), and the
tests pin the code half.

``--run`` runs the closing set whole (issue #730): the
recorded steps under the record's discipline — the owed
ones run and are recorded exactly as ``--record`` runs
them, PROVED ones stand on their recorded verdicts — and
the EXCLUDED steps run with it, through the CLI itself:
``prove deps``, the two lookups on the session's own
``--name``/``--keyword`` choices, and the recorded
profile's coordination steps. Every verdict prints as
rendered, and the run closes PASS when every step that
took part rendered healthy, FAIL naming the steps that
did not — the closing report an adoption's prose used to
transcribe by hand, printed by the command instead.

The closing set follows the tree's scenario (issue
#556): the profile recorded in SETUP_NOTES.md's
``gameright-scenario`` block (scenarioprofile.py). The
shared profile's set adds the coordination verification
steps — ``status claims-check``, ``status
decisions-check``, ``status gates-check`` — as EXCLUDED
steps: their subject is the coordination state as it
stands when they run, not a fixed tree input set, so
they are re-run every session and never fingerprinted.
A solo tree's set is the working core's alone, and a
tree with no recorded scenario renders exactly the set
above. Changing the profile re-opens exactly the
affected steps: the fingerprinted steps' inputs do not
include the profile, so their verdicts stand across a
change; the added steps stand owed, the dropped steps
take no part.
"""
from __future__ import annotations
from .block import (
    _inputs_text,  # noqa: F401
    parse_block,  # noqa: F401
    render_block,  # noqa: F401
    step_states,  # noqa: F401
    write_block,  # noqa: F401
)
from .handler import proof  # noqa: F401
from .inputs import (
    CODE_SUFFIXES,  # noqa: F401
    EXCLUDED,  # noqa: F401
    EXCLUDED_POSITIONAL,  # noqa: F401
    FLOWS_REL,  # noqa: F401
    MARK_END,  # noqa: F401
    MARK_START,  # noqa: F401
    NOTES_REL,  # noqa: F401
    STEPS,  # noqa: F401
    closing_excluded,  # noqa: F401
    excluded_argv,  # noqa: F401
    fingerprint,  # noqa: F401
    input_groups,  # noqa: F401
)
