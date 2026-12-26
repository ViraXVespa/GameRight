"""Generated files, regenerated at commit time: the pre-commit
hook `gameright setup hooks` installs, and the act the hook
runs (issue #1213).

The settled principle this build carries: generated files
regenerate at commit time and ride the same commit — no one
thinks about them, and no one thinks about committing them
either; CI checks that committed generated files match their
sources, and never authors. Until this build, the freshness
of the tree's generated surfaces was kept by the auto-render
workflow: a bot re-rendering on every push to the default
branch and committing back — a commit every checkout then has
to pull to stay synced, so the arrangement manufactured the
staleness it cured. The regeneration itself was never the
problem; its home was. This module moves the authoring to
the commit that causes it.

Two parts, one command (``gameright setup hooks``):

- **The install** (the default act) — writes the pre-commit
  hook into this clone's hooks directory, in the setup form
  the merge driver set: generated content, stamped with the
  version that wrote it, refreshed on every install, removed
  by ``--uninstall``, read for drift by ``--check``. A hook
  is the clone's own (git hooks are never committed), and an
  existing hook this tool did not write is never overwritten
  — the install refuses in plain words and names the file
  standing in the way. The hook itself is a shim: it names
  the interpreter that installed it and invokes this module
  (``python3 -m gameright.core.commitrender pre-commit``),
  the merge driver's command form.

- **The hook's act** (:func:`commit_render_run`) — runs
  inside ``git commit``, before the commit is made. It reads
  the surfaces the merge driver declares (the same
  declarations, from :func:`mergeregen.surface_generated`:
  the registry surfaces, the roadmap render, the code-map
  sync, the size baselines, the CI workflows, a carried
  showcase site) and regenerates the ones whose inputs this
  commit touches — a surface's inputs are its declared
  sources and its own outputs. The benchmark summaries stand
  outside the set: that component is graded for retirement
  on its own issue (#1231), and a record under that grade is
  not re-rendered here either. Each triggered surface
  renders twice and must settle — the double-render
  idempotence law the landing checks stand on — through the
  same render dispatch the merge resolver and the verify
  read run; no second render implementation stands in
  this module. What the renders change is staged, so the
  regenerated files ride the commit being made. A commit
  touching no generated input passes on one read.

  The renders read the working tree, so the act refuses —
  the commit does not happen, in plain words — when a
  triggered surface's inputs or outputs carry changes
  standing outside the commit (unstaged or untracked):
  regenerating from them would bake uncommitted state into
  the commit's surfaces. The baselines derivation measures
  the whole tree, so when it stands triggered the refusal
  covers every change outside the commit. Commit or stash
  them first — the auto-render's own tree-dirty refusal,
  scoped to what the commit's renders would read.

  Two surfaces carry their own forms, as they do everywhere
  this machinery renders them. The roadmap render derives
  from the live board, so its two passes stand on one board:
  the first captures the board it read (the render's
  ``--board-records-out`` snapshot) and the second renders
  against it — the one-board discipline (issue #1257), in
  the auto-render's own form. The baselines render is the
  landing derivation: with a merge in progress it names
  MERGE_HEAD, the merge resolver's form; on an ordinary
  commit the incoming side is the commit being formed, which
  has no ref, so the act writes the staged tree as a commit
  object — an unreachable claims commit, never a branch —
  and names it, and the derivation reads the change's own
  recorded claims from the staged baseline files beside
  HEAD's standing file, judging the tree being committed
  against their union exactly as it judges a landing.
  Growth beyond every claim refuses the render, and so
  refuses the commit, in the derivation's own words: a
  raise still takes its recorded, deliberate act before the
  commit, never a silent banking by the hook. The shared
  baseline's declarations ride their own commits this way —
  the one append-target every parallel branch banked
  against becomes a file each commit re-derives for its own
  tree, and the merge driver's regeneration settles what
  two landings' derivations meet as a conflict.

What this module never does: it never commits, never
pushes, and never renders on a schedule or a push — the
commit in progress is the only trigger. A commit made
without the hook (never installed, or git's own
``--no-verify``) lands with its surfaces as they stood;
the catch for that is the verify-only read over every
surface (:func:`verify_generated`, ``gameright setup
verify``, issue #1307): each declared surface rendered
twice in a scratch worktree of the committed tree and the
committed files compared against the settled render, in
CI's generated-surfaces job and by hand alike. The read
authors nothing — the judged tree is never written, and
the scratch worktrees are removed in the act.

The read also takes a change set (``--diff``, issue
#1399): handed the pull request's diff, it renders only
the surfaces the change triggers — the hook's own
triggering discipline, the same declarations read the
same way — and names every surface it did not render as
not triggered, with the rule stated. A change can only
stale a surface whose declared inputs or outputs it
touches, so the scoped read judges everything the change
could have moved; the surfaces it skips stand exactly as
their last triggered verification left them, and the
unscoped read stands unchanged as the form a push, a
manual run, and any caller without a diff receives.
"""
from __future__ import annotations
from .all import (
    EMPTY_TREE,  # noqa: F401
    EXCLUDED_SURFACES,  # noqa: F401
    HOOK_FILE,  # noqa: F401
    HOOK_MARKER,  # noqa: F401
    README_REL,  # noqa: F401
    _git_dir,  # noqa: F401
    hook_script,  # noqa: F401
)
from .commit_render_run import commit_render_run  # noqa: F401
from .hooks import (
    _diff_paths,  # noqa: F401
    hooks,  # noqa: F401
    main,  # noqa: F401
    verify,  # noqa: F401
)
from .install_hook import install_hook  # noqa: F401
from .outside_paths import (
    _claims_ref,  # noqa: F401
    _invocation,  # noqa: F401
    _render_surface,  # noqa: F401
    _run_cli,  # noqa: F401
)
from .verify_generated import verify_generated  # noqa: F401
