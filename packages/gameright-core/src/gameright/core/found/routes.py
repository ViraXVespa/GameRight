from __future__ import annotations
from collections.abc import Callable, Iterable
from pathlib import Path
from ..doclayout import tree_path
from .roots import _clip
from .routesread import _content_line


# --------------------------------------------------------------------------
# routes.yaml — the subset parser the route cards need
# --------------------------------------------------------------------------


# The escape sequences YAML defines for a double-quoted
# scalar (YAML 1.2 §5.7): the single-letter forms, beside
# the \x## / \u#### / \U######## code-point forms the
# decoder handles inline. A double-quoted scalar's text
# is its escapes decoded — a reader that strips only the
# outer quotes hands its consumers a string the author
# never wrote (issue #925: a prove case's run: declared
# with \" escapes reached the executor carrying literal
# backslashes, and the shell grammar mangled the argv).
_DOUBLE_QUOTED_ESCAPES = {
    "0": "\0",
    "a": "\a",
    "b": "\b",
    "t": "\t",
    "\t": "\t",
    "n": "\n",
    "v": "\v",
    "f": "\f",
    "r": "\r",
    "e": "\x1b",
    '"': '"',
    "/": "/",
    "\\": "\\",
    " ": " ",
    "N": "\x85",
    "_": "\xa0",
    "L": "\u2028",
    "P": "\u2029",
}


def _double_quoted_text(inner: str) -> str:
    """A double-quoted scalar's inner text with its YAML
    escape sequences decoded. An escape the table does
    not name, or a code-point form whose digits are not
    hex, keeps its literal characters — the subset reader
    is lenient where YAML would refuse, and the text it
    returns is still the text that stands in the file,
    never a silent invention."""
    out: list[str] = []
    i = 0
    while i < len(inner):
        ch = inner[i]
        if ch != "\\" or i + 1 >= len(inner):
            out.append(ch)
            i += 1
            continue
        nxt = inner[i + 1]
        if nxt in ("x", "u", "U"):
            width = {"x": 2, "u": 4, "U": 8}[nxt]
            digits = inner[i + 2 : i + 2 + width]
            try:
                out.append(chr(int(digits, 16)))
            except ValueError:
                out.append(ch)
                i += 1
                continue
            i += 2 + width
            continue
        if nxt in _DOUBLE_QUOTED_ESCAPES:
            out.append(_DOUBLE_QUOTED_ESCAPES[nxt])
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _without_trailing_comment(text: str) -> str:
    """Drop a trailing `` #`` comment outside quotes (issue #1254).

    A ``#`` inside quotes stays, and so does a ``#`` with no space
    before it. The release marker stays on the source line as well."""
    quote = ""
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if quote == "'":
            if ch == "'" and i + 1 < n and text[i + 1] == "'":
                i += 2
                continue
            if ch == "'":
                quote = ""
        elif quote == '"':
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif i and ch == "#" and text[i - 1] == " ":
            return text[:i].rstrip()
        i += 1
    return text


