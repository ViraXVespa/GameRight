"""The pr-submit act's steps (issue #3035): derive, ensure,
check, submit, register — in that order, each step's failure
the submission's own, stated in plain words before anything
further is attempted."""
from __future__ import annotations
import importlib
import io
from pathlib import Path
from types import SimpleNamespace
from ..changelog.check import check_changeset
from ..changelog.changeset import _is_entry_path
from ..changelog.gather import gather_changeset
from ..changelog.gitread import _base_pool, git_tags
from ..changelog.headings import UNRELEASED_REL
from ..changelog.versions import _discover_base_ref, base_from, derive_version
from ..changelogpool import EntryError, load_entries, parse_entry, read_mode
from ..contract import Reporter
from ..found import _gh, _gh_json, _git, _root
from ..found.issuefields import field_standing as _field_standing
from ..found.issuefields import set_field as _set_issue_field
from ..registry import Context
from .scaffold import (
    branch_facts,
    repo_from_remote,
    scaffold_text,
    slug_for,
    uncompleted_sites,
)


def _refuse(ctx, error: str, lines: list[str], **fields) -> tuple[str, dict]:
    for line in lines:
        ctx.out.line(line)
    return "FAIL", {"state": "refused", "error": error, **fields}


def _porcelain_paths(root: Path) -> list[str]:
    """The working tree's uncommitted paths, from
    ``git status --porcelain``: staged, unstaged and
    untracked alike — the submission carries commits, so
    every standing path is the act's business. A rename's
    new path is the standing one."""
    _rc, out, _err = _git(root, "status", "--porcelain")
    paths = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        paths.append(path.strip().strip('"'))
    return paths


def _completion_problems(name: str, text: str) -> list[str]:
    """What stands between an entry and completed: each
    scaffold placeholder still standing in it, named by
    site, and the entry parser's own refusal where it does
    not parse. Empty when the entry stands completed."""
    problems = [
        f"{name}: the scaffold's {site} placeholder still stands — "
        "replace it with the entry's own value"
        for site in uncompleted_sites(text)
    ]
    try:
        parse_entry(name, text)
    except EntryError as exc:
        problems.append(str(exc))
    return problems


def _pool_version(root: Path, base_ref: str):
    """The version the pending pool as it stands derives —
    ``changelog next``'s anchored derivation (the base ref's
    pool plus this tree's own entries), computed in-process:
    the figure the scaffold report names as the position the
    completed entry will be judged by. None where the pool
    derives none (nothing parseable pending)."""
    unreleased = root / UNRELEASED_REL
    derivation, _mode_problem = read_mode(unreleased.parent)
    entries, _problems = load_entries(unreleased, derivation)
    _names, base_entries, base_text, _base_problems = _base_pool(root, base_ref)
    base, _source = base_from(git_tags(root), base_text)
    standing = {entry.name for entry in base_entries}
    own = [entry for entry in entries if entry.name not in standing]
    return derive_version(base, [*base_entries, *own], derivation)


def _derive(ctx, root: Path, base_ref: str):
    """The change set, derived in the act: the three-dot
    name-status diff against the base ref (CI's own form),
    gathered by the changelog family's gather. Returns
    (changeset, diff_text) or (None, refusal)."""
    rc, diff_text, err = _git(
        root, "diff", "--name-status", f"{base_ref}...HEAD"
    )
    if rc != 0:
        return None, _refuse(
            ctx,
            "diff-unreadable",
            [
                f"PR submit refused: git could not read the change "
                f"set ({base_ref}...HEAD) in {root}: "
                f"{err.strip() or 'no reason stated'}. Nothing was "
                "submitted."
            ],
        )
    try:
        return gather_changeset(root, diff_text, base_ref), None
    except EntryError as exc:
        return None, _refuse(
            ctx, "changeset-unreadable", [f"PR submit refused: {exc}"]
        )


