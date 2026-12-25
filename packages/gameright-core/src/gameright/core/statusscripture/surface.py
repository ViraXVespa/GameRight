from __future__ import annotations
from pathlib import Path
from .patterns import SURFACE_KINDS, _DECLARED_RE
from .spans import _is_ruling_record, _source_for, _spans, _verify_span
from .records import parse_records


def _check_surface(
    path: Path, roots: list[Path], cache: dict[str, str | None]
) -> dict:
    """One surface's read: its records parsed, every
    cited span verified against its source (sources
    read once per run, through the cache), its
    candidates and declared records named."""
    kind = SURFACE_KINDS.get(path.name, "generic")
    surface: dict = {
        "path": str(path),
        "kind": kind,
        "state": "read",
        "problem": "",
        "records": 0,
        "verified": 0,
        "declared": [],
        "candidates": [],
    }
    if not path.is_file():
        surface["state"] = "unverified"
        surface["problem"] = "the path is not a file"
        return surface
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        surface["state"] = "unverified"
        surface["problem"] = "the file cannot be read as UTF-8 text"
        return surface
    for record in parse_records(kind, text):
        if not _is_ruling_record(kind, record):
            continue
        surface["records"] += 1
        spans = [
            s for s in _spans(record) if s["citation"] is not None
        ]
        if not spans:
            if _DECLARED_RE.search(record["text"]):
                surface["declared"].append(record["name"])
            else:
                surface["candidates"].append(
                    {
                        "kind": "gloss-only",
                        "record": record["name"],
                        "detail": (
                            "carries no cited quoted span — "
                            "no verbatim of hers stands in it"
                        ),
                        "quote": "",
                        "extra": "",
                    }
                )
            continue
        for span in spans:
            source = _source_for(span["citation"], path, roots)
            key = str(source)
            if key not in cache:
                try:
                    cache[key] = source.read_text(
                        encoding="utf-8-sig"
                    )
                except (OSError, UnicodeDecodeError):
                    cache[key] = None
            source_text = cache[key]
            if source_text is None:
                surface["candidates"].append(
                    {
                        "kind": "unresolved-source",
                        "record": record["name"],
                        "detail": (
                            f"the cited source {key} could "
                            "not be read, so the span cannot "
                            "be verified against it"
                        ),
                        "quote": span["quote"],
                        "extra": "",
                    }
                )
                continue
            anchor = span["citation"].get("line")
            outcome, detail, extra = _verify_span(
                span["quote"], source_text, anchor
            )
            if outcome == "verified":
                surface["verified"] += 1
            else:
                surface["candidates"].append(
                    {
                        "kind": outcome,
                        "record": record["name"],
                        "detail": detail,
                        "quote": span["quote"],
                        "extra": extra,
                        "source": key,
                    }
                )
    return surface
