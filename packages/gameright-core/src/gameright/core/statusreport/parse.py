from __future__ import annotations
import re


_HEADING_PREFIX = "## Active Work (machine-lifted"


_ENTRY_RE = re.compile(r"^- (\S+) (?:—|-) (.+)$")


def parse_active_work(text: str) -> tuple[list[tuple[str, str]], str]:
    """(entries, problem) for the checkpoint's machine-lifted
    Active Work block: the lines under the ``## Active Work
    (machine-lifted ...`` heading, up to the next heading, each
    ``- <Repo> - <work>`` (an em dash may stand for the second
    separator). Nothing outside the block is read — the
    checkpoint's prose is the driver's, and scraping it would
    make the report stand on sentences nobody wrote for it."""
    lines = text.splitlines()
    start = None
    for i, raw in enumerate(lines):
        if raw.strip().startswith(_HEADING_PREFIX):
            start = i
            break
    if start is None:
        return [], (
            "the checkpoint carries no Active Work block: no line "
            f"begins {_HEADING_PREFIX!r}. The block is the report's "
            "only source for Active Work — the driver writes it "
            "in the agreed shape, and the report never scrapes "
            "the checkpoint's prose instead"
        )
    entries: list[tuple[str, str]] = []
    for raw in lines[start + 1:]:
        stripped = raw.strip()
        if stripped.startswith("#"):
            break
        if not stripped:
            continue
        match = _ENTRY_RE.match(stripped)
        if match is None:
            return [], (
                "the checkpoint's Active Work block carries a "
                f"line that is not an entry: {stripped!r}. An "
                "entry is '- <Repo> - <the work being done>'"
            )
        entries.append((match.group(1), match.group(2).strip()))
    if not entries:
        return [], (
            "the checkpoint's Active Work block names no entries: "
            "it stands empty, and a report with an empty Active "
            "Work section would say the house is idle when it "
            "may only be unrecorded"
        )
    return entries, ""


def parse_bullets(
    text: str, known: set[str]
) -> tuple[dict[str, list[str]], str]:
    """(bullets, problem) for the bullets file: ``## <Repo>``
    sections over ``- <bullet>`` lines, keyed by display name.
    A ``# `` title line is the file's own and is passed over;
    anything else that is not a section or a bullet is a problem
    in plain words — the file is the report's one hand-written
    input, so a typo in it is named, never silently dropped."""
    bullets: dict[str, list[str]] = {}
    current: str | None = None
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("## "):
            current = stripped[3:].strip()
            if current not in known:
                return {}, (
                    f"the bullets file names a section for "
                    f"{current!r}, which is not one of the "
                    f"watched repos ({', '.join(sorted(known))}); "
                    "a heading is '## <Repo>' with the repo's "
                    "display name"
                )
            bullets.setdefault(current, [])
            continue
        if stripped.startswith("# "):
            continue
        if stripped.startswith("#"):
            return {}, (
                f"the bullets file carries a heading that is "
                f"not a repo section: {stripped!r}. A section "
                "heading is '## <Repo>'"
            )
        if current is None:
            return {}, (
                f"the bullets file carries a line before any "
                f"repo section: {stripped!r}. Bullets live under "
                "a '## <Repo>' heading"
            )
        if not stripped.startswith("- "):
            return {}, (
                f"the bullets file's {current} section carries "
                f"a line that is not a bullet: {stripped!r}. A "
                "bullet is '- <the notable work>'"
            )
        bullets[current].append(stripped[2:].strip())
    return bullets, ""
