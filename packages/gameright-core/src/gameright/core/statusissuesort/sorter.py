from __future__ import annotations
from .. import statusrows
from .tables import Tables
from .config import _prior_sort
from .suggest import IssueSortSuggest


class IssueSort(IssueSortSuggest):
    """The sort pass over one board. Talks to
    GitHub only through `gh`, so tests can fake it;
    judges every issue through statusrows'
    issue_entry — the rows check's own read."""

    def __init__(self, gh, cfg: dict, tables: Tables):
        self.gh, self.cfg, self.tables = gh, cfg, tables

    # -- the suggestion (only where no record stands)


    # -- the sort comment


    # -- one issue's pass

    def evaluate_issue(
        self, record: dict, dry_run: bool = False
    ) -> str:
        """The sorter's acts on one open issue.
        Returns the outcome words: the acts performed,
        joined with `+`, or `named` when a sort
        comment was posted without a label act, or
        `sorted` when the standing sort already
        covers the issue's state, or `clean` when
        nothing stands to do or say."""
        number = record["number"]
        labels = list(record.get("labels") or [])
        comments = record.get("comments")
        if not isinstance(comments, list):
            comments = []
        applied: list[tuple[str, str]] = []
        acts: list[str] = []
        cured: set[str] = set()
        named: list[str] = []
        suggestion_text = None
        sugg_sig = "-"
        rec_sig = "underived"
        row_labels_after: list[str] = sorted(
            name[4:] for name in labels if name.startswith("row:")
        )

        if self.tables.vocabulary is not None:
            entry = statusrows.issue_entry(
                number,
                record.get("body"),
                comments,
                labels,
                self.tables.vocabulary,
            )
            rec = entry["record"]
            if rec is not None:
                rec_sig = (
                    rec["slug"] if rec["kind"] == "row" else "none"
                )
            kinds = {f["kind"] for f in entry["findings"]}
            declared = (
                rec is not None
                and rec["kind"] == "row"
                and rec["slug"] in self.tables.vocabulary
            )
            if "record-without-label" in kinds and declared:
                slug = rec["slug"]
                if not dry_run:
                    self.gh.add_label(number, f"row:{slug}")
                applied.append(
                    (
                        f"row:{slug}",
                        f"its derivation record ({rec['source']}) "
                        f"names {slug} and no row: label stood — "
                        "the rows check's record-without-label "
                        "remedy",
                    )
                )
                acts.append("row-labelled")
                cured.add("record-without-label")
                row_labels_after = [slug]
            elif "disagreement" in kinds:
                if rec is not None and rec["kind"] == "row" and declared:
                    old = entry["labels"][0]
                    slug = rec["slug"]
                    if not dry_run:
                        self.gh.remove_label(number, f"row:{old}")
                        self.gh.add_label(number, f"row:{slug}")
                    applied.append(
                        (
                            f"row:{slug}",
                            f"relabelled from row:{old} — its "
                            f"derivation record ({rec['source']}) "
                            f"names {slug}, and the label is a "
                            "cache of the record",
                        )
                    )
                    acts.append("row-relabelled")
                    cured.add("disagreement")
                    row_labels_after = [slug]
                elif rec is not None and rec["kind"] == "none":
                    old = entry["labels"][0]
                    if not dry_run:
                        self.gh.remove_label(number, f"row:{old}")
                    applied.append(
                        (
                            f"row:{old} (removed)",
                            f"its derivation record says Row: "
                            f"none — {rec['reason']} — and the "
                            "label is a cache of the record",
                        )
                    )
                    acts.append("row-label-dropped")
                    cured.add("disagreement")
                    row_labels_after = []
            elif "multi-label" in kinds:
                if rec is not None and rec["kind"] == "row" and declared:
                    slug = rec["slug"]
                    for old in entry["labels"]:
                        if old == slug:
                            continue
                        if not dry_run:
                            self.gh.remove_label(number, f"row:{old}")
                        applied.append(
                            (
                                f"row:{old} (removed)",
                                "the cache holds one primary row, "
                                f"and its derivation record names "
                                f"{slug}",
                            )
                        )
                    if slug not in entry["labels"]:
                        if not dry_run:
                            self.gh.add_label(number, f"row:{slug}")
                        applied.append(
                            (
                                f"row:{slug}",
                                f"its derivation record "
                                f"({rec['source']}) names {slug}",
                            )
                        )
                    acts.append("row-labels-trimmed")
                    cured.add("multi-label")
                    row_labels_after = [slug]
                elif rec is not None and rec["kind"] == "none":
                    for old in entry["labels"]:
                        if not dry_run:
                            self.gh.remove_label(number, f"row:{old}")
                        applied.append(
                            (
                                f"row:{old} (removed)",
                                f"its derivation record says Row: "
                                f"none — {rec['reason']}",
                            )
                        )
                    acts.append("row-label-dropped")
                    cured.add("multi-label")
                    row_labels_after = []
            for finding in entry["findings"]:
                if finding["kind"] not in cured:
                    named.append(finding["detail"])
            if rec is None:
                _slug, suggestion_text, sugg_sig = self._suggestion(
                    record, labels
                )

        # The desk axis: the standing default fills an
        # empty axis, named as a default. The sorter
        # never moves a standing desk label.
        desk = next(
            (name[5:] for name in labels if name.startswith("desk:")),
            None,
        )
        if desk is None and self.cfg["default_desk"]:
            desk = self.cfg["default_desk"]
            if not dry_run:
                self.gh.add_label(number, f"desk:{desk}")
            applied.append(
                (
                    f"desk:{desk}",
                    "the standing default in "
                    ".github/issue-sort.yml — no desk: label "
                    "stood, and a default is named as a "
                    "default, never a filer's answer",
                )
            )
            acts.append("desk-defaulted")

        sig = {
            "rec": rec_sig,
            "labels": ",".join(row_labels_after) or "-",
            "desk": desk or "-",
            "sugg": sugg_sig,
        }
        prior = _prior_sort(comments)
        stands = bool(applied or named or suggestion_text)
        if stands and (applied or prior != sig):
            if not dry_run:
                self.gh.comment(
                    number,
                    self._comment_text(sig, applied, named, suggestion_text),
                )
            if not acts:
                acts.append("named")
        if acts:
            return "+".join(acts)
        if prior is not None and prior == sig:
            return "sorted"
        return "clean"

    # -- the passes

    def sweep(self, dry_run: bool = False) -> list[tuple[int, str]]:
        out = []
        for record in self.gh.open_issues():
            out.append(
                (record["number"], self.evaluate_issue(record, dry_run))
            )
        out.sort(key=lambda pair: pair[0])
        return out
