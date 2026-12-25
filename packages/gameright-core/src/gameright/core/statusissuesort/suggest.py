from __future__ import annotations
from .config import is_bot, marker
from .tables import named_paths


class IssueSortSuggest:
    def _door_clause(self, slug: str) -> str:
        doors = self.tables.doors_for(slug)
        if doors:
            return (
                f"its door: {', '.join(doors)} (the row-to-door "
                "join in design/routes.yaml)"
            )
        if self.tables.is_doorless(slug):
            return (
                "it has no door — the row stands in routes.yaml's "
                "doorless list, so there is no door to suggest"
            )
        return "no door is recorded for it in design/routes.yaml"

    def _suggestion(self, record: dict, labels: list[str]):
        """(slug, text, sig) — the suggested row for
        an issue no derivation record stands on, or
        (None, text, sig) naming why none settles.
        Sources in the placeholder's order: the
        settings' template defaults keyed by a
        standing label, then the code-map ownership
        of the files the body names."""
        vocab = self.tables.vocabulary or set()
        for label, slug in self.cfg["template_rows"].items():
            if label in labels and slug in vocab:
                return (
                    slug,
                    f"**Suggested row: {slug}** (`row:{slug}`), "
                    f"from the `{label}` template's standing "
                    f"default in .github/issue-sort.yml; "
                    f"{self._door_clause(slug)}.",
                    slug,
                )
        owners: dict[str, list[str]] = {}
        for path in named_paths(record.get("body")):
            for slug in self.tables.owners_of(path):
                owners.setdefault(slug, []).append(path)
        if len(owners) == 1:
            slug, paths = next(iter(owners.items()))
            named = ", ".join(f"`{p}`" for p in paths)
            return (
                slug,
                f"**Suggested row: {slug}** (`row:{slug}`), "
                f"from the files the body names ({named}), owned "
                f"through the board's code-map; "
                f"{self._door_clause(slug)}.",
                slug,
            )
        if len(owners) > 1:
            named = "; ".join(sorted(owners))
            return (
                None,
                f"**Suggested row: one of {named}** — the files "
                "the body names live in more than one system, "
                "so a person confirms which row this work "
                "belongs to.",
                "multi",
            )
        return (
            None,
            "No row could be suggested: no template default "
            "applies, and the files the body names settle no "
            "system. The row awaits the judgment pass.",
            "none",
        )

    def _comment_text(
        self,
        sig: dict,
        applied: list[tuple[str, str]],
        named: list[str],
        suggestion_text: str | None,
    ) -> str:
        lines = [
            marker(
                "sorted",
                rec=sig["rec"],
                labels=sig["labels"],
                desk=sig["desk"],
                sugg=sig["sugg"],
            ),
            "**Sorted by the issue sorter** — the birth rule's "
            "mechanical half, applied by `gameright status "
            "issue-sort` (issue #841): the row cache follows "
            "the derivation record the rows check reads.",
        ]
        if applied:
            lines += ["", "Labels applied:"]
            lines += [
                f"- `{label}` — {src}." for label, src in applied
            ]
        if suggestion_text:
            lines += ["", suggestion_text]
        if named:
            lines += ["", "Named for a person:"]
            lines += [f"- {detail}." for detail in named]
        if suggestion_text:
            lines += [
                "",
                "A suggested row is a suggestion, not the "
                "record: it stands until a person confirms it. "
                "Confirming rows, spotting exceptions and naming "
                "gates are the judgment half of sorting, which "
                "runs when a person asks.",
            ]
        return "\n".join(lines)

    def handle_event(
        self, event_name: str, event: dict
    ) -> tuple[int | None, str]:
        """One event's handling: (issue number,
        outcome words). Only events that can change
        an issue's sort state reach an evaluation —
        an issue opened or edited, a comment created
        (a comment can carry the derivation record);
        the rest are ignored with their reason,
        without a board read."""
        issue = event.get("issue") or {}
        number = issue.get("number")
        if not number:
            return None, "ignored"
        if "pull_request" in issue:
            return number, "ignored (pull request)"
        action = event.get("action")
        if event_name == "issues" and action in ("opened", "edited"):
            pass
        elif event_name == "issue_comment" and action == "created":
            comment = event.get("comment") or {}
            if is_bot(comment.get("user")):
                return number, "ignored (bot)"
        else:
            return number, "ignored"
        record = self.gh.issue(number)
        if record is None:
            return number, "unread"
        if str(record.get("state", "")).lower() != "open":
            return number, "ignored (closed)"
        outcome = self.evaluate_issue(record)
        return number, (
            "no-act" if outcome in ("clean", "sorted") else outcome
        )
