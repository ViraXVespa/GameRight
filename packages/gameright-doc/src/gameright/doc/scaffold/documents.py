from __future__ import annotations
from gameright.core.starter import _DECIDED_SECTION, _run_cli


# ---------------------------------------------------------------------------
# the doc templates — the starter's shapes, mirrored
# ---------------------------------------------------------------------------


def _design_doc(title: str, kind: str, read_when: str) -> str:
    """A design doc with the prescribed header: kind in the
    Status line, the Read when trigger, a prompt body."""
    return (
        f"# {title}\n"
        "\n"
        f"Status: {kind}\n"
        f"Read when: {read_when}\n"
        "\n"
        f"<{title} in plain words: what it settles and why it "
        "exists — the owner replaces this prompt with the real "
        "content. An unmade owner decision stays an open "
        "question in this doc, never an agent-filled "
        "assumption.>\n"
    )


def _protocol_doc(title: str, lifecycle: str, read_when: str) -> str:
    """A protocol doc in the prescribed shape (docs/doc.md):
    title, Status line carrying the lifecycle, Read when,
    plain-words body, and the Decided record the doc rests on.
    The Status line's owner/date prompts are the starter's own —
    the tree's start-here task already tells the owner to
    replace them as each doc is adopted."""
    return (
        f"# {title}\n"
        "\n"
        f"Status: {lifecycle} — decided by <the project owner>, <YYYY-MM-DD>\n"
        f"Read when: {read_when}\n"
        "\n"
        f"<{title} in plain words: what it governs and how — "
        "the owner replaces this prompt with the real "
        "content.>\n"
        + _DECIDED_SECTION
    )


# ---------------------------------------------------------------------------
# the finishing check — prove load-graph over the scaffold's own work
# ---------------------------------------------------------------------------


def _prove_available() -> bool:
    try:
        from gameright.core.registry import load_registry

        return any(c.id == "prove load-graph" for c in load_registry().commands())
    except Exception:
        return False
