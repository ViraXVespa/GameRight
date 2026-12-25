from __future__ import annotations
import re


def _glob_class(pat: str, i: int) -> tuple[str, int]:
    """The [...] character class starting at pat[i] == "[": returns
    (regex fragment, index just past the class). "!" right after
    the bracket negates (fnmatch's rule; a leading "^" is a literal
    member, escaped so the regex does not read it as negation),
    and a "]" in first place is a member, not the close. A "["
    that never closes is a literal "[" — the glob the author
    wrote, read the way fnmatch reads it."""
    j = i + 1
    negate = j < len(pat) and pat[j] == "!"
    if negate:
        j += 1
    body_start = j
    if j < len(pat) and pat[j] == "]":
        j += 1
    while j < len(pat) and pat[j] != "]":
        j += 1
    if j >= len(pat):
        return re.escape("["), i + 1
    body = pat[body_start:j].replace("\\", "\\\\")
    if negate:
        return "[^" + body + "]", j + 1
    if body.startswith(("^", "[")):
        body = "\\" + body
    return "[" + body + "]", j + 1


def _glob_braces(pat: str, i: int) -> tuple[list[str] | None, int]:
    """The {a,b,...} group starting at pat[i] == "{": returns
    (alternatives, index just past "}"), or (None, i) when the
    group never closes — the brace is then a literal. Alternatives
    split on commas outside nested groups and character classes,
    whose commas and braces are members, not structure."""
    alts: list[str] = []
    depth = 0
    start = i + 1
    j = i
    while j < len(pat):
        c = pat[j]
        if c == "[":
            j += 1
            if j < len(pat) and pat[j] == "!":
                j += 1
            if j < len(pat) and pat[j] == "]":
                j += 1
            while j < len(pat) and pat[j] != "]":
                j += 1
            if j >= len(pat):
                return None, i
            j += 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                alts.append(pat[start:j])
                return alts, j + 1
        elif c == "," and depth == 1:
            alts.append(pat[start:j])
            start = j + 1
        j += 1
    return None, i


def _glob_body(pat: str) -> str:
    out, i = "", 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pat[i] == "*":
            out += "[^/]*"
            i += 1
        elif pat[i] == "?":
            out += "[^/]"
            i += 1
        elif pat[i] == "[":
            frag, i = _glob_class(pat, i)
            out += frag
        elif pat[i] == "{":
            alts, nxt = _glob_braces(pat, i)
            if alts is None:
                out += re.escape("{")
                i += 1
            else:
                out += "(?:" + "|".join(_glob_body(a) for a in alts) + ")"
                i = nxt
        else:
            out += re.escape(pat[i])
            i += 1
    return out


def _glob_re(pat: str) -> re.Pattern:
    """A states.json glob as a regex over repo-relative paths.
    "*" and "?" keep their path meaning (never crossing "/") and
    "**/" spans directories; "[...]" classes and "{a,b}"
    alternation translate too. The old translator escaped both
    literally, so a states source naming scenes/[abc]*.gd or
    *.{gd,tscn} silently matched no file at all and the --changed
    gaps pass examined none of its states (the GR-04 sweep)."""
    return re.compile("^" + _glob_body(pat) + "$")
