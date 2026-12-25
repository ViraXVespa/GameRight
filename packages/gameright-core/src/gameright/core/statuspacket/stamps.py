from __future__ import annotations

from . import ghseam
import copy
import hashlib
from datetime import date, datetime, timezone
from pathlib import Path
from ..found import (
    Found,
    _content_line,
    _folded_block,
    _gh,
    _gh_json,
    _gh_on_path,
    _git,
    _root,
    _yaml_scalar,
    parse_routes,
)
from ..doclayout import tree_path
from .configkeys import Config, _iso
from .roadmapgithub import ROADMAP_REPO_PATH
from .watch import Watch
from .roadmapitems import _checkout_provenance
from .roadmapread import _citation_states_now
from .citations import _db_words, _derivation_words, _github_words, _provenance_words, _stamp_head_words


def _stamp_reuse(
    root: Path,
    config: Config,
    watch: Watch,
    repo: str,
    stamp: dict,
    since: datetime | None,
    moment: datetime,
) -> tuple[dict, dict[int, str]] | None:
    """The stamp reuse, guarded: the probes are an evidence
    layer over the full read, never a new way for a run to
    fail — any probe that raises or misanswers declines to
    the full read, exactly as a probe that answers *changed*
    does."""
    try:
        return _stamp_reuse_probed(
            root, config, watch, repo, stamp, since, moment
        )
    except Exception:
        return None


def _stamp_reuse_probed(
    root: Path,
    config: Config,
    watch: Watch,
    repo: str,
    stamp: dict,
    since: datetime | None,
    moment: datetime,
) -> tuple[dict, dict[int, str]] | None:
    """(section, issue_states) reusing the repo's run stamp, or
    None to read in full (issue #875).

    The probes — each a light read, each required to answer
    positively; any failure, ambiguity or mismatch declines
    the reuse and the run reads in full, exactly as a run with
    no stamp does:

    - the repo's open count (the repository read's own
      ``open_issues_count``, open issues and PRs together)
      against the stamp's;
    - the roadmap source identity: for a GitHub read, the
      roadmap blob's sha on the default branch; for a
      checkout, its HEAD, branch, dirty flag and the roadmap
      text's own hash;
    - board activity: the issues read ``since`` the stamp's
      run time must come back empty, and short of a full
      page — any record touched since the stamp, or a page
      too full to prove the set whole, declines;
    - the cited issues' states, re-read directly, against
      the stamp's citation fingerprint.

    A reuse that stands builds the repo's section from the
    stamp's stored section: the new window's delta lists are
    empty by the activity probe's own evidence, the counts
    and the roadmap are the stamp's, and the derivation names
    the stamp it rests on. The reuse is only ever attempted
    over a window that starts at or after the stamp's run
    time — the probes cover (stamp, now], so a window
    reaching back before the stamp could hide deltas the
    probes never saw."""
    if since is None or _iso(since) < stamp["run_at"]:
        return None
    if not ghseam._gh_on_path():
        return None
    info = _gh_json("api", f"repos/{repo}")
    if not isinstance(info, dict):
        return None
    open_total = info.get("open_issues_count")
    if not isinstance(open_total, int) or open_total != stamp["open_total"]:
        return None
    if watch.read_for(repo) == "github":
        blob = _gh_json(
            "api", f"repos/{repo}/contents/{ROADMAP_REPO_PATH}"
        )
        content = blob.get("content") if isinstance(blob, dict) else None
        sha = blob.get("sha") if isinstance(blob, dict) else None
        if not isinstance(content, str) or not isinstance(sha, str) or not sha:
            return None
        ref = info.get("default_branch")
        head_now: dict = {
            "source": "github",
            "ref": ref if isinstance(ref, str) else None,
            "sha": sha,
        }
    else:
        raw_path = config.checkouts.get(repo)
        if not raw_path:
            return None
        checkout = Path(raw_path).expanduser()
        if not checkout.is_absolute():
            checkout = root / checkout
        checkout = checkout.resolve()
        source = tree_path(checkout, 'design') / "roadmap.yaml"
        if not checkout.is_dir() or not source.exists():
            return None
        try:
            text = source.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return None
        provenance = _checkout_provenance(checkout)
        head_now = {
            "source": "checkout",
            "head": provenance.get("head"),
            "branch": provenance.get("branch"),
            "roadmap_dirty": provenance.get("roadmap_dirty"),
            "text_sha256": hashlib.sha256(
                text.encode("utf-8")
            ).hexdigest(),
        }
    if head_now != stamp["head"]:
        return None
    activity = _gh_json(
        "api",
        f"repos/{repo}/issues?since={stamp['run_at']}"
        "&state=all&per_page=100",
    )
    if not isinstance(activity, list) or len(activity) >= 100 or activity:
        return None
    citations = stamp["citations"]
    if citations:
        numbers = sorted(int(number) for number in citations)
        if _citation_states_now(repo, numbers) != citations:
            return None
    section = copy.deepcopy(stamp["section"])
    section["window"] = {
        "since": _iso(since) if since is not None else None,
        "until": _iso(moment),
        "baseline": since is None,
    }
    # The stored section's delta lists are the stamp run's
    # window, not this one: this window's are empty, by the
    # activity probe's evidence above. The open lists and
    # counts are the stamp's, probed unchanged.
    section["issues"]["new"] = []
    section["issues"]["closed"] = []
    section["issues"]["new_count"] = 0
    section["issues"]["closed_count"] = 0
    section["prs"]["merged"] = []
    section["prs"]["merged_count"] = 0
    roadmap = section["roadmap"]
    derivation = roadmap.get("derivation")
    if isinstance(derivation, dict):
        derivation["reused_stamp"] = {
            "run_at": stamp["run_at"],
            "head": _stamp_head_words(stamp["head"]),
        }
    entry = roadmap.get("stamp")
    if isinstance(entry, dict):
        entry["reused"] = True
    issue_states = {
        int(number): state
        for number, state in stamp["issue_states"].items()
    }
    return section, issue_states


