from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _fail, _missing_root, _pass, _root, read_routes
from gameright.core.starter import _DECIDED_SECTION, _run_cli
from gameright.core.doclayout import tree_path, tree_rel
from .names import DESIGN, INDEX_REL, KEBAB_RE, PROTOCOL, ROUTES_REL, _Refused, _UNSAFE, _slug_when, _title
from .documents import _design_doc, _protocol_doc, _prove_available
from .index import _index_names, _pick_table
from .routes import _routes_with_entry
from .vocabulary import declared_vocabularies
from .request import _check_request, _read_folder, _require_free, _resolve_vocabulary
from .legs import _compose_legs, _write_legs, _finish_check


# ---------------------------------------------------------------------------
# the build
# ---------------------------------------------------------------------------


def build_new(root: Path, opts: dict) -> Found:
    """Scaffold one doc under ``root``; refusals become FAIL results."""
    if not root.is_dir():
        return _missing_root(root, "a design/protocol tree")
    try:
        return _scaffold(root, opts)
    except _Refused as exc:
        return _fail([str(exc)], changed=0)










def _scaffold(root: Path, opts: dict) -> Found:
    name, folder, dry, rel, title, index_rel = _check_request(root, opts)
    (
        index_path, routes_path, index_file, routes_data, routes_file,
    ) = _read_folder(root, folder, index_rel)
    entry_key = _require_free(
        root, name, folder, rel, index_rel, index_file, routes_file, routes_data,
    )
    kind, lifecycle = _resolve_vocabulary(folder, index_rel, opts, index_file)
    legs, lines, lifecycles = _compose_legs(
        root, opts, name, folder, dry, rel, title, index_rel, entry_key,
        kind, lifecycle, index_path, routes_path, index_file, routes_file,
    )
    if dry:
        return _pass(lines, doc=rel, changed=0, dry_run=True)
    failed = _write_legs(rel, legs)
    if failed is not None:
        return failed
    return _finish_check(root, rel, lines)
