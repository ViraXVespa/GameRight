"""Drawing primitives for the panel-book package (issue #379):
the fonts, the word wrap and the text card — the parts of
``gameright.media.panelbook``'s model that touch pixels. The
lettering engine (``gameright.media.lettering``) draws its
balloons and boxes with these; the composer
(``gameright.media.book``) renders its cards with them.

Fonts are files, never fontconfig: ``--font`` / ``--font-italic``
name them, else the platform's font directories are searched for
the platform's faces, in order, and no font at all is a
plain-words refusal — lettering in a fallback bitmap font would
be wrong output delivered silently. The search is stated
per platform (issue #946): off Windows, the well-known system
paths of the Liberation, DejaVu and Noto families; on Windows,
the system font directory and the per-user font directory, and
the faces Windows carries (Arial, Segoe UI, Tahoma, Verdana —
Arial first, the platform's Liberation-metric sans); on macOS,
the system's Supplemental and Library font folders and the
user's own, with Arial first (issue #2364).
"""
from __future__ import annotations

import os
from pathlib import Path

from gameright.core import platformfact
from gameright.core.platformfact import is_windows

from .clip import ClipError

CARD_SIZE = (1920, 1080)

_FONT_FILES = {
    "bold": ("LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf",
             "NotoSans-Bold.ttf"),
    "italic": ("LiberationSans-BoldItalic.ttf", "DejaVuSans-Oblique.ttf",
               "NotoSans-BoldItalic.ttf"),
    "regular": ("LiberationSans-Regular.ttf", "DejaVuSans.ttf",
                "NotoSans-Regular.ttf"),
}
_FONT_DIRS = ("/usr/share/fonts/truetype/liberation",
              "/usr/share/fonts/truetype/dejavu",
              "/usr/share/fonts/truetype/noto")
_FONT_FILES_WINDOWS = {
    "bold": ("arialbd.ttf", "segoeuib.ttf", "tahomabd.ttf",
             "verdanab.ttf"),
    "italic": ("arialbi.ttf", "segoeuiz.ttf", "georgiaz.ttf"),
    "regular": ("arial.ttf", "segoeui.ttf", "tahoma.ttf",
                "verdana.ttf"),
}


_FONT_FILES_MACOS = {
    "bold": ("Arial Bold.ttf", "Verdana Bold.ttf", "Tahoma Bold.ttf"),
    "italic": ("Arial Bold Italic.ttf", "Verdana Bold Italic.ttf"),
    "regular": ("Arial.ttf", "Verdana.ttf", "Tahoma.ttf"),
}


def _is_macos() -> bool:
    return platformfact.detect_platform() == "macos"


def _font_dirs() -> tuple[Path, ...]:
    """The running platform's font directories, in search
    order: on Windows the system font directory, then the
    per-user one; on macOS the system folders, then the
    user's; everywhere else the standing POSIX paths."""
    if _is_macos():
        return (Path("/System/Library/Fonts/Supplemental"),
                Path("/Library/Fonts"),
                Path.home() / "Library" / "Fonts")
    if is_windows():
        windir = Path(os.environ.get("WINDIR") or r"C:\Windows")
        local = Path(os.environ.get("LOCALAPPDATA")
                     or Path.home() / "AppData" / "Local")
        return (windir / "Fonts",
                local / "Microsoft" / "Windows" / "Fonts")
    return tuple(Path(folder) for folder in _FONT_DIRS)


def _font_files(which: str) -> tuple[str, ...]:
    """The face file names a style searches for, on the
    running platform."""
    if _is_macos():
        return _FONT_FILES_MACOS[which]
    if is_windows():
        return _FONT_FILES_WINDOWS[which]
    return _FONT_FILES[which]


def find_font(which: str) -> Path | None:
    """The first standing font file for a style (``bold``,
    ``italic``, ``regular``) in the platform's font
    directories, or None when the platform carries none of
    them. The one search: the lettering resolver above and
    clip's default-font resolution both read it, so the
    platform's font locations are stated once."""
    for folder in _font_dirs():
        for name in _font_files(which):
            path = folder / name
            if path.is_file():
                return path
    return None


def _pil():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise ClipError(
            "the panel-book tools need Pillow (the PIL package) "
            "to draw with") from None
    return Image, ImageDraw, ImageFont


class Fonts:
    """The resolved font files and the loader over them. The
    italic face falls back to the bold face when no italic file
    exists: a radio box's identity is its double border, not
    its slant."""

    def __init__(self, bold: Path, italic: Path | None,
                 regular: Path | None) -> None:
        self.bold, self.italic, self.regular = bold, italic, regular

    def load(self, size: int, *, italic: bool = False,
             regular: bool = False):
        _, _, ImageFont = _pil()
        path = self.bold
        if italic and self.italic is not None:
            path = self.italic
        elif regular and self.regular is not None:
            path = self.regular
        return ImageFont.truetype(str(path), max(4, int(size)))


def resolve_fonts(bold: str = "", italic: str = "") -> Fonts:
    """The Fonts for a run: explicit paths win; a named file that
    does not exist, and no font found at all, refuse in plain
    words."""
    def find(which: str, given: str) -> Path | None:
        if given:
            path = Path(given).expanduser()
            if not path.is_file():
                raise ClipError(f"the {which} font {path} is not a file. "
                                "Nothing was written.")
            return path
        return find_font(which)

    bold_path = find("bold", bold)
    if bold_path is None:
        raise ClipError(
            "no bold TrueType font was found (looked in "
            + ", ".join(str(folder) for folder in _font_dirs())
            + "); pass --font with the font file to letter with. "
              "Nothing was written.")
    return Fonts(bold_path, find("italic", italic), find("regular", ""))


def wrap_text(draw, text: str, font, maxw: float) -> list[str]:
    """Greedy word wrap at ``maxw`` px — the novel build's wrap,
    unchanged: a word longer than the line stands alone on it."""
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


def render_card(text: str, fonts: Fonts, size: tuple[int, int] = CARD_SIZE):
    """A text card: black, the words centred in white bold —
    wrapped and shrunk from 72pt until the block fits, the novel
    build's card with its fixed size made a fit."""
    Image, ImageDraw, _ = _pil()
    img = Image.new("RGB", size, "black")
    draw = ImageDraw.Draw(img)
    pt = 72
    while True:
        font = fonts.load(pt)
        lines = wrap_text(draw, text, font, size[0] * 0.9)
        block = (pt + 10) * len(lines)
        widest = max(draw.textlength(line, font=font) for line in lines)
        if (widest <= size[0] * 0.9 and block <= size[1] * 0.8) or pt <= 12:
            break
        pt -= 4
    y = (size[1] - block) / 2
    for line in lines:
        w = draw.textlength(line, font=font)
        draw.text(((size[0] - w) / 2, y), line, font=font, fill="white")
        y += pt + 10
    return img
