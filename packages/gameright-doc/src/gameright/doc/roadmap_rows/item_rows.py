from __future__ import annotations
from dataclasses import dataclass, field as dc_field
from .prediction import MEASURED, PREDICTED, Prediction


@dataclass
class IssueRow:
    """One cited issue's row evidence: its measured row (from
    its closing PR, when one exists), its recorded prediction
    (when one stands), and its `row:` cache label (when one is
    applied) — the three witnesses the item derivation and
    the miss report judge."""

    num: int
    measured_slug: str | None = None
    measured_satellites: tuple[str, ...] = ()
    pr: int | None = None
    prediction: Prediction | None = None
    label_slug: str | None = None

    def effective(self) -> tuple[str | None, str]:
        """(primary slug, kind): measurement outranks the
        record — a closed issue's row is what its PR touched;
        the prediction is what an open issue carries until
        then. (None, "") when neither witness speaks."""
        if self.measured_slug:
            return self.measured_slug, MEASURED
        if self.prediction is not None and self.prediction.kind == "row":
            return self.prediction.slug, PREDICTED
        return None, ""


@dataclass
class ItemRow:
    """One cited item's derived row: the primary slug its
    cited issues' evidence elects (plurality of issues;
    measured weight, then slug order, break ties), the
    satellite slugs the evidence also touches, and the kinds
    the evidence came in — a rendered line names them, so a
    predicted row never wears a measured row's clothes."""

    slug: str | None = None
    satellites: tuple[str, ...] = ()
    kinds: tuple[str, ...] = ()

    def kind_name(self) -> str:
        return "+".join(self.kinds)


def item_row(issues: list[IssueRow]) -> ItemRow:
    votes: dict[str, int] = {}
    weight: dict[str, int] = {}
    satellites: set[str] = set()
    kinds: list[str] = []
    for issue in issues:
        slug, kind = issue.effective()
        if slug is None:
            continue
        votes[slug] = votes.get(slug, 0) + 1
        if kind == MEASURED:
            weight[slug] = weight.get(slug, 0) + 1
        if kind not in kinds:
            kinds.append(kind)
        if issue.measured_slug:
            satellites.update(issue.measured_satellites)
        if issue.prediction is not None:
            satellites.update(issue.prediction.satellites)
    if not votes:
        return ItemRow()
    ranked = sorted(
        votes.items(),
        key=lambda kv: (-kv[1], -weight.get(kv[0], 0), kv[0]),
    )
    primary = ranked[0][0]
    # Every other row the evidence elected or touched is a
    # satellite of the item; the primary never lists itself.
    satellites.update(s for s in votes if s != primary)
    satellites.discard(primary)
    order = {MEASURED: 0, PREDICTED: 1}
    kinds.sort(key=lambda k: order.get(k, 9))
    return ItemRow(
        slug=primary, satellites=tuple(sorted(satellites)),
        kinds=tuple(kinds),
    )


def miss_lines(issue: IssueRow, valid: dict[str, str]) -> list[str]:
    """The derivation-miss lines one issue's row evidence
    earns: a prediction a measurement contradicts, the cache
    label disagreeing with — or standing without — its
    record, a recorded or cached row the code-map does not
    declare. Plain words, one line per fact, each naming the
    remedy."""
    out: list[str] = []
    pred = issue.prediction
    if (
        pred is not None and pred.kind == "row"
        and issue.measured_slug and pred.slug != issue.measured_slug
    ):
        out.append(
            f"issue #{issue.num}'s recorded row (predicted) "
            f"{pred.slug} is contradicted by its closing PR "
            f"#{issue.pr}'s measured row {issue.measured_slug} — "
            "a derivation miss: correct the record on the issue, "
            "or the code-map row it was read from"
        )
    if pred is not None and pred.kind == "row" and pred.slug not in valid:
        out.append(
            f"issue #{issue.num}'s derivation record names row "
            f"{pred.slug}, which design/code-map.md does not "
            "declare — correct the record, or add the system to "
            "the map"
        )
    if issue.label_slug:
        if issue.label_slug not in valid:
            out.append(
                f"issue #{issue.num} carries row:{issue.label_slug}, "
                "which design/code-map.md does not declare — "
                "relabel it to a declared row, or add the system "
                "to the map"
            )
        if pred is None:
            out.append(
                f"issue #{issue.num} carries row:{issue.label_slug} "
                "but no derivation record stands on its body or "
                "comments — the label is a cache of the record, "
                "not a source: record the row (`Row (predicted): "
                "…`), or drop the label"
            )
        elif pred.kind == "none":
            out.append(
                f"issue #{issue.num} carries row:{issue.label_slug} "
                f"but its derivation record says Row: none — "
                f"{pred.reason} — the label is a cache of the "
                "record and the two disagree (a derivation miss): "
                "drop the label, or correct the record"
            )
        elif pred.slug != issue.label_slug:
            out.append(
                f"issue #{issue.num} carries row:{issue.label_slug} "
                f"but its derivation record names {pred.slug} — "
                "the label is a cache of the record and the two "
                "disagree (a derivation miss): relabel to match "
                "the record, or correct the record"
            )
    return out
