from __future__ import annotations
from .constants import GROUP_KEYS, _Refused
from .model import Roadmap
from .edits_fields import _field_lines, _scalar_text, _shift_spans
from .validate import _valid_date


def _insert_at(rm: Roadmap, entries: list, section: str) -> int | None:
    """The line a section's new entry goes at: just past the
    section's last entry, else just past its header line, else
    None (the section does not exist yet)."""
    if entries:
        return entries[-1].end + 1
    if section in rm.section_lines:
        return rm.section_lines[section] + 1
    return None


def _set_group_field(
    lines: list[str], entry, kind: str, key: str, value: str | None
):
    """Set (or, with value None, clear) one nested field of a group
    entry, in place. A nested entry's field lines are rewritten or
    removed; a missing field is inserted in canonical field order;
    a scalar entry converts to the nested shape, its title carried
    over verbatim.

    Returns (changed, splice) on the same terms as _set_field:
    the entry's own spans and end are updated here — including
    `nested` and the field-span map when a scalar entry converts —
    and the caller shifts the rest of the model (#312)."""
    text = "true" if key == "stretch" else _scalar_text(value or "")
    if key in entry.field_spans:
        start, end = entry.field_spans[key]
        if value is None:
            del lines[start:end + 1]
            delta = -(end - start + 1)
            _shift_spans(entry.field_spans, end, delta)
            del entry.field_spans[key]
            entry.end += delta
            return True, (end, delta)
        new = [f"    {key}: {text}"]
        if lines[start:end + 1] == new:
            return False, None
        lines[start:end + 1] = new
        delta = 1 - (end - start + 1)
        _shift_spans(entry.field_spans, end, delta)
        entry.field_spans[key] = (start, start)
        entry.end += delta
        return True, (end, delta)
    if value is None:
        return False, None
    if entry.nested:
        keys = GROUP_KEYS[kind]
        at = entry.end + 1
        for later in keys[keys.index(key) + 1:]:
            if later in entry.field_spans:
                at = entry.field_spans[later][0]
                break
        lines[at:at] = [f"    {key}: {text}"]
        _shift_spans(entry.field_spans, at - 1, 1)
        entry.field_spans[key] = (at, at)
        entry.end += 1
        return True, (at - 1, 1)
    block = [
        f"  {entry.id}:",
        f"    title: {_scalar_text(entry.title)}",
        f"    {key}: {text}",
    ]
    start, end = entry.start, entry.end
    lines[start:end + 1] = block
    delta = len(block) - (end - start + 1)
    entry.field_spans = {
        "title": (start + 1, start + 1), key: (start + 2, start + 2)
    }
    entry.end = start + len(block) - 1
    entry.nested = True
    return True, (end, delta)


def _group_block(eid: str, title: str, extras: dict[str, str]) -> list[str]:
    """A new group entry: the scalar line, or the nested block when
    the group carries extras (`stretch:` / `by:`)."""
    if not extras:
        return [f"  {eid}: {_scalar_text(title)}"]
    block = [f"  {eid}:", f"    title: {_scalar_text(title)}"]
    for key in ("stretch", "by"):
        if key in extras:
            text = "true" if key == "stretch" else _scalar_text(extras[key])
            block.append(f"    {key}: {text}")
    return block


def _stretch_opt(raw: object) -> str | None:
    """A --stretch value, canonical: None when not given, "true" to
    set the field, "" to clear it (only `true` is ever stored)."""
    if raw is None:
        return None
    value = str(raw)
    if value == "":
        return ""
    if value.strip().lower() == "true":
        return "true"
    if value.strip().lower() == "false":
        return ""
    raise _Refused(f"--stretch is {value!r}; true or false is expected.")


def _by_opt(raw: object) -> str | None:
    """A --by value, canonical: None when not given, "" to clear."""
    if raw is None:
        return None
    value = str(raw)
    if value == "":
        return ""
    if not _valid_date(value):
        raise _Refused(
            f"--by is {value!r}; a date as YYYY-MM-DD is expected."
        )
    return value


def _append_section(lines: list[str], header: str, block: list[str]) -> None:
    if lines and lines[-1] != "":
        lines.append("")
    lines += [header] + block


def _item_block(
    iid: str, title: str, mid: str, pid: str, issue: str, needs: str,
    group: str, stretch: str, want: str, manual: str = "",
    ahead: str = "",
) -> list[str]:
    block = [
        f"  - id: {_scalar_text(iid)}",
        f"    title: {_scalar_text(title)}",
    ]
    if mid:
        block.append(f"    milestone: {_scalar_text(mid)}")
    if pid:
        block.append(f"    pillar: {_scalar_text(pid)}")
    if issue:
        block.append(f"    issue: {_scalar_text(issue)}")
    if manual:
        block += _field_lines("manual", manual, dash=False)
    if ahead:
        block += _field_lines("ahead", ahead, dash=False)
    block.append("    status: planned")
    if needs:
        block.append(f"    needs: {_scalar_text(needs)}")
    if group:
        block.append(f"    group: {_scalar_text(group)}")
    if stretch:
        block.append("    stretch: true")
    if want:
        block += _field_lines("want", want, dash=False)
    return block
