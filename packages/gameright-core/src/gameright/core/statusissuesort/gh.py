from __future__ import annotations
import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from ..found import github_stand_down, read_only_stand_down
from .config import CONFIG_REL, load_config


class Gh:
    """The REST client, in the claims sweep's form:
    the run's token against the API, every read
    normalized to the shapes the checks judge —
    comments carry `body` and `user`, as the
    sorter's marker read needs them."""

    def __init__(self, repo: str, token: str, api: str = "https://api.github.com"):
        self.repo, self.token, self.api = repo, token, api.rstrip("/")

    def _req(self, method: str, path: str, body: dict | None = None, params: dict | None = None):
        url = f"{self.api}{path}" + (("?" + urllib.parse.urlencode(params)) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json", "User-Agent": "gameright-issue-sort"})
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
        return {"user": c.get("user"), "body": c.get("body") or ""}

    @staticmethod
    def _issue(d: dict, comments: list[dict]) -> dict:
        return {"number": d["number"], "state": d["state"],
                "title": d.get("title") or "",
                "labels": [l["name"] for l in d["labels"]],
                "body": d.get("body") or "",
                "comments": comments}

    def _comments(self, n: int) -> list[dict]:
        return [self._comment(c) for c in self._pages(f"/repos/{self.repo}/issues/{n}/comments")]

    def open_issues(self) -> list[dict]:
        return [self._issue(d, self._comments(d["number"]))
                for d in self._pages(f"/repos/{self.repo}/issues", {"state": "open"})
                if "pull_request" not in d]

    def issue(self, n: int) -> dict | None:
        try:
            d, _ = self._req("GET", f"/repos/{self.repo}/issues/{n}")
        except RuntimeError:
            return None
        if not isinstance(d, dict) or "pull_request" in d:
            return None
        return self._issue(d, self._comments(n))

    def contents(self, rel: str) -> tuple[str | None, str]:
        """(text, state) for one committed file:
        `read` when its text stands, `absent` when
        the repo answers 404 for it, `failed` when
        the read did not answer — absence is claimed
        only from an answer, never from a silence."""
        try:
            blob, _ = self._req("GET", f"/repos/{self.repo}/contents/{rel}")
        except RuntimeError as exc:
            return None, ("absent" if "HTTP 404" in str(exc) else "failed")
        content = blob.get("content") if isinstance(blob, dict) else None
        if not isinstance(content, str) or not content:
            return None, "failed"
        try:
            return base64.b64decode(content).decode("utf-8-sig"), "read"
        except (ValueError, UnicodeDecodeError):
            return None, "failed"

    def comment(self, n: int, body: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/comments", {"body": body})

    def add_label(self, n: int, label: str) -> None:
        self._req("POST", f"/repos/{self.repo}/issues/{n}/labels", {"labels": [label]})

    def remove_label(self, n: int, label: str) -> None:
        self._req("DELETE", f"/repos/{self.repo}/issues/{n}/labels/{urllib.parse.quote(label)}")


def _prepare(ctx, what: str, disables: str, acting: bool = True):
    """The handlers' shared ground: (refusal, cfg,
    repo, gh) — exactly one of the pair stands.
    Every refusal is plain words before any act:
    unreadable settings, no repo, no token. The tree's
    posture gates first (issue #944): under a non-GitHub
    source-control posture the surface stands down by
    name, and under the read-only posture an acting run
    stands down by name — the read (dry-run) form still
    prepares."""
    root_raw = str(getattr(ctx.args, "root", "") or "")
    root = Path(root_raw).expanduser() if root_raw else Path.cwd()
    for gate in (
        github_stand_down(root, what, disables),
        read_only_stand_down(root, what, "its acts on the board")
        if acting else None,
    ):
        if gate is not None:
            for line in gate.lines:
                ctx.out.line(line)
            state = (
                "refused" if gate.fields.get("posture_problem")
                else "stood-down"
            )
            return (
                (gate.status, {"state": state, **gate.fields}),
                None, None, None,
            )
    try:
        cfg = load_config(root)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        ctx.out.line(f"Issue sort refused: the settings at {root / CONFIG_REL} cannot be read ({exc}). Nothing was sorted.")
        return (("FAIL", {"state": "refused", "error": "bad-config"}), None, None, None)
    repo = str(getattr(ctx.args, "repo", "") or "").strip() or os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or "/" not in repo:
        ctx.out.line(
            "Issue sort refused: no repo is named — pass --repo OWNER/REPO "
            "or run where GITHUB_REPOSITORY names it. Nothing was sorted."
        )
        return (("FAIL", {"state": "refused", "error": "no-repo"}), None, None, None)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not token:
        ctx.out.line(
            "Issue sort refused: no GitHub token stands in the environment "
            "(GITHUB_TOKEN, else GH_TOKEN) — the actors read and act "
            "through the GitHub API. Nothing was sorted."
        )
        return (("FAIL", {"state": "refused", "error": "no-token"}), None, None, None)
    gh = Gh(repo, token, os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    return (None, cfg, repo, gh)
