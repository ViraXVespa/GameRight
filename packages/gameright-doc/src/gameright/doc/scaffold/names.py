from __future__ import annotations
import re


DESIGN = "design"


PROTOCOL = "protocol"


ROUTES_REL = "design/routes.yaml"


INDEX_REL = {DESIGN: "design/README.md", PROTOCOL: "protocol/README.md"}


KEBAB_RE = re.compile(r"[a-z0-9][a-z0-9-]*$")


# The words a caller-supplied cell or quoted scalar cannot carry:
# a pipe breaks the index tables, a double quote breaks the
# routes subset parser's quoted scalars, a newline breaks both.
_UNSAFE = ('|', '"', "\n")


class _Refused(Exception):
    """A plain-words refusal: the handler turns it into a FAIL result."""


def _title(slug: str) -> str:
    return slug.replace("-", " ").capitalize()


def _slug_when(phrases: str) -> str:
    """Trigger phrases as a gate's ``when`` key: the starter's
    gates carry slugified phrases (``starting_or_resuming_work``)."""
    return re.sub(r"[^a-z0-9]+", "_", phrases.lower()).strip("_")


# ---------------------------------------------------------------------------
# the declared vocabularies — the folder index's status key is the source
# ---------------------------------------------------------------------------


def _status_key_section(text: str) -> str:
    """The index's ``## Status key`` section, or '' when it has none."""
    lines = text.split("\n")
    start = next(
        (i for i, ln in enumerate(lines) if ln.strip().lower().startswith("## status key")),
        None,
    )
    if start is None:
        return ""
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )
    return "\n".join(lines[start + 1:end])


def _paragraphs(section: str) -> list[str]:
    return [p for p in re.split(r"\n\s*\n", section) if p.strip()]


def _words(paragraph: str) -> list[str]:
    """The backticked vocabulary words of one status-key paragraph.

    Header names cited in backticks (``Status:``) are not words of
    the vocabulary; the ':' suffix is what marks them."""
    out: list[str] = []
    for token in re.findall(r"`([^`]+)`", paragraph):
        word = token.strip()
        if word and not word.endswith(":") and word not in out:
            out.append(word)
    return out
