from __future__ import annotations
from datetime import datetime, timezone
from .corpus import SPECIMEN_FIGURE
from .populate import _issue_number


def manifest_for(repo: str, pull: dict, counts: dict, *,
                 act: str, bound: dict | None = None,
                 gap: dict | None = None,
                 heal: dict | None = None,
                 divergence: dict | None = None,
                 relations: dict | None = None,
                 landings: dict | None = None) -> dict:
    """The manifest: what was pulled, when, over how many
    pages, at what measured cost — and what landed,
    reconciled against the corpus's own totals. The
    reconciliation's rule, stated: the issues endpoint's
    plain issues stand as issues rows; its pull requests
    stand as pull_requests rows, and a pull request also
    stands in issues where a comment delivery upserted
    it, exactly as the live path stands it — so the
    issues-row count is the plain issues plus the
    distinct commented pull requests, both counted from
    the corpus itself.

    A gap pull's manifest states its bound (GR #1802):
    the watermark it read and the ``since`` it asked
    under, beside the requests it issued — and its
    reconciliation is the gap's own (see
    :func:`gap_reconciliation`), the whole corpus's
    totals being the standing server's, not the gap's
    to assert. A catch-up's manifest also carries
    the undated heal's record (GR #1917) where the
    leg ran: the eligibility read at the act's
    start, the re-reads it issued (counted in the
    cost with every request), and its own
    reconciliation, stated beside the gap's. The
    divergence leg's record (GR #2478) rides the
    same way: the standings it read, the divergent
    numbers it landed, the healed named by number,
    and its remainder, beside the heal's."""
    issues = pull["issues"]
    pr_numbers = {int(i["number"]) for i in issues if "pull_request" in i}
    commented_prs = {
        n for n in (_issue_number(c) for c in pull["comments"])
        if n in pr_numbers}
    expected_issue_rows = (len(issues) - len(pr_numbers)) + len(commented_prs)
    if bound is None:
        bound = {"form": "whole-corpus", "watermark": None,
                 "since": None}
    reconciliation = (
        gap if gap is not None else {
            "issues_rows_expected": expected_issue_rows,
            "issues_rows": counts.get("issues_rows"),
            "pull_requests_rows_expected": len(pr_numbers),
            "pull_requests_rows": counts.get("pull_requests_rows"),
            "reconciled": (
                counts.get("issues_rows") == expected_issue_rows
                and counts.get("pull_requests_rows") == len(pr_numbers)),
        })
    manifest = {
        "repo": repo,
        "act": act,
        "bound": bound,
        "pulled_at_utc": datetime.now(timezone.utc).isoformat(),
        "issues_total": len(issues),
        "pull_requests_among_them": len(pr_numbers),
        "issues_open": sum(1 for i in issues
                           if i.get("state") == "open"),
        "comments_total": len(pull["comments"]),
        "requests": pull["requests"],
        "cost": {
            "requests_issued": len(pull["requests"]),
            "pages": len(pull["requests"]),
            "seconds": round(pull["seconds"], 3),
            "rate_counter_before": pull["rate_before"],
            "rate_counter_after": pull["rate_after"],
            "rate_counter_delta": (
                None if pull["rate_before"] is None
                or pull["rate_after"] is None
                else pull["rate_before"] - pull["rate_after"]),
            "measurement_calls": 2,
            "supersedes": SPECIMEN_FIGURE,
        },
        "landed": counts,
        "reconciliation": reconciliation,
        "scope": ("issues (all states) + repo-wide issue comments "
                  "+ the design documents the status read draws "
                  "(design/roadmap.yaml, design/routes.yaml, "
                  "design/code-map.md); no reactions, no review "
                  "comments, no events"),
    }
    if heal is not None:
        # The undated heal's record (GR #1917): its
        # own section, beside the gap's — the totals
        # above are the gap pull's, the cost counts
        # every request the act issued, the heal's
        # included.
        manifest["heal"] = heal
    if divergence is not None:
        # The divergence leg's record (GR #2478):
        # its own section, beside the heal's, on the
        # same terms.
        manifest["divergence"] = divergence
    if relations is not None:
        # The relations leg's record (GR #2870):
        # its own section, beside the divergence
        # leg's, on the same terms.
        manifest["relations"] = relations
    if landings is not None:
        # The landing leg's record (GR #2869):
        # its own section, beside the relations
        # leg's, on the same terms.
        manifest["landings"] = landings
    return manifest


