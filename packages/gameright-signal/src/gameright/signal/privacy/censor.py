from __future__ import annotations
import re
from .marks import CENSORED_LABEL, CENSORED_REPO, PrivacyMarks, _GITHUB_URL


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
