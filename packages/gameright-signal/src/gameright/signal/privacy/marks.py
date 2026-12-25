from __future__ import annotations
import json
import re
import time
from pathlib import Path
from ..ghaccess import run_gh


#: The name a marked repo stands under in every served form.
CENSORED_REPO = "private"


#: The standing title a censored item carries: authored
#: here, in plain words, so the entry reads as censored at a
#: glance — never the repo's own title, never a blank dressed
#: as a name.
CENSORED_LABEL = "Private repo — content hidden"


_GITHUB_URL = re.compile(r"github\.com/[^/\s]+/([^/\s]+)")


def _short_repo(repo) -> str:
    s = str(repo or "")
    return s.rsplit("/", 1)[-1] if "/" in s else s


class PrivacyMarks:
    """The marked set: the repos whose served forms are
    censored. Carries the full names as derived (for source
    key scrubbing) and the short names (the form the fold
    keys items by). An empty marks censors nothing."""

    def __init__(self, private_full_names=()):
        self.fulls = frozenset(
            str(name) for name in private_full_names if name)
        self.shorts = frozenset(
            _short_repo(name) for name in self.fulls)

    def __bool__(self) -> bool:
        return bool(self.fulls)

    def marks_repo(self, repo) -> bool:
        """Whether a repo name (full or short) is marked."""
        if not self.fulls or not repo:
            return False
        return str(repo) in self.fulls or \
            _short_repo(repo) in self.shorts


EMPTY_MARKS = PrivacyMarks()


def _gh_runner(argv: list[str]) -> str:
    # Through the one access boundary (ghaccess.run_gh,
    # GR #1586): a failure on the token itself raises
    # GitHubAccessRefused naming the component, never a raw
    # subprocess error.
    return run_gh(argv)


def derive_marks(repos, runner=None) -> dict:
    """Each named repo's privacy, read from the repo itself
    through the gh CLI (the house's live-read form): returns
    ``{repo: private_bool}`` in the names as given. The
    runner is injectable so the derivation is testable
    without a network, in GhCliSource's form."""
    run = runner or _gh_runner
    marks = {}
    for repo in repos:
        out = run(["gh", "api", f"repos/{repo}",
                   "--jq", ".private"])
        marks[repo] = str(out).strip().lower() == "true"
    return marks


def write_marks(path, marks: dict, *, read_at: float) -> None:
    """The marks file's form: every repo read, with its
    privacy and the read's moment — the whole derivation
    stands on the file, so a reader can see what was read
    and when, and only the private entries censor."""
    payload = {"repos": {
        repo: {"private": bool(private), "read_at": read_at}
        for repo, private in sorted(marks.items())}}
    Path(path).write_text(
        json.dumps(payload, indent=1, sort_keys=True) + "\n",
        encoding="utf-8")


def read_marks(path) -> PrivacyMarks:
    """The marks a marks file carries: the private repos it
    names. A missing or unreadable file carries none — the
    file's absence is the deployment's uncensored default,
    stated in setup's own terms, never an error."""
    try:
        payload = json.loads(
            Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return EMPTY_MARKS
    repos = payload.get("repos") or {}
    return PrivacyMarks(
        repo for repo, entry in repos.items()
        if isinstance(entry, dict) and entry.get("private"))


class MarksFile:
    """The server's marks provider: re-reads the marks file
    when its mtime moves, so a census refresh takes effect
    on the next serve with no restart. Called per request;
    the read is a stat in the steady state."""

    def __init__(self, path):
        self.path = Path(path)
        self._mtime: float | None = None
        self._marks = EMPTY_MARKS

    def __call__(self) -> PrivacyMarks:
        try:
            mtime = self.path.stat().st_mtime
        except OSError:
            self._mtime = None
            self._marks = EMPTY_MARKS
            return self._marks
        if mtime != self._mtime:
            self._marks = read_marks(self.path)
            self._mtime = mtime
        return self._marks


def refresh_deployment_marks(deployment_dir, runner=None,
                             now: float | None = None) -> dict:
    """One census-rhythm refresh for a deployment: derive
    the marks for the repos its config declares and write
    its marks file. Returns the derivation, for the caller's
    own report."""
    config = json.loads(
        (Path(deployment_dir) / "deployment.json").read_text(
            encoding="utf-8"))
    repos = [str(repo) for repo in config.get("repos", [])]
    marks = derive_marks(repos, runner=runner)
    write_marks(
        Path(deployment_dir) / MARKS_FILENAME, marks,
        read_at=time.time() if now is None else now)
    return marks


#: The marks file's standing name beside a deployment's
#: config — written by the derivation, read by the server.
MARKS_FILENAME = "privacy-marks.json"