def _yaml_scalar(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        inner = raw[1:-1]
        return _double_quoted_text(inner) if raw[0] == '"' else inner
    return raw


def parse_routes(text: str) -> dict:
    """Parse the routes.yaml subset the cards need: nested string maps.

    routes.yaml is written in a regular block style (two-space indents,
    scalar values, ``{}`` / ``[]`` for empties, no anchors), so a small
    indentation parser covers it without a YAML dependency. Inline maps
    like ``{a: 1}`` are kept as their literal text — the cards never
    need their insides. List shapes (flow ``[a, b]`` and block ``- a``)
    parse to real lists, never to their literal text: a consumer that
    needs a mapping (see routes_jobs) can then see the shape and refuse
    it plainly, instead of iterating a string per character or dropping
    the entries in silence.
    """
    root_node: dict = {}
    # Stack entries are [indent, node, parent, key]: parent/key name the
    # slot node lives in, so a block list item can find its owner.
    stack: list[list] = [[-1, root_node, None, None]]
    for raw in text.splitlines():
        content = _content_line(raw)
        if content is None:
            continue
        stripped, indent = content
        stripped = _without_trailing_comment(stripped)
        if stripped == "-" or stripped.startswith("- "):
            item = _yaml_scalar(stripped[1:])
            for entry in reversed(stack):
                if entry[0] >= indent or entry[2] is None:
                    continue
                node, parent, key = entry[1], entry[2], entry[3]
                if isinstance(node, dict) and not node:
                    node = parent[key] = []
                    entry[1] = node
                if isinstance(node, list):
                    node.append(item)
                break
            continue
        key, sep, value = stripped.partition(":")
        if not sep:
            continue
        key = _yaml_scalar(key)
        value = value.strip()
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if not isinstance(parent, dict):
            continue  # a key cannot hang on a list; mixed shapes keep the list
        if value in ("", "|", ">"):
            child: dict = {}
            parent[key] = child
            stack.append([indent, child, parent, key])
        elif value == "{}":
            parent[key] = {}
        elif value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            parent[key] = [_yaml_scalar(part) for part in inner.split(",")] if inner else []
        else:
            parent[key] = _yaml_scalar(value)
    return root_node


def _subset_holds_entries(text: str) -> bool:
    """Whether subset text holds any entry at all — a line
    that is neither blank nor a comment. The scan refuses an
    entries-less file as empty; a reader whose declarations
    also stand elsewhere (the fragment forms, GR #2474)
    asks this first, so the empty species of the refusal is
    answered by what stands elsewhere while every other
    species — a list's shape, an unusable line — stands."""
    return any(
        line.strip() and not line.lstrip().startswith("#")
        for line in text.splitlines()
    )


def _subset_scan_problem(
    text: str, noun: str, clip: Callable[[str], str], remedy: str = ""
) -> str:
    """The first line of subset text the parser cannot use, or ''.

    routes.yaml and prove_rules.yaml share this scan, so the two
    readers cannot drift. parse_routes skips lines it cannot use;
    this scan names that line. A ``|`` / ``>`` block's interior is
    literal and is skipped. ``noun`` names the file's kind, ``clip``
    shortens a line, and ``remedy`` appends to the no-'key:'-shape
    refusal when a reader passes one."""
    content = 0
    keys = 0
    block_indent: int | None = None
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if block_indent is not None:
            if indent > block_indent:
                continue
            block_indent = None
        stripped = _without_trailing_comment(raw.strip())
        if not stripped or stripped.startswith("#"):
            continue
        content += 1
        if stripped == "-" or stripped.startswith("- "):
            continue
        keys += 1
        _key, sep, value = stripped.partition(":")
        if not sep:
            problem = (
                f"line {number} is not a {noun} entry: "
                f"{clip(stripped)!r} has no 'key:' shape"
            )
            if remedy:
                problem += f"; {remedy}"
            return problem
        value = value.strip()
        if value in ("|", ">"):
            block_indent = indent
        elif value.startswith("[") and not value.endswith("]"):
            return f"line {number} opens a '[' list it never closes: {clip(stripped)!r}"
        elif value.startswith("{") and value != "{}" and not value.endswith("}"):
            return f"line {number} opens a '{{' map it never closes: {clip(stripped)!r}"
    if not content:
        return f"the file holds no {noun} entries (it is empty, or comments only)"
    if not keys:
        return f"the file holds no 'key:' entries (it is a list, not a {noun} mapping)"
    return ""


def _routes_problem(text: str) -> str:
    """The first line of routes text the subset parser cannot use, or ''.

    The shared subset scan (``_subset_scan_problem``) under routes'
    own noun and clipping."""
    return _subset_scan_problem(text, "routes", lambda line: _clip(line, 80))


def read_routes(path: Path) -> tuple[dict | None, str]:
    """(data, problem) for a routes.yaml file.

    data is the parsed routes mapping when the file read and parsed
    cleanly; otherwise data is None and problem names why, in plain
    words, so a consumer reports the unreadable file itself instead
    of an empty map. Callers handle the absent file themselves (that
    case is an honest "not carried", not a problem).

    The doors compose at this read (GR #2474): when a ``routes.d``
    folder stands beside the file, each ``<door>.yaml`` fragment in
    it declares one door (compose_door_fragments), and the composed
    mapping carries the fragments' doors beside the file's own. A
    tree with no fragment folder reads exactly as it read before."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"design/routes.yaml cannot be read: {exc.strerror or exc}"
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "design/routes.yaml is not readable UTF-8 text"
    problem = _routes_problem(text)
    if problem:
        return None, f"design/routes.yaml is not readable routes: {problem}"
    data = parse_routes(text)
    fragment_dir = path.parent / ROUTES_FRAGMENT_DIR
    if fragment_dir.is_dir():
        fragments = []
        for fragment in sorted(fragment_dir.glob("*.yaml")):
            try:
                fragment_text = fragment.read_bytes().decode("utf-8-sig")
            except (OSError, UnicodeDecodeError) as exc:
                return None, (
                    f"design/routes.d/{fragment.name} cannot be read: "
                    f"{exc.strerror or exc}"
                    if isinstance(exc, OSError)
                    else f"design/routes.d/{fragment.name} is not readable UTF-8 text"
                )
            fragments.append((fragment.stem, fragment_text))
        data, problem = compose_door_fragments(data, fragments)
        if problem:
            return None, problem
    return data, ""


#: The fragment folder's name (GR #2474): a tree's doors stand as
#: per-door fragments — one file per door, carrying that door's
#: spec alone — in a folder of this name beside routes.yaml:
#: ``design/routes.d/<door>.yaml``. A door is born as one new
#: fragment file, touching no other door's file.
ROUTES_FRAGMENT_DIR = "routes.d"


def compose_door_fragments(
    data: dict, fragments: Iterable[tuple[str, str]]
) -> tuple[dict, str]:
    """(data, problem) with the per-door fragments composed in.

    ``fragments`` is (door name, fragment text) pairs — from the
    routes.d folder beside a routes.yaml (read_routes), from a
    repo's standing documents, or from a GitHub read; the
    composition is the same at every transport. Each fragment's
    text is one door's spec (file / read_when / systems / jobs)
    in the routes subset, parsed by the same parser; the doors
    compose into data's ``doors`` mapping in the order the
    fragments are given (read_routes gives door-name order).
    A fragment the subset scan cannot use, a fragment carrying
    no spec or carrying a ``doors`` block of its own, and a door
    declared both in the file and in a fragment (or by two
    fragments) are each refused with a plain-words problem —
    a door stands in exactly one place, and a composition that
    guessed would hand its consumers a map the tree never
    declared."""
    doors = data.get("doors")
    if doors is None:
        doors = {}
    if not isinstance(doors, dict):
        return data, (
            "design/routes.yaml declares 'doors' as "
            f"{doors!r}, not a mapping of door names to their "
            "specs — the fragments have no mapping to compose into"
        )
    composed = dict(doors)
    for name, text in fragments:
        where = f"design/routes.d/{name}.yaml"
        problem = _subset_scan_problem(
            text, "routes", lambda line: _clip(line, 80)
        )
        if problem:
            return data, f"{where} is not readable routes: {problem}"
        spec = parse_routes(text)
        if not spec:
            return data, (
                f"{where} declares no door spec — a fragment "
                "carries one door's spec (file / read_when / "
                "systems / jobs) as its top level"
            )
        if "doors" in spec:
            return data, (
                f"{where} declares a 'doors' block — a fragment "
                "carries one door's spec as its top level, not "
                "the doors mapping"
            )
        if name in composed:
            return data, (
                f"{where} declares door {name!r}, which already "
                "stands declared — a door stands in exactly one "
                "place: in design/routes.yaml, or in its own "
                "fragment"
            )
        composed[name] = spec
    out = dict(data)
    out["doors"] = composed
    return out, ""