def _ensure_entry(ctx, root: Path, cs, branch: str, base_ref: str, args):
    """The entry step. Returns (changeset, entry, refusal):
    the change's completed entry standing in the derived
    change set, or a refusal — the scaffold written, an
    uncompleted entry named, a count the check must judge
    left to it (entry None then, and the check speaks)."""
    unreleased = root / UNRELEASED_REL
    diff_names = {
        path.rsplit("/", 1)[-1]
        for status, path in cs.entry_pairs
        if status in ("A", "M")
    } - {"README.md"}
    if diff_names:
        # The change carries entry paths of its own. An entry
        # the gather could not stand in the pool — a scaffold
        # committed uncompleted is the type case — is missing
        # from the touched set with its parse problem carried
        # on the change set; it is judged here, by the
        # completion test, before the check ever runs.
        touched_names = {entry.name for entry in cs.touched}
        migrated_names = {entry.name for entry in cs.migrated}
        missing = diff_names - touched_names - migrated_names
        problems: list[str] = []
        for name in sorted(missing):
            text = cs.pending_entry_texts.get(name, "")
            problems.extend(_completion_problems(name, text))
        for entry in cs.touched:
            text = cs.pending_entry_texts.get(entry.name)
            if text is None:
                path = unreleased / entry.name
                text = path.read_text(encoding="utf-8") if path.is_file() else ""
            problems.extend(_completion_problems(entry.name, text))
        if problems:
            return None, None, _refuse(
                ctx, "entry-incomplete",
                ["PR submit refused: the change's changelog entry "
                 "stands uncompleted:"]
                + [f"  {problem}" for problem in problems]
                + ["Complete the entry, commit it, and run the "
                   "submission again. Nothing was pushed or opened."],
            )
        entry = cs.touched[0] if len(cs.touched) == 1 else None
        return cs, entry, None
    # No entry in the change set: one standing uncommitted in
    # the tree is the scaffold flow's second run — completed,
    # the act commits it alone and re-derives; uncompleted,
    # it is named.
    standing = [
        path
        for path in _porcelain_paths(root)
        if _is_entry_path(path) and not path.endswith("/README.md")
    ]
    if len(standing) > 1:
        return None, None, _refuse(
            ctx,
            "entries-standing",
            ["PR submit refused: more than one changelog entry "
             "stands uncommitted in this tree — "
             + ", ".join(sorted(standing))
             + ". Each change carries exactly one entry; commit "
             "the change's own and run the submission again."],
        )
    if standing:
        rel = standing[0]
        name = rel.rsplit("/", 1)[-1]
        text = (root / rel).read_text(encoding="utf-8")
        problems = _completion_problems(name, text)
        if problems:
            return None, None, _refuse(
                ctx, "entry-incomplete",
                [f"PR submit refused: the changelog entry standing "
                 f"in this tree ({rel}) stands uncompleted:"]
                + [f"  {problem}" for problem in problems]
                + ["Complete it and run the submission again. "
                   "Nothing was pushed or opened."],
            )
        rc, _out, err = _git(root, "add", "--", rel)
        if rc == 0:
            rc, _out, err = _git(
                root, "commit", "-m",
                f"changelog: the {name} entry (gameright status pr-submit)",
            )
        if rc != 0:
            reason = err.strip() or "git gave no reason"
            return None, None, _refuse(
                ctx,
                "entry-commit-failed",
                [f"PR submit refused: the completed entry at {rel} "
                 f"could not be committed: {reason}. Nothing was "
                 "pushed or opened."],
            )
        ctx.out.line(
            f"entry: {name} stood completed in the tree; committed "
            "by the submission act."
        )
        cs, refusal = _derive(ctx, root, base_ref)
        if refusal is not None:
            return None, None, refusal
        entry = cs.touched[0] if len(cs.touched) == 1 else None
        return cs, entry, None
    # No entry anywhere: scaffold one and refuse — the words
    # are the author's, and the submission waits for them.
    slug, issue = slug_for(branch, str(getattr(args, "slug", "") or ""))
    if slug is None:
        return None, None, _refuse(
            ctx,
            "no-entry-name",
            [f"PR submit refused: the change carries no changelog "
             f"entry, and no entry name can be derived — the branch "
             f"({branch}) names no issue to take the slug from. "
             "Name the entry's slug with --slug, and the submission "
             "scaffolds it. Nothing was pushed or opened."],
        )
    name = f"next-{slug}.md"
    unreleased.mkdir(parents=True, exist_ok=True)
    (unreleased / name).write_text(scaffold_text(issue), encoding="utf-8")
    lines = [
        f"PR submit refused: the change carries no changelog entry. "
        f"One stands scaffolded at {UNRELEASED_REL}/{name}: its "
        "headers (bump, ship, kind) and its summary are placeholders "
        "for the author's own words.",
        "Complete the entry — replace each placeholder with the "
        "entry's own value and write its summary — and run the "
        "submission again; the act commits a completed entry "
        "standing in the tree itself. Nothing was pushed or opened.",
    ]
    try:
        version = _pool_version(root, base_ref)
    except EntryError:
        version = None
    if version is not None:
        lines.append(
            f"The pool's derived version stands at {version}: the "
            "position the completed entry is judged by. The entry "
            "carries the versionless working name — its number is "
            "the landing step's assignment, never a copy made by hand."
        )
    return None, None, _refuse(
        ctx, "entry-scaffolded", lines, entry=name
    )


