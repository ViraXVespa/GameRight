"""Per-repo privacy censorship at the serve layer (GR #1471).

The Author's direction (2026-12-19 18:21 CST): private repos
show up hidden/censored in the signal page, and cannot be
farmed through the server/page system. The page is public and
its state is served whole, so a render-layer hiding would
leave the content farmable through the endpoint — the
censorship therefore stands at the serve layer, in the
publish endpoint's read forms (``/state``, ``/feed``,
``/tail``), over the stored journal untouched: redaction is a
serve act, so a repo the Author later makes public serves
whole with no data cure, and a repo made private is censored
from the next serve after the marks refresh.

The mark is derived, never hand-kept: a repo's privacy is
read from the repo's own GitHub visibility (``derive_marks``,
through the gh CLI in the house's live-read form), written to
a marks file the deployment's census rhythm refreshes
(``gameright signal privacy``), and read by the server
through :class:`MarksFile`, which re-reads the file when it
changes — a refreshed mark takes effect on the next serve,
no restart. A deployment with no marks file censors nothing:
the marks are the deployment's own derivation, refreshed on
its census rhythm, never a list kept by hand in code.

What censorship does to a marked repo's served forms:

- The repo stands present as a censored entry. Its name is
  replaced everywhere it would leave the server by the
  marker ``private``; its events keep their kind, their
  moment and their count, and nothing else content-bearing:
  summaries, viewer lines and labels are blanked, refs are
  dropped, and a source key's repo segments are scrubbed.
- In the state record, a marked repo's items stand under the
  marker key with the standing censored title (authored
  here, never the repo's own words), no line and no URL; a
  worker holding a marked item keeps its identity and its
  counts, with its face (label, line, activity, screen)
  blanked; the triggers' evidence keeps the firing's kind
  and moment with the repo marker and no detail; a GPU job
  whose issue names a marked repo carries the censored
  title and the marker key's issue form. Figures, counts and
  series are numbers and stand untouched.
- Censored items key under the marker, so two marked repos'
  same-numbered items stand as one censored entry: presence
  without identity, by construction.
- A payload carrying no marked repo is returned as the very
  object it was — a public repo's served record is
  byte-for-byte what it was before this build.

Attribution follows the fold's own reading (statefold): an
event is its repo's when the repo field names it, or its
refs do (an ``issue_ref``, an ``issue`` in ``Repo#N`` form, a
GitHub URL). A record entry is its repo's by the repo the
fold recorded on it, or — for a worker — by the items it
holds. What carries no repo attribution (the GPU channel's
idle line, a desk's name) is not judged here: desks are the
house's own names, and the channel's tenant is named by its
queue key, not by repo content.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .ghaccess import run_gh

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


# ------------------------------------------------------------------
# The derivation: marks read from GitHub, on the census rhythm.
# ------------------------------------------------------------------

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


# ------------------------------------------------------------------
# Attribution: the repos a served form names.
# ------------------------------------------------------------------

def _ref_repos(refs) -> set:
    found = set()
    if not isinstance(refs, dict):
        return found
    for key in ("issue_ref", "issue"):
        value = refs.get(key)
        if isinstance(value, str) and value.find("#") > 0:
            found.add(value.split("#")[0])
    direct = refs.get("repo")
    if isinstance(direct, str) and direct:
        found.add(direct)
    url = refs.get("url")
    if isinstance(url, str):
        match = _GITHUB_URL.search(url)
        if match:
            found.add(match.group(1))
    return found


def event_repos(data: dict) -> set:
    """Every repo a served event names, in the forms it
    names them: its repo field and its refs, read as the
    fold reads them."""
    found = set()
    repo = data.get("repo")
    if repo:
        found.add(str(repo))
    found |= _ref_repos(data.get("refs"))
    return found


def _scrub_source_key(source_key: str, marks: PrivacyMarks) -> str:
    """A source key with its repo segments scrubbed: the
    webhook form names the repo (``github:owner/repo:...``),
    so the full name is replaced whole, and a bare short
    name standing as its own segment goes with it."""
    out = source_key
    for full in marks.fulls:
        out = out.replace(full, CENSORED_REPO)
    for short in marks.shorts:
        out = re.sub(
            r"(?<![A-Za-z0-9_.-])" + re.escape(short) +
            r"(?![A-Za-z0-9_.-])", CENSORED_REPO, out)
    return out


# ------------------------------------------------------------------
# The censorship itself: events, then the state record.
# ------------------------------------------------------------------

def censor_event(data: dict, marks: PrivacyMarks) -> dict:
    """One served event in censored form, where its repo is
    marked: kind, moment and provenance stand; every content
    string is blanked, dropped or scrubbed. An unmarked
    event is returned as the very dict it was."""
    if not marks or not any(
            marks.marks_repo(repo) for repo in event_repos(data)):
        return data
    out = dict(data)
    if marks.marks_repo(out.get("repo")):
        out["repo"] = CENSORED_REPO
    out["summary"] = ""
    out.pop("line", None)
    out.pop("line_source", None)
    if "label" in out:
        out["label"] = ""
    out["refs"] = {}
    if out.get("source_key"):
        out["source_key"] = _scrub_source_key(
            str(out["source_key"]), marks)
    return out


def censor_key(key: str, marks: PrivacyMarks) -> str:
    """An item key in censored form (``Repo#N`` under the
    marker); any other key form stands as it was."""
    if not marks or "#" not in key:
        return key
    repo, _, number = key.rpartition("#")
    if repo and number.isdigit() and marks.marks_repo(repo):
        return f"{CENSORED_REPO}#{number}"
    return key


def _censor_item(item: dict, marks: PrivacyMarks):
    """(new_key, new_item) for one standing item: the
    censored pair where its repo is marked, else the item
    as it stands under its own key."""
    key = item.get("key") or ""
    if not marks.marks_repo(item.get("repo")):
        return key, item
    out = dict(item)
    out["repo"] = CENSORED_REPO
    out["title"] = CENSORED_LABEL
    out["line"] = ""
    out["lineSource"] = ""
    out["url"] = ""
    number = item.get("number")
    if item.get("kind") in ("issue", "pr") and number is not None:
        new_key = f"{CENSORED_REPO}#{number}"
        out["key"] = new_key
        return new_key, out
    return key, out


def _censor_worker(worker: dict, marks: PrivacyMarks,
                   key_map: dict) -> dict:
    """One worker record: tainted — holding a marked repo's
    item, by the item keys it carries — it keeps its
    identity, its desk and its counts, with its face blanked
    and its item keys carried to their censored forms. An
    untainted worker stands as it was. The scan reference
    is censored on its own repo's mark, tainted or not —
    the fold derives it from the worker's movements, so it
    can name a repo whose item no longer stands beside it."""
    items = worker.get("items") or []
    open_item = worker.get("openItem")
    tainted = any(
        key in key_map or censor_key(key, marks) != key
        for key in items)
    if open_item and (
            open_item in key_map
            or censor_key(open_item, marks) != open_item):
        tainted = True
    # The scan reference is its own leak path: the fold
    # derives it from the worker's movements as
    # "repo #number", so it is censored on its own repo's
    # mark, whether or not the item still stands beside it.
    scan = worker.get("scanRef") or ""
    scan_match = re.match(r"^(.*) #(\d+)$", scan)
    scan_marked = bool(
        scan_match and marks.marks_repo(scan_match.group(1)))
    if not tainted and not scan_marked:
        return worker
    out = dict(worker)
    if scan_marked:
        out["scanRef"] = f"{CENSORED_REPO} #{scan_match.group(2)}"
    if not tainted:
        return out
    out["items"] = [key_map.get(key, censor_key(key, marks))
                    for key in items]
    if open_item:
        out["openItem"] = key_map.get(
            open_item, censor_key(open_item, marks))
    lifecycles = worker.get("lifecycles") or {}
    if lifecycles:
        out["lifecycles"] = {
            key_map.get(lk, censor_key(lk, marks)): lc
            for lk, lc in lifecycles.items()}
    face = worker.get("face")
    if isinstance(face, dict):
        face = dict(face)
        for field in ("label", "line", "activity", "screen",
                      "screenStatus"):
            if field in face:
                face[field] = ""
        out["face"] = face
    return out


def _censor_gpu(gpu: dict, marks: PrivacyMarks) -> dict:
    jobs = gpu.get("jobs") or {}
    changed = False
    new_jobs = {}
    for key, job in jobs.items():
        issue = job.get("issue") or ""
        repo = issue.split("#")[0] if issue.find("#") > 0 else ""
        if repo and marks.marks_repo(repo):
            job = dict(job)
            job["title"] = CENSORED_LABEL
            job["issue"] = censor_key(issue, marks)
            changed = True
        new_jobs[key] = job
    if not changed:
        return gpu
    out = dict(gpu)
    out["jobs"] = new_jobs
    return out


def _censor_triggers(triggers: dict, marks: PrivacyMarks) -> dict:
    changed = False
    out = dict(triggers)
    fired = triggers.get("fired")
    if fired:
        new_fired = []
        for entry in fired:
            if marks.marks_repo(entry.get("repo")):
                entry = dict(entry)
                entry["repo"] = CENSORED_REPO
                entry["detail"] = ""
                changed = True
            new_fired.append(entry)
        if changed:
            out["fired"] = new_fired
    webhooks = triggers.get("webhooks")
    if webhooks:
        new_hooks = {}
        hooks_changed = False
        for repo, at in webhooks.items():
            if marks.marks_repo(repo):
                hooks_changed = True
                repo = CENSORED_REPO
            if repo not in new_hooks or (
                    at is not None and
                    (new_hooks[repo] is None or at > new_hooks[repo])):
                new_hooks[repo] = at
        if hooks_changed:
            out["webhooks"] = new_hooks
            changed = True
    return out if changed else triggers


def censor_subjects(subjects: dict, marks: PrivacyMarks) -> dict:
    """A subjects-shaped dict (a state record, or a patch's
    subjects section, which carries the same sections) with
    every marked repo's entries censored. Sections absent
    stand absent; a dict with no marked entry is returned
    as the very object it was, so an all-public answer is
    byte-for-byte the answer it was before this build."""
    if not marks or not subjects:
        return subjects
    items = subjects.get("items") or {}
    key_map: dict = {}
    new_items: dict = {}
    items_changed = False
    for key, item in items.items():
        new_key, new_item = _censor_item(item, marks)
        if new_key != key or new_item is not item:
            items_changed = True
            key_map[key] = new_key
        new_items[new_key] = new_item
    workers = subjects.get("workers") or {}
    new_workers: dict = {}
    workers_changed = False
    for key, worker in workers.items():
        new_worker = _censor_worker(worker, marks, key_map)
        if new_worker is not worker:
            workers_changed = True
        new_workers[key] = new_worker
    gpu = subjects.get("gpu")
    new_gpu = _censor_gpu(gpu, marks) if gpu else gpu
    triggers = subjects.get("triggers")
    new_triggers = _censor_triggers(triggers, marks) \
        if triggers else triggers
    if not (items_changed or workers_changed
            or new_gpu is not gpu or new_triggers is not triggers):
        return subjects
    out = dict(subjects)
    if items_changed:
        out["items"] = new_items
    if workers_changed:
        out["workers"] = new_workers
    if new_gpu is not gpu:
        out["gpu"] = new_gpu
    if new_triggers is not triggers:
        out["triggers"] = new_triggers
    return out


def censor_record(record: dict, marks: PrivacyMarks) -> dict:
    """The state record in censored form — the record is a
    subjects dict with aggregates standing beside it, and
    the aggregates are numbers, so the subjects censorship
    is the whole act."""
    return censor_subjects(record, marks)


def censor_removals(removals: dict, marks: PrivacyMarks) -> dict:
    """A patch's removals: the item keys under their
    censored forms, so a removed private item's key names
    the marker, never the repo. Other sections' keys are
    the house's own and stand."""
    if not marks or not removals:
        return removals
    items = removals.get("items")
    if not items:
        return removals
    new_items = [censor_key(key, marks) for key in items]
    if new_items == list(items):
        return removals
    out = dict(removals)
    out["items"] = new_items
    return out


