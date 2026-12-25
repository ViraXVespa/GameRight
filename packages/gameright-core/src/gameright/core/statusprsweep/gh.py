from __future__ import annotations
import json
import urllib.error
import urllib.parse
import urllib.request


class Gh:
    def __init__(self, repo: str, token: str, api: str = "https://api.github.com"):
        self.repo, self.token, self.api = repo, token, api.rstrip("/")

    def _req(self, method: str, path: str, body: dict | None = None, params: dict | None = None):
        url = f"{self.api}{path}" + (("?" + urllib.parse.urlencode(params)) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json", "User-Agent": "gameright-pr-sweep"})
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

    def open_prs(self) -> list[dict]:
        return [{"number": p["number"], "draft": bool(p.get("draft")),
                 "head_sha": p["head"]["sha"],
                 "mergeable_state": p.get("mergeable_state"),
                 "labels": [l["name"] for l in p["labels"]],
                 "updated_at": p["updated_at"],
                 "author": p["user"]["login"]}
                for p in self._pages(f"/repos/{self.repo}/pulls", {"state": "open"})]

    def pr_comments(self, n: int) -> list[dict]:
        return [{"id": c["id"], "user": c["user"], "body": c.get("body") or "", "created_at": c["created_at"]}
                for c in self._pages(f"/repos/{self.repo}/issues/{n}/comments")]

    def comment(self, n: int, body: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/comments", {"body": body})

    def add_label(self, n: int, label: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/labels", {"labels": [label]})

    def remove_label(self, n: int, label: str) -> None:
        self._req("DELETE", f"/repos/{self.repo}/issues/{n}/labels/{urllib.parse.quote(label)}")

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
