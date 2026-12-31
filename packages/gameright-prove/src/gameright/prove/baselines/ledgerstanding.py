from __future__ import annotations
import json
import subprocess
from pathlib import Path
from .cap import GROWTH_LEDGER, LEDGER_BASELINES, _parse_ledger_text
from .records import _git_lines
from .ledger import _ledger_problems, _ledger_ref_problem
from .base import _parse_size_records_text
from .component import _raises_of


def _ref_texts(
    root: Path, ref: str, rels: list[str]
) -> dict[str, str | None]:
    """{rel: text | None} — every path's text at a git ref,
    read in one `git cat-file --batch` session (the batch
    form issue #1944 set for reads at a ref — the records
    reader's shape, and the changelog reader's): one spawn
    for the whole list, where the per-path `git show` form
    paid one spawn per path for the identical texts. The
    contract mirrors the per-path read exactly: a path's
    text, or None when git cannot produce it — a path
    that does not stand at the ref answers `missing` in
    the batch where the show answers non-zero, a git that
    cannot be run reads None for every path, and an
    answer shape this reader does not know leaves the
    paths it cannot account for standing None. A non-blob
    answer (a path naming a tree) falls back to the
    per-path read, whose output for a tree is git's own
    rendering, as the batch contract's standing form
    carries it."""
    texts: dict[str, str | None] = dict.fromkeys(rels)
    if not rels:
        return texts
    query = "".join(f"{ref}:{rel}\n" for rel in rels)
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "cat-file", "--batch"],
            input=query.encode(),
            capture_output=True,
        )
    except OSError:
        return texts
    if proc.returncode != 0:
        return texts
    data, pos = proc.stdout, 0
    for rel in rels:
        end = data.find(b"\n", pos)
        if end < 0:
            break
        line = data[pos:end]
        pos = end + 1
        if line.endswith((b" missing", b" ambiguous")):
            continue
        header = line.split(b" ")
        if len(header) != 3:
            break
        try:
            size = int(header[2])
        except ValueError:
            break
        raw, pos = data[pos : pos + size], pos + size + 1
        if len(raw) < size:
            break
        if header[1] != b"blob":
            code, text = _git_lines(root, ["show", f"{ref}:{rel}"])
            texts[rel] = text if code == 0 else None
            continue
        try:
            texts[rel] = raw.decode("utf-8").replace("\r\n", "\n")
        except UnicodeDecodeError:
            texts[rel] = None
    return texts


def _ledger_inputs(
    root: Path, ref: str
) -> tuple[dict[str, dict[str, int] | None], list[dict], list[str]]:
    """(base size maps, the ledger's records at the ref,
    problems) — the reads at the ref a ledger judgement
    or assembly is made of: each size baseline's entries
    at the ref (None where the file does not stand
    there), and the ledger as it stood at the ref (no
    records where it did not stand — its introduction
    is judged whole, the pawl's rule). A read that
    cannot be made is a problem in plain words, never a
    silent pass."""
    problems: list[str] = []
    base_maps: dict[str, dict[str, int] | None] = {}
    texts = _ref_texts(root, ref, [*LEDGER_BASELINES, GROWTH_LEDGER])
    for rel in LEDGER_BASELINES:
        text = texts[rel]
        if text is None:
            base_maps[rel] = None
            continue
        entries, _records, problem = _parse_size_records_text(text, rel)
        if problem:
            problems.append(f"at the ledger base {ref}: {problem}")
            base_maps[rel] = None
        else:
            base_maps[rel] = entries
    base_ledger: list[dict] = []
    records, problem = _parse_ledger_text(texts[GROWTH_LEDGER])
    if problem:
        problems.append(f"at the ledger base {ref}: {problem}")
    elif records is not None:
        base_ledger = records
    return base_maps, base_ledger, problems


def _standing_ledger_state(
    root: Path,
) -> tuple[
    dict[str, dict[str, int] | None],
    dict[str, dict[str, dict]],
    list[dict] | None,
    str,
]:
    """(standing size maps, standing entry records, the
    standing ledger's records, problem) — the landed
    tree's half of a ledger judgement or assembly. The
    ledger records are None when no ledger stands."""
    maps: dict[str, dict[str, int] | None] = {}
    records_by_rel: dict[str, dict[str, dict]] = {}
    problem = ""
    for rel in LEDGER_BASELINES:
        path = root / rel
        if not path.is_file():
            maps[rel] = None
            records_by_rel[rel] = {}
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            return maps, records_by_rel, None, (
                f"the size baseline at {rel} could not be read: {exc}"
            )
        entries, records, parse_problem = _parse_size_records_text(text, rel)
        if parse_problem:
            return maps, records_by_rel, None, parse_problem
        maps[rel] = entries
        records_by_rel[rel] = records or {}
    target = root / GROWTH_LEDGER
    if not target.is_file():
        return maps, records_by_rel, None, problem
    from ..basedb import store as _store

    repo = _store.crossed_repo(root)
    if repo is not None:
        conn = _store.connect()
        if conn is not None:
            try:
                entries = _store.growth_entries(conn, repo)
            finally:
                conn.close()
            if entries:
                return maps, records_by_rel, entries, problem
    try:
        text = target.read_text(encoding="utf-8-sig")
    except OSError as exc:
        return maps, records_by_rel, None, (
            f"{GROWTH_LEDGER} could not be read: {exc}"
        )
    records, parse_problem = _parse_ledger_text(text)
    if parse_problem:
        return maps, records_by_rel, None, parse_problem
    return maps, records_by_rel, records, problem


