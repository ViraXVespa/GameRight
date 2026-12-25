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
from .payloads import (
    censor_record,  # noqa: F401
    censor_removals,  # noqa: F401
    censor_state_payload,  # noqa: F401
)
from .censor import (
    censor_event,  # noqa: F401
    censor_key,  # noqa: F401
    censor_subjects,  # noqa: F401
    event_repos,  # noqa: F401
)
from .marks import (
    CENSORED_LABEL,  # noqa: F401
    CENSORED_REPO,  # noqa: F401
    EMPTY_MARKS,  # noqa: F401
    MARKS_FILENAME,  # noqa: F401
    MarksFile,  # noqa: F401
    PrivacyMarks,  # noqa: F401
    derive_marks,  # noqa: F401
    read_marks,  # noqa: F401
    refresh_deployment_marks,  # noqa: F401
    write_marks,  # noqa: F401
)
