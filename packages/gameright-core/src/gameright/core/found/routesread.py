from __future__ import annotations


def _content_line(raw: str) -> tuple[str, int] | None:
    """(stripped, indent) for one content line of subset-YAML text.

    None for a blank or comment line — the lines every subset
    reader skips. indent counts leading spaces. The one home for
    this classification: the routes parser, the roadmap parser
    and its summary mirror all read the same subset, so what
    counts as content is decided here, once."""
    stripped = raw.strip()
    if not stripped or stripped.startswith("#"):
        return None
    return stripped, len(raw) - len(raw.lstrip(" "))


def _folded_block(lines: list[str], i: int, indent: int) -> tuple[str, int]:
    """(text, next line) for a folded block (``>`` / ``>-``) whose
    header line is ``i``: the following lines that are blank or
    indented past ``indent`` fold to one string with single
    spaces, the way YAML folds prose. Shared by the roadmap
    parser and the status packet's summary mirror, which read
    the same folded shape."""
    parts: list[str] = []
    j = i + 1
    last = i
    while j < len(lines):
        line = lines[j]
        if not line.strip():
            j += 1
            continue
        if len(line) - len(line.lstrip(" ")) <= indent:
            break
        parts.append(line.strip())
        last = j
        j += 1
    return " ".join(parts), last + 1


def routes_jobs(spec: object) -> tuple[dict, str]:
    """A door spec's jobs mapping, plus a problem line ('' when fine).

    The canonical jobs shape is a mapping of job name to doc. A list
    (flow ``[a, b]`` or block ``- a``) or a bare scalar is not: counted
    as a mapping it either iterates per character or vanishes, and its
    docs escape every routed-doc check — so consumers refuse the shape
    plainly instead. An empty list is the sanctioned empty (``[]``),
    read as no jobs.
    """
    if not isinstance(spec, dict) or "jobs" not in spec:
        return {}, ""
    jobs = spec["jobs"]
    if isinstance(jobs, dict):
        return jobs, ""
    if isinstance(jobs, list) and not jobs:
        return {}, ""
    return {}, '"jobs" must be a mapping of job name to doc, not a list or a single value'
