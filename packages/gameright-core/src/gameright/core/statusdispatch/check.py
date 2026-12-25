from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from .. import statusgates, statuspacket
from ..found import Found, _root
from ..statusreport import _resolve
from .patterns import STORE_MARKER, STORE_README, STORE_REL
from .section import _check_found, compute_section, unverified_section
from .resolve import _gate_verdicts, _read_registry, resolve_entry
from .parse import parse_entry


def run_dispatch_check(
    store_path: Path,
    registry_path: Path,
    root: Path,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over one store.
    Nothing is written; the run fails on any state but
    sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    store = str(store_path)
    if not store_path.is_dir():
        section = unverified_section(
            store, "the path is not a directory", moment
        )
        return _check_found(section), section
    entry_files = sorted(
        p for p in store_path.glob("*.md") if p.name != STORE_README
    )
    declared_empty = False
    entries: list[dict] = []
    if not entry_files:
        readme = store_path / STORE_README
        if readme.is_file():
            try:
                declared_empty = STORE_MARKER in (
                    readme.read_text(encoding="utf-8-sig").lower()
                )
            except (OSError, UnicodeDecodeError):
                declared_empty = False
    registry, registry_problem = _read_registry(registry_path)
    seen: set[str] = set()
    for path in entry_files:
        name = path.stem
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            entry = parse_entry(name, "")
            entry["defects"] = []
            entry["unverifiable"] = "the entry file cannot be read as UTF-8 text"
            entries.append(entry)
            continue
        entry = parse_entry(name, text)
        if name in seen:
            entry["defects"].append(
                {
                    "kind": "malformed",
                    "detail": (
                        f"the store carries two entries named "
                        f"{name} — one name must name one dispatch"
                    ),
                }
            )
        seen.add(name)
        resolve_entry(entry, root)
        if registry is not None:
            _gate_verdicts(entry, registry)
        entries.append(entry)
    section = compute_section(
        entries, store, registry_problem, declared_empty, moment
    )
    if not entries and not declared_empty:
        section["counts"]["defects"] += 1
        section["state"] = "defective"
    return _check_found(section), section


def dispatch_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status dispatch-check``.

    With ``--store`` named directly, the store is the
    run's subject: the registry defaults to the
    ``gates.md`` beside the store's tree (the store is
    the tree's ``dispatch.d``) unless ``--registry``
    names it, file citations resolve against that
    tree, and the config is not loaded — an unrelated
    config problem must not block the read, the
    gates-check rule. Without ``--store``, the store
    and registry resolve through the config exactly
    as gates-check resolves its registry."""
    args = ctx.args
    store_arg = str(getattr(args, "store", "") or "")
    registry_arg = str(getattr(args, "registry", "") or "")
    if store_arg:
        store_path = Path(store_arg).expanduser()
        root = store_path.parent
        if registry_arg:
            registry_path = Path(registry_arg).expanduser()
        else:
            registry_path = root / statusgates.REGISTRY_REL
        found, _section = run_dispatch_check(
            store_path, registry_path, root
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        ctx.out.extend(problems + ["The check did not run."])
        return "FAIL", {"error": "bad-config"}
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    store_path = _resolve(root, watch.dispatch or STORE_REL)
    if registry_arg:
        registry_path = Path(registry_arg).expanduser()
        if not registry_path.is_absolute():
            registry_path = root / registry_path
    else:
        registry_path = _resolve(
            root, watch.gates or statusgates.REGISTRY_REL
        )
    found, _section = run_dispatch_check(store_path, registry_path, root)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
