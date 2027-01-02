from __future__ import annotations
import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request


# ---------------------------------------------------------------------------
# the ledger home (issue #2994, on the SQL Design desk's
# verdict at GR #2992's Step 6d gate): the status sweeps'
# one GitHub access home, standing beside the gh seam
# (found/gh.py) — not an extension of it. The seam's
# contract is reads over the gh CLI, None on failure,
# callers degrade; this home's contract is the opposite
# shape: direct REST with token auth, write acts, and
# raise-on-failure, classified, never swallowed. Two
# homes, two contracts, each scoped on its own record.
#
# The token's keeping: this module is the one place
# that reads it — from the environment the deployment
# declares (GITHUB_TOKEN, else GH_TOKEN), at the home's
# construction, never per call and never per sweep. The
# token appears in no output, error face, specimen, or
# record the home produces; a failure classifies the
# access (the act attempted, what GitHub answered)
# without carrying the credential. An absent token is
# the classified no-token error, raised at construction,
# from which each sweep's prepare renders its own
# standing refusal.
#
# The boundary: transport, pagination, and response
# normalization live here, once. The records carry the
# union the sweeps need, in the field names their
# standing reads judge. Ledger semantics — what a
# claims row, an issue ordering, a PR record *is* —
# stay in the sweeps, which compose their ledgers from
# the home's normalized answers. The surface is the
# named operations the sweeps perform, not a general
# REST passthrough; a new operation joins by this
# module's own record, named, when a sweep's work
# needs it.
# ---------------------------------------------------------------------------


class GhLedgerError(RuntimeError):
    """The home's classified raise: what was attempted
    (method, path) and what GitHub answered (status),
    its message in the standing form the sweeps'
    commands already render — ``GitHub {method} {path}
    failed: HTTP {status} {body}`` — so the sweeps'
    failure faces derive from it unchanged. A failure
    below HTTP (a transport error) is not reclassified:
    it propagates as it does today. The no-token error
    carries no method, path, or status — no act was
    attempted."""

    def __init__(self, message: str, method: str | None = None,
                 path: str | None = None, status: int | None = None):
        super().__init__(message)
        self.method, self.path, self.status = method, path, status