def censor_state_payload(payload: dict, marks: PrivacyMarks) -> dict:
    """One /state answer in censored form, in whichever of
    its forms the answer stands: the full or bounded record
    under ``state``, or a patch's ``subjects``, ``removals``
    and ``transients``. Forms carrying no content (the long
    series, the point read) pass through untouched, as does
    any answer with no marked repo in it."""
    if not marks:
        return payload
    out = payload
    if isinstance(payload.get("state"), dict):
        state = censor_record(payload["state"], marks)
        if state is not payload["state"]:
            out = dict(payload)
            out["state"] = state
    if isinstance(payload.get("subjects"), dict):
        subjects = censor_subjects(payload["subjects"], marks)
        if subjects is not payload["subjects"]:
            if out is payload:
                out = dict(payload)
            out["subjects"] = subjects
    if isinstance(payload.get("removals"), dict):
        removals = censor_removals(payload["removals"], marks)
        if removals is not payload["removals"]:
            if out is payload:
                out = dict(payload)
            out["removals"] = removals
    if payload.get("transients"):
        transients = [censor_event(ev, marks)
                      for ev in payload["transients"]]
        if any(new is not old for new, old in
               zip(transients, payload["transients"])):
            if out is payload:
                out = dict(payload)
            out["transients"] = transients
    return out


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