def render_manifest(manifest: dict) -> list[str]:
    """The manifest as the command surface's lines: the
    act, the corpus's totals, the measured cost, and the
    reconciliation's verdict — the whole story in the
    few lines a startup prints."""
    repo = manifest["repo"]
    if manifest["act"] == "already-populated":
        return [f"{repo}: already populated "
                f"({manifest['issues_rows']} issue rows standing); "
                f"no pull made"]
    cost = manifest["cost"]
    landed = manifest["landed"]
    rec = manifest["reconciliation"]
    lines = [
        f"{repo}: {manifest['act']} — {manifest['issues_total']} issues "
        f"({manifest['pull_requests_among_them']} pull requests among "
        f"them), {manifest['comments_total']} comments pulled in one "
        f"pass over {cost['pages']} pages",
    ]
    bound = manifest.get("bound") or {}
    heal = manifest.get("heal") or {}
    divergence = manifest.get("divergence") or {}
    relations = manifest.get("relations") or {}
    landings = manifest.get("landings") or {}
    if bound.get("form") == "watermark":
        lines.append(
            f"bound: since {bound['since']} — the standing "
            f"corpus's watermark ({bound['watermark']}); the "
            "gap pull asked under it"
            + (" and nothing outside it"
               if not heal.get("eligible")
               and not divergence.get("divergent") else ""))
    if heal:
        heal_line = (
            f"undated heal: {heal['eligible']} row(s) stood "
            f"undated at the catch-up's start; {heal['re_read']} "
            "re-read by number regardless of the watermark; "
            f"{len(heal['remaining_undated'])} still stand "
            "undated")
        if heal["absent_on_platform"]:
            heal_line += (
                "; absent on the platform: "
                + ", ".join(str(n)
                            for n in heal["absent_on_platform"]))
        lines.append(heal_line)
    if divergence:
        div_line = (
            f"divergence heal: {divergence['standing_open']} "
            f"row(s) stood open against the board's "
            f"{divergence['board_open']} open; "
            f"{len(divergence['divergent'])} stood divergent "
            f"at the catch-up's start; "
            f"{len(divergence['healed'])} healed")
        if divergence["healed"]:
            div_line += (
                " ("
                + ", ".join(str(n) for n in divergence["healed"])
                + ")")
        div_line += (
            f"; {len(divergence['remaining_divergent'])} "
            "still stand divergent")
        if divergence["remaining_divergent"]:
            div_line += (
                " ("
                + ", ".join(str(n)
                            for n in divergence["remaining_divergent"])
                + ")")
        if divergence["absent_on_platform"]:
            div_line += (
                "; absent on the platform: "
                + ", ".join(str(n)
                            for n in divergence["absent_on_platform"]))
        lines.append(div_line)
    if relations:
        rel_line = (
            f"relations heal: {relations['standing_parented']} "
            f"child(ren) stood parented against "
            f"{relations['board_parents_read']} parent(s) read "
            f"on the board; {len(relations['divergent'])} stood "
            f"divergent at the act's start; "
            f"{len(relations['healed'])} healed")
        if relations["healed"]:
            rel_line += (
                " ("
                + ", ".join(str(n) for n in relations["healed"])
                + ")")
        rel_line += (
            f"; {len(relations['remaining_divergent'])} "
            "still stand divergent")
        if relations["remaining_divergent"]:
            rel_line += (
                " ("
                + ", ".join(str(n)
                            for n in relations["remaining_divergent"])
                + ")")
        if relations["absent_on_platform"]:
            rel_line += (
                "; absent on the platform: "
                + ", ".join(str(n)
                            for n in relations["absent_on_platform"]))
        lines.append(rel_line)
    if landings:
        linked = landings["linked"]
        land_line = (
            f"landing heal: {landings['eligible']} merged pull "
            f"request(s) attempted of "
            f"{landings.get('eligible_total', landings['eligible'])} "
            f"standing entry-less in the link's era; "
            f"{len(linked)} linked")
        if linked:
            land_line += (
                " ("
                + ", ".join(f"#{n}: {c} entr"
                            f"{'y' if c == 1 else 'ies'}"
                            for n, c in linked.items())
                + ")")
        land_line += (
            f"; {len(landings['remaining_entryless'])} still "
            "stand entry-less")
        if landings["remaining_entryless"]:
            land_line += (
                " ("
                + ", ".join(str(n)
                            for n in landings["remaining_entryless"])
                + ")")
        if landings["unnamed"]:
            land_line += (
                "; named by no read form: "
                + ", ".join(str(n) for n in landings["unnamed"]))
        if landings.get("deferred"):
            land_line += (
                f"; {len(landings['deferred'])} deferred past "
                "this run's slice, by number in the manifest, "
                "the next cycles' work in the same order")
        if landings["absent_on_platform"]:
            land_line += (
                "; absent on the platform: "
                + ", ".join(str(n)
                            for n in landings["absent_on_platform"]))
        lines.append(land_line)
    return lines + [
        f"cost: {cost['requests_issued']} requests issued "
        f"({cost['seconds']}s; rate counter "
        f"{cost['rate_counter_before']} -> {cost['rate_counter_after']}, "
        f"its delta the shared pool's, not the pull's)",
        f"landed: {landed.get('issues_rows')} issue rows, "
        f"{landed.get('pull_requests_rows')} pull request rows, "
        f"{landed.get('label_rows')} label rows, "
        f"{landed.get('claims_standing')} claims standing; "
        f"reconciled: {'yes' if rec['reconciled'] else 'NO'}",
    ]
