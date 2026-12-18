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
platform support, with the platform a denominated property
of the product. This module is the denomination's one home:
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
  Generation-time denominations read it — the generated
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

The denominated names are ``windows``, ``linux`` and
``macos``. Detection maps ``sys.platform`` onto them
(``win32`` → windows, ``darwin`` → macos, a ``linux``
prefix → linux); any other platform keeps its
``sys.platform`` value as its name — recorded verbatim,
posix in its constructions, and refused in plain words by
a consumer that must denominate it and has no form for it
(the CI generator is the one such consumer).
"""
from __future__ import annotations

import re
import shlex
import sys
from typing import NamedTuple
from pathlib import Path

NOTES_REL = "SETUP_NOTES.md"
MARK_START = "<!-- gameright-platform:start -->"
MARK_END = "<!-- gameright-platform:end -->"

WINDOWS = "windows"
LINUX = "linux"
MACOS = "macos"

#: The platforms the product denominates. Detection can
#: produce other names (an unmapped sys.platform stands
#: verbatim); consumers that denominate per platform
#: refuse those in plain words rather than guessing.
NAMED_PLATFORMS = (WINDOWS, LINUX, MACOS)


def detect_platform() -> str:
    """The running platform's denominated name, detected
    live: ``windows``, ``linux`` or ``macos`` for the
    platforms the product denominates, the raw
    ``sys.platform`` value for any other."""
    raw = sys.platform
    if raw == "win32":
        return WINDOWS
    if raw == "darwin":
        return MACOS
    if raw.startswith("linux"):
        return LINUX
    return raw


def is_windows(platform: str | None = None) -> bool:
    """Whether a platform — the running one when none is
    named — is Windows: the construction question, asked
    of the detected or the recorded value alike."""
    return (detect_platform() if platform is None else platform) == WINDOWS


def sibling_program(name: str, platform: str | None = None) -> Path:
    """The installed console script ``name`` beside the
    running interpreter, as a path: ``name.exe`` on
    Windows, ``name`` everywhere else. The one form of
    the sibling resolution — the call sites that used to
    spell ``Path(sys.executable).with_name("gameright")``
    (wheelsmoke, mcpverify, the watch acts) read this
    instead, so the suffix lives in exactly one place."""
    suffix = ".exe" if is_windows(platform) else ""
    return Path(sys.executable).with_name(name + suffix)


# ---------------------------------------------------------------------------
# the record block
# ---------------------------------------------------------------------------

_PLATFORM_RE = re.compile(r"^- platform: (.+)$")


def parse_platform(text: str) -> str | None:
    """The recorded platform name in a SETUP_NOTES text, or
    None when the file carries no platform block. The raw
    value comes back as recorded: the block is a detected
    fact, not an authored vocabulary, so no value is
    refused here — a consumer that must denominate the
    platform refuses in its own words."""
    if MARK_START not in text or MARK_END not in text:
        return None
    body = text.split(MARK_START, 1)[1].split(MARK_END, 1)[0]
    for line in body.splitlines():
        if match := _PLATFORM_RE.match(line):
            return match.group(1).strip()
    return None


def render_block(name: str, recorded: str) -> str:
    return "\n".join([
        MARK_START,
        "Kept by the tool, between these markers; the rest",
        "of this file is the project's. The platform this",
        "setup serves, as data: the generated CI's runner",
        "denomination reads it (a tree declares the",
        "platform its CI serves; no block declares the",
        "generator's standing default). The starter",
        "recorded the platform it detected, at lay-down",
        "or in a block-keeping run that found no block;",
        "value is the project's from there — change it",
        "by editing the line below. Constructions (an",
        "executable's name, a command line's grammar)",
        "follow the platform the tool runs on, never",
        "this record.",
        "",
        f"- platform: {name}",
        f"- recorded: {recorded}",
        MARK_END,
    ])


def write_block(notes_path: Path, name: str, recorded: str) -> None:
    """Write the platform block into SETUP_NOTES.md:
    replace it between the markers when they stand, append
    it (under its heading) when the file carries none,
    create a minimal notes file when none stands — the
    scenario block's write discipline, kept beside it."""
    block = render_block(name, recorded)
    if not notes_path.is_file():
        notes_path.write_text(
            "# Setup notes\n\nThe setup's record of itself.\n\n"
            "## Platform\n\n" + block + "\n",
            encoding="utf-8", newline="\n",
        )
        return
    text = notes_path.read_text(encoding="utf-8")
    if MARK_START in text and MARK_END in text:
        head, rest = text.split(MARK_START, 1)
        _old, tail = rest.split(MARK_END, 1)
        notes_path.write_text(head + block + tail, encoding="utf-8", newline="\n")
    else:
        notes_path.write_text(
            text.rstrip("\n") + "\n\n## Platform\n\n" + block + "\n",
            encoding="utf-8", newline="\n",
        )


def recorded_platform(root: Path) -> str | None:
    """The platform a tree's SETUP_NOTES records, or None
    when the tree carries no block — no recorded platform,
    the pre-record behaviour for every reader."""
    notes = root / NOTES_REL
    if not notes.is_file():
        return None
    return parse_platform(notes.read_text(encoding="utf-8", errors="replace"))


# ---------------------------------------------------------------------------
# declared command lines: one split, per platform grammar
# ---------------------------------------------------------------------------


