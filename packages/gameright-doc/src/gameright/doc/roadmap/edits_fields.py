from __future__ import annotations
import textwrap
from .constants import ITEM_KEYS, _Refused
from .model import Item, Roadmap


# ---------------------------------------------------------------------------
# in-place edits of the source
# ---------------------------------------------------------------------------


def _plain_safe(value: str) -> bool:
    if not value or value != value.strip():
        return False
    if any(c in value for c in '"\\') or ": " in value or " #" in value:
        return False
    if value[0] in "!&*?|>%@`\"'#,[]{}:":
        return False
    if value.startswith("- ") or value.endswith(":"):
        return False
    if value.lower() in ("true", "false", "null", "~", "yes", "no", "on", "off"):
        return False
    return True


def _scalar_text(value: str) -> str:
    if _plain_safe(value):
        return value
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _field_lines(key: str, value: str, *, dash: bool) -> list[str]:
    first = "  - " if dash else "    "
    if key == "stretch":
        # Only `true` is ever stored (absence is false); it is
        # written literally, not through the quoting scalar writer.
        return [first + "stretch: true"]
    if key in ("want", "manual", "ahead"):
        wrapped = textwrap.wrap(
            " ".join(value.split()), width=72,
            break_long_words=False, break_on_hyphens=False,
        ) or [""]
        return [first + f"{key}: >-"] + ["      " + w for w in wrapped]
    return [first + f"{key}: {_scalar_text(value)}"]


def _shift_spans(spans: dict, after: int, delta: int) -> None:
    """Shift the spans in one entry's span map that sit past
    ``after`` by ``delta`` — an edit's sibling fields, once the
    edit's own span has been recorded."""
    if not delta:
        return
    for key, (a, b) in list(spans.items()):
        if a > after:
            spans[key] = (a + delta, b + delta)


def _shift_positions(rm: Roadmap, after: int, delta: int, target) -> None:
    """Shift every line position ``rm`` records past ``after`` by
    ``delta`` — the bookkeeping that lets one parse serve a whole
    edit command (#312): an edit splices the working lines in
    place, and the positions the parse recorded for everything
    below the splice would otherwise point at the wrong lines.
    The edit's own target is skipped — its helper has already
    recorded its new spans — and only positions move: the model's
    field values stay the loaded snapshot, exactly as the
    re-parse-per-change loop they replace left them."""
    if not delta:
        return

    def mv(pos: int) -> int:
        return pos + delta if pos > after else pos

    for it in rm.items:
        if it is target:
            continue
        it.start, it.end = mv(it.start), mv(it.end)
        it.spans = {key: (mv(a), mv(b)) for key, (a, b) in it.spans.items()}
    for entry in rm.pillars + rm.milestones:
        if entry is target:
            continue
        entry.start, entry.end = mv(entry.start), mv(entry.end)
        entry.field_spans = {
            key: (mv(a), mv(b)) for key, (a, b) in entry.field_spans.items()
        }
    rm.section_lines = {key: mv(v) for key, v in rm.section_lines.items()}
    rm.top_lines = {key: mv(v) for key, v in rm.top_lines.items()}


def _set_field(lines: list[str], item: Item, key: str, value: str | None):
    """Set (or, with value None, remove) one field of ``item`` in place.

    Returns (changed, splice): ``splice`` is (after, delta) —
    every line position past ``after`` moved by ``delta`` — or
    None when nothing moved. The item's own spans and end are
    updated here; the caller shifts the rest of the model with
    _shift_positions, so one parse serves the whole command
    (#312)."""
    if key in item.spans:
        start, end = item.spans[key]
        if value is None:
            if start == item.start:
                raise _Refused(
                    f"item {item.id}: `{key}:` sits on the item's `- ` line; "
                    "move it onto its own line by hand before clearing it."
                )
            del lines[start:end + 1]
            delta = -(end - start + 1)
            _shift_spans(item.spans, end, delta)
            del item.spans[key]
            item.end += delta
            return True, (end, delta)
        new = _field_lines(key, value, dash=start == item.start)
        if lines[start:end + 1] == new:
            return False, None
        lines[start:end + 1] = new
        delta = len(new) - (end - start + 1)
        _shift_spans(item.spans, end, delta)
        item.spans[key] = (start, start + len(new) - 1)
        item.end += delta
        return True, (end, delta)
    if value is None:
        return False, None
    insert_at = item.end + 1
    for later in ITEM_KEYS[ITEM_KEYS.index(key) + 1:]:
        if later in item.spans:
            at = item.spans[later][0]
            insert_at = at if at != item.start else item.start + 1
            break
    new = _field_lines(key, value, dash=False)
    lines[insert_at:insert_at] = new
    _shift_spans(item.spans, insert_at - 1, len(new))
    item.spans[key] = (insert_at, insert_at + len(new) - 1)
    item.end += len(new)
    return True, (insert_at - 1, len(new))
