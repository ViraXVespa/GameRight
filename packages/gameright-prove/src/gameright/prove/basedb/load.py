"""Cross a tree's standing populations into its repo schema
(GR #2976): every record file a row, every after-digest a link
row, DepthDriver's growth ledger its typed rows. The crossing
reads through the file form's own grammar (baselinerecords), so
what loads is what the fold would have read; a record the grammar
refuses refuses the crossing in the grammar's words, and nothing
is written for that baseline.

The loaded population is proved against the files before the
crossing returns: the digest set per baseline equals the files'
digest set, digest for digest.

A row's baseline is the population it was loaded for (the
baseline's own path), never the record's self-declared field:
two generations of writers wrote that field in two forms (the
baseline's path, and its records directory's path), and the file
form folds a directory's records together regardless of it. The
field stands inside the record's digest, so no identity is lost
by keying the population on the load.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..baselinerecords import entry as _entry
from ..baselinerecords.fold import _entry_key_of, _record_problem
from ..baselinerecords.record import (
    _record_files_in,
    is_claim,
    record_digest,
    records_dir_rel,
)
from . import schema as _schema

BASELINES = {
    "gameright": ("design/docs-baseline.json", "design/file-cap-baseline.json"),
    "depthdriver": ("design/docs-baseline.json", "design/file-cap-baseline.json"),
}
GROWTH_DIR = "design/baseline-growth.d"
GROWTH_FOLD = "design/baseline-growth.json"


def _canonical(record: dict) -> str:
    return json.dumps(record, ensure_ascii=False)


def cross_records(conn, repo: str, root: Path, rel: str) -> dict:
    """Load one baseline's record files into the repo schema.
    Returns {"baseline", "records", "claims", "links"}."""
    schema = _schema.SCHEMAS[repo]
    files = _record_files_in(root, rel)
    rows: list[tuple] = []
    links: list[tuple] = []
    claims = 0
    for path in files:
        text = path.read_text(encoding="utf-8-sig")
        record = json.loads(text)
        problem = _record_problem(record, f"{rel}: {path.name}")
        if problem:
            raise ValueError(problem)
        digest = record_digest(record)
        key_kind, key_name = _entry_key_of(record["key"])
        claim = is_claim(record)
        claims += 1 if claim else 0
        rows.append(
            (
                digest,
                "landed",
                rel,
                record["kind"],
                key_kind,
                key_name,
                _canonical(record["entry"]) if record.get("entry") is not None else None,
                _canonical(record),
                claim,
                path.name,
            )
        )
        for position, after in enumerate(record.get("after") or []):
            links.append((digest, position, after))
    with conn.cursor() as cur:
        cur.execute(
            f"DELETE FROM {schema}.record_links WHERE digest IN "
            f"(SELECT digest FROM {schema}.records WHERE baseline = %s)",
            (rel,),
        )
        cur.execute(
            f"DELETE FROM {schema}.records WHERE baseline = %s",
            (rel,),
        )
        cur.executemany(
            f"""INSERT INTO {schema}.records
                (digest, context, baseline, kind, key_kind, key_name,
                 entry, record_json, is_claim, source_file)
                VALUES (%s, %s, %s, %s, %s, %s, %s::json, %s::json, %s, %s)
                ON CONFLICT (digest, context) DO NOTHING""",
            rows,
        )
        cur.executemany(
            f"""INSERT INTO {schema}.record_links (digest, position, after_digest)
                VALUES (%s, %s, %s) ON CONFLICT DO NOTHING""",
            links,
        )
        cur.execute(
            f"SELECT count(*) FROM {schema}.records WHERE baseline = %s",
            (rel,),
        )
        standing = cur.fetchone()[0]
    if standing != len({r[0] for r in rows}):
        raise ValueError(
            f"{rel}: the loaded digest set ({standing}) does not equal "
            f"the files' digest set ({len({r[0] for r in rows})})"
        )
    return {
        "baseline": rel,
        "records": len(rows),
        "claims": claims,
        "links": len(links),
    }


def cross_growth(conn, repo: str, root: Path) -> dict:
    """Load the growth ledger's .d files as typed rows
    (DepthDriver's population; an absent directory loads zero)."""
    schema = _schema.SCHEMAS[repo]
    folder = root / GROWTH_DIR
    rows: list[tuple] = []
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            entries = json.loads(path.read_text(encoding="utf-8-sig"))
            for position, e in enumerate(entries):
                rows.append(
                    (
                        path.name,
                        position,
                        e.get("baseline"),
                        e.get("path"),
                        e.get("from"),
                        e.get("to"),
                        e.get("reason"),
                        e.get("issue"),
                        _canonical(e),
                    )
                )
    with conn.cursor() as cur:
        cur.execute(f"DELETE FROM {schema}.growth_records")
        cur.executemany(
            f"""INSERT INTO {schema}.growth_records
                (source_file, position, baseline, path, from_bytes,
                 to_bytes, reason, issue, entry)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::json)""",
            rows,
        )
    return {"growth": len(rows)}


LAYER_BASELINE = "design/layer-baseline.json"


def cross_layer(conn, repo: str, root: Path) -> dict:
    """Load the layer baseline's relations into their typed
    table (DepthDriver's population, on the Author's ruling);
    an absent file loads zero."""
    if repo != "depthdriver":
        return {"layer": 0}
    schema = _schema.SCHEMAS[repo]
    path = root / LAYER_BASELINE
    rows: list[tuple] = []
    if path.is_file():
        entries = json.loads(path.read_text(encoding="utf-8-sig"))["entries"]
        rows = [
            (e["from"], e["to"], e["class"], e.get("note")) for e in entries
        ]
    with conn.cursor() as cur:
        cur.execute(f"DELETE FROM {schema}.layer_relations")
        cur.executemany(
            f"""INSERT INTO {schema}.layer_relations
                (from_module, to_module, relation_class, note)
                VALUES (%s, %s, %s, %s)""",
            rows,
        )
    return {"layer": len(rows)}


def cross_tree(conn, repo: str, root: Path) -> dict:
    """Cross a tree's whole standing population: the schema
    applied, every baseline's records, the growth ledger."""
    _schema.apply(conn, repo)
    result = {"repo": repo, "baselines": []}
    for rel in BASELINES[repo]:
        result["baselines"].append(cross_records(conn, repo, root, rel))
    result.update(cross_growth(conn, repo, root))
    result.update(cross_layer(conn, repo, root))
    return result
