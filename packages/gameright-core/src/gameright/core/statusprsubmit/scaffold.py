"""The pr-submit scaffold: the entry's name, its scaffolded
text, and the completion test — pure derivations, no git, no
files (issue #3035).

The name is the versionless working name every mode's entry
in flight carries (``next-<slug>.md``): the derived version
is the machinery's to compute, never a copy an author makes
by hand (issues #655, #2128). The slug comes from the branch:
the house's course branches name their issue and their work
(``seat/3035-pr-submit``, ``build/3026-assignment-notation``),
and the slug is the work's words with the issue behind them —
the standing pool's own shape (``assignment-notation-3026``).

The scaffold writes the three headers the entry parser
requires, each carrying a placeholder value, and a summary
placeholder line. The words are the author's; the file, the
name, the headers and the placement are the tool's. An entry
stands uncompleted while any placeholder stands in it — the
completion test is a scan for the scaffold's own tokens,
named site by site — or while the parser refuses it.
"""
from __future__ import annotations
import re


#: The scaffold's unfilled sites: the placeholder token each
#: site carries, beside the site's name. The placeholder
#: values stand outside every header's legal set, so the
#: changelog family's own check also judges a scaffolded,
#: uncompleted entry red — the two reads agree by construction.
PLACEHOLDERS = (
    ("<major|minor|patch>", "bump"),
    ("<yes|no>", "ship"),
    ("<added|changed|deprecated|removed|fixed|security>", "kind"),
    ("<summary:", "summary"),
)


_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_DIGITS_RE = re.compile(r"\d+")
_DASHES_RE = re.compile(r"-+")


def branch_facts(branch: str) -> tuple[int | None, str]:
    """The (issue, words) a branch name carries: the first
    run of digits in its last path segment is the issue; the
    segment with that run removed, dashes collapsed, is the
    work's words. A branch naming no number carries no issue."""
    segment = branch.rsplit("/", 1)[-1]
    match = _DIGITS_RE.search(segment)
    if match is None:
        return None, _DASHES_RE.sub("-", segment).strip("-")
    words = _DASHES_RE.sub(
        "-", segment[: match.start()] + "-" + segment[match.end() :]
    ).strip("-")
    return int(match.group()), words


def slug_for(branch: str, override: str = "") -> tuple[str | None, int | None]:
    """The entry's slug for a branch, and the branch's issue.

    An explicit ``--slug`` names the slug outright (the issue
    still comes from the branch, for the PR's title and
    closing line). Without one, the slug is the branch's
    words with its issue behind them; a branch carrying no
    issue names no slug — the caller refuses, naming --slug
    as the remedy. A slug outside the working name's shape
    (lowercase words and digits, dash-joined) names none."""
    issue, words = branch_facts(branch)
    slug = override.strip() if override.strip() else (
        f"{words}-{issue}" if issue is not None and words else None
    )
    if slug is None or not _SLUG_RE.match(slug):
        return None, issue
    return slug, issue


def scaffold_text(issue: int | None) -> str:
    """The scaffolded entry's whole text: the required
    headers, each at its placeholder, a blank line, and the
    summary placeholder naming what the author writes."""
    answers = f" (issue #{issue})" if issue is not None else ""
    return (
        "bump: <major|minor|patch>\n"
        "ship: <yes|no>\n"
        "kind: <added|changed|deprecated|removed|fixed|security>\n"
        "\n"
        f"<summary: the change in plain words — what changed, "
        f"and the record it answers{answers}.>\n"
    )


def uncompleted_sites(text: str) -> list[str]:
    """The scaffold sites still standing in an entry's text,
    in header order. Empty when the author has replaced every
    placeholder the scaffold wrote."""
    return [site for token, site in PLACEHOLDERS if token in text]


_REMOTE_RES = (
    re.compile(r"^(?:https?|ssh)://(?:[^@/]+@)?[^/]+/([^/]+)/([^/]+?)(?:\.git)?$"),
    re.compile(r"^[^@/:]+@[^/:]+:([^/]+)/([^/]+?)(?:\.git)?$"),
)


def repo_from_remote(url: str) -> str | None:
    """The OWNER/REPO a git remote URL names, in the shapes
    the house's remotes stand in (https, ssh, and the scp
    form); None where the URL names none."""
    url = url.strip()
    for pattern in _REMOTE_RES:
        match = pattern.match(url)
        if match:
            return f"{match.group(1)}/{match.group(2)}"
    return None
