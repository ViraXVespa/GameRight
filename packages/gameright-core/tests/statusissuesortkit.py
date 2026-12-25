from gameright.core import definitions, mcp, statusrows
from gameright.core import statusissuesort as sort_mod


CODEMAP = """# Code map

| System | Live |
|---|---|
| Smoke | `tools/smoke.py`, `depthdriver/` |
| Catalog | `tools/catalog.py` |
| Bench | `tools/bench.py` |
"""


ROUTES = """doors:
  front:
    systems: [Smoke]
doorless_systems:
  - Bench
"""


CFG = {
    "default_desk": "pool",
    "desks": ["hq", "pool"],
    "template_rows": {"benchmark": "bench"},
}


def tables():
    return sort_mod.Tables(
        vocabulary=statusrows.parse_vocabulary(CODEMAP),
        owners=sort_mod.parse_owners(CODEMAP),
        doors={"front": ["Smoke"]},
        doorless={"Bench"},
    )


def record(number, body, labels=(), comments=()):
    return {
        "number": number,
        "state": "open",
        "title": f"issue {number}",
        "labels": list(labels),
        "body": body,
        "comments": [
            {"body": c, "user": {"login": "someone", "type": "User"}}
            for c in comments
        ],
    }


class FakeGh:
    """A mutating board double: acts land on the records
    the way GitHub's would, so a second pass reads the
    board the first left."""

    def __init__(self, issues, files=None):
        self.issues = {r["number"]: r for r in issues}
        self.files = files or {}
        self.posts = []
        self.adds = []
        self.removes = []

    def open_issues(self):
        return [self.issues[n] for n in sorted(self.issues)]

    def issue(self, number):
        return self.issues[number]

    def comment(self, number, body):
        self.posts.append((number, body))
        self.issues[number]["comments"].append(
            {"body": body, "user": {"login": "gameright[bot]", "type": "Bot"}}
        )

    def add_label(self, number, label):
        self.adds.append((number, label))
        labels = self.issues[number]["labels"]
        if label not in labels:
            labels.append(label)

    def remove_label(self, number, label):
        self.removes.append((number, label))
        labels = self.issues[number]["labels"]
        if label in labels:
            labels.remove(label)

    def contents(self, path):
        if path in self.files:
            return self.files[path], "read"
        return None, "absent"


def entry_of(rec):
    return statusrows.issue_entry(
        rec["number"], rec["body"] or "", rec["comments"],
        rec["labels"], {"smoke", "catalog", "bench"},
    )
