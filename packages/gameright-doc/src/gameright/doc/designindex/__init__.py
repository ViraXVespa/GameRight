"""The design index's composition (GR #2493, census stage 11).

design/README.md is the design corpus's front door; its index
tables are not hand-kept. Every design doc carries its own
entry in its head — the `Status:` and `Read when:` headers the
scaffold already writes — and the index block between the
markers in the README renders from those headers, composed
here. A design landing that births a doc re-renders the block
in its own act (the scaffold's design leg does it for its
docs), and a specimen pins the committed block to this
composition, so the index cannot drift from the corpus it
indexes. The README's prose around the block — the layout,
the status key, the specimen convention — stays authored;
only the tables render.
"""
from .compose import (  # noqa: F401
    BEGIN,
    END,
    INDEX_FILE,
    compose_block,
    parse_header,
    read_entries,
    render_index_text,
    splice_block,
)