def _standing_pr_url(repo: str, branch: str) -> str:
    """The branch's standing open PR's URL, or "" where none
    stands. A re-submission's form (GR #3076's landing act):
    the branch was pushed in this act, so a PR already
    standing on it stands updated by that push — its head is
    the pushed branch — and the submission takes it as its
    reference instead of dying at an open gh refuses."""
    read = _gh_json(
        "pr", "list", "--repo", repo, "--head", branch,
        "--state", "open", "--json", "number,url",
    )
    if isinstance(read, list) and read and isinstance(read[0], dict):
        return str(read[0].get("url") or "").strip()
    return ""


def _register_interest(ctx, *, worker: str, desk: str, repo: str,
                       number: str, deployment: str):
    """The registration step (GR #3021's mechanism, the
    Author's amendment on this card): arm the submitting
    worker's interest in the opened PR's settling through
    the standing arming act — ``signal trigger-arm``'s own
    handler, resolved through the federated registry and
    called with a composed context, so the judge and the
    write are the standing act's own and core imports
    nothing of the signal package. The condition names the
    worker and the PR — in its name, its watch, and its
    delivery's summary — and delivers to the worker's desk.

    The watch stands on the verdict's settling (GR
    #3021's build): the pull-requests panel carries the
    row's composed verdict as data, and its
    ``verdict_settled`` standing — the verdict standing
    settled, green or red — is the field the condition
    names, its expected standing the boolean itself,
    composed here in-process as the handler carries it.
    The form this replaces watched the row's ``state``
    standing (``merged``): a completion the armed
    landings perform, standing in for a settling the
    watch could not name until the verdict stood as a
    field. The name and the delivery stand as they
    stood; a re-arm in this form restates a standing
    merged-watch on the same name as a new condition,
    by the arming act's own rule. The delivery states
    the settling, not the color: the woken seat re-reads
    the verdict for the color and the failing names —
    the consumption form, a wake and a re-read.
    Returns (armed, name, reason): on a failure the reason
    carries the arming act's own words where it spoke."""
    name = (
        f"pr-settling-{worker}-"
        f"{repo.rsplit('/', 1)[-1].lower()}-{number}"
    )
    summary = (
        f"{worker} — {repo}#{number} has settled: the PR "
        "this submission opened stands at a verdict — "
        "wake and read it."
    )
    try:
        command = ctx.registry.get("signal", "trigger-arm")
    except (KeyError, AttributeError):
        return False, name, (
            "the signal toolset does not stand in this install, "
            "so the arming act cannot be reached"
        )
    module_name, _, func_name = command.handler.partition(":")
    try:
        handler = getattr(importlib.import_module(module_name), func_name)
    except (ImportError, AttributeError) as exc:
        return False, name, f"the arming act could not be loaded: {exc}"
    child_args = SimpleNamespace(
        name=name,
        panel="pull_requests",
        repo=repo,
        number=int(number),
        watch_name=None,
        field="verdict_settled",
        equals=True,
        desk=desk,
        kind="pr.settled",
        summary=summary,
        dsn=None,
        deployment=deployment or None,
    )
    out = Reporter(io.StringIO())
    child = Context(command, child_args, out, ctx.registry)
    try:
        status, _fields = handler(child)
    except Exception as exc:  # the arming act's own failure face
        return False, name, f"the arming act failed: {exc}"
    if status != "PASS":
        spoken = "; ".join(line for line in out.buffered if line)
        return False, name, spoken or "the arming act did not stand"
    return True, name, ""


