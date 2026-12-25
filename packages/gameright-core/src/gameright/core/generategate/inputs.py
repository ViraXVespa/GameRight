from __future__ import annotations
import hashlib
import os
import subprocess
from pathlib import Path
from .. import cisetup, commitrender, mergeregen
from .state import _ABSENT


def _git_lines(root: Path, args: list[str]) -> list[str] | None:
    """One read-only git query over the tree, NUL-split by
    the caller. None when git does not answer — the gate
    then prices nothing and every surface renders."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, timeout=60, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.decode("utf-8", "surrogateescape").split("\0")


def _blob_id(root: Path, rel: str, algo: str) -> str:
    """One file's git blob id, computed from its content in
    git's own form (the `blob <length>` header and the
    content, hashed with the repo's object format): the
    identity a clean file carries in the index, computed
    for a file the index does not speak for, so a file's
    identity is its content's — staging it, which moves
    its content into the index unchanged, never moves its
    identity. A symlink's content is its target's name, as
    git records it. An absent file digests as its absence,
    cisetup's sentinel."""
    full = root / rel
    if not full.is_symlink() and not full.is_file():
        return _ABSENT
    try:
        if full.is_symlink():
            data = os.fsencode(os.readlink(full))
        else:
            data = full.read_bytes()
    except OSError:
        return _ABSENT
    h = hashlib.new(algo)
    h.update(b"blob ")
    h.update(str(len(data)).encode("ascii"))
    h.update(b"\0")
    h.update(data)
    return "blob:" + h.hexdigest()


def tree_file_ids(root: Path) -> dict[str, str] | None:
    """Every file git can see in the tree, mapped to its
    identity: the index's blob id where the file stands
    clean against the index, and the same blob id computed
    from content where it does not (modified,
    staged-differing, untracked, ignored, a symlink) — one
    identity per content, however the file stands against
    the index. None when git does not answer."""
    listed = _git_lines(root, ["ls-files", "-s", "-z"])
    if listed is None:
        return None
    index: dict[str, str] = {}
    for entry in listed:
        if not entry or "\t" not in entry:
            continue
        meta, rel = entry.split("\t", 1)
        parts = meta.split()
        if len(parts) >= 2:
            index[rel] = parts[1]
    status = _git_lines(
        root,
        ["status", "--porcelain", "-z", "--untracked-files=all"],
    )
    if status is None:
        return None
    dirty: set[str] = set()
    i = 0
    while i < len(status):
        entry = status[i]
        i += 1
        if len(entry) < 4:
            continue
        code, rel = entry[:2], entry[3:]
        dirty.add(rel)
        if code[0] in "RC" or code[1] in "RC":
            # A rename or copy entry carries its source path
            # as the next NUL field; that path moved too.
            if i < len(status):
                dirty.add(status[i])
                i += 1
    others = _git_lines(
        root, ["ls-files", "--others", "-z", "--exclude-standard"],
    )
    ignored = _git_lines(
        root, ["ls-files", "--others", "-z", "-i",
               "--exclude-standard"],
    )
    if others is None or ignored is None:
        return None
    fmt = _git_lines(root, ["rev-parse", "--show-object-format"])
    algo = fmt[0].strip() if fmt and fmt[0].strip() else "sha1"
    ids: dict[str, str] = {}
    paths = set(index) | set(others) | set(ignored)
    for rel in sorted(paths):
        full = root / rel
        if rel in index and rel not in dirty and not full.is_symlink():
            ids[rel] = "blob:" + index[rel]
        else:
            ids[rel] = _blob_id(root, rel, algo)
    return ids


def surface_inputs(
    decl: mergeregen.GeneratedSurface,
    ids: dict[str, str],
    extra_paths: tuple[str, ...] = (),
) -> dict[str, str]:
    """One surface's input set priced off the tree identity
    map: the files its declared sources name, its own
    outputs, and any extra paths the caller names (the
    roadmap's README, which its render rewrites, rides
    here). A tree-wide surface's set is the whole map,
    unless its declaration names gate sources (the
    baselines surface's read set, issue #1956), which
    price instead. An
    output the tree does not hold yet prices as absent —
    a surface never rendered is a surface whose inputs
    moved, in the only sense the gate needs."""
    if decl.tree_wide and decl.gate_sources is None:
        return dict(ids)
    patterns = (
        decl.gate_sources if decl.gate_sources is not None else decl.sources
    )
    out: dict[str, str] = {}
    for rel in sorted(ids):
        if any(
            mergeregen._pattern_matches(pat, rel)
            for pat in patterns
        ) or (
            # The docs sweep's root leg (issue #1956): a
            # gate-priced surface's set also carries the
            # tree's root-level markdown, which no prefix
            # pattern names — a root doc is priced by its
            # standing at the root, never by a glob that
            # would also price generated markdown the
            # sweep never reads.
            decl.gate_sources is not None
            and "/" not in rel
            and rel.endswith(".md")
        ):
            out[rel] = ids[rel]
    for rel in decl.paths + tuple(extra_paths):
        out[rel] = ids.get(rel, _ABSENT)
    return out


def inputs_digest(
    inputs: dict[str, str], extras: dict[str, str],
) -> str:
    """The one digest a surface's priced state stands or
    falls by: its input files' identities and its named
    extras (a claims ref, a board snapshot's digest),
    folded in sorted order."""
    h = hashlib.sha256()
    for rel in sorted(inputs):
        h.update(rel.encode("utf-8", "surrogateescape"))
        h.update(b"\0")
        h.update(inputs[rel].encode("ascii", "replace"))
        h.update(b"\0")
    for name in sorted(extras):
        h.update(b"extra:")
        h.update(name.encode("utf-8"))
        h.update(b"\0")
        h.update(extras[name].encode("utf-8", "surrogateescape"))
        h.update(b"\0")
    return h.hexdigest()


def output_digests(
    root: Path, paths: tuple[str, ...],
) -> dict[str, str]:
    """A surface's outputs as they stand now, content-hashed
    (the outputs arm of the gate: a hand-edited output is an
    input that moved, and the surface re-renders)."""
    return {
        rel: cisetup._file_digest(root, rel) for rel in paths
    }


def stands(
    state: dict,
    key: str,
    inputs: dict[str, str],
    extras: dict[str, str],
    root: Path,
    paths: tuple[str, ...],
) -> bool:
    """Whether the surface may stand ungenerated: a record
    stands for it, the record's input digest is the digest
    the tree prices now, and its outputs stand exactly as
    the record left them."""
    record = state.get("surfaces", {}).get(key)
    if not isinstance(record, dict):
        return False
    if record.get("inputs") != inputs_digest(inputs, extras):
        return False
    return record.get("outputs") == output_digests(root, paths)


def record(
    state: dict,
    key: str,
    inputs: dict[str, str],
    extras: dict[str, str],
    root: Path,
    paths: tuple[str, ...],
) -> None:
    """Record a settled render's priced state: the inputs
    as they stand after the render (a render can move its
    own sources — the roadmap render rewrites its source
    roadmap — so the record prices the settled tree, never
    the pre-render one) and the outputs it settled on."""
    state.setdefault("surfaces", {})[key] = {
        "inputs": inputs_digest(inputs, extras),
        "outputs": output_digests(root, paths),
    }
