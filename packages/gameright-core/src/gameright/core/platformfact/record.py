from __future__ import annotations
import re
import sys
from pathlib import Path


NOTES_REL = "SETUP_NOTES.md"


MARK_START = "<!-- gameright-platform:start -->"


MARK_END = "<!-- gameright-platform:end -->"


WINDOWS = "windows"


LINUX = "linux"


MACOS = "macos"


#: The platforms the product states. Detection can
#: produce other names (an unmapped sys.platform stands
#: verbatim); consumers that state per platform
#: refuse those in plain words rather than guessing.
NAMED_PLATFORMS = (WINDOWS, LINUX, MACOS)


def detect_platform() -> str:
    """The running platform's stated name, detected
    live: ``windows``, ``linux`` or ``macos`` for the
    platforms the product states, the raw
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
    # Looked up on the facade, where tests patch detect_platform.
    from gameright.core import platformfact

    return (platformfact.detect_platform() if platform is None else platform) == WINDOWS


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
    refused here — a consumer that must state the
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
        "stated form reads it (a tree declares the",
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
