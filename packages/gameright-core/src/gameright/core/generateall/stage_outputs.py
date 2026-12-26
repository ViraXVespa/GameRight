from __future__ import annotations
from .. import cisetup, generategate, mergeregen
from ..commitrender import EXCLUDED_SURFACES, README_REL, _invocation, _render_surface, _run_cli
from ..found import Found, _git, _ignored_paths, _missing_root, _root, git_stand_down
from .pull import _tracked_paths


def _stage_outputs(top, declared, remade, fresh, gated, excluded, lines):
    candidates: list[str] = []
    for key in declared:
        candidates += list(declared[key].paths)
        if key == "showcase":
            candidates += list(mergeregen._showcase_paths(top))
        if key == "roadmap":
            candidates.append(README_REL)
    candidates = sorted(set(candidates))
    tracked = _tracked_paths(top)
    # The staging set is the surfaces this act owns, never
    # the tree's ignored derived outputs (issue #1800): a
    # derived output standing unversioned under issue
    # #1747's settled form — the baselines' JSON fold, the
    # registry's machine-read catalogue, the showcase site —
    # is not named into the add, because git refuses an add
    # that names an ignored path, and the refusal would fail
    # an act whose composition stands.
    ignored = _ignored_paths(top, candidates)
    addable = [
        rel
        for rel in candidates
        if rel not in ignored
        and ((top / rel).is_file() or rel in tracked)
    ]
    staged: list[str] = []
    if addable:
        code, _out, err = _git(top, "add", "--", *addable)
        if code != 0:
            lines.append(
                "The renders settled, but staging their "
                f"output did not succeed: {err.strip()} The "
                "regenerated files stand in the working "
                "tree, unstaged."
            )
            return ("return", Found(
                lines=lines,
                status="FAIL",
                fields={
                    "error": "staging-failed",
                    "surfaces": ",".join(declared),
                    "remade": ",".join(remade),
                },
            ))
        # The staged set is read back from the index, not
        # from this run's render delta: an earlier partial
        # run of the act (a refusal cured, the act re-run)
        # leaves its remade files standing unstaged, and
        # the composed set the seat's commit must carry is
        # every declared output standing changed against
        # HEAD, whenever the act's renders changed it.
        code, out, _err = _git(
            top, "diff", "--cached", "--name-only", "--", *addable
        )
        if code == 0:
            staged = sorted(
                line for line in out.splitlines() if line.strip()
            )
    for key in declared:
        if key in remade:
            lines.append(f"Remade: the {key} surface.")
            lines += [f"  remade: {path}" for path in remade[key]]
        elif key in gated:
            lines.append(
                f"Gated: the {key} surface — its inputs stand "
                "exactly as its last settled render left them, "
                "so nothing was regenerated."
            )
        else:
            lines.append(
                f"Fresh: the {key} surface — its files "
                "already matched their settled render."
            )
    if staged:
        lines.append(
            "The regenerated files stand staged, so the "
            "seat's next commit carries them:"
        )
        lines += [f"  staged: {path}" for path in staged]
    elif remade:
        lines.append(
            "The remade surfaces' outputs stand unversioned "
            "under the tree's ignore rules, so nothing "
            "further stands staged."
        )
    else:
        lines.append(
            "Every generated surface was already fresh; "
            "nothing further stands staged."
        )
    for key in excluded:
        lines.append(
            f"The {key} surface stands outside the "
            "generate set (its retirement is graded on "
            "issue #1231) and was not rendered."
        )
    return ("ok", staged)
