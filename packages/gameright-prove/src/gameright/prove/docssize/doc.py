from __future__ import annotations
import json
import re
from pathlib import Path


# The confession file, relative to the target root: a JSON list of
# {"sentence": ..., "why": ...} entries naming the repeated
# sentences that stand repeated on purpose.
DOC_DUPES_ALLOW = "design/doc-dupes-allow.json"


# The demo's sentence split: on sentence-ending punctuation
# (. ! ? : ;) followed by whitespace, and on newlines.
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?:;])\s+|\n+")


_NON_WORD = re.compile(r"[^a-z0-9]+")


def _normalize_sentence(text: str) -> str:
    """The demo's normalization: lowercase, every run of
    non-alphanumerics becomes one space, stripped. Markdown
    furniture, punctuation and case all wash out, so two copies
    of a rule match however each home dressed it."""
    return _NON_WORD.sub(" ", text.lower()).strip()


def _doc_sentences(text: str):
    """Yield (segment, 1-based line of its first character) over
    one doc's prose, split the demo's way.

    Fenced code blocks are not prose: fence lines toggle a
    blanking that preserves line numbers, so code standing in
    two docs is never a finding. Table rows are compared (the
    demo compared them; normalization strips the pipes anyway)."""
    lines = text.split("\n")
    in_fence = False
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            lines[i] = ""
        elif in_fence:
            lines[i] = ""
    prose = "\n".join(lines)
    start = 0
    line_no = 1
    for match in _SENTENCE_SPLIT.finditer(prose):
        yield prose[start : match.start()], line_no
        line_no += prose.count("\n", start, match.end())
        start = match.end()
    yield prose[start:], line_no


def _load_doc_dupes_allow(root: Path, allow_rel: str):
    """(entries, problem): entries maps a normalized sentence to
    its written why. The file is user-maintained, so it is
    validated at the load in plain words: unreadable JSON, a
    non-list top level, an entry with no "sentence", or an entry
    with no written "why" is a problem the sweep reports instead
    of sweeping — the do-not-merge discipline (a confession
    nobody can read the reason for is a confession nobody can
    judge)."""
    path = root / allow_rel
    if not path.is_file():
        return {}, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        return None, f"allow file {allow_rel} cannot be read as JSON: {e}"
    if not isinstance(data, list):
        return None, f"allow file {allow_rel} must hold a JSON list of allow entries"
    entries: dict[str, str] = {}
    for n, entry in enumerate(data, 1):
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("sentence"), str)
            or not entry["sentence"].strip()
        ):
            return None, f'allow file {allow_rel} entry {n} has no "sentence"'
        if not str(entry.get("why", "")).strip():
            return None, (
                f'allow file {allow_rel} entry {n} has no "why": a '
                "confession with no reason written is not a confession"
            )
        entries[_normalize_sentence(entry["sentence"])] = str(entry["why"]).strip()
    return entries, None