def ledger_base_problems(root: Path, ref: str) -> list[str]:
    """The growth ledger judged on the standing tree
    against a git ref (issue #760): the pawl's
    adjudications as properties of the assembled record —
    the problem lines, empty for a pass. A tree carrying
    no ledger is judged nothing and owes nothing: the
    empty list, on the declaration rule. A base that
    cannot be read is a failure in plain words, never a
    silent pass."""
    if not (root / GROWTH_LEDGER).is_file():
        return []
    problem = _ledger_ref_problem(root, ref)
    if problem:
        return [problem]
    base_maps, base_records, problems = _ledger_inputs(root, ref)
    if problems:
        return problems
    head_maps, _records, head_records, problem = _standing_ledger_state(root)
    if problem:
        return [problem]
    if head_records is None:
        return []
    return _ledger_problems(
        base_maps, head_maps, base_records, head_records, ref
    )


def _ledger_chain(
    entry: dict, frm: int | None, to: int
) -> list[dict] | None:
    """The raise records standing on one baseline entry
    that chain across a verified move — each taken in
    standing order, each starting where the last ended,
    the walk ending exactly at the move's end — or None
    when the entry's records do not cover the move: the
    move then rose without its authored half standing on
    the entry, and there is nothing to assemble its
    ledger record from."""
    chain: list[dict] = []
    current = frm
    for record in _raises_of(entry):
        if current == to:
            break
        if (
            isinstance(record, dict)
            and record.get("from") == current
            and isinstance(record.get("to"), int)
            and not isinstance(record.get("to"), bool)
        ):
            chain.append(record)
            current = record["to"]
    return chain if current == to else None


def _append_ledger_records(root: Path, appended: list[dict]) -> None:
    """Append records to the standing ledger textually:
    the new records are inserted before the closing
    bracket in the canonical record shape, and every
    byte that already stands stands untouched — the
    ledger's history carries the serialisations of every
    era that wrote it, and a re-serialisation of the
    whole file is exactly the incident the ledger's
    keepers recorded. An empty ledger (a bare list) is
    written whole, in the same shape.

    Where the tree's repo stands crossed, the rows are
    the ledger: the append writes rows and the file is
    re-rendered from them whole (the render's byte form
    is the ledger's canonical form, proved byte-equal at
    the crossing) — the textual-preservation rule governs
    the file form's era, whose serialisations the rows'
    entry column carries as written."""
    from ..basedb import store as _store

    conn, repo, _context, problem = _store.write_session(root, GROWTH_LEDGER)
    if problem:
        raise ValueError(problem)
    if conn is not None:
        try:
            _store.append_growth(conn, repo, appended)
            conn.commit()
            entries = _store.growth_entries(conn, repo)
        finally:
            conn.close()
        from ..basedb import fold as _fold

        target = root / GROWTH_LEDGER
        target.write_text(
            _fold.growth_text(entries), encoding="utf-8", newline="\n"
        )
        return
    target = root / GROWTH_LEDGER
    text = target.read_text(encoding="utf-8-sig")
    rendered = []
    for record in appended:
        body = json.dumps(record, indent=2, ensure_ascii=False)
        rendered.append(
            "\n".join("  " + line for line in body.splitlines())
        )
    joined = ",\n".join(rendered)
    stripped = text.rstrip()
    if json.loads(text) == []:
        # A declared ledger standing empty, in whatever
        # spacing its declaration chose: written whole.
        target.write_text(
            "[\n" + joined + "\n]\n", encoding="utf-8", newline="\n"
        )
        return
    if not stripped.endswith("]"):
        # _parse_ledger_text already read this file as a
        # list, so its last byte is the closing bracket;
        # anything else is a shape this writer does not
        # touch.
        raise ValueError(f"{GROWTH_LEDGER} does not end with its bracket")
    head = stripped[:-1].rstrip()
    target.write_text(
        head + ",\n" + joined + "\n]\n", encoding="utf-8", newline="\n"
    )