class GhLedger:
    """The sweeps' GitHub access: one repo, the run's
    token, the named operations below."""

    def __init__(self, repo: str):
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
        if not token:
            raise GhLedgerError(
                "GitHub access refused: no token stands in the "
                "environment (GITHUB_TOKEN, else GH_TOKEN) — the "
                "sweeps read and act through the GitHub API."
            )
        api = os.environ.get("GITHUB_API_URL") or "https://api.github.com"
        self.repo, self.token, self.api = repo, token, api.rstrip("/")

    # -- transport: the one request act and the one page fold

    def _req(self, method: str, path: str, body: dict | None = None, params: dict | None = None, headers: dict | None = None):
        url = f"{self.api}{path}" + (("?" + urllib.parse.urlencode(params)) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json", "User-Agent": "gameright",
            **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                return (json.loads(raw) if raw else None), resp.headers
        except urllib.error.HTTPError as exc:
            if method == "DELETE" and exc.code == 404:
                return None, {}
            raise GhLedgerError(
                f"GitHub {method} {path} failed: HTTP {exc.code} {exc.read().decode()[:300]}",
                method=method, path=path, status=exc.code,
            ) from exc

    def _pages(self, path: str, params: dict | None = None) -> list:
        out, page = [], 1
        while True:
            chunk, _ = self._req("GET", path, params={**(params or {}), "per_page": 100, "page": page})
            out += chunk
            if len(chunk) < 100:
                return out
            page += 1

    # -- the record normalizations, in one place

    @staticmethod
    def _comment(c: dict) -> dict:
        return {"id": c["id"], "user": c["user"], "body": c.get("body") or "",
                "created_at": c["created_at"]}

    @staticmethod
    def _issue(d: dict) -> dict:
        return {"id": d.get("id"), "number": d["number"],
                "state": d["state"],
                "title": d.get("title") or "",
                "body": d.get("body") or "",
                "labels": [l["name"] for l in d["labels"]],
                "assignees": [
                    {"login": u["login"]}
                    for u in d.get("assignees") or []
                    if isinstance(u, dict) and u.get("login")
                ],
                "pull_request": "pull_request" in d}

    @staticmethod
    def _pr(p: dict) -> dict:
        return {"number": p["number"], "title": p.get("title") or "",
                "body": p.get("body") or "",
                "draft": bool(p.get("draft")),
                "head_sha": p["head"]["sha"],
                "mergeable_state": p.get("mergeable_state"),
                "labels": [l["name"] for l in p["labels"]],
                "author": p["user"]["login"],
                "created_at": p["created_at"],
                "updated_at": p["updated_at"]}

    # -- the named operations: reads

    def open_prs(self) -> list[dict]:
        return [self._pr(p) for p in self._pages(f"/repos/{self.repo}/pulls", {"state": "open"})]

    def comments(self, n: int) -> list[dict]:
        return [self._comment(c) for c in self._pages(f"/repos/{self.repo}/issues/{n}/comments")]

    def issues(self, state: str = "open", labels: str | None = None) -> list[dict]:
        params: dict = {"state": state}
        if labels is not None:
            params["labels"] = labels
        return [self._issue(d) for d in self._pages(f"/repos/{self.repo}/issues", params)]

    def issue(self, n: int) -> dict:
        d, _ = self._req("GET", f"/repos/{self.repo}/issues/{n}")
        if not isinstance(d, dict):
            raise GhLedgerError(
                f"GitHub GET /repos/{self.repo}/issues/{n} failed: "
                "the answer carried no issue record",
                method="GET", path=f"/repos/{self.repo}/issues/{n}",
            )
        return self._issue(d)

    def head_commit(self, sha: str) -> dict:
        d, _ = self._req("GET", f"/repos/{self.repo}/commits/{sha}")
        commit = d["commit"]
        return {"message": commit.get("message") or "",
                "date": (commit.get("committer") or {}).get("date")}

    def check_runs(self, sha: str) -> dict:
        """The head's whole check-run read, in the
        canonical payload's shape. ``filter=all`` is
        load-bearing: the endpoint's default collapses
        the read to the newest run per name, which
        would set a failing run aside before the judge
        could see it — the dual-event shape of issue
        #865. Every page is gathered, so the judge
        reads the union."""
        runs, page = [], 1
        while True:
            d, _ = self._req(
                "GET", f"/repos/{self.repo}/commits/{sha}/check-runs",
                params={"filter": "all", "per_page": 100, "page": page})
            chunk = (d or {}).get("check_runs") or []
            runs += chunk
            if len(chunk) < 100:
                return {"total_count": len(runs), "check_runs": runs}
            page += 1

    def contents(self, rel: str) -> str:
        """One committed file's text, decoded from the
        contents answer. An answer carrying no readable
        text is a failure of the read, classified here;
        the caller reads absence only from the error's
        status (404), never from a silence."""
        path = f"/repos/{self.repo}/contents/{rel}"
        blob, _ = self._req("GET", path)
        content = blob.get("content") if isinstance(blob, dict) else None
        if not isinstance(content, str) or not content:
            raise GhLedgerError(
                f"GitHub GET {path} failed: the answer carried no readable text",
                method="GET", path=path,
            )
        try:
            return base64.b64decode(content).decode("utf-8-sig")
        except (ValueError, UnicodeDecodeError) as exc:
            raise GhLedgerError(
                f"GitHub GET {path} failed: the answer's text did not decode",
                method="GET", path=path,
            ) from exc

    def account_login(self) -> str:
        d, _ = self._req("GET", "/user")
        if isinstance(d, dict) and d.get("login"):
            return str(d["login"])
        raise GhLedgerError(
            "GitHub GET /user failed: the answer carried no login",
            method="GET", path="/user",
        )

    def board_labels(self) -> list[str]:
        return [l["name"] for l in self._pages(f"/repos/{self.repo}/labels")]

    # -- the named operations: writes

    def comment(self, n: int, body: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/comments", {"body": body})

    def add_label(self, n: int, label: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/labels", {"labels": [label]})

    def remove_label(self, n: int, label: str) -> None:
        self._req("DELETE", f"/repos/{self.repo}/issues/{n}/labels/{urllib.parse.quote(label)}")

    def assign(self, n: int, login: str) -> None:
        self._req(
            "POST", f"/repos/{self.repo}/issues/{n}/assignees",
            {"assignees": [login]},
        )

    def unassign(self, n: int, login: str) -> None:
        self._req(
            "DELETE", f"/repos/{self.repo}/issues/{n}/assignees",
            {"assignees": [login]},
        )

    def create_label(self, label: str, description: str, color: str) -> None:
        self._req("POST", f"/repos/{self.repo}/labels", {
            "name": label,
            "description": description,
            "color": color,
        })

    # -- the filing operations (GR #3059): the acts the
    # per-unit filing form performs, joining here as
    # named operations by this module's own record —
    # the create, the milestone's own PATCH (GitHub
    # refuses a milestone at creation through this
    # route's form), the sub-issue attach and the
    # blocked-by link (both addressed by the issues'
    # database ids, which the normalized record now
    # carries), and the one-argument close.

    def milestones(self) -> list[dict]:
        """The repo's milestones, open and closed, in
        the form the filing form verifies a fit
        against: number, title, state, and the
        description carrying the charter."""
        return [{
            "number": m["number"],
            "title": m.get("title") or "",
            "state": m.get("state") or "",
            "description": m.get("description") or "",
        } for m in self._pages(
            f"/repos/{self.repo}/milestones", {"state": "all"})]

    def create_issue(self, title: str, body: str,
                     labels: list[str]) -> dict:
        d, _ = self._req("POST", f"/repos/{self.repo}/issues", {
            "title": title, "body": body, "labels": labels,
        })
        if not isinstance(d, dict) or "number" not in d:
            raise GhLedgerError(
                f"GitHub POST /repos/{self.repo}/issues failed: "
                "the answer carried no issue record",
                method="POST", path=f"/repos/{self.repo}/issues",
            )
        return self._issue(d)

    def set_milestone(self, n: int, milestone: int) -> None:
        self._req("PATCH", f"/repos/{self.repo}/issues/{n}",
                  {"milestone": milestone})

    def add_sub_issue(self, parent: int, child_id: int) -> None:
        self._req(
            "POST",
            f"/repos/{self.repo}/issues/{parent}/sub_issues",
            {"sub_issue_id": child_id})

    def add_blocked_by(self, n: int, blocker_id: int) -> None:
        self._req(
            "POST",
            f"/repos/{self.repo}/issues/{n}/dependencies/blocked_by",
            {"issue_id": blocker_id})

    def graphql(self, query: str, variables: dict) -> dict:
        """One GraphQL call on the home's own transport
        (GR #3188): the issue fields' faces stand behind
        their feature header, which rides the request as
        the route GR #3186 proved. Answers the response's
        data; a refusal — HTTP or the payload's own
        errors — raises GhLedgerError, as every act here
        raises. The fields' acts compose over this
        operation (``gameright.core.issuefields``); no
        query text stands in this module."""
        d, _ = self._req(
            "POST", "/graphql",
            {"query": query, "variables": variables},
            headers={"GraphQL-Features": "issue_fields"})
        if not isinstance(d, dict):
            raise GhLedgerError(
                "GitHub POST /graphql failed: the answer "
                "carried no record",
                method="POST", path="/graphql")
        if d.get("errors"):
            raise GhLedgerError(
                "GitHub POST /graphql failed: "
                + str(d["errors"][0].get("message", "")),
                method="POST", path="/graphql")
        return d.get("data") or {}

    def close_issue(self, n: int, state_reason: str) -> dict:
        d, _ = self._req("PATCH", f"/repos/{self.repo}/issues/{n}", {
            "state": "closed", "state_reason": state_reason,
        })
        if not isinstance(d, dict):
            raise GhLedgerError(
                f"GitHub PATCH /repos/{self.repo}/issues/{n} "
                "failed: the answer carried no issue record",
                method="PATCH",
                path=f"/repos/{self.repo}/issues/{n}",
            )
        return self._issue(d)
