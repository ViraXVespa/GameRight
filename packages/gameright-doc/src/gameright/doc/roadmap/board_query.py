from __future__ import annotations
import json
from .model import Roadmap
from .board_read import _group_label_prefix


# ---------------------------------------------------------------------------
# the composed board read (issue #1717): the whole gather the
# derivation stands on — the group spans, every cited issue's
# record and evidence, and the closing-PR map for the cited
# set — composed as ONE scoped GraphQL request, in the form
# the status packet's citation-states read (#1228's line of
# work) already stands in: aliased fields over a named set,
# one round trip, the answer stating its own span. The
# standing many-request read above remains the form the
# scoped read falls back to when the board outgrows the
# scope — a span that reports a next page anywhere in the
# answer — or when the scoped request does not answer: the
# fallback is the standing read's own, never a second
# assembly, and the derivation's line names which form
# served. The scoped map's one asymmetry with the standing
# read's stands in the open: the standing closing-PR read
# is windowed at the newest 1000 merged PRs, while the
# scoped read asks each cited issue for its own closers and
# so is complete for the cited set; on a board inside the
# window the two agree exactly (measured on the live board
# at this build: every cited issue's winning PR and file
# list, identical). The winner rule is the standing map's
# own construction read backwards: `gh pr list` answers
# newest-first and the map's later writes win, so an issue's
# standing closer is its OLDEST merged closing PR — the
# scoped read picks the same winner from the issue's own
# closers by (createdAt, number).
# ---------------------------------------------------------------------------


_COMPOSED_GROUP_PAGE = 100


_COMPOSED_LABEL_PAGE = 100


_COMPOSED_COMMENT_PAGE = 100


_COMPOSED_CLOSER_PAGE = 10


_COMPOSED_FILE_PAGE = 100


def _graphql_string(text: str) -> str:
    """One GraphQL string literal for `text`: JSON's quoting
    is GraphQL's for the escapes both share, so the literal
    is json's encoding of the string."""
    return json.dumps(text)


def _graphql_board_query(
    rm: Roadmap, cited: list[int], repo: str = ""
) -> str:
    """The one scoped request's text: a span per declared
    group (its labelled issues, one page), and a node per
    cited issue carrying its record, its body and comments
    (the row evidence's read) and its closing PRs with their
    files (the closing map's read, scoped to the cited set).
    Every connection carries its pageInfo, so an answer that
    outgrew the scope says so in its own form."""
    prefix = _group_label_prefix(rm)
    parts: list[str] = []
    for idx, g in enumerate(rm.groups()):
        label = _graphql_string(f"{prefix}{g.id}")
        parts.append(
            f"g{idx}: issues(first: {_COMPOSED_GROUP_PAGE}, "
            f"labels: [{label}], states: [OPEN, CLOSED]) {{ "
            "pageInfo { hasNextPage } "
            "nodes { number state title "
            f"labels(first: {_COMPOSED_LABEL_PAGE}) {{ "
            "pageInfo { hasNextPage } nodes { name } } "
            "milestone { title } } }"
        )
    for num in cited:
        parts.append(
            f"i{num}: issue(number: {num}) {{ "
            "number state title "
            f"labels(first: {_COMPOSED_LABEL_PAGE}) {{ "
            "pageInfo { hasNextPage } nodes { name } } "
            "milestone { title } body "
            f"comments(first: {_COMPOSED_COMMENT_PAGE}) {{ "
            "pageInfo { hasNextPage } nodes { body } } "
            f"closedByPullRequestsReferences(first: {_COMPOSED_CLOSER_PAGE}) {{ "
            "pageInfo { hasNextPage } "
            "nodes { number state createdAt "
            f"files(first: {_COMPOSED_FILE_PAGE}) {{ "
            "pageInfo { hasNextPage } nodes { path } } } } }"
        )
    owner, _, name = repo.partition("/")
    return (
        "query { repository(owner: "
        + _graphql_string(owner)
        + ", name: "
        + _graphql_string(name)
        + ") { "
        + " ".join(parts)
        + " } }"
    )


def _graphql_record(node: object) -> tuple[int, dict] | None:
    """One GraphQL issue node → the board record every read
    in this module carries ({state, labels, title,
    milestone}), the `_issue_record` shape read off the
    GraphQL form of the same fields."""
    if not isinstance(node, dict):
        return None
    number = node.get("number")
    if not isinstance(number, int):
        return None
    labels: set[str] = set()
    conn = node.get("labels")
    if isinstance(conn, dict):
        for lab in conn.get("nodes") or []:
            if isinstance(lab, dict) and isinstance(lab.get("name"), str):
                labels.add(lab["name"])
    milestone = node.get("milestone")
    return number, {
        "state": str(node.get("state") or ""),
        "labels": labels,
        "title": str(node.get("title") or ""),
        "milestone": (
            str(milestone.get("title") or "")
            if isinstance(milestone, dict) else ""
        ),
    }


def _connection_overflow(conn: object) -> bool:
    """Whether a GraphQL connection in the scoped answer
    reports a next page — the board outgrew the scope at
    that span, stated in the answer's own form."""
    if not isinstance(conn, dict):
        return True
    page = conn.get("pageInfo")
    if not isinstance(page, dict):
        return True
    return bool(page.get("hasNextPage"))
