from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _fail, _missing_root, _pass, _root, read_routes
from gameright.core.starter import _DECIDED_SECTION, _run_cli
from gameright.core.doclayout import tree_path, tree_rel
from .names import DESIGN, INDEX_REL, KEBAB_RE, PROTOCOL, ROUTES_REL, _Refused, _UNSAFE, _slug_when, _title
from ..designindex import BEGIN, END, read_entries, render_index_text
from .documents import _design_doc, _protocol_doc, _prove_available
from .index import _index_names, _pick_table
from .routes import _routes_with_entry
from .vocabulary import declared_vocabularies


def _compose_legs(
    root: Path, opts: dict, name: str, folder: str, dry: bool, rel: str,
    title: str, index_rel: str, entry_key: str, kind: str, lifecycle: str,
    index_path: Path, routes_path: Path, index_file: docio.TextFile,
    routes_file: docio.TextFile,
) -> tuple[list, list[str], list[str]]:
    kinds, lifecycles = declared_vocabularies(index_file.text)
    # ---- compose the three legs in memory ---------------------------
    read_when = str(opts.get("read_when") or "")
    read_when_text = read_when or (
        f"<the triggers for {title} — the owner replaces these "
        "with the real ones>"
    )
    if folder == DESIGN:
        doc_text = _design_doc(title, kind, read_when_text)
        entry = [
            f"  {name}:",
            f"    file: {rel}",
            f'    read_when: "{read_when_text}"',
            "    jobs: {}",
        ]
        routes_text = _routes_with_entry(routes_file.text, "doors", entry, rel)
    else:
        doc_text = _protocol_doc(title, lifecycle, read_when_text)
        when = _slug_when(read_when) if read_when else entry_key
        entry = [
            f"  {entry_key}:",
            f"    file: {rel}",
            f"    when: {when}",
        ]
        routes_text = _routes_with_entry(routes_file.text, "gates", entry, rel)

    covers = str(opts.get("covers") or "")
    # An index carrying the design-index markers renders from
    # the docs' own headers (GR #2493): the scaffold's index
    # leg re-renders the block in its own act, the new doc's
    # header composed in — no row is appended by hand to an
    # index no reader derives. An index without the markers
    # (the starter's laid-down shape) keeps the append form.
    rendered = (
        folder == DESIGN
        and BEGIN in index_file.text
        and END in index_file.text
    )
    if rendered:
        index_lines, insert_at, table = index_file.text.split("\n"), -1, "rendered"
    else:
        index_lines, insert_at, table = _pick_table(index_file.text, folder, rel)
    if folder == DESIGN and lifecycle:
        # A supplied lifecycle is judged against the declared set
        # whichever table takes the row; the Topics row simply
        # has no cell to record it in.
        if not lifecycles:
            raise _Refused(
                f"--lifecycle {lifecycle!r} cannot be judged: "
                f"{index_rel} declares no lifecycle vocabulary "
                "in its status key; declare the set there first, "
                "or drop --lifecycle."
            )
        if lifecycle not in lifecycles:
            raise _Refused(
                f"--lifecycle {lifecycle!r} is not one of the "
                f"lifecycles {index_rel} declares "
                f"({', '.join(lifecycles)}); pick a declared one."
            )
    if rendered:
        entries, problems = read_entries(index_path.parent)
        if problems:
            raise _Refused(
                "the design index cannot be re-rendered: "
                + "; ".join(problems)
            )
        entries.append((Path(rel).name, kind, read_when_text))
        entries.sort(key=lambda entry: entry[0])
        index_text, problem = render_index_text(index_file.text, entries)
        if problem:
            raise _Refused(problem)
    elif folder == DESIGN and table == "topics":
        row = f"| {read_when_text} | {rel} |"
    elif folder == DESIGN:
        if not lifecycle:
            if "open" in lifecycles:
                lifecycle = "open"
            else:
                raise _Refused(
                    "the index row needs a lifecycle and none was "
                    "given; this tree declares no 'open' lifecycle "
                    f"to default to (it declares: "
                    f"{', '.join(lifecycles) or 'none'}); name one "
                    "with --lifecycle."
                )
        row = f"| {rel} | {covers or read_when_text} | {lifecycle} |"
    else:
        if not covers:
            covers = (
                f"<{title}: the {kind} — what it covers, in plain "
                "words; the owner replaces this>"
                if kind
                else f"<what {title} covers — the owner replaces this>"
            )
        row = f"| {rel} | {covers} | {lifecycle} |"
    if not rendered:
        index_text = "\n".join(
            index_lines[: insert_at + 1] + [row] + index_lines[insert_at + 1:]
        )

    legs = [
        (rel, tree_path(root, rel), doc_text, None),
        (ROUTES_REL, routes_path, routes_text, routes_file),
        (index_rel, index_path, index_text, index_file),
    ]
    lines = [
        f"{'would scaffold' if dry else 'scaffolded'} {rel}: "
        f"the doc file, the {'door' if folder == DESIGN else 'gate'} "
        f"in {ROUTES_REL}, and "
        f"{'the re-rendered index' if rendered else 'the row'} "
        f"in {index_rel}"
    ]
    return legs, lines, lifecycles


def _write_legs(rel: str, legs: list) -> Found | None:
    # ---- write the legs; a failure reports exactly what landed -----
    landed: list[str] = []
    try:
        for leg_rel, path, text, before in legs:
            if before is None:
                docio.write_text(path, text)
            else:
                docio.write_text(path, text, eol=before.eol, bom=before.bom)
            landed.append(leg_rel)
    except docio.WriteError as exc:
        return _fail(
            [
                f"scaffold of {rel} stopped mid-transaction: {exc}",
                "landed: " + (", ".join(landed) if landed else "nothing")
                + ". The legs are independent files; complete or "
                "remove them by hand, then re-run — a re-run "
                "refuses while any leg already names the doc.",
            ],
            doc=rel, changed=len(landed), error="write-failed",
        )
    return None


def _finish_check(root: Path, rel: str, lines: list[str]) -> Found:
    # ---- finish by checking the routing over the new doc -----------
    fields: dict[str, object] = {"doc": rel, "changed": 1, "dry_run": False}
    if not _prove_available():
        lines.append(
            "check prove load-graph: not run — the prove toolset "
            "is not installed here; run `gameright prove "
            "load-graph` where it is."
        )
        return _pass(lines, **fields)
    code, glines = _run_cli(
        ["prove", "load-graph", "--root", str(root)],
        prefix="gameright-scaffold-",
    )
    result = next((ln for ln in reversed(glines) if ln.startswith("RESULT")), "(no RESULT line)")
    lines.append(f"check prove load-graph: {result}")
    if code != 0:
        naming = [ln for ln in glines if rel in ln]
        if naming:
            lines += [f"- {ln}" for ln in naming]
            lines.append(
                "the routing check fails on the new doc itself; "
                "the scaffold's legs are written — the check line "
                "above names what to fix."
            )
            return _fail(lines, **fields, error="checks-failed")
        lines.append(
            "the routing check fails on problems the tree already "
            "had — none of them names the new doc; they are the "
            "tree's to fix, not the scaffold's."
        )
    return _pass(lines, **fields)
