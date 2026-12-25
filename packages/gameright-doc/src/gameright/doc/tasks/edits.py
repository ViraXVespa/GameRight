from __future__ import annotations
import re
from pathlib import Path
from .. import docio
from .model import _Refused, parse_head


def set_head(root: Path, path: Path, key: str, value: str) -> bool:
    """Replace one header line `key: ...`; True when the file changed."""
    before = docio.read_text(path)
    lines = before.text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("## "):
            break
        if re.match(re.escape(key) + r":\s*", line):
            new = f"{key}: {value}"
            if new == line:
                return False
            lines[i] = new
            docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
            return True
    return False


def ensure_head(root: Path, path: Path, key: str, value: str) -> bool:
    """Add header line `key: value` after `id:` when the file has none."""
    if parse_head(docio.read_text(path).text).get(key):
        return False
    before = docio.read_text(path)
    lines = before.text.split("\n")
    at = next((i + 1 for i, line in enumerate(lines) if line.startswith("id:")), 1)
    lines.insert(at, f"{key}: {value}")
    docio.write_text(path, "\n".join(lines), eol=before.eol, bom=before.bom)
    return True


def set_section(root: Path, path: Path, title: str, body: str) -> bool:
    """Replace the body of `## title` (added at the end when missing)."""
    before = docio.read_text(path)
    lines = before.text.rstrip("\n").split("\n")
    start = next((i for i, ln in enumerate(lines) if ln.strip() == f"## {title}"), -1)
    new_body = body.strip("\n").split("\n")
    if start < 0:
        out = lines + ["", f"## {title}"] + new_body
    else:
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        tail = [""] + lines[end:] if end < len(lines) else []
        out = lines[: start + 1] + new_body + tail
    new = "\n".join(out) + "\n"
    if new == before.text:
        return False
    docio.write_text(path, new, eol=before.eol, bom=before.bom)
    return True


def skeleton(tid: str, owner: str, title: str, done_when: str, resume: str, needs: list[str], body: str) -> str:
    lines = [
        f"# {title}",
        "",
        f"id: {tid}",
        f"owner: {owner}",
        f"status: {'blocked' if needs else 'open'}",
        f"done-when: {done_when}",
    ]
    if needs:
        lines.append("needs: " + ", ".join(needs))
    body_text = (body.strip() or "## Notes\nnone yet").rstrip()
    if resume:
        body_text += f"\n\n## Next Steps (User Only)\n{resume}"
    return "\n".join(lines + ["", body_text, ""])


def _add_bullet(text: str, bullet: str) -> str:
    """The bullet after the entry's last `- ` line (before `Summary:`), else at the end."""
    lines = text.rstrip("\n").split("\n") if text.strip() else []
    if lines and lines[0].startswith("## ") and (len(lines) == 1 or lines[1] != ""):
        lines.insert(1, "")
    last = max((i for i, ln in enumerate(lines) if ln.startswith("- ")), default=-1)
    if last < 0:
        last = next((i - 1 for i, ln in enumerate(lines) if ln.startswith("Summary:")), len(lines) - 1)
    return "\n".join(lines[: last + 1] + [bullet] + lines[last + 1:]) + "\n"


def _body_arg(opts: dict, root: Path) -> str:
    body_file = opts.get("body_file")
    if body_file:
        cand = Path(str(body_file))
        path = cand if cand.is_absolute() else root / cand
        if not path.is_file():
            path = cand
        if not path.is_file():
            raise _Refused(f"--body-file {body_file} is not a file.")
        try:
            return docio.read_text(path).text
        except (OSError, UnicodeDecodeError):
            raise _Refused(f"--body-file {body_file} is not readable UTF-8 text.") from None
    body = str(opts.get("body") or "")
    if "\\n" in body and "\n" not in body:
        return body.replace("\\n", "\n")
    return body
