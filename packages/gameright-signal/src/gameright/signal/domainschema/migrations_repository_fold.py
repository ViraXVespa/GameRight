"""The repositories record's fold (GR #3180),
carried onto a schema that already stands: the
record's malformed rows — a bare name landed as an
owner with an empty name, the whole shorthand
stuffed into the two-part key — fold into the
canonical row of the same repository, and the
record stands one row per repository.

The canonical form is the stated full name,
(owner, name) as the repository states it: the
pair is GitHub's own identity for the repo, the
form the webhook payloads carry, and the form
every other record in the layer already speaks.
The malformed row is not a second spelling of the
identity — it is a shorthand landed in the key,
minted where an act upserted a bare name (the
GR #2143 minting) and stocked where a consumer's
config spelling became the record's partition:
stock and takes stood on both sides of one
repository, and which side a take landed on
depended on which form stocked it, so a cycle
reading one partition never saw the other's rows
— GR #3180's specimen, a taken row stranded where
the prep's partition did not reach.

The fold, per malformed row, in the guarded form
this tail's fragments carry — it reads the
standing record first and acts only where the
judged shape stands, so a database already folded
(a fresh database, or this fragment's own second
running) changes nothing:

- the row's canonical namesake is the one
  standing row whose name the shorthand is. No
  namesake, or several, and the row is not this
  fold's to judge: it stands whole, for a course
  of its own — the fold never guesses a target.
- the collision census runs before any write:
  where a unique-keyed dependent (issues and
  pull_requests by number, pushes by ref and
  after-head, repo_documents by path) carries the
  same natural key on both sides, the two rows
  are duplicate landings of one entity, and
  merging them is a judgment this fold does not
  make in silence — the malformed row stands
  whole, no partial fold, for a course of its
  own. Silent loss of stock is the one refused
  outcome.
- collision-free, every dependent the census
  names is re-pointed to the canonical row —
  assignments, issues, pull_requests, pushes,
  regression_records, repo_documents, the
  verification assignment rows, worktree_queue —
  takes and stock preserved whole: the fold moves
  references, it does not rewrite the stock they
  name. The queue's rows are movements' records
  with no unique key of their own; both sides'
  rows stand after the fold under the one
  repository, exactly as one partition's own
  history already stands, and the pool's standing
  read judges per path as it always has. The
  history twins carry repository_id as a copied
  fact of a version's standing, not a reference,
  and no twin row names a malformed row on the
  record this fold judges; they stand as written.
- the malformed row retires.

The resolution that keeps the fold folded stands
in the code, not here: the record's own
resolution (domainwrite.resolve_repository),
which every consumer now reads — a bare name
resolves to a standing row or refuses, and never
creates one.
"""
from __future__ import annotations

#: This migration's place in the tail's landing
#: order: the wake-divergence fragment stands at
#: 19 on the merged head, and this fragment takes
#: the next order.
ORDER = 20

STATEMENTS: tuple[str, ...] = (
    """DO $$
DECLARE
    malformed RECORD;
    namesakes BIGINT;
    canonical_id BIGINT;
    collisions BIGINT;
BEGIN
    FOR malformed IN
        SELECT id, owner FROM repositories
        WHERE name = '' ORDER BY id
    LOOP
        SELECT count(*) INTO namesakes
        FROM repositories
        WHERE name = malformed.owner AND id <> malformed.id;
        IF namesakes <> 1 THEN
            CONTINUE;
        END IF;
        SELECT id INTO canonical_id
        FROM repositories
        WHERE name = malformed.owner AND id <> malformed.id;
        SELECT
            (SELECT count(*) FROM issues m
             JOIN issues c ON c.number = m.number
               AND c.repository_id = canonical_id
             WHERE m.repository_id = malformed.id)
          + (SELECT count(*) FROM pull_requests m
             JOIN pull_requests c ON c.number = m.number
               AND c.repository_id = canonical_id
             WHERE m.repository_id = malformed.id)
          + (SELECT count(*) FROM pushes m
             JOIN pushes c ON c.ref = m.ref
               AND c.after_sha = m.after_sha
               AND c.repository_id = canonical_id
             WHERE m.repository_id = malformed.id)
          + (SELECT count(*) FROM repo_documents m
             JOIN repo_documents c ON c.path = m.path
               AND c.repository_id = canonical_id
             WHERE m.repository_id = malformed.id)
        INTO collisions;
        IF collisions > 0 THEN
            CONTINUE;
        END IF;
        UPDATE assignments
            SET repository_id = canonical_id
            WHERE repository_id = malformed.id;
        UPDATE issues
            SET repository_id = canonical_id
            WHERE repository_id = malformed.id;
        UPDATE pull_requests
            SET repository_id = canonical_id
            WHERE repository_id = malformed.id;
        UPDATE pushes
            SET repository_id = canonical_id
            WHERE repository_id = malformed.id;
        UPDATE regression_records
            SET repository_id = canonical_id
            WHERE repository_id = malformed.id;
        UPDATE repo_documents
            SET repository_id = canonical_id
            WHERE repository_id = malformed.id;
        UPDATE verification_assignments
            SET repository_id = canonical_id
            WHERE repository_id = malformed.id;
        UPDATE worktree_queue
            SET repository_id = canonical_id
            WHERE repository_id = malformed.id;
        DELETE FROM repositories WHERE id = malformed.id;
    END LOOP;
END;
$$""",
)