class RunnerForm(NamedTuple):
    """A platform's generated-CI runner denomination: the
    ``runs-on`` value its jobs stand on, and the shell its
    ``run:`` steps are denominated in (None where the
    runner's own default is the denominated shell — the
    Linux form, whose generated scripts are bash and whose
    runner's default shell is bash)."""

    runs_on: str
    shell: str | None


def runner_form(platform: str | None) -> RunnerForm:
    """The CI runner denomination of a platform — the
    recorded one, or the running tree's when none is named
    (a tree with no platform block generates the Linux
    form, exactly as it did before the fact existed).

    The platform named is the tree's **recorded** one: a
    generation is a function of the tree, never of the
    machine that happens to generate it, so the running
    platform is never consulted here. Two forms stand
    denominated: **linux** (and no recorded platform —
    a tree with no block generates exactly what it
    generated before the fact existed) generates
    ``ubuntu-latest`` with the runner's default shell;
    **windows** generates ``windows-latest`` with its
    jobs' ``run:`` steps denominated in bash — the
    generated scripts are bash on every platform, and
    the Windows runner carries bash (Git Bash), while
    its own default shell is not bash, so the
    denomination is stated on the job rather than left
    to the default. Any other recorded platform has no
    denominated runner form, and generation refuses it
    in plain words rather than generating a form nobody
    denominated.
    """
    if platform is None or platform == LINUX:
        return RunnerForm("ubuntu-latest", None)
    if platform == WINDOWS:
        return RunnerForm("windows-latest", "bash")
    raise ValueError(
        f"the tree records the {platform} platform, and the CI "
        "generator denominates a runner form for the linux "
        "and windows platforms only — a tree on another "
        "platform generates no CI until its platform's "
        "runner form is denominated in "
        "gameright.core.platformfact (issue #946); record "
        "linux or windows in the platform block if this "
        "tree's CI is meant to run there"
    )


def venv_program_dir(platform: str | None) -> str:
    """The directory a venv lays its programs under, for a
    recorded platform — the layout half of the runner
    denomination (issue #1092). A venv created on Windows
    lays its programs under ``Scripts`` (``Scripts\\python.exe``,
    ``Scripts\\gameright.exe``); a venv created on Linux —
    and a tree recording no platform, which generates the
    Linux form — lays them under ``bin``. Stated from the
    same recorded platform :func:`runner_form` reads, so a
    generated script's venv invocation is a function of
    the tree, never of the machine that happens to
    generate it. A platform with no denominated runner
    form has no denominated venv layout either, and this
    refuses it in plain words rather than assuming one."""
    if platform is None or platform == LINUX:
        return "bin"
    if platform == WINDOWS:
        return "Scripts"
    raise ValueError(
        f"the tree records the {platform} platform, and the CI "
        "generator denominates a venv layout for the linux "
        "and windows platforms only — a tree on another "
        "platform generates no CI until its platform's "
        "runner form is denominated in "
        "gameright.core.platformfact (issue #946); record "
        "linux or windows in the platform block if this "
        "tree's CI is meant to run there"
    )


def split_command(command: str, platform: str | None = None) -> list[str]:
    """Split a declared command line into its argv, by the
    grammar of a platform — the running one when none is
    named. This is the one split every declared-command
    surface uses (the prove case runner at declaration and
    at execution, the MCP server command, the mechanisms'
    and substrates' commands, the reviewer command), so a
    command is split the same way wherever it is read.

    The grammars, each denominated:

    - **POSIX** (every non-Windows platform): ``shlex``
      in its POSIX mode — a quoted stretch is one
      argument, a backslash escapes the next character
      anywhere. The #925 cure denominated this grammar;
      it stands unchanged.
    - **Windows**: the argv grammar a Windows process
      receives — the CommandLineToArgvW / MSVC convention.
      Whitespace delimits outside quotes; a double quote
      toggles the quoted state; backslashes are literal
      except before a double quote, where 2n backslashes
      yield n literal backslashes and the quote acts as
      a delimiter, and 2n+1 yield n backslashes and one
      literal quote. A Windows path (``C:\\tools\\x.py``)
      therefore survives the split intact, which is the
      whole point: under POSIX rules its backslashes are
      escapes and the path is mangled.

    A line whose quoting does not close raises ValueError
    under either grammar, so a refusal written against the
    POSIX split (the case declaration's, #925) refuses
    the Windows form in the same words.
    """
    if is_windows(platform):
        return _split_windows(command)
    return shlex.split(command)


def _split_windows(command: str) -> list[str]:
    """The Windows argv grammar (CommandLineToArgvW), as
    denominated in split_command's record. No stdlib
    splitter implements it (shlex is POSIX-only), so it
    stands here, small and whole."""
    args: list[str] = []
    current: list[str] = []
    in_quotes = False
    started = False  # the current argument has begun (a quote alone begins one)
    i = 0
    while i < len(command):
        char = command[i]
        if char == "\\":
            run = 0
            while i < len(command) and command[i] == "\\":
                run += 1
                i += 1
            if i < len(command) and command[i] == '"':
                current.append("\\" * (run // 2))
                if run % 2 == 1:
                    current.append('"')
                else:
                    in_quotes = not in_quotes
                started = True
                i += 1
            else:
                current.append("\\" * run)
                started = True
            continue
        if char == '"':
            in_quotes = not in_quotes
            started = True
            i += 1
            continue
        if char in " \t" and not in_quotes:
            if started:
                args.append("".join(current))
                current = []
                started = False
            i += 1
            continue
        current.append(char)
        started = True
        i += 1
    if in_quotes:
        raise ValueError("No closing quotation")
    if started:
        args.append("".join(current))
    return args