def _card_field_step(ctx, repo: str, issue) -> dict:
    """The submission's field step (GR #3188): the
    course card's Priority field set from the priority
    the card itself states, and its Severity field
    likewise where the card states a severity. A card
    states its priority on two faces in the crossing
    window: its field, where one stands — the field
    governs (GR #3185) — and its ``priority:`` label,
    the field's carriage until GR #3189 retires it;
    the step reads the field first and the label
    beside it, so a card filed in either era's form is
    read whole. The submission is the standing act
    that touches the card beside its filing; the field
    is set here so the card stands with its field set,
    its standing reported in the result beside the arms.

    The step names what it cannot set, in plain words,
    in the lines and the result both: a branch naming
    no card, a card stating no priority, a set the
    platform refuses. An unset field is a visible empty
    slot on the card's face — never a silent absence
    dressed as set. Returns the result's field entries:
    ``priority_field`` (and ``severity_field`` where the
    card carries a severity) — the standing's name, or
    the not-set naming."""
    if issue is None:
        ctx.out.line(
            "Priority field: not set — the branch names "
            "no card, so no card's field stands to set.")
        return {"priority_field": "not-set — the branch "
                "names no card"}
    read = _gh_json(
        "issue", "view", str(issue), "--repo", repo,
        "--json", "labels")
    labels: list[str] = []
    if isinstance(read, dict):
        labels = [
            str(label.get("name") or "")
            for label in read.get("labels") or []
            if isinstance(label, dict)
        ]
    entries: dict = {}
    for field, prefix in (("Priority", "priority:"),
                          ("Severity", "severity:")):
        key = f"{field.lower()}_field"
        labelled = next(
            (label[len(prefix):] for label in labels
             if label.startswith(prefix) and label[len(prefix):]),
            "")
        try:
            standing_now = _field_standing(repo, issue, field)
            stated = standing_now or labelled
            if not stated:
                if field == "Priority":
                    ctx.out.line(
                        f"Priority field: not set — card "
                        f"#{issue} states no priority; its "
                        "field stands empty, named here "
                        "rather than dressed as set.")
                    entries[key] = ("unset — the card states "
                                    "no priority")
                continue
            standing = _set_issue_field(repo, issue, field, stated)
        except Exception as exc:  # the platform's refusal, named
            ctx.out.line(f"{field} field: not set — {exc}")
            entries[key] = f"not-set — {exc}"
            continue
        ctx.out.line(
            f"{field} field: card #{issue}'s field stands "
            f"at {standing} (the submission's act).")
        entries[key] = standing
    return entries


