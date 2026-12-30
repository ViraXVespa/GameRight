from __future__ import annotations
import subprocess
from pathlib import Path
from .. import readonly
from ..found import Found, RootRefusal
from .records import ABOUT_HANDLER, Judge, judge_for


def _git(path: Path, *args: str) -> tuple[int, str]:
    """(returncode, stdout) for one git read at path; (-1, "")
    when git itself cannot be run."""
    try:
        result = subprocess.run(
            ["git", "-C", str(path), *args],
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.SubprocessError):
        return -1, ""
    return result.returncode, result.stdout


def source_head(judge: Judge) -> str | None:
    """The head commit of the checkout the judge's install
    records as its source, or None when the install records
    no source or the source's head cannot be read (no git
    tree stands there, or git cannot run)."""
    if judge.source is None:
        return None
    code, out = _git(judge.source, "rev-parse", "--verify", "--quiet", "HEAD")
    if code != 0:
        return None
    return out.strip() or None


def source_standing_head(judge: Judge) -> str | None:
    """The standing head of the judge's own repo line, read
    from the source checkout's remote-tracking refs: the
    upstream of the branch the checkout stands on where one
    is configured, else the checkout's ``origin/HEAD``. None
    when the install records no source, no such ref stands,
    or the ref cannot be read. The read is a local git read
    and reaches no network, so its freshness is the
    checkout's own refresh act's standing: a line stands at
    its last fetch, and the head read here is named in the
    verdict's fields wherever the foreign weighing uses it,
    so the ground is always inspectable."""
    if judge.source is None:
        return None
    for ref in ("@{upstream}^{commit}", "origin/HEAD^{commit}"):
        code, out = _git(
            judge.source, "rev-parse", "--verify", "--quiet", ref
        )
        if code == 0 and out.strip():
            return out.strip()
    return None


def _foreign_currency(judge: Judge, head: str) -> str:
    """The currency of a cross-repo judgment, weighed on the
    judge's own line (issue #2876): ``foreign-current`` when
    the source head stands at its own repo's standing head,
    or ahead of it (the readers are the newer form, as in
    the same-repo ahead case); ``foreign-stale`` when it
    stands behind it; ``unknown`` when the standing head
    cannot be read, or the checkout's line has diverged from
    its own repo's line — provenance the read cannot
    establish, named as in the same-repo form."""
    standing = source_standing_head(judge)
    if standing is None:
        return "unknown"
    if standing == head:
        return "foreign-current"
    behind, _ = _git(
        judge.source, "merge-base", "--is-ancestor", head, standing
    )
    if behind == 0:
        return "foreign-stale"
    ahead, _ = _git(
        judge.source, "merge-base", "--is-ancestor", standing, head
    )
    if ahead == 0:
        return "foreign-current"
    return "unknown"


def judge_currency(
    judge: Judge, root: Path
) -> tuple[str, str | None, str | None]:
    """(currency, source_head, tree_head) — the judging
    install's standing against the tree under judgment at
    root, weighed in the tree's own history:

    - ``current`` — the source head is the tree's head, or
      stands ahead of it (the judge's readers are the newer
      form; the readers read older declarations by design,
      so an ahead judge judges an older tree soundly);
    - ``stale`` — the source head stands behind the tree's
      head on the tree's own line: landings the tree carries
      changed — or may have changed — the readers this judge
      reads the tree's declarations with, so its verdicts are
      the instrument's findings, not the tree's;
    - ``foreign-current`` / ``foreign-stale`` — the tree
      stands in another repo than the judge's source (the
      source head is not a commit in the tree's repository
      at all), so the tree's history cannot weigh the judge:
      the currency is weighed on the judge's own line, the
      source head against its own repo's standing head
      (``source_standing_head``), current or stale in that
      form (issue #2876);
    - ``unknown`` — either head cannot be read, or the two
      stand on lines neither contains (a diverged checkout,
      a foreign weighing whose standing head cannot be
      read): provenance the read cannot establish is named,
      never silently weighed as current.
    """
    code, out = _git(root, "rev-parse", "--verify", "--quiet", "HEAD")
    tree_head = out.strip() if code == 0 and out.strip() else None
    head = source_head(judge)
    if head is None or tree_head is None:
        return "unknown", head, tree_head
    if head == tree_head:
        return "current", head, tree_head
    behind, _ = _git(root, "merge-base", "--is-ancestor", head, tree_head)
    if behind == 0:
        return "stale", head, tree_head
    ahead, _ = _git(root, "merge-base", "--is-ancestor", tree_head, head)
    if ahead == 0:
        return "current", head, tree_head
    # Neither head contains the other. Where the source head
    # does not stand as a commit in the tree's repository at
    # all, the tree stands in another repo — the composition's
    # chaining step judging a DepthDriver tree with the
    # GameRight install is the standing case — and the
    # currency is weighed on the judge's own line. Where it
    # does stand, the two are diverged lines of one repo:
    # the standing unknown.
    code, _ = _git(root, "cat-file", "-e", f"{head}^{{commit}}")
    if code == 0:
        return "unknown", head, tree_head
    return _foreign_currency(judge, head), head, tree_head


