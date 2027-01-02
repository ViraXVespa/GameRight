"""The issue fields' write face (GR #3188; the route
GR #3186 proved, the standing GR #3187's readers judge):
a card's Priority field — and its Severity field, where
a filing carries a severity — set in the filing act
itself, through the fields' GraphQL face under its
feature header.

The acts stand over a transport: a callable taking
(query, variables) and answering the response's data,
raising on a refusal. Two transports stand in the
house — this module's default, the caller's gh access
(the seam both landed faces ride), and the ledger
home's own (``GhLedger.graphql``), which the filing
form composes over its token transport. The logic —
the definitions resolved by name at the act, the
create-or-update choice judged on the standing the
read carries — stands here once, over either.

A field's standing is read in the fragment form the
platform's union demands: selections ride the concrete
single-select value type, never the union itself (the
refusal GR #3204's cure carries). Absence is the unset
standing: no value node stands for an unset field, and
the empty string is its name on every face here.

The update act's input names the issue and the field's
new value alone — no value id stands in it (the input
proved against the platform's schema and on a live
specimen in this course; an assumed shape carrying the
standing value's id was refused at the first live
exercise).
"""
from __future__ import annotations

import json
import subprocess

#: The fields feature's header, on every call — the
#: one route to the fields' faces (GR #3186).
FEATURE_HEADER = "GraphQL-Features: issue_fields"


class FieldError(RuntimeError):
    """A field act refused, in plain words: what was
    attempted and what the platform answered. No
    credential stands in it, ever."""


def gh_graphql(query: str, variables: dict) -> dict:
    """The default transport: one GraphQL call through
    the caller's gh access, under the feature header.
    A refusal raises FieldError with gh's own words."""
    argv = ["gh", "api", "graphql", "-H", FEATURE_HEADER,
            "-f", f"query={query}"]
    for key, value in variables.items():
        argv += ["-F", f"{key}={value}"]
    proc = subprocess.run(argv, capture_output=True, text=True)
    if proc.returncode != 0:
        raise FieldError(
            "gh api graphql refused: "
            + (proc.stderr.strip().splitlines() or [""])[-1])
    payload = json.loads(proc.stdout)
    if payload.get("errors"):
        raise FieldError(
            "gh api graphql refused: "
            + str(payload["errors"][0].get("message", "")))
    return payload.get("data") or {}


_READ = """
query($owner: String!, $name: String!, $number: Int!) {
  user(login: $owner) {
    issueFields(first: 50) {
      nodes {
        ... on IssueFieldSingleSelect {
          id
          name
          options { id name }
        }
      }
    }
  }
  repository(owner: $owner, name: $name) {
    issue(number: $number) {
      id
      issueFieldValues(first: 20) {
        nodes {
          ... on IssueFieldSingleSelectValue {
            id
            name
            field { ... on IssueFieldSingleSelect { name } }
          }
        }
      }
    }
  }
}
"""

_CREATE = """
mutation($issue: ID!, $field: ID!, $option: ID!) {
  createIssueFieldValue(input: {
    issueId: $issue,
    issueField: { fieldId: $field, singleSelectOptionId: $option }
  }) {
    issueFieldValue {
      ... on IssueFieldSingleSelectValue { id }
    }
  }
}
"""

_UPDATE = """
mutation($issue: ID!, $field: ID!, $option: ID!) {
  updateIssueFieldValue(input: {
    issueId: $issue,
    issueField: { fieldId: $field, singleSelectOptionId: $option }
  }) {
    issueFieldValue {
      ... on IssueFieldSingleSelectValue { id }
    }
  }
}
"""


def _read(graphql, repo: str, number: int) -> dict:
    owner, _, name = repo.partition("/")
    if not owner or not name:
        raise FieldError(
            f"the repo {repo!r} names no OWNER/REPO — no "
            "field act stands against it")
    return graphql(_READ, {
        "owner": owner, "name": name, "number": int(number)})


def _standing_node(data: dict, field: str) -> dict | None:
    issue = (data.get("repository") or {}).get("issue") or {}
    values = (issue.get("issueFieldValues") or {}).get("nodes") or []
    for node in values:
        if (node.get("field") or {}).get("name") == field:
            return node
    return None


def field_standing(repo: str, number: int, field: str, *,
                   graphql=None) -> str:
    """A card's standing in one field, read at the
    asking: the standing value's name, or an empty
    string where the field stands unset — absence is
    the unset standing, on this face as on the layer's
    record (GR #3187)."""
    graphql = graphql or gh_graphql
    node = _standing_node(_read(graphql, repo, number), field)
    return str(node.get("name") or "") if node else ""


def set_field(repo: str, number: int, field: str, value: str, *,
              graphql=None) -> str:
    """Set a card's field to the named value, in the
    filing act: the field and its option resolved by
    name at the act from the account's definitions,
    the mutation the standing requires — a create
    where the field stands unset, an update where it
    stands at another value, no mutation where it
    already stands at the value. Returns the standing
    after the act (the value, read from the act's own
    ground). A field or value the account's definitions
    do not name refuses in plain words before any
    mutation stands."""
    graphql = graphql or gh_graphql
    data = _read(graphql, repo, number)
    definitions = (
        (data.get("user") or {}).get("issueFields") or {}
    ).get("nodes") or []
    field_id = option_id = None
    for node in definitions:
        if node.get("name") == field:
            field_id = node.get("id")
            for option in node.get("options") or []:
                if option.get("name") == value:
                    option_id = option.get("id")
    if not field_id or not option_id:
        raise FieldError(
            f"the account's field definitions name no "
            f"{field} field with a {value} option — the "
            "field was not set")
    issue = (data.get("repository") or {}).get("issue") or {}
    issue_id = issue.get("id")
    if not issue_id:
        raise FieldError(
            f"{repo}#{number} does not stand on the board "
            "— the field was not set")
    standing = _standing_node(data, field)
    if standing and standing.get("name") == value:
        return value
    if standing:
        graphql(_UPDATE, {
            "issue": issue_id, "field": field_id,
            "option": option_id})
    else:
        graphql(_CREATE, {
            "issue": issue_id, "field": field_id,
            "option": option_id})
    return value
