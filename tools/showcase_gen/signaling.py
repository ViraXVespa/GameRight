from __future__ import annotations
from pathlib import Path
from .page import _page
from .templates import _template


# The §3.6 envelope the journal's endpoint serves and the page
# folds. The generator no longer reads a journal — the tuple
# stands here as the contract's stated form in the codebase,
# and the demo's tests pin the page's feed shape against it.
# `line` is the envelope's own field (the authored viewer line);
# `line_source` is the derivation's, served beside the envelope
# on each item (issue #951). `phase` is the envelope's own
# field too (issue #1079): the worker's stated GUIP step,
# served on the lifecycle movements that carry one and absent
# where none was stated. `door` likewise (issue #1157): the
# dispatch batch the worker belongs to, stated by its desk,
# served where one stands and absent where none does.
ENVELOPE_FIELDS = (
    "event_id",
    "type",
    "occurred_at",
    "observed_at",
    "provenance",
    "ingress",
    "sub_contact",
    "worker",
    "repo",
    "refs",
    "summary",
    "source_hash",
    "line",
    "line_source",
    "label",
    "phase",
    "door",
)


SIGNALING_CSS = _template("signaling_css.txt")


SIGNALING_BODY = _template("signaling_body.txt")


def _signaling_page(stamp: dict | None) -> str:
    # The tree's layout library, vendored and pinned (#951):
    # d3-hierarchy 3.0.1 stands in-tree at tools/vendor/ (its
    # registry integrity verified at vendoring; its license
    # beside it), and the generator inlines it into the page —
    # no CDN, no runtime fetch: the published page stays one
    # self-contained file, the library part of its source.
    vendor = (Path(__file__).resolve().parents[1] / "vendor" /
              "d3-hierarchy-3.0.1.min.js").read_text(encoding="utf-8")
    body = SIGNALING_BODY.replace(
        "<!--D3-HIERARCHY-->",
        "<script>\n" + vendor.rstrip() + "\n</script>")
    return _page(
        "GameRight — signaling: the house at work",
        body,
        stamp,
        stylesheet=None,
        head_extra=f"<style>\n{SIGNALING_CSS}</style>\n",
    )
