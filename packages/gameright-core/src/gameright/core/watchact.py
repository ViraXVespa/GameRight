"""watchact — the watcher's hands: the reconciliation
act the green-unmergeable transition triggers.

The Author's amendment (2026-12-14): "we should
probably have this system autocorrect/reconcile and
only flag when valid issues." The named transition is
not a flag for a human — it is the trigger for the
system to reconcile the PR itself:

- merge the base branch in;
- re-derive the baselines at landing — the seam to
  #661's landing derivation: until that surface lands,
  the default here composes the checks' own saves over
  the merged tree, seeded with the union of both sides'
  banked entries so every entry's raise record
  survives, exactly as #661's acceptance names;
- correct the changelog label at landing — the seam
  to #655's landing step: until that surface lands,
  the default here performs its transitional
  verify-and-correct, re-deriving a claimed label
  against the live chain through the changelog
  machinery's own expected-label derivation, anchored
  at the base ref (#564);
- push, and let CI re-settle on the reconciled head;
- record the act on the PR, with its evidence.

The routine main-moved case never reaches a human. A
flag fires only for a valid issue: a content conflict
the merge cannot take cleanly, checks red on the
reconciled tree (judged in ``watchverdict``, where the
settle is seen), a baseline recomputation beyond
measured growth (the owning save's refusal, carried
verbatim), or the reconciliation failing repeatedly
on the same PR. Every seam (git, re-derivation, label
correction, the PR record) is a parameter, so the act
is fixture-testable end to end over local git trees
with no live GitHub — #616's testing shape, extended
to the act the amendment adds.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from . import changelog, changelogpool, watch, watchverdict

# The baselines the landing re-derivation recomputes,
# by the check that owns each one's save (#661's set:
# the files the prove checks bank).
BASELINE_CHECKS = {
    "docs-baseline.json": "docs-size",
    "file-cap-baseline.json": "file-cap",
    "script-cap-baseline.json": "script-cap",
}
ENTRY_PREFIX = changelog.UNRELEASED_REL + "/"
RECONCILED = "reconciled"
RECONCILED_TITLE = "reconciled: base merged in"
CORRECTION_COMMIT = (
    "watch: reconciliation corrections — baselines "
    "re-derived at landing, changelog label corrected"
)


def _is_baseline(path: str) -> bool:
    return path.startswith("design/") and path.rsplit("/", 1)[-1] in BASELINE_CHECKS


def _is_entry(path: str) -> bool:
    return path.startswith(ENTRY_PREFIX) and path.endswith(".md")


class Git:
    """The act's git hands, over one checkout of the
    PR's branch. Every method is a thin subprocess
    call; tests drive the real thing over local trees
    (a local bare remote stands in for the host)."""

    def __init__(self, checkout) -> None:
        self.root = Path(checkout).expanduser()

    def _run(self, *args: str) -> tuple[int, str, str]:
        proc = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout, proc.stderr

    def rev_parse(self, ref: str) -> str:
        rc, out, _ = self._run("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        return out.strip() if rc == 0 else ""

    def fetch(self) -> bool:
        rc, _, _ = self._run("fetch", "origin")
        return rc == 0

    def checkout(self, ref: str) -> bool:
        rc, _, _ = self._run("checkout", ref)
        return rc == 0

    def dirty(self) -> bool:
        _, out, _ = self._run("status", "--porcelain")
        return bool(out.strip())

    def diff_names(self, a: str, b: str) -> list[str]:
        _, out, _ = self._run("diff", "--name-only", f"{a}...{b}")
        return [line for line in out.splitlines() if line]

    def diff_name_status(self, a: str, b: str) -> str:
        _, out, _ = self._run("diff", "--name-status", f"{a}...{b}")
        return out

    def merge(self, ref: str) -> tuple[bool, list[str]]:
        rc, _, _ = self._run("merge", "--no-edit", ref)
        if rc == 0:
            return True, []
        return False, sorted(self.conflicted())

    def conflicted(self) -> dict[str, set[int]]:
        """Conflicted paths with the stages standing for
        each: {1 base, 2 ours, 3 theirs}; an add/add
        conflict stands as {2, 3} with no stage 1."""
        _, out, _ = self._run("ls-files", "-u")
        found: dict[str, set[int]] = {}
        for line in out.splitlines():
            meta, _, path = line.partition("\t")
            parts = meta.split()
            if len(parts) >= 3 and path:
                found.setdefault(path, set()).add(int(parts[2]))
        return found

    def stage_text(self, path: str, stage: int) -> str | None:
        rc, out, _ = self._run("show", f":{stage}:{path}")
        return out if rc == 0 else None

    def write(self, rel: str, text: str) -> None:
        target = self.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def add(self, *paths: str) -> None:
        if paths:
            self._run("add", "--", *paths)

    def add_all(self) -> None:
        self._run("add", "-A")

    def remove_file(self, rel: str) -> None:
        target = self.root / rel
        if target.exists():
            target.unlink()
        self._run("add", "-A", "--", rel)

    def commit_no_edit(self) -> bool:
        rc, _, _ = self._run("commit", "--no-edit")
        return rc == 0

    def commit(self, message: str) -> bool:
        rc, _, _ = self._run("commit", "-m", message)
        return rc == 0

    def abort_merge(self) -> None:
        self._run("merge", "--abort")

    def push(self, ref: str) -> tuple[bool, str]:
        rc, _, err = self._run("push", "origin", ref)
        return rc == 0, err.strip()


def _union_baseline(ours: str, theirs: str) -> str | None:
    """The union of two banked baseline versions: every
    entry either side carries, at the larger banked
    size, with both sides' raise records — so the
    landing re-derivation starts from everything any
    landing measured, and a raise beyond that is the
    refusal #661 names. None when either side is not
    the baseline shape (a list of path/bytes entries):
    the merge then judges it a content conflict."""
    try:
        left, right = json.loads(ours), json.loads(theirs)
    except json.JSONDecodeError:
        return None
    if not isinstance(left, list) or not isinstance(right, list):
        return None
    merged: dict[str, dict] = {}
    for side in (left, right):
        for entry in side:
            if not isinstance(entry, dict) or "path" not in entry or "bytes" not in entry:
                return None
            standing = merged.get(entry["path"])
            if standing is None:
                merged[entry["path"]] = {
                    "path": entry["path"],
                    "bytes": entry["bytes"],
                    "raises": list(entry.get("raises") or []),
                }
                continue
            standing["bytes"] = max(standing["bytes"], entry["bytes"])
            seen = {(r.get("from"), r.get("to"), r.get("issue")) for r in standing["raises"]}
            for record in entry.get("raises") or []:
                key = (record.get("from"), record.get("to"), record.get("issue"))
                if key not in seen:
                    standing["raises"].append(record)
                    seen.add(key)
    rows = [merged[path] for path in sorted(merged)]
    return json.dumps(rows, indent=1) + "\n"


def plan_label_corrections(git: Git, base_ref: str, branch_entries: list[str]) -> dict[str, str]:
    """#655's seam — the transitional verify-and-correct:
    for each changelog entry the branch carries, the
    label the live chain assigns it, derived through
    the changelog machinery's own expected label
    anchored at the base ref (#564). Returns
    {old path: corrected path} for the entries whose
    claimed label the chain has taken. Sequential repos
    only: pooled mode derives one version for the whole
    pool, so no label can go stale (#655's boundary).
    When #655's landing step lands, this seam re-points
    at it; the act's shape does not change."""
    if not branch_entries:
        return {}
    mode, problem = changelogpool.read_mode(git.root / "changelog")
    if problem or mode != "sequential":
        return {}
    try:
        cs = changelog.gather_changeset(
            git.root, git.diff_name_status(base_ref, "HEAD"), base_ref
        )
    except changelogpool.EntryError:
        return {}
    pending = {entry.name: entry for entry in cs.pending}
    corrections: dict[str, str] = {}
    for rel in branch_entries:
        entry = pending.get(rel.rsplit("/", 1)[-1])
        if entry is None:
            continue
        expected = changelog.expected_label(cs.base, cs.base_pending, entry)
        if str(expected) != str(entry.label):
            corrections[rel] = f"{changelog.UNRELEASED_REL}/{expected}-{entry.slug}.md"
    return corrections


def default_rederive(checkout) -> tuple[list[str], list[str], str | None]:
    """#661's seam — the landing re-derivation: run
    each baseline's owning check's own save over the
    merged tree. Returns (re-derived, skipped,
    refusal): a save that refuses — a recomputation
    beyond measured growth — comes back as the refusal
    text, and the act flags it rather than pushing
    past it. When #661's derivation surface lands,
    this seam re-points at it."""
    root = Path(checkout).expanduser()
    derived: list[str] = []
    skipped: list[str] = []
    design = root / "design"
    if not design.is_dir():
        return derived, skipped, None
    cli = Path(sys.executable).with_name("gameright")
    program = [str(cli)] if cli.exists() else ["gameright"]
    for path in sorted(design.glob("*-baseline.json")):
        rel = f"design/{path.name}"
        check = BASELINE_CHECKS.get(path.name)
        if check is None:
            skipped.append(rel)
            continue
        proc = subprocess.run(
            [*program, "prove", check, "--save-baseline", rel],
            cwd=root, capture_output=True, text=True,
        )
        if proc.returncode != 0 or "RESULT FAIL" in proc.stdout:
            lines = [line for line in proc.stdout.splitlines() if line.strip()]
            tail = lines[-1] if lines else "no output"
            return derived, skipped, (
                f"the {check} baseline re-derivation at landing refused: {tail}"
            )
        derived.append(rel)
    return derived, skipped, None


def default_record(repo: str, pr: int, text: str) -> bool:
    """The act's record on the PR: one comment carrying
    the act and its evidence, the way a desk's acts
    stand on the record."""
    proc = subprocess.run(
        ["gh", "pr", "comment", str(pr), "--repo", repo, "--body", text],
        capture_output=True, text=True,
    )
    return proc.returncode == 0


def _flag_failure(state, entry, sha, flag, issue, events, now) -> dict:
    """Count a failed reconciliation and fire its flag:
    the flag names the valid issue, and the count is
    what a later trigger reads for the repetition."""
    watchverdict.note_reconcile_failure(state, entry["repo"], int(entry["pr"]), flag, now)
    record = watchverdict.flag_event(state, entry, sha, flag, issue, "reconcile-act", now)
    if record is not None:
        events.append(record)
    return {"acted": False, "reason": "flagged", "flag": flag}


def reconcile_act(state, entry, *, pr_read, checkout, git=None, rederive=None,
                  correct_label=None, record=None, now=None) -> tuple[list[dict], dict]:
    """Perform the reconciliation for one registered
    PR whose settled-green head stands conflicting.
    Returns (events, outcome): the events the act fires
    (the transition it completes, its own reconciled
    record, or a flag), and the outcome the command
    reports. The verdict core is never consulted and
    never touched — the act reads the mergeable fact
    and the fired ledger, nothing else."""
    repo, pr = entry["repo"], int(entry["pr"])
    pr_obj = pr_read.get("pull_request") if isinstance(pr_read, dict) else None
    if not isinstance(pr_obj, dict):
        pr_obj = pr_read if isinstance(pr_read, dict) else {}
    value = watchverdict.mergeable_from_pr(pr_obj)
    if value != "conflicting":
        return [], {"acted": False, "reason": "not-conflicting", "mergeable": value}
    head = pr_obj.get("head") or {}
    sha = head.get("sha") or ""
    events: list[dict] = []
    watchverdict.note_mergeable(state, repo, pr, value, sha)
    events.extend(watchverdict._unmergeable_transition(state, entry, sha, "reconcile-act", now))
    if f"{repo}|{pr}|{sha}|{watchverdict.UNMERGEABLE}" not in state["fired"]:
        return events, {"acted": False, "reason": "not-triggered"}
    failures = watchverdict.reconcile_failure_count(state, repo, pr)
    if failures >= watchverdict.MAX_RECONCILE_FAILURES:
        last = (state.get("reconcile_failures") or {}).get(f"{repo}|{pr}", {})
        record = watchverdict.flag_event(
            state, entry, sha, watchverdict.FLAG_REPEATED_FAILURE,
            f"the reconciliation has failed {failures} times on this PR "
            f"(last: {last.get('last_flag') or 'the act itself'}); "
            "it is not retried automatically",
            "reconcile-act", now,
        )
        if record is not None:
            events.append(record)
        return events, {"acted": False, "reason": "flagged", "flag": watchverdict.FLAG_REPEATED_FAILURE}

    git = git if git is not None else Git(checkout)
    rederive = rederive if rederive is not None else default_rederive
    correct_label = correct_label if correct_label is not None else plan_label_corrections
    record = record if record is not None else default_record
    head_ref = head.get("ref") or entry.get("branch") or ""
    base_name = (pr_obj.get("base") or {}).get("ref") or "main"
    base_ref = f"origin/{base_name}"
    if not head_ref or not git.fetch() or not git.checkout(head_ref):
        watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
        return events, {"acted": False, "reason": "checkout-failed"}
    pre = git.rev_parse("HEAD")
    if pre != sha:
        return events, {"acted": False, "reason": "head-moved", "head": pre}

    branch_entries = [p for p in git.diff_names(base_ref, "HEAD") if _is_entry(p)]
    corrections = correct_label(git, base_ref, branch_entries)
    applied: set[str] = set()
    merged, conflicts = git.merge(base_ref)
    if not merged:
        stages = git.conflicted()
        content = [
            path for path in conflicts
            if not _is_baseline(path)
            and not (_is_entry(path) and stages.get(path) == {2, 3})
        ]
        if content:
            git.abort_merge()
            outcome = _flag_failure(
                state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                "a content conflict the merge cannot take cleanly: " + ", ".join(content),
                events, now,
            )
            return events, outcome
        for path in conflicts:
            if _is_baseline(path):
                union = _union_baseline(
                    git.stage_text(path, 2) or "", git.stage_text(path, 3) or ""
                )
                if union is None:
                    git.abort_merge()
                    outcome = _flag_failure(
                        state, entry, sha, watchverdict.FLAG_CONTENT_CONFLICT,
                        f"the baseline at {path} conflicted in a shape the "
                        "landing re-derivation cannot recompute",
                        events, now,
                    )
                    return events, outcome
                git.write(path, union)
                git.add(path)
            else:  # an entry add/add: the landed entry keeps the name;
                # the branch's entry takes its corrected label. Both
                # stage texts are read before the add clears the stages.
                ours_text = git.stage_text(path, 2) or ""
                theirs_text = git.stage_text(path, 3) or ""
                git.write(path, theirs_text)
                git.add(path)
                target = corrections.get(path)
                if target and target != path:
                    git.write(target, ours_text)
                    git.add(target)
                    applied.add(path)
        if not git.commit_no_edit():
            watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
            return events, {"acted": False, "reason": "commit-failed"}
    elif git.rev_parse("HEAD") == pre:
        return events, {"acted": False, "reason": "already-up-to-date"}

    derived, skipped, refusal = rederive(git.root)
    if refusal is not None:
        outcome = _flag_failure(
            state, entry, sha, watchverdict.FLAG_BASELINE_BEYOND_GROWTH,
            refusal, events, now,
        )
        return events, outcome

    renames: list[tuple[str, str]] = []
    for old, new in sorted(corrections.items()):
        if old in applied or old == new:
            continue
        source = git.root / old
        if source.is_file():
            git.write(new, source.read_text(encoding="utf-8"))
            git.remove_file(old)
            renames.append((old, new))
    if git.dirty():
        git.add_all()
        if not git.commit(CORRECTION_COMMIT):
            watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
            return events, {"acted": False, "reason": "commit-failed"}

    new_head = git.rev_parse("HEAD")
    ok, err = git.push(head_ref)
    if not ok:
        watchverdict.note_reconcile_failure(state, repo, pr, "act-failed", now)
        return events, {"acted": False, "reason": "push-failed", "detail": err.splitlines()[-1] if err else ""}

    watchverdict.note_reconciled(state, repo, pr, new_head)
    lines = [
        "Reconciliation act — the watcher system, on the green-unmergeable transition.",
        "",
        f"- merged {base_ref} ({git.rev_parse(base_ref)}) into {head_ref} at {sha}",
    ]
    if derived:
        lines.append(
            "- baselines re-derived at landing (the checks' own saves over "
            "the merged tree): " + ", ".join(derived)
        )
    for old, new in renames + [(o, corrections[o]) for o in sorted(applied)]:
        lines.append(f"- changelog label corrected: {old} → {new} (the chain moved)")
    lines.append(f"- new head: {new_head} — CI re-settles on the reconciled head.")
    recorded = record(repo, pr, "\n".join(lines))
    events.append({
        "kind": watchverdict.EVENT_KIND,
        "version": watchverdict.EVENT_VERSION,
        "repo": repo,
        "pr": pr,
        "head_sha": new_head,
        "verdict": "",
        "mergeable": "conflicting",
        "transition": RECONCILED,
        "title": RECONCILED_TITLE,
        "remedy": "CI re-settles on the reconciled head",
        "from_head": sha,
        "merged_base": base_ref,
        "rederived": derived,
        "renames": [{"from": o, "to": n} for o, n in renames] +
                   [{"from": o, "to": corrections[o]} for o in sorted(applied)],
        "destination": entry["destination"],
        "source": "reconcile-act",
        "fired_at": watchverdict._iso(now),
    })
    outcome = {"acted": True, "head": new_head, "recorded": recorded}
    return events, outcome


def reconcile_act_command(ctx) -> tuple[str, dict]:
    """Handler for ``gameright watch reconcile-act``:
    perform the reconciliation for one registered PR
    from a saved PR read and a checkout of its branch,
    firing the act's events into the sink."""
    repo, pr, problem = watch._repo_pr(ctx)
    if problem:
        return watch._refusal(ctx, [f"watch reconcile-act: {problem} Nothing was written."], "bad-registration")
    checkout = str(getattr(ctx.args, "checkout", "") or "")
    if not checkout:
        return watch._refusal(ctx, ["watch reconcile-act names the checkout of the PR's branch (--checkout). Nothing was written."], "bad-registration")
    path = watch.state_path(ctx)
    state, problem = watch.load_state(path)
    if problem:
        return watch._refusal(ctx, [f"watch reconcile-act: {problem} Nothing was written."], "bad-state")
    entry = watchverdict.find_registration(state, repo, pr)
    if entry is None:
        return watch._refusal(
            ctx,
            [f"watch reconcile-act: {repo} #{pr} is not registered; register it first. Nothing was written."],
            "not-registered",
        )
    read_arg = str(getattr(ctx.args, "pr_read", "") or "")
    try:
        pr_read = json.loads(Path(read_arg).expanduser().read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return watch._refusal(ctx, [f"watch reconcile-act: the PR read at {read_arg} cannot be read ({exc})."], "bad-read")
    if not isinstance(pr_read, dict):
        return watch._refusal(ctx, [f"watch reconcile-act: the PR read at {read_arg} is not a pull-request read (no object at its head)."], "bad-read")
    events, outcome = reconcile_act(state, entry, pr_read=pr_read, checkout=checkout)
    watch.save_state(path, state)
    sink = str(getattr(ctx.args, "sink", "") or "")
    if events and sink:
        watch.append_events(Path(sink).expanduser(), events)
    fields = {"repo": repo, "pr": pr, "events": len(events), "acted": outcome["acted"]}
    if outcome["acted"]:
        ctx.out.line(
            f"reconciled: {repo} #{pr} — base merged in; new head {outcome['head']}; "
            "CI re-settles on the reconciled head."
        )
        fields["head"] = outcome["head"]
        return "PASS", fields
    reason = outcome["reason"]
    if reason == "flagged":
        flag = next(e for e in events if e.get("transition") == watchverdict.FLAG_TRANSITION)
        ctx.out.line(f"flags: {flag['flag']} for {repo} #{pr} — issue: {flag['issue']}")
        fields["flag"] = outcome["flag"]
        return "PASS", fields
    if reason in ("checkout-failed", "commit-failed", "push-failed"):
        ctx.out.line(f"watch reconcile-act: the act failed ({reason}) for {repo} #{pr}; the failure is counted in the watch state.")
        fields["error"] = reason
        return "FAIL", fields
    ctx.out.line(f"watch reconcile-act: nothing to reconcile for {repo} #{pr} ({reason}).")
    fields["reason"] = reason
    return "INFO", fields
