"""The marks pass over a state answer's rows.

The page that reads these answers is the signaling
page (``tools/showcase_gen/templates/signaling_body.txt``).
Since GR #2776 the page's state is read from the read
layer's binding views — the models for the page's
View Models are the db itself — and no projection
stands on the page's path: the composed public
document this module once projected at refresh
(GR #2301; GR #2420, slice 3) stands retired whole
with its composer and its store.

What remains here is the one pass both `/state`
legs take over the rows they answer: the privacy
marks (GR #1471). A marked repo's issue and
pull-request titles are withheld from every served
form — the credentialed document at the serve, as
it always stood, and the public bindings' rows at
the read, under the layer's own marks record
(GR #2580). The pass walks the answer's rows in
place; it picks no field and filters no row.
"""

from __future__ import annotations


def withhold_marked_titles(state, marks):
    """The marks pass (GR #1471), in the one form both
    readers take it: a marked repo's issue and
    pull-request titles are withheld from every served
    form, the credentialed document and the public
    bindings alike. The pass walks the answer's rows
    in place."""
    if not isinstance(state, dict):
        return
    for panel in ("issues", "pull_requests"):
        for row in state.get(panel) or []:
            repo = (f"{row.get('repo_owner')}/"
                    f"{row.get('repo_name')}")
            if marks.marks_repo(repo):
                row["title"] = ""