def is_verdict_command(command) -> bool:
    """Whether a command's dispatch is gated: the prove group's
    commands, the shared about listing exempt."""
    return command.group == "prove" and command.handler != ABOUT_HANDLER


def verdict_fields(judge: Judge) -> dict:
    """The RESULT fields a gated verdict carries: its judge, named."""
    return {
        "judged_by": judge.dist,
        "judge_version": judge.version,
        "judge_via": judge.via,
    }


def dispatch(command, handler, ctx) -> tuple[str, dict]:
    """Invoke one command's handler under the dispatch gates.

    The shared handler-invocation layer: the CLI and the MCP server
    both call the handler through here, so a verdict is gated and
    stamped identically by either door (issue #533). A gated command
    whose judge cannot be named refuses in plain words before the
    handler runs; a gated verdict that runs carries its judge in
    its fields; a handler's no-root refusal (``RootRefusal``)
    answers the same way. Ungated commands pass through untouched,
    and a handler that gates itself (the doc roadmap ``check``) is
    never stamped twice — the gate binds only the prove group.

    Ahead of it stands the read-only posture's gate
    (``readonly.gate``, issue #1123): on a tree whose scenario
    block records ``read_only: true``, an acting call takes its
    stated read form (the gate forces the form's arguments
    and says so) or stands down by name, before any handler
    runs — so no acting surface writes on a read-only tree by
    accident of never having been asked, by either door.
    """
    posture = readonly.gate(command, ctx)
    if posture is not None:
        ctx.out.extend(posture.lines)
        return posture.status, posture.fields
    gated = is_verdict_command(command)
    identity = None
    if gated:
        module_name = command.handler.partition(":")[0]
        identity = judge_for(module_name)
        if identity is None:
            refusal = unnamed_refusal(command, module_name)
            ctx.out.extend(refusal.lines)
            return refusal.status, refusal.fields
    try:
        status, fields = handler(ctx)
    except RootRefusal as exc:
        # The no-root refusal (issue #137), same words by either door.
        ctx.out.line(str(exc))
        return "FAIL", {"error": "no-root"}
    if gated:
        fields = {**fields, **verdict_fields(identity)}
    # #1942: sizes, by the surface.
    if command.id in ("prove file-cap", "prove docs-size", "prove script-cap", "prove baselines"):
        try:
            from gameright.prove.surfacegate import quiet_for_surface
        except ImportError:
            quiet_for_surface = None
        if quiet_for_surface is not None:
            root = Path(getattr(ctx.args, "root", None) or ".")
            status, kept, fields = quiet_for_surface(root, status, list(getattr(ctx.out, "_lines", [])), fields)
            if hasattr(ctx.out, "_lines"):
                ctx.out._lines[:] = kept
    return status, fields


def unnamed_refusal(command, module_name: str) -> Found:
    """The gate's refusal, in plain words, before any handler runs:
    no PASS can be minted by code nobody can name."""
    return Found(
        lines=[
            f"{command.id}: this check cannot run here — no installed "
            f"GameRight distribution carries its handler module "
            f"({module_name}), so a verdict from this code would name "
            "no install.",
            "A verdict that cannot name the install that produced it "
            "is not a verdict (the judging-installs gate, incorporation "
            "item 5): run the check from an installed distribution — a "
            "pip install of the toolsets — not from a bare source tree.",
        ],
        status="FAIL",
        fields={"error": "judge-unnamed", "handler": module_name},
    )
