"""Size baselines — the warnscan ratchet for the size checks.

Shared by the docs-size and file-cap families (``docssize`` and
``filecap``): a committed JSON baseline records the standing
over-cap files, and the checks ratchet against it. Split out of
``prove.py`` along the check boundaries (issue #307); semantics
unchanged.

The cap checks (file-cap, and the Godot toolset's script-cap)
record duplicate basenames in the same file (issue #338): a
``{"dupe", "paths"}`` record beside the ``{"path", "bytes"}``
ones, judged by the same standing / new / grown / stale split.
Since issue #748 the size checks' baselines also carry the
component tier's records — a ``{"component", "bytes"}`` record
banking a declared subsystem's total — judged by the same
split and guarded by the same never-up discipline.

A baseline is the user's committed record, not the writer's
schema: an entry may carry keys beyond the ones the check
judges by — a per-entry ``note``, say — and a re-save carries
every such key forward untouched (issue #463). Only the values
the re-save exists to update (a size entry's ``bytes``, a dupe
entry's ``paths``) and the entries added or removed under the
checks' standing rules may change; the writers read the
standing file back before they rewrite it so nothing the user
wrote is silently eaten.

Since issue #472 the re-save is also where the ratchet's
"never up" half is enforced: a re-save that would RAISE an
entry (a recorded file's new size above its recorded size, a
recorded dupe standing at paths beyond its recorded set) or
ADD an entry the baseline never recorded is refused in plain
words, unless the save carries an explicit allowance
(--allow-raise with its reason and authorising issue), in
which case the move is written onto the entry it authorises
as a raise record in the entry's ``raises`` list — the record
and the value it authorises in one place, never a separate
ledger. The checks can also judge a standing baseline against
its version at a git ref (--baseline-base), the CI half a
consumer's own pawl script used to carry: upward moves since
the ref must be covered by the raise records standing on the
entries, and the records themselves are append-only while
their entry stands.

Since issue #1747 a baseline may stand in the records form
instead: its decisions version as individual append-only
record files (``baselinerecords``), the JSON file is their
generated fold — unversioned, materialized wherever a
reader stands — and every read in this module (the loaders,
the re-save's carry-forward, the base and change judgements'
anchors at a ref, the landing derivation's claims) reads the
fold wherever records stand, in the tree or at the ref. The
floor a check enforces is unchanged; its expected values
come from the base's records, never from a baseline file a
change carries in its own tree. A baseline with no records
stands in the file form above, untouched.
"""
from __future__ import annotations
from .assemble import assemble_ledger  # noqa: F401
from .basebaseline import baseline_base_problems  # noqa: F401
from .baseline import (
    DOCS_BASELINE,  # noqa: F401
    FILE_CAP_BASELINE,  # noqa: F401
    SCRIPT_CAP_BASELINE,  # noqa: F401
    _load_size_baseline,  # noqa: F401
)
from .baseline2 import (
    _change_baseline_lines,  # noqa: F401
    _change_component_baseline_lines,  # noqa: F401
    _change_dupe_baseline_lines,  # noqa: F401
)
from .baselinecap import _load_cap_baseline  # noqa: F401
from .baselinechange import change_baseline  # noqa: F401
from .baselineform import _store_baseline  # noqa: F401
from .baselinelines import (
    _component_baseline_fields,  # noqa: F401
    _component_baseline_lines,  # noqa: F401
    _dupe_baseline_lines,  # noqa: F401
    _raise_refusal_remedy,  # noqa: F401
)
from .baselinesize import (
    _baseline_fields,  # noqa: F401
    _baseline_split,  # noqa: F401
    _write_size_baseline,  # noqa: F401
)
from .baselinewrite import (
    _dupe_baseline_fields,  # noqa: F401
    _dupe_split,  # noqa: F401
    _write_cap_baseline,  # noqa: F401
)
from .cap import (
    GROWTH_LEDGER,  # noqa: F401
    LEDGER_BASELINES,  # noqa: F401
    _landing_cap_payload,  # noqa: F401
    _write_cap_baseline_at_landing,  # noqa: F401
)
from .component import RAISES_KEY  # noqa: F401
from .landing import change_claims, landing_claims  # noqa: F401
from .landingcarry import (
    _claims_from_payload,  # noqa: F401
    _landing_idempotence_defect,  # noqa: F401
)
from .landingsize import (
    _landing_size_payload,  # noqa: F401
    _write_size_baseline_at_landing,  # noqa: F401
)
from .ledgerstanding import ledger_base_problems  # noqa: F401
from .lines import _baseline_lines  # noqa: F401
