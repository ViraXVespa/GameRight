"""The fold read from the views (GR #2976): the payload the
standing fold states, assembled from fold_entries in the writers'
own order, and the problems the views flag — stated in the fold's
own words (baselinerecords.fold), so a fork, a cycle, a stray
chain, or a claim conflict refuses here exactly as it refuses
over files. The serialization is the writers' byte form:
json.dumps(payload, indent=2) + "\\n" (entry.fold_text's form).

A branch's own read — the claimed form of a tree whose claims
stand unlanded — composes outside the views: the landed payload
here, with the branch context's claims applied over it by the
file form's claims step, as the file form applies claims over a
chain. The views carry the landed derivation; the composition is
the reader's, in the open.
"""

from __future__ import annotations

import json

from . import schema as _schema

_KIND_ORDER = {"path": 0, "dupe": 1, "component": 2}


def fold_payload(conn, repo: str, baseline: str):
    """(payload, heads, problem) — fold_baseline's return shape,
    read from the repo schema's views for one baseline. heads
    maps (key_kind, key_name) to the head digest, chain entries
    only."""
    schema = _schema.SCHEMAS[repo]
    with conn.cursor() as cur:
        cur.execute(
            f"""SELECT key_kind, key_name, head_digest, problem
                FROM {schema}.fold_heads WHERE baseline = %s""",
            (baseline,),
        )
        head_rows = cur.fetchall()
        cur.execute(
            f"""SELECT key_kind, key_name, entry::text, problem
                FROM {schema}.fold_entries WHERE baseline = %s""",
            (baseline,),
        )
        entry_rows = cur.fetchall()
    heads: dict[tuple[str, str], str] = {}
    for key_kind, key_name, head_digest, problem in head_rows:
        if problem:
            label = f"{key_kind} {key_name}"
            if problem == "fork":
                return None, {}, (
                    f"{baseline}: the records for {label} fork — "
                    "standing heads and no record chaining them "
                    "together. Land a \"resolve\" record whose "
                    "\"after\" names every head's digest and whose "
                    "entry is the resolved standing form; a fork "
                    "is cured by recording the resolution, never "
                    "by taking a side whole."
                )
            if problem == "cycle":
                return None, {}, (
                    f"{baseline}: the records for {label} form a "
                    "cycle — every record succeeds another, so no "
                    "standing head stands. Break the cycle with a "
                    "record that succeeds the chain's head."
                )
            return None, {}, (
                f"{baseline}: the records for {label} carry a "
                "chain that never joins the standing head. Land a "
                "\"resolve\" record chaining it in, or the fold "
                "cannot state the entry's standing form."
            )
        if head_digest is not None:
            heads[(key_kind, key_name)] = head_digest
    for key_kind, key_name, _entry, problem in entry_rows:
        if problem == "claim-conflict":
            return None, {}, (
                f"{baseline}: the claims for {key_kind} {key_name} "
                "cannot both stand — one discharges the entry "
                "while another carries it standing, so no claimed "
                "form can be stated. A discharge against a "
                "standing form is a genuine conflict — a person's "
                "decision, recorded by hand; the fold takes no "
                "side between claims."
            )
    payload = [
        json.loads(entry_text)
        for key_kind, key_name, entry_text, problem in sorted(
            entry_rows, key=lambda r: (_KIND_ORDER[r[0]], r[1])
        )
        if entry_text is not None
    ]
    return payload, heads, ""


def fold_text(payload: list) -> str:
    """The writers' byte form of a fold payload."""
    return json.dumps(payload, indent=2) + "\n"


def layer_payload(conn, repo: str) -> list:
    """The layer baseline's entries from their table, in the
    file's standing order (from, to), each entry in the file's
    key order."""
    schema = _schema.SCHEMAS[repo]
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT from_module, to_module, relation_class, note "
            f"FROM {schema}.layer_relations ORDER BY from_module, to_module"
        )
        entries = []
        for from_module, to_module, relation_class, note in cur.fetchall():
            entry = {"from": from_module, "to": to_module, "class": relation_class}
            if note is not None:
                entry["note"] = note
            entries.append(entry)
        return entries


def layer_text(entries: list) -> str:
    """The layer baseline's byte form: the entries object in
    the writers' dumps form."""
    return json.dumps({"entries": entries}, indent=2) + "\n"


def growth_payload(conn, repo: str) -> list:
    """The growth ledger's fold from its table, in standing
    order, each entry in its own key order (two writer
    generations wrote the ledger in two orders; the entry
    column carries each as written)."""
    schema = _schema.SCHEMAS[repo]
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT entry::text FROM {schema}.growth_records "
            "ORDER BY source_file, position"
        )
        return [json.loads(r[0]) for r in cur.fetchall()]


def growth_text(payload: list) -> str:
    """The ledger's byte form: one entry per line, the writers'
    own dumps, between the array's brackets."""
    body = ",\n".join(json.dumps(e, ensure_ascii=False) for e in payload)
    return "[\n" + body + "\n]\n"
