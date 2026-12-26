from __future__ import annotations
import shlex
from typing import NamedTuple
from .record import LINUX, WINDOWS, is_windows


# ---------------------------------------------------------------------------
# declared command lines: one split, per platform grammar
# ---------------------------------------------------------------------------


class RunnerForm(NamedTuple):
    """A platform's generated-CI runner form: the
    ``runs-on`` value its jobs stand on, and the shell its
    ``run:`` steps are stated in (None where the
    runner's own default is the stated shell — the
    Linux form, whose generated scripts are bash and whose
    runner's default shell is bash)."""

    runs_on: str
    shell: str | None


def runner_form(platform: str | None) -> RunnerForm:
    """The CI runner form of a platform — the
    recorded one, or the running tree's when none is named
    (a tree with no platform block generates the Linux
    form, exactly as it did before the fact existed).

    The platform named is the tree's **recorded** one: a
    generation is a function of the tree, never of the
    machine that happens to generate it, so the running
    platform is never consulted here. Two forms stand
    stated: **linux** (and no recorded platform —
    a tree with no block generates exactly what it
    generated before the fact existed) generates
    ``ubuntu-latest`` with the runner's default shell;
    **windows** generates ``windows-latest`` with its
    jobs' ``run:`` steps stated in bash — the
    generated scripts are bash on every platform, and
    the Windows runner carries bash (Git Bash), while
    its own default shell is not bash, so the
    form is stated on the job rather than left
    to the default. Any other recorded platform has no
    stated runner form, and generation refuses it
    in plain words rather than generating a form nobody
    stated.
    """
    if platform is None or platform == LINUX:
        return RunnerForm("ubuntu-latest", None)
    if platform == WINDOWS:
        return RunnerForm("windows-latest", "bash")
    raise ValueError(
        f"the tree records the {platform} platform, and the CI "
        "generator states a runner form for the linux "
        "and windows platforms only — a tree on another "
        "platform generates no CI until its platform's "
        "runner form is stated in "
        "gameright.core.platformfact (issue #946); record "
        "linux or windows in the platform block if this "
        "tree's CI is meant to run there"
    )


def venv_program_dir(platform: str | None) -> str:
    """The directory a venv lays its programs under, for a
    recorded platform — the layout half of the runner
    stated form (issue #1092). A venv created on Windows
    lays its programs under ``Scripts`` (``Scripts\\python.exe``,
    ``Scripts\\gameright.exe``); a venv created on Linux —
    and a tree recording no platform, which generates the
    Linux form — lays them under ``bin``. Stated from the
    same recorded platform :func:`runner_form` reads, so a
    generated script's venv invocation is a function of
    the tree, never of the machine that happens to
    generate it. A platform with no stated runner
    form has no stated venv layout either, and this
    refuses it in plain words rather than assuming one."""
    if platform is None or platform == LINUX:
        return "bin"
    if platform == WINDOWS:
        return "Scripts"
    raise ValueError(
        f"the tree records the {platform} platform, and the CI "
        "generator states a venv layout for the linux "
        "and windows platforms only — a tree on another "
        "platform generates no CI until its platform's "
        "runner form is stated in "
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

    The grammars, each stated:

    - **POSIX** (every non-Windows platform): ``shlex``
      in its POSIX mode — a quoted stretch is one
      argument, a backslash escapes the next character
      anywhere. The #925 cure stated this grammar;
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
    stated in split_command's record. No stdlib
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
