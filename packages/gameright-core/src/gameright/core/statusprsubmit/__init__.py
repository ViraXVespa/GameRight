"""``gameright status pr-submit``: the PR submission as one
tooling act, the changelog inside it (issue #3035).

The Author's commission: "can we make the changelog part of
the PR submission tooling in GameRight? Like, part of the
same steps." Before this command the tooling's PR surface
was read-only (``status pr-verify``) and PRs were opened by
hand, with the changelog a hand-fed gate beside the manual
act: the check consumed a name-status diff its author made
by hand, the entry was authored as a separate remembered
step, and nothing connected the two acts — the documented
procedure (a changelog entry written before the PR opens)
was carried by the author's memory. This command is the
procedure's new carrier; its substance stands unchanged.

Given the tree and its branch, the act runs in order:

- **Derive.** The base ref is ``--base-ref`` or the
  changelog family's own discovery (``origin/HEAD``, else
  ``origin/main``; a remote with no discoverable base
  refuses, as ``changelog next`` refuses — never a silent
  partial read). The change set is the three-dot name-status
  diff against that base — the form CI's changelog job
  already runs — computed in the act through the shared git
  runner. No hand-made diff file stands anywhere in the
  flow.
- **Ensure.** The change's changelog entry stands inside
  the act or the submission does not proceed. Absent one,
  the act scaffolds it — the versionless working name from
  the branch's issue and words, the three required headers
  at their placeholders, the summary a placeholder — and
  refuses, naming what to complete: the words are the
  author's, the mechanics the tool's. An entry stands
  uncompleted while any scaffold placeholder stands in it
  or the entry parser refuses it, and the refusal names
  each site. A completed entry standing uncommitted in the
  tree is committed by the act alone, and the change set
  re-derived, so what is checked is exactly what is pushed.
  The submission carries commits, not dirt: uncommitted
  changes outside the entry file refuse the act, naming the
  paths. A tree whose changelog declaration stands
  ``entries: off`` idles the step, and a release-shaped
  change set (entries removed, CHANGELOG.md changed) is
  judged as a release, never scaffolded for.
- **Check.** The family's change-set check
  (``gather_changeset`` + ``check_changeset``, the pair the
  ``doc changelog check`` handler calls) runs over the
  derived diff as a step of the submission: a red check is
  the submission's own failure, printed as such, before any
  push or PR opens.
- **Submit.** Push through the shared git runner, then the
  PR open through the shared gh seam. The repo derives from
  the origin remote's URL (``--repo`` overrides); the title
  is ``--title`` or the branch's issue's title read through
  gh; the body is ``--body`` / ``--body-file`` or composed —
  the entry's summary, then the closing line for the
  branch's issue. ``--auto-merge`` arms auto-merge on the
  opened PR, the house's landing form, as an opt-in. The
  act's result is the PR's reference, carried in the fields
  as ``pr`` beside the branch, base, entry and the check's
  derived version.
- **Register.** The act's final step (GR #3021's
  mechanism, the Author's amendment on this card): with
  ``--worker`` and ``--desk`` named, the submission
  registers the submitting worker's interest in the PR's
  settling — the layer's addressed standing interest, a
  wiring condition armed through the standing arming act
  (``signal trigger-arm``'s handler, resolved through the
  federated registry; core imports nothing of the signal
  package), named for the worker and the PR, delivered to
  the worker's desk. A registration that does not stand
  makes the submission state its own incompleteness: the
  PR stands opened, its reference carried in the fields,
  and the result is FAIL, state ``registration-failed``.
  No worker named, no registration stands and none is
  owed: the result carries ``registration: none``. The
  standing watch judges the PR row's ``state`` standing
  (``merged`` — the completion the house's armed landings
  perform); a watch on the composed red/green verdict
  itself is GR #3021's mechanism build, named on that
  card as this registration's re-point.

The scaffold's version line: the derived version is the
machinery's to compute, never a copy an author makes by
hand (issues #655, #2128), so the entry carries the
versionless working name and the act reports the pool's
derived version — ``changelog next``'s anchored
derivation — as the position the completed entry will be
judged by, the same position line the check prints for a
working entry.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status pr-submit`` is a **write** — it scaffolds and may
commit the changelog entry, pushes the branch, and opens
the PR. Under the read-only posture it stands down.
"""
from __future__ import annotations
from .submit import pr_submit  # noqa: F401
