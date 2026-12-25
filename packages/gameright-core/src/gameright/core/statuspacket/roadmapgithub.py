from __future__ import annotations

from . import ghseam
import base64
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
from .configkeys import CONFIG_REL, Config, DEFAULT_READ
from .roadmapitems import _checkout_provenance
from .roadmaprefusal import _summary_or_problem


def _roadmap_section(
    root: Path, config: Config, repo: str, today: date,
    read: str = DEFAULT_READ,
    issue_states: dict[int, str] | None = None,
    stamp: dict | None = None,
) -> tuple[dict | None, str, bool]:
    """(section, note, read_failed) for one repo's roadmap.

    The transport is the run's read source for the repo. The
    checkout read stands on a configured local checkout. No
    checkout: a note, no section. A checkout with no
    design/roadmap.yaml: no section and no note — the repo simply
    has no roadmap, and the packet omits the section entirely. A
    checkout that is not there, or a source outside the summary
    subset: a note naming why. A read section carries its
    provenance (see :func:`_checkout_provenance` and
    :func:`_github_roadmap`), so which copy was read is part of
    the packet, not an assumption behind it. ``read_failed`` is
    the GitHub transport's failure signal — a checkout read never
    sets it, so checkout-mode watermark behaviour is exactly what
    it has always been.

    ``issue_states`` is the run's live read of the repo's issues
    (from :func:`_read_repo`); it threads to the GitHub transport
    only. The checkout transport deliberately derives nothing:
    its text is a local copy whose relationship to the live
    board is exactly what is unmeasured, so its figures carry
    the source-state naming whenever the roadmap cites issues."""
    if read == "github":
        return _github_roadmap(repo, today, issue_states, stamp)
    raw_path = config.checkouts.get(repo)
    if not raw_path:
        return None, (
            f"roadmap not read for {repo}: no local checkout is "
            f"configured for it in {CONFIG_REL} (checkouts:)"
        ), False
    checkout = Path(raw_path).expanduser()
    if not checkout.is_absolute():
        checkout = root / checkout
    checkout = checkout.resolve()
    if not checkout.is_dir():
        return None, (
            f"roadmap not read for {repo}: the configured checkout "
            f"{checkout} is not a directory"
        ), False
    source = tree_path(checkout, 'design') / "roadmap.yaml"
    if not source.exists():
        return None, "", False
    try:
        text = source.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None, f"roadmap not read for {repo}: {source} cannot be read as UTF-8 text", False
    provenance = _checkout_provenance(checkout)
    # The stamp's head identity for a checkout (issue #875):
    # the provenance's own fields plus a hash of the roadmap
    # text itself, so a dirty file's identity is the copy
    # actually read, not the commit it diverges from.
    head = {
        "source": "checkout",
        "head": provenance.get("head"),
        "branch": provenance.get("branch"),
        "roadmap_dirty": provenance.get("roadmap_dirty"),
        "text_sha256": hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest(),
    }
    section, note = _summary_or_problem(
        repo, text, today, stamp=stamp, head=head
    )
    if note:
        return None, note, False
    assert section is not None
    section["checkout"] = provenance
    return section, "", False


ROADMAP_REPO_PATH = "design/roadmap.yaml"


def _github_roadmap_absent(repo: str) -> bool:
    """Whether GitHub positively shows the repo carries no
    design/roadmap.yaml: the design/ listing answers without the
    file in it, or the root listing answers without a design/
    entry at all. A `gh` call answers None for a 404 and for a
    network failure alike, so absence is only ever claimed from a
    listing that DID answer — anything less is a failed read,
    never a silent omission."""
    listing = _gh_json("api", f"repos/{repo}/contents/design")
    if isinstance(listing, list):
        return all(
            not (isinstance(entry, dict) and entry.get("name") == "roadmap.yaml")
            for entry in listing
        )
    root_listing = _gh_json("api", f"repos/{repo}/contents")
    if isinstance(root_listing, list):
        return all(
            not (isinstance(entry, dict) and entry.get("name") == "design")
            for entry in root_listing
        )
    return False


def _github_roadmap(
    repo: str, today: date,
    issue_states: dict[int, str] | None = None,
    stamp: dict | None = None,
) -> tuple[dict | None, str, bool]:
    """(section, note, read_failed): the roadmap read from the
    repo's default branch on GitHub, through the same `gh` seam
    as the issue/PR reads — the contents API returns the file's
    text (base64) and its blob sha in one call, and the summary
    reader above does the counting, exactly as for a checkout:
    one parser, two transports. No local checkout is consulted,
    so a stale or missing one cannot freeze the numbers (#216).

    ``issue_states`` (the run's issue read of this same repo)
    lets the summary derive cited items' states from the board:
    the roadmap text and the issue states then come from the
    same GitHub universe in the same run, which is the only
    pairing derivation is honest over.

    The section carries ``github`` provenance — the default
    branch's name and the blob sha the API returned — and never a
    ``checkout`` key, so the two sources cannot be mistaken for
    each other. A repo GitHub shows carrying no roadmap omits the
    section silently, as in checkout mode. A transport failure
    (no `gh`, no network, an undecodable answer) degrades the
    section to a note and reports ``read_failed`` — the caller
    holds the repo's watermark, the anti-silent-loss rule."""
    failed = (
        f"roadmap not read for {repo}: the GitHub read of "
        f"{ROADMAP_REPO_PATH} failed (no network, or `gh` is not "
        "signed in)"
    )
    if not ghseam._gh_on_path():
        return None, (
            f"roadmap not read for {repo}: the GitHub CLI (`gh`) "
            "is not on PATH; the github roadmap read goes through "
            "it. Install gh from https://cli.github.com and run "
            "`gh auth login` once"
        ), True
    info = _gh_json("api", f"repos/{repo}")
    ref = None
    if isinstance(info, dict) and isinstance(info.get("default_branch"), str):
        ref = info["default_branch"]
    blob = _gh_json("api", f"repos/{repo}/contents/{ROADMAP_REPO_PATH}")
    content = blob.get("content") if isinstance(blob, dict) else None
    if not isinstance(content, str) or (not content and blob.get("size")):
        if _github_roadmap_absent(repo):
            return None, "", False
        return None, failed, True
    try:
        text = base64.b64decode(content).decode("utf-8-sig")
    except (ValueError, UnicodeDecodeError):
        return None, failed, True
    sha = blob.get("sha")
    # The stamp's head identity for a GitHub read (issue
    # #875): the ref and the blob sha the API returned — the
    # same pair the section's provenance carries. A read
    # whose blob carries no sha has no identity to stamp or
    # reuse against, so it passes none.
    head = (
        {"source": "github", "ref": ref, "sha": sha}
        if isinstance(sha, str) and sha
        else None
    )
    section, note = _summary_or_problem(
        repo, text, today, issue_states, stamp=stamp, head=head
    )
    if note:
        return None, note, False
    assert section is not None
    section["github"] = {
        "ref": ref,
        "sha": sha if isinstance(sha, str) and sha else None,
    }
    return section, "", False
