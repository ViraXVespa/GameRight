"""Platform facts (issue #946): the platform a setup runs
on and serves, as data.

Windows is the primary use platform, and until this module
core carried no platform concept at all: sibling executables
were resolved as ``Path(sys.executable).with_name(
"gameright")`` — a file that does not exist on Windows,
where the installed console script is ``gameright.exe`` —
declared command lines were split by POSIX grammar only,
and the generated CI named a Linux runner unconditionally.
The Author's ruling (#945's census, #946): full Windows
platform support, with the platform a stated property
of the product. This module is the stated form's one home:
every platform-shaped construction in the product reads
its platform from here, so the spellings cannot drift.

Two different questions live here, and they are not the
same question:

- **The running platform** — the machine this process is
  executing on, detected live from ``sys.platform``.
  Constructions follow it: an executable's sibling name,
  a declared command line's splitting grammar. A
  construction never reads a record for this; the machine
  it runs on is the fact.
- **The tree's recorded platform** — a declared fact of a
  tree, kept in ``SETUP_NOTES.md`` as a machine-kept block
  between the ``gameright-platform`` markers, beside the
  scenario block (scenarioprofile.py is the form's home).
  Generation-time stated forms read it — the generated
  CI's runner above all: a tree declares the platform its
  CI serves, which is a fact about the tree, not about
  the machine that happens to generate the workflow. The
  starter records the detected platform in the lay-down
  frame, and its block-keeping act — a run naming a
  scenario, the scenario block's own trigger — also
  records it on an existing tree carrying no block; the
  value is the project's from there — change it by
  editing the block, the way the tree's other declared
  facts change. A tree with no block has no recorded
  platform: every reader behaves exactly as it did before
  the record existed (the CI generator's standing default
  is the Linux runner form).

The stated names are ``windows``, ``linux`` and
``macos``. Detection maps ``sys.platform`` onto them
(``win32`` → windows, ``darwin`` → macos, a ``linux``
prefix → linux); any other platform keeps its
``sys.platform`` value as its name — recorded verbatim,
posix in its constructions, and refused in plain words by
a consumer that must state it and has no form for it
(the CI generator is the one such consumer).
"""
from __future__ import annotations
from .record import (
    LINUX,  # noqa: F401
    MACOS,  # noqa: F401
    MARK_END,  # noqa: F401
    MARK_START,  # noqa: F401
    NAMED_PLATFORMS,  # noqa: F401
    NOTES_REL,  # noqa: F401
    WINDOWS,  # noqa: F401
    detect_platform,  # noqa: F401
    is_windows,  # noqa: F401
    parse_platform,  # noqa: F401
    recorded_platform,  # noqa: F401
    render_block,  # noqa: F401
    sibling_program,  # noqa: F401
    write_block,  # noqa: F401
)
from .runner import (
    RunnerForm,  # noqa: F401
    runner_form,  # noqa: F401
    split_command,  # noqa: F401
    venv_program_dir,  # noqa: F401
)
