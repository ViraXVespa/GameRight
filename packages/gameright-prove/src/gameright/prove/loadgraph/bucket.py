from __future__ import annotations
from pathlib import Path
from .status import _ROUTE_REF_RE
from .ref import _boot_citations, _named_docs


def _missing_doc_fail(path: str) -> bool:
    """Whether a missing-doc fail for this path is the bucket's to
    report: the generic referenced-doc check above already reports
    every design/docs/protocol path named in the routes text, so
    the buckets report only the paths that check cannot see
    (root docs and other non-routed shapes)."""
    return _ROUTE_REF_RE.fullmatch(path) is None


def _boot_bucket_fails(
    root: Path,
    data: dict,
    entries: dict[str, list[str]] | None,
    budgets,
) -> list[str]:
    fails: list[str] = []
    boot = data.get("boot") if isinstance(data.get("boot"), dict) else {}
    boot_paths = boot.get("paths") if isinstance(boot.get("paths"), dict) else {}
    agents = boot.get("agents") if isinstance(boot.get("agents"), str) else ""

    boot_files: list[str] = []
    if entries is not None:
        for name in sorted(entries):
            if name not in boot_paths:
                known = ", ".join(sorted(boot_paths)) or "none declared"
                fails.append(
                    f"boot_max: {name} is not a boot path in "
                    f"design/routes.yaml (boot paths: {known})"
                )
        for name in sorted(boot_paths):
            if name not in entries:
                fails.append(f"boot_max: boot path {name} has no boot_max entry")
        # The citations a boot doc may always make: the sections
        # that stand outside any one boot read (the demo's allowed
        # set — recipes, gates, indexes, skills, the bot-job docs;
        # here worker_jobs is the bot-job analog and exempt is the
        # notes-exempt analog).
        allowed_extra: set[str] = set()
        for key in ("recipes", "indexes", "worker_jobs", "skills"):
            allowed_extra |= set(_named_docs(data.get(key)).values())
        gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}
        for spec in gates.values():
            if isinstance(spec, dict) and isinstance(spec.get("file"), str):
                allowed_extra.add(spec["file"])
        exempt = data.get("exempt") if isinstance(data.get("exempt"), list) else []

        def exempted(cite: str) -> bool:
            return any(
                cite == str(entry) or (str(entry).endswith("/") and cite.startswith(str(entry)))
                for entry in exempt
            )

        for name, listed in sorted(entries.items()):
            if name not in boot_paths:
                continue
            own = str(boot_paths[name])
            for required, what in ((own, "the boot doc itself"), (agents, "the agents file")):
                if required and required not in listed:
                    fails.append(
                        f"boot_max: {name} must list {what} ({required})"
                    )
            for posix in listed:
                if posix not in boot_files:
                    boot_files.append(posix)
                if not (root / posix).is_file() and _missing_doc_fail(posix):
                    fails.append(
                        f"boot_max: {name} lists a doc that is not in "
                        f"the tree: {posix}"
                    )
            boot_doc = root / own
            if boot_doc.is_file():
                text = boot_doc.read_text(encoding="utf-8-sig", errors="replace")
                allowed = set(listed) | allowed_extra | {own}
                extra = sorted(
                    {
                        cite
                        for cite in _boot_citations(text, agents)
                        if cite != own and cite not in allowed and not exempted(cite)
                    }
                )
                if extra:
                    fails.append(
                        f"boot_max: {own} (boot path {name}) sends its "
                        "reader outside its boot_max set: " + ", ".join(extra)
                    )
    if budgets is not None:
        unbudgeted = set(budgets.unbudgeted)
        for posix, cap in sorted(budgets.files.items()):
            if posix in unbudgeted:
                continue
            path = root / posix
            if not path.is_file():
                if _missing_doc_fail(posix):
                    fails.append(
                        f"boot_budgets: the budget names a doc that is "
                        f"not in the tree: {posix}"
                    )
                continue
            size = path.stat().st_size
            if size > cap:
                fails.append(
                    f"boot file over its byte budget: {posix} is {size} "
                    f"bytes, budget {cap} (design/routes.yaml boot_budgets)"
                )
        if entries is not None:
            for posix in boot_files:
                if posix in unbudgeted or posix in budgets.files:
                    continue
                fails.append(
                    f"boot_budgets: no byte budget declared for boot "
                    f"file {posix}, and it is not in boot_budgets' "
                    "unbudgeted list"
                )
        for name, (cap, members) in sorted(budgets.sets.items()):
            total = 0
            for posix in members:
                path = root / posix
                if not path.is_file():
                    if _missing_doc_fail(posix):
                        fails.append(
                            f"boot_budgets: set {name} names a doc that "
                            f"is not in the tree: {posix}"
                        )
                    continue
                total += path.stat().st_size
            if total > cap:
                fails.append(
                    f"boot read set over its byte budget: {name} totals "
                    f"{total} bytes, budget {cap} "
                    "(design/routes.yaml boot_budgets)"
                )
    return fails


def _fetch_bucket_fails(root: Path, entries: dict[str, list[str]]) -> list[str]:
    fails: list[str] = []
    for posix, phrases in sorted(entries.items()):
        path = root / posix
        if not path.is_file():
            if _missing_doc_fail(posix):
                fails.append(f"fetch_ban: {posix} is not in the tree")
            continue
        lowered = path.read_text(encoding="utf-8-sig", errors="replace").lower()
        for phrase in dict.fromkeys(phrases):
            if phrase.lower() in lowered:
                fails.append(
                    f"fetch_ban: {posix} contains the banned phrase "
                    f"{phrase!r}"
                )
    return fails