def pr_submit(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status pr-submit``: the
    submission as one act — the change set derived against
    the base, the changelog entry ensured and checked as a
    step of the act, then the push and the PR open through
    the standing seams, the PR's reference the result — a
    re-submission taking the branch's standing PR as its
    reference, the push its update."""
    args = ctx.args
    root = _root(ctx)
    _rc, out, _err = _git(root, "branch", "--show-current")
    branch = out.strip()
    if not branch:
        return _refuse(
            ctx,
            "no-branch",
            ["PR submit refused: this tree stands on no branch "
             "(a detached HEAD names nothing to submit). Check out "
             "the change's branch and run the submission again."],
        )
    base_ref = str(getattr(args, "base_ref", "") or "").strip()
    if not base_ref:
        base_ref, standalone, problem = _discover_base_ref(root)
        if problem:
            return _refuse(ctx, "no-base-ref", [f"PR submit refused: {problem}"])
        if standalone or not base_ref:
            return _refuse(
                ctx,
                "no-remote",
                ["PR submit refused: this tree has no remote, so no "
                 "base stands to derive the change set against and "
                 "no remote stands to push to. A submission is a "
                 "remote act; nothing was submitted."],
            )
    base_branch = base_ref.removeprefix("origin/")
    issue, _words = branch_facts(branch)
    # The submission carries commits, not dirt — the one
    # exemption is the change's own entry file, whose standing
    # the entry step reads.
    dirty = _porcelain_paths(root)
    outside = [
        path
        for path in dirty
        if not (_is_entry_path(path) and not path.endswith("/README.md"))
    ]
    if outside:
        return _refuse(
            ctx,
            "tree-not-clean",
            ["PR submit refused: the working tree carries "
             "uncommitted changes the submission cannot carry — "
             "it submits the branch's commits, and only those:"]
            + [f"  {path}" for path in sorted(outside)]
            + ["Commit the change (or set it aside) and run the "
               "submission again. Nothing was pushed or opened."],
        )
    cs, refusal = _derive(ctx, root, base_ref)
    if refusal is not None:
        return refusal
    entry = None
    release_shape = bool(cs.removed and cs.changelog_changed)
    if cs.entries_required and not release_shape:
        if cs.touched and any(
            _is_entry_path(path) and not path.endswith("/README.md")
            for path in dirty
        ):
            return _refuse(
                ctx,
                "entries-standing",
                ["PR submit refused: the change carries its entry "
                 "in its commits, and another entry stands "
                 "uncommitted in this tree — an entry for another "
                 "change standing here enters this tree's pool "
                 "read and is not this submission's to carry. "
                 "Commit it with its own change, or set it aside."],
            )
        cs, entry, refusal = _ensure_entry(ctx, root, cs, branch, base_ref, args)
        if refusal is not None:
            return refusal
    # The check, as a step of the submission: a red check is
    # the submission's own failure, before any PR opens.
    verdict = check_changeset(cs)
    if verdict.ok:
        ctx.out.line(f"changelog check: the change set stands ({verdict.mode}).")
    else:
        ctx.out.line(
            "PR submit stopped: the change set's changelog check "
            "failed — the submission's own check step, before any "
            "push or PR:"
        )
        for problem in verdict.problems:
            ctx.out.line(f"  problem: {problem}")
        return "FAIL", {
            "state": "check-failed",
            "problems": len(verdict.problems),
            "branch": branch,
        }
    for name, position in sorted(verdict.positions.items()):
        ctx.out.line(
            f"{name}: judged by its position-to-be, {position} — "
            "the label the landing step assigns if the chain "
            "stands as read."
        )
    repo = str(getattr(args, "repo", "") or "").strip()
    if not repo:
        _rc, remote_url, _err = _git(root, "remote", "get-url", "origin")
        repo = repo_from_remote(remote_url) or ""
    if not repo:
        return _refuse(
            ctx,
            "no-repo",
            ["PR submit refused: the repo could not be read from "
             "this tree's origin remote. Name it with --repo "
             "OWNER/REPO. Nothing was pushed or opened."],
            branch=branch,
        )
    rc, _out, err = _git(
        root, "push", "--set-upstream", "origin", branch, timeout=300
    )
    if rc != 0:
        reason = err.strip() or "git gave no reason"
        ctx.out.line(
            f"PR submit failed at the push: git push of {branch} "
            f"to origin did not stand: {reason}. No PR was opened."
        )
        return "FAIL", {
            "state": "push-failed",
            "branch": branch,
            "repo": repo,
        }
    ctx.out.line(f"pushed: {branch} to origin.")
    title = str(getattr(args, "title", "") or "").strip()
    if not title and issue is not None:
        read = _gh_json(
            "issue", "view", str(issue), "--repo", repo, "--json", "title"
        )
        if isinstance(read, dict):
            title = str(read.get("title") or "").strip()
    if not title:
        return _refuse(
            ctx,
            "no-title",
            ["PR submit refused: no PR title stands — none was "
             "given with --title, and the branch's issue title "
             "could not be read through gh. The branch stands "
             "pushed; name the title and run the submission "
             "again, and it opens the PR."],
            branch=branch,
            repo=repo,
        )
    body = str(getattr(args, "body", "") or "")
    body_file = str(getattr(args, "body_file", "") or "").strip()
    if not body and body_file:
        try:
            body = Path(body_file).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return _refuse(
                ctx,
                "body-unreadable",
                [f"PR submit refused: the body file {body_file} is "
                 "not readable. The branch stands pushed; name a "
                 "readable --body-file (or --body) and run again."],
                branch=branch,
                repo=repo,
            )
    if not body:
        parts = []
        if entry is not None and entry.summary:
            parts.append(entry.summary)
        if issue is not None:
            parts.append(f"Closes #{issue}")
        body = "\n\n".join(parts) if parts else title
    url = _standing_pr_url(repo, branch)
    if url:
        ctx.out.line(
            f"standing: {url} — the branch's PR already stands; "
            "the push above is its update, and the submission "
            "registers against it."
        )
    else:
        opened = _gh(
            "pr", "create", "--repo", repo, "--head", branch,
            "--base", base_branch, "--title", title, "--body", body,
        )
        if not opened or not opened.strip():
            ctx.out.line(
                "PR submit failed at the open: gh pr create returned "
                "nothing. The branch stands pushed; run gh pr create "
                "by hand to read its words, or run the submission again."
            )
            return "FAIL", {
                "state": "pr-open-failed",
                "branch": branch,
                "repo": repo,
            }
        url = opened.strip().splitlines()[-1].strip()
    fields: dict = {
        "state": "submitted",
        "pr": url,
        "branch": branch,
        "base": base_branch,
        "repo": repo,
    }
    if entry is not None:
        fields["entry"] = entry.name
    if verdict.version is not None:
        fields["version"] = str(verdict.version)
    ctx.out.line(f"submitted: {url}")
    number = url.rstrip("/").rsplit("/", 1)[-1]
    # The field step, beside the arms in the result:
    # the course card's fields set from the priority
    # (and severity) the card itself states (GR #3188).
    fields.update(_card_field_step(ctx, repo, issue))
    if getattr(args, "auto_merge", False):
        armed = _gh(
            "pr", "merge", number, "--repo", repo, "--auto", "--merge"
        )
        if armed is None:
            fields["auto_merge"] = "not-armed"
            ctx.out.line(
                "auto-merge: the arming call failed through gh — "
                "the PR stands opened, unarmed; arm it by hand."
            )
        else:
            fields["auto_merge"] = "armed"
            ctx.out.line("auto-merge: armed.")
    # The registration, the act's final step: the submitting
    # worker's interest in the PR's settling, registered
    # inside the submission — no separate step stands for a
    # worker's memory to carry.
    worker = str(getattr(args, "worker", "") or "").strip()
    desk = str(getattr(args, "desk", "") or "").strip()
    if not worker:
        fields["registration"] = "none"
        ctx.out.line(
            "registration: no worker interest registered — no "
            "--worker named; a hand submission registers none."
        )
        return "PASS", fields
    if not desk:
        armed_ok, name, reason = False, None, (
            "no desk was named for the worker — the registration "
            "is addressed to the worker's desk; name it with --desk"
        )
        name = (
            f"pr-settling-{worker}-"
            f"{repo.rsplit('/', 1)[-1].lower()}-{number}"
        )
    else:
        armed_ok, name, reason = _register_interest(
            ctx,
            worker=worker,
            desk=desk,
            repo=repo,
            number=number,
            deployment=str(getattr(args, "deployment", "") or ""),
        )
    if not armed_ok:
        ctx.out.line(
            f"PR submit stands incomplete: {url} stands opened, "
            f"but {worker}'s interest in its settling could not "
            f"be registered: {reason}. The worker will not be "
            "woken at the settling; arm the interest by hand "
            "(gameright signal trigger-arm) or run the submission "
            "again once the arming stands."
        )
        return "FAIL", {
            "state": "registration-failed",
            "pr": url,
            "branch": branch,
            "base": base_branch,
            "repo": repo,
            "registration": "failed",
            "registration_name": name,
        }
    fields["registration"] = "armed"
    fields["registration_name"] = name
    ctx.out.line(
        f"registered: {worker}'s interest in {repo}#{number}'s "
        f"settling stands armed as {name} — the layer wakes "
        f"{desk} when the PR's verdict stands settled."
    )
    return "PASS", fields
