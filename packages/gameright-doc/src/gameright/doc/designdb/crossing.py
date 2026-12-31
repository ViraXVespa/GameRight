"""The crossing (GR #2750): the standing corpus gains its rows.

The census walks a tree's ``design/`` folder and stands every piece
up as a row, classified by the stratum rule stated here: a data file
(``.yaml`` / ``.toml`` / ``.json``) is a fact piece, a markdown file
is a prose piece, and a file of any other form stands named in the
census's return as unclassified — counted, never silently dropped
and never force-fit. The snapshot the render writes
(``design/design-snapshot.json``) is a render, not a piece, and is
excluded by name: a snapshot does not census itself.

A fact piece's records cross whole: the file's comment head — its
prose about its own records — is lifted into a statement row on the
piece (kind ``note``, the crossing named as its source, inserted
once), and its records become section rows (GR #2972: the design
record's model; the rows carry no establishing statement — a file
crossing's provenance is the crossing itself). Re-crossing is
idempotent, over a rendered tree as over the hand-written one:
piece rows update in place, a fact piece's sections are replaced
whole from the file as it stands — the one replace-whole act in
the sections form, the route's appends never edited in place —
the comment-head statement is not duplicated, and the
render's own generated notice — a rendered file's only head — is
never lifted and never titles the piece (its standing title, read
from the hand-written file at the first crossing, is kept).

A prose piece crosses as its census row in this course; its
statements cross as each piece is settled (the build's own pieces
first — see the landing's staged remainder on GR #2750's face).
"""
from __future__ import annotations

from pathlib import Path

from . import factsio, schema, sections

#: The render's own file: excluded from the census by name.
SNAPSHOT_PATH = "design/design-snapshot.json"

FACT_SUFFIXES = (".yaml", ".yml", ".toml", ".json")
PROSE_SUFFIXES = (".md",)

#: The crossing's source line on every row it dispatches, so the
#: rows it wrote are readable as the crossing's own, apart from any
#: surface's notes.
CROSSING_SOURCE = "crossing:GR#2750"


def classify(path: str) -> str | None:
    """A piece's stratum from its form, or None where the census
    does not classify it."""
    if path.endswith(FACT_SUFFIXES):
        return "fact"
    if path.endswith(PROSE_SUFFIXES):
        return "prose"
    return None


def piece_title(path: str, text: str) -> str:
    """A piece's title from its own head: a markdown piece's first
    heading, a fact file's comment head's first line, else its file
    name."""
    if path.endswith(PROSE_SUFFIXES):
        for line in text.splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    comment = factsio.liftable_head(path, text)
    if comment:
        return comment.splitlines()[0].strip()
    return Path(path).stem


def census_paths(root: Path) -> list[str]:
    """Every file under the tree's design/ folder, as repo-relative
    paths in standing order, the snapshot excluded."""
    design_dir = root / "design"
    found = []
    for path in sorted(design_dir.rglob("*")):
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            if rel != SNAPSHOT_PATH:
                found.append(rel)
    return found


def cross_tree(conn, root: Path) -> dict:
    """Stand the tree's corpus up in the database: every piece a
    row, every fact piece's records its section rows, every fact
    file's comment head a statement row. Runs in the caller's
    transaction; returns the census's counts."""
    counts = {"pieces": 0, "fact_pieces": 0, "facts": 0, "statements": 0,
              "unclassified": [], "exceptions": []}
    with conn.cursor() as cur:
        for rel in census_paths(root):
            stratum = classify(rel)
            if stratum is None:
                counts["unclassified"].append(rel)
                continue
            text = (root / rel).read_text(encoding="utf-8")
            title = piece_title(rel, text)
            if stratum == "fact" and not factsio.liftable_head(rel, text):
                # A rendered fact file carries no head of its own;
                # its piece keeps the title the first crossing read
                # from the hand-written file, never the stem and
                # never the render's notice.
                cur.execute(
                    f"SELECT title FROM {schema.SCHEMA}.pieces WHERE path = %s",
                    (rel,),
                )
                standing = cur.fetchone()
                if standing is not None:
                    title = standing[0]
            cur.execute(
                f"""INSERT INTO {schema.SCHEMA}.pieces (path, title, stratum)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (path) DO UPDATE
                        SET title = EXCLUDED.title, stratum = EXCLUDED.stratum,
                            updated_at = now()
                    RETURNING id""",
                (rel, title, stratum),
            )
            piece_id = cur.fetchone()[0]
            counts["pieces"] += 1
            if stratum != "fact":
                continue
            counts["fact_pieces"] += 1
            comment = factsio.liftable_head(rel, text)
            if comment:
                cur.execute(
                    f"""SELECT 1 FROM {schema.SCHEMA}.statements
                        WHERE piece_id = %s AND kind = 'note'
                            AND source = %s AND body = %s""",
                    (piece_id, CROSSING_SOURCE, comment),
                )
                if cur.fetchone() is None:
                    cur.execute(
                        f"""INSERT INTO {schema.SCHEMA}.statements
                            (piece_id, kind, body, standing, source, author)
                            VALUES (%s, 'note', %s, 'standing', %s, %s)""",
                        (piece_id, comment, CROSSING_SOURCE, "the crossing"),
                    )
                    counts["statements"] += 1
            try:
                data = factsio.parse_fact_file(rel, text)
                triples = factsio.split_records(rel, data)
            except factsio.FactsIoError as exc:
                # A fact piece whose records the fact grain cannot
                # carry stands as the crossing's named exception —
                # its piece row stands, its records do not cross,
                # and the exception is reported, never forced and
                # never silent. (The standing case: prove_rules.yaml,
                # whose data stands in its prove_rules.d/ fragments —
                # those cross as their own pieces.)
                counts["exceptions"].append((rel, str(exc)))
                continue
            cur.execute(
                f"DELETE FROM {schema.SCHEMA}.sections WHERE piece_id = %s",
                (piece_id,),
            )
            # One round trip per piece, not per record: the crossing
            # writes over the chain's direct reach, and a record-at-a-
            # time write is a thousand small waits on that road.
            cur.executemany(
                f"""INSERT INTO {schema.SCHEMA}.sections
                    (piece_id, slug, ordinal, body, document, statement_id)
                    VALUES (%s, %s, %s, %s, %s::json, NULL)""",
                [
                    (piece_id, key, ordinal, *sections.value_to_row(record))
                    for key, record, ordinal in triples
                ],
            )
            counts["facts"] += len(triples)
    return counts
