from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root, _rel
from .doc import DOC_DUPES_ALLOW, _doc_sentences, _load_doc_dupes_allow, _normalize_sentence
from .docs import DOC_DUPES_MIN_CHARS, _doc_files


def doc_dupes(
    root: Path,
    *,
    min_chars: int = DOC_DUPES_MIN_CHARS,
    allow_rel: str = DOC_DUPES_ALLOW,
) -> Found:
    """Sentences standing in two or more of the tree's docs —
    the repeated-sentence half of the demo's doc signal-to-noise
    sweep (docs-size --dupes), over the same doc set docs_size
    walks. Each repeat is a candidate for one canonical home
    with pointers elsewhere: the docs-sweep job's standing rule
    ("every standing rule has exactly one canonical home, with
    pointers — never copies — everywhere else").

    Two copies are the same sentence under the demo's
    normalization at or over `min_chars` normalized characters.
    A repeat inside one doc is not a finding — a doc may restate
    its own summary; the drift hazard is a rule living in two
    homes. A repeat confessed in the allow file with a written
    why stands resolved (INFO, the why quoted); an unconfessed
    repeat FAILs, and so does an allow entry naming a sentence
    no longer repeated (stale — the file is the exact list of
    kept confessions) — the dupes gate's discipline at doc
    scale. A tree with no docs says so plainly (INFO), never a
    vacuous PASS over an empty doc set."""
    if min_chars < 1:
        return Found(
            lines=[
                f"--min-chars must be 1 or more, got {min_chars}: a "
                "minimum of zero or less names no length — every "
                "fragment would compare. Nothing was swept."
            ],
            status="FAIL",
            fields={"error": "bad-min-chars", "min_chars": min_chars},
        )
    if not root.is_dir():
        return _missing_root(root, "docs to sweep for repeated sentences")
    files = _doc_files(root)
    if not files:
        return Found(
            lines=[
                f"No Markdown docs under {root} (root, design/, docs/, .grok/skills/).",
                "The repeated-sentence sweep examines a documented "
                "tree; this one has no docs to sweep.",
            ],
            fields={"files": 0, "repeated": 0},
        )
    allow, problem = _load_doc_dupes_allow(root, allow_rel)
    if problem is not None:
        return Found(
            lines=[problem + " Nothing was swept."],
            status="FAIL",
            fields={"error": "allow-file", "allow": allow_rel},
        )
    seen: dict[str, dict[str, int]] = {}
    for path in files:
        rel = _rel(root, path)
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            return Found(
                lines=[
                    f"{rel} cannot be read: {e}. The sweep covers "
                    "the whole doc set or says why not — nothing "
                    "was swept."
                ],
                status="FAIL",
                fields={"error": "unreadable-doc", "file": rel},
            )
        per_doc: dict[str, int] = {}
        for segment, line_no in _doc_sentences(text):
            sentence = _normalize_sentence(segment)
            if len(sentence) >= min_chars and sentence not in per_doc:
                per_doc[sentence] = line_no
        for sentence, line_no in per_doc.items():
            seen.setdefault(sentence, {})[rel] = line_no
    hits = {s: homes for s, homes in seen.items() if len(homes) > 1}
    unconfessed = {s: h for s, h in hits.items() if s not in allow}
    confessed = {s: h for s, h in hits.items() if s in allow}
    stale = sorted(s for s in allow if s not in hits)
    lines = [
        f"doc-dupes: {len(files)} docs, {len(seen)} sentences of "
        f"{min_chars}+ chars, {len(hits)} repeated across docs "
        f"({len(unconfessed)} unconfessed, {len(confessed)} "
        f"confessed, {len(stale)} stale allow entries)"
    ]
    for sentence in sorted(unconfessed, key=lambda s: (-len(s), s)):
        homes = ", ".join(
            f"{rel}:{line}" for rel, line in sorted(unconfessed[sentence].items())
        )
        lines.append(f"  [{len(sentence)}] {homes} :: {sentence[:90]}")
    for sentence in sorted(confessed, key=lambda s: (-len(s), s)):
        homes = ", ".join(
            f"{rel}:{line}" for rel, line in sorted(confessed[sentence].items())
        )
        lines.append(
            f"  confessed [{len(sentence)}] {homes} :: "
            f"{sentence[:90]} — why: {allow[sentence]}"
        )
    for sentence in stale:
        lines.append(
            f"  stale allow entry :: {sentence[:90]} — no longer "
            "repeated; the allow file is the exact list of kept "
            "confessions, so retire the entry or restore the copy"
        )
    if not hits and not stale:
        lines.append(
            f"no sentence of {min_chars}+ chars stands in more than one doc"
        )
    status = (
        "FAIL"
        if (unconfessed or stale)
        else ("INFO" if confessed else "PASS")
    )
    return Found(
        lines=lines,
        status=status,
        fields={
            "files": len(files),
            "sentences": len(seen),
            "repeated": len(hits),
            "unconfessed": len(unconfessed),
            "confessed": len(confessed),
            "stale": len(stale),
            "min_chars": min_chars,
        },
    )
