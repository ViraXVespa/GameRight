from __future__ import annotations
import json
import urllib.error
import urllib.parse
import urllib.request
from .. import statusactive, statusclaimboard, statusclaimjournal


class Gh:
    """The REST client, in the PR sweep's form: the
    run's token against the API, every read normalized
    to the shapes the ledger and the sweep judge —
    comments carry `body`, `createdAt` and `user`, as
    `gh`'s reads hand them to the ledger."""

    def __init__(self, repo: str, token: str, api: str = "https://api.github.com"):
        self.repo, self.token, self.api = repo, token, api.rstrip("/")

    def _req(self, method: str, path: str, body: dict | None = None, params: dict | None = None):
        url = f"{self.api}{path}" + (("?" + urllib.parse.urlencode(params)) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json", "User-Agent": "gameright-claims-sweep"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                return (json.loads(raw) if raw else None), resp.headers
        except urllib.error.HTTPError as exc:
            if method == "DELETE" and exc.code == 404:
                return None, {}
            raise RuntimeError(f"GitHub {method} {path} failed: HTTP {exc.code} {exc.read().decode()[:300]}") from exc

    def _pages(self, path: str, params: dict | None = None) -> list:
        out, page = [], 1
        while True:
            chunk, _ = self._req("GET", path, params={**(params or {}), "per_page": 100, "page": page})
            out += chunk
            if len(chunk) < 100:
                return out
            page += 1

    @staticmethod
    def _comment(c: dict) -> dict:
        return {"id": c["id"], "user": c["user"], "body": c.get("body") or "",
                "createdAt": c["created_at"]}

    @staticmethod
    def _issue(d: dict, comments: list[dict]) -> dict:
        return {"number": d["number"], "state": d["state"],
                "labels": [l["name"] for l in d["labels"]],
                "assignees": [
                    {"login": u["login"]}
                    for u in d.get("assignees") or []
                    if isinstance(u, dict) and u.get("login")
                ],
                "comments": comments}

    def _comments(self, n: int) -> list[dict]:
        return [self._comment(c) for c in self._pages(f"/repos/{self.repo}/issues/{n}/comments")]

    def open_issues(self) -> list[dict]:
        return [self._issue(d, self._comments(d["number"]))
                for d in self._pages(f"/repos/{self.repo}/issues", {"state": "open"})
                if "pull_request" not in d]

    def labelled_issues(self, label: str) -> list[dict]:
        return [self._issue(d, []) for d in
                self._pages(f"/repos/{self.repo}/issues", {"labels": label, "state": "all"})
                if "pull_request" not in d]

    def issue(self, n: int) -> dict | None:
        try:
            d, _ = self._req("GET", f"/repos/{self.repo}/issues/{n}")
        except RuntimeError:
            return None
        if not isinstance(d, dict) or "pull_request" in d:
            return None
        return self._issue(d, self._comments(n))

    def open_prs(self) -> list[dict]:
        return [{"number": p["number"], "title": p.get("title") or "",
                 "body": p.get("body") or "", "createdAt": p["created_at"],
                 "updatedAt": p["updated_at"]}
                for p in self._pages(f"/repos/{self.repo}/pulls", {"state": "open"})]

    def assigned_issues(self) -> list[dict]:
        return [self._issue(d, []) for d in
                self._pages(f"/repos/{self.repo}/issues", {"state": "all"})
                if "pull_request" not in d and d.get("assignees")]

    def account_login(self) -> str | None:
        try:
            d, _ = self._req("GET", "/user")
        except RuntimeError:
            return None
        if isinstance(d, dict) and d.get("login"):
            return str(d["login"])
        return None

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

    def comment(self, n: int, body: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/comments", {"body": body})

    def add_label(self, n: int, label: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/labels", {"labels": [label]})

    def remove_label(self, n: int, label: str) -> None:
        self._req("DELETE", f"/repos/{self.repo}/issues/{n}/labels/{urllib.parse.quote(label)}")

    def board_labels(self) -> list[str] | None:
        try:
            return [l["name"] for l in self._pages(f"/repos/{self.repo}/labels")]
        except RuntimeError:
            return None

    def create_label(self, label: str) -> bool:
        description, color = statusclaimboard.LABEL_SPECS.get(
            label,
            (
                statusclaimboard.LABEL_DESCRIPTION,
                statusclaimboard.LABEL_COLOR,
            ),
        )
        try:
            self._req("POST", f"/repos/{self.repo}/labels", {
                "name": label,
                "description": description,
                "color": color,
            })
        except RuntimeError:
            return False
        return True