def _stamp_from_section(
    section: dict, issue_states: dict[int, str], moment: datetime
) -> dict | None:
    """The stored run stamp for one repo's fresh read (issue
    #875), or None when the roadmap carries no stamp entry —
    a read with no head identity has nothing to stamp. The
    stored section is the section as built, minus its window
    (each run's window is its own) and with the derivation's
    reuse naming removed: the stamp records the derivation
    itself, and a later reuse names itself when it happens."""
    roadmap = section.get("roadmap")
    if not isinstance(roadmap, dict):
        return None
    entry = roadmap.get("stamp")
    if not isinstance(entry, dict) or not isinstance(
        entry.get("head"), dict
    ):
        return None
    stored_section = copy.deepcopy(section)
    stored_section.pop("window", None)
    stored_roadmap = stored_section["roadmap"]
    stored_derivation = stored_roadmap.get("derivation")
    if isinstance(stored_derivation, dict):
        stored_derivation.pop("reused_stamp", None)
    stored_entry = stored_roadmap.get("stamp")
    run_at = entry.get("run_at")
    if not isinstance(run_at, str) or not run_at:
        run_at = _iso(moment)
    if isinstance(stored_entry, dict):
        stored_entry["reused"] = False
        stored_entry["run_at"] = run_at
    derivation = roadmap.get("derivation")
    if isinstance(derivation, dict):
        derivation = copy.deepcopy(derivation)
        derivation.pop("reused_stamp", None)
    else:
        derivation = None
    return {
        "run_at": run_at,
        "head": entry["head"],
        "citations": entry.get("citations") or {},
        "items": entry.get("items") or {},
        "derivation": derivation,
        "issue_states": {
            str(number): state for number, state in issue_states.items()
        },
        "open_total": (
            section["issues"]["remaining_open"]
            + section["prs"]["open_count"]
        ),
        "section": stored_section,
    }


