"""The generate gate (issue #1717): `setup generate`'s
record of what each generated surface's last settled render
stood on, so a later run can leave a surface untouched when
nothing it stands on has moved.

The house definition of a surface's inputs stands in
`commitrender`: its declared sources (mergeregen's
declarations) and its own outputs. The gate prices exactly
that set, from the tree's own state — file identity is
the file's git blob id, taken from the index where the
file stands clean and computed from the content in git's
own form where it does not, so one content carries one
identity however it stands against the index — never
from a clock, a timestamp, or a seat's say-so. A surface whose recorded
inputs and outputs both stand exactly as its last settled
render left them is not regenerated; anything else renders
in the standing form, and the render's settled state is
what the gate records. A gated run and a full run over the
same tree state therefore produce identical surfaces, byte
for byte: the gate only ever skips a render whose inputs
provably did not move, and the render itself is the same
double-render settle the ungated act runs.

The record stands in the clone's common git dir, beside
the claims file the surfaces already keep there: per-clone
state, never committed, shared by every worktree of the
clone the way the surfaces' own renders are. A record that
cannot be read is no record — the run renders everything,
as an ungated run does — and a record that cannot be
written never fails the act: the render stands, and the
next run prices the surface again.

Two surfaces carry an input no file pattern names, and
their declarations say so in their own form. The baselines
surface's caution is tree-wide — its derivation measures
the merged tree, so a conflict anywhere refuses it — but
what the derivation reads is its checks' sweep, and its
declaration names that set as its gate sources (issue
#1956): the code roots, design/, docs/ and the skill
docs — with the sweep's root-level markdown priced by
rule beside them — priced like any other surface's
inputs, so a
change outside the sweep (a regenerated catalog, a
workflow file) leaves the baselines standing instead of
paying the derivation again. A tree whose code roots
cannot be read declares no gate sources, and the gate
prices the whole tree for it — every file git can see,
tracked or not, ignored or not — the widest honest
reading, standing as the fallback. And a
render can stand on state outside the tree's files: the
claims read the baselines render folds in, and the board
read the roadmap render stands on. Those ride the record
as caller-named extras, digested like any other input, so
a caller that cannot price them does not pass them and
the surface is simply never gated on their account."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

from . import cisetup, commitrender, mergeregen

STATE_REL = "gameright-generate-gate.json"
STATE_VERSION = 1
_ABSENT = "<absent>"


def state_path(root: Path) -> Path | None:
    """The gate record's home: the clone's common git dir,
    resolved from the tree's own files (commitrender's
    `_git_dir`, the same resolution the claims file's home
    stands on). None when the tree names no git dir — the
    gate simply does not stand there."""
    git_dir, problem = commitrender._git_dir(root)
    if problem:
        return None
    return git_dir / STATE_REL


def load_state(root: Path) -> dict:
    """The recorded gate state, or an empty state when no
    usable record stands: an absent file, an unreadable
    one, or a record of another version all read as no
    record, and the run that reads them renders in full."""
    path = state_path(root)
    if path is None:
        return {"version": STATE_VERSION, "surfaces": {}}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"version": STATE_VERSION, "surfaces": {}}
    if (
        not isinstance(raw, dict)
        or raw.get("version") != STATE_VERSION
        or not isinstance(raw.get("surfaces"), dict)
    ):
        return {"version": STATE_VERSION, "surfaces": {}}
    return raw


def save_state(root: Path, state: dict) -> bool:
    """Write the record beside itself and move it into
    place, so a reader never meets a half-written record.
    Best-effort by design: a failed write returns False and
    the act that rendered stands regardless."""
    path = state_path(root)
    if path is None:
        return False
    try:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(
            json.dumps(state, indent=1, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        tmp.replace(path)
    except OSError:
        return False
    return True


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
