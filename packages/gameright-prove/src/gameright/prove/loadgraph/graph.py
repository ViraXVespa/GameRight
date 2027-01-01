from __future__ import annotations
from pathlib import Path
from gameright.core.found import (
    ROUTES_FRAGMENT_DIR,
    Found,
    _missing_root,
    _rel,
    boot_budgets,
    boot_max,
    conflicts_with,
    fetch_ban,
    read_routes,
    routes_jobs,
)
from ..docssize import DOC_SKIP_PREFIXES
from ..trackedfiles import repo_files
from gameright.core.doclayout import tree_path, under
from .indexfails import _INDEX_FOLDERS, _status_truth_fails
from .status import _ROUTE_REF_RE
from .index import _bucket_fails
from .agreement import _index_agreement
from .statusproblems import _status_vocabulary_problems
from gameright.core import protocolsrc


# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ("claim", "drift")}


def load_graph(root: Path) -> Found:
    """Routes vs docs: routed docs exist; design docs are routed;
    and where the folder indexes declare the status vocabularies,
    the routed docs' Status headers and the indexes' Status
    columns use only the declared words (issue #178)."""
    if not root.is_dir():
        return _missing_root(root, "routes")
    routes_path = tree_path(root, 'design') / "routes.yaml"
    if not routes_path.exists():
        return Found(
            lines=[
                f"No routes file at design/routes.yaml under {root}.",
                "Load-graph checks a tree whose design docs are routed from "
                "design/routes.yaml (the game repos carry one; this tools "
                "repo does not).",
            ],
            fields={"found": 0},
        )
    docs: list[str] = []
    design_dir = tree_path(root, 'design')
    if design_dir.is_dir():
        carried = repo_files(root)
        for path in sorted(design_dir.rglob("*.md")):
            rel = _rel(root, path)
            if carried is not None and rel not in carried:
                # A design surface standing in the checkout but
                # not carried by it is a render (the code map
                # renders into design/): derived content, judged
                # at its authored source — the rows file — never
                # routed or rowed as a hand doc (GR #3037).
                continue
            if not under(root, rel, *DOC_SKIP_PREFIXES):
                docs.append(rel)
    if not routes_path.is_file():
        return Found(
            lines=[
                "load-graph: design/routes.yaml is not a file",
                "FAIL\tdesign/routes.yaml is a directory, not a file: "
                "no routes were read",
            ],
            status="FAIL",
            fields={"doors": 0, "jobs": 0, "docs": len(docs), "problems": 1},
        )
    data, problem = read_routes(routes_path)
    if problem:
        # A present-but-unreadable routes file is a problem in its own
        # right: the cross-checks below would run over an empty map and
        # either pass vacuously (a doc-less tree) or name only the
        # symptom (unrouted docs), never the unreadable root cause.
        return Found(
            lines=[
                "load-graph: design/routes.yaml could not be read",
                f"FAIL\t{problem}",
            ],
            status="FAIL",
            fields={"doors": 0, "jobs": 0, "docs": len(docs), "problems": 1},
        )
    text = routes_path.read_text(encoding="utf-8-sig", errors="replace")
    # The reference scan reads the declaration whole (GR #2474):
    # a tree's doors may stand as per-door fragments beside the
    # file, and a doc a fragment's job names stands routed
    # exactly as it did in the monolith's text — the scan's
    # text is the file's text and every fragment's, composed
    # here at the scan's one read.
    fragment_dir = routes_path.parent / ROUTES_FRAGMENT_DIR
    if fragment_dir.is_dir():
        for fragment in sorted(fragment_dir.glob("*.yaml")):
            text += "\n" + fragment.read_text(
                encoding="utf-8-sig", errors="replace"
            )
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}

    fails: list[str] = []
    door_files: dict[str, str] = {}
    for name, spec in sorted(doors.items()):
        if isinstance(spec, dict) and spec.get("file"):
            target = str(spec["file"])
            if target in door_files:
                fails.append(f"duplicate door file: {target} ({door_files[target]}, {name})")
            door_files[target] = name

    referenced = set(_ROUTE_REF_RE.findall(text))
    protocol_templates = (
        set(protocolsrc.tree_template_names(root))
        if protocolsrc.carries_source(root)
        else set()
    )
    for rel in sorted(referenced):
        if (root / rel).is_file():
            continue
        if (
            rel.startswith("protocol/")
            and rel[len("protocol/"):] in protocol_templates
        ):
            # The render's source stands in the tree (GR
            # #2493): the protocol docs render at the publish
            # and stand unversioned, so a referenced render
            # whose template stands in a tree carrying the
            # protocol source resolves to its source form —
            # the code-map surface's rule (a tree whose map
            # stands only as its source still carries the
            # surface) carried to the reference.
            continue
        fails.append(f"routes names a doc that is not in the tree: {rel}")

    for rel in docs:
        if rel not in referenced:
            fails.append(f"design doc not routed in routes.yaml: {rel}")

    index_lines: list[str] = []
    index_rows = 0
    indexes = 0
    for folder in _INDEX_FOLDERS:
        lines_i, fails_i, rows_i, present = _index_agreement(root, folder)
        index_lines += lines_i
        fails += fails_i
        index_rows += rows_i
        if present:
            indexes += 1

    job_count = 0
    for name, spec in sorted(doors.items()):
        jobs, problem = routes_jobs(spec)
        if problem:
            fails.append(f"door {name}: {problem}")
        job_count += len(jobs)
    bucket_fails, bucket_count = _bucket_fails(root, data)
    fails.extend(bucket_fails)
    vocab_problems, vocab_notes = _status_vocabulary_problems(
        root, docs, referenced
    )
    fails += vocab_problems
    truth_fails = _status_truth_fails(root)
    fails.extend(truth_fails)
    from ..bootcheck import check_boot_ownership, check_surface_configuration
    fails.extend(check_boot_ownership(root, data))
    fails.extend(check_surface_configuration(root, data))
    lines = [
        f"load-graph: {len(doors)} doors, {job_count} jobs, {len(gates)} gates, "
        f"{len(docs)} design docs, {bucket_count} routes buckets declared"
    ]
    lines += vocab_notes
    lines += index_lines
    lines += [f"FAIL\t{fail}" for fail in fails]
    if not fails:
        lines.append("every routed doc exists and every design doc is routed")
        if indexes:
            lines.append("every index row resolves and every indexed folder's docs carry a row")
    return Found(
        lines=lines,
        status="FAIL" if fails else "PASS",
        fields={
            "doors": len(doors),
            "jobs": job_count,
            "docs": len(docs),
            "buckets": bucket_count,
            "untruthful": len(truth_fails),
            "problems": len(fails),
            "indexes": indexes,
            "index_rows": index_rows,
        },
    )
