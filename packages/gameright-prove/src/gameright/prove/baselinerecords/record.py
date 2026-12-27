from __future__ import annotations
import hashlib
import json
import re
import subprocess
from pathlib import Path
from gameright.core.doclayout import tree_rel


RECORDS_REL = "state/baseline-records"


_RECORD_KINDS = ("bank", "raise", "shrink", "restate", "remove", "resolve")


_KEY_NAMES = ("path", "dupe", "component")


def records_dir_rel(rel: str, root: Path | None = None) -> str:
    """The records directory a baseline's decisions stand
    in, tree-relative: the baseline's own filename without
    its suffix, under the records root."""
    name = Path(rel).name
    if name.endswith(".json"):
        name = name[: -len(".json")]
    placed = f"{RECORDS_REL}/{name}"
    if root is None:
        return placed
    return tree_rel(root, placed)


def _record_files_in(root: Path, rel: str) -> list[Path]:
    """The record files standing in the tree for a baseline,
    sorted by name so every read walks them in one order."""
    folder = root / records_dir_rel(rel, root)
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.json"))


def records_stand(root: Path, rel: str) -> bool:
    """Whether any decision records stand for the baseline
    at rel in this tree — the form's whole declaration."""
    return bool(_record_files_in(root, rel))


def _git_lines(root: Path, args: list[str]) -> tuple[int, str]:
    """(returncode, stdout) for one git read in root; (-1, "")
    when git itself cannot be run."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
        )
    except OSError:
        return -1, ""
    return result.returncode, result.stdout


def _record_texts_at_ref(
    root: Path, rel: str, ref: str
) -> tuple[list[tuple[str, str]] | None, str]:
    """([(record filename, text)], problem) for the records
    standing for a baseline at a git ref — None when no
    records stand there. A ref that does not resolve is a
    problem in plain words: an anchor that cannot be read
    must refuse, never guess.

    The texts are read in one batch (issue #1944): the
    folder's names come from one ls-tree, and the records
    themselves from a single `git cat-file --batch`
    session — the diff-semantics preload's shape — never
    a subprocess per record. A real tree's records number
    in the thousands, and the per-record form priced a
    derivation in tens of minutes of process spawns for
    the identical texts."""
    folder = records_dir_rel(rel, root)
    code, _ = _git_lines(
        root, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"]
    )
    if code == -1:
        return None, (
            f"{rel}: the records at {ref!r} could not be read "
            "— git itself could not be run on this machine, so "
            "the base's records cannot anchor the judgement."
        )
    if code != 0:
        return None, (
            f"{rel}: the records at {ref!r} could not be read "
            "— no commit by that name in this tree's git "
            "history. Pass a ref that resolves (the base "
            "branch, a merge base, a commit)."
        )
    code, listing = _git_lines(
        root, ["ls-tree", "-r", "--name-only", ref, "--", folder]
    )
    if code != 0 or not listing.strip():
        return None, ""
    names = [
        name
        for name in sorted(name.strip() for name in listing.splitlines())
        if name.endswith(".json")
    ]
    if not names:
        return [], ""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "cat-file", "--batch"],
            input="".join(f"{ref}:{name}\n" for name in names).encode(),
            capture_output=True,
        ).stdout
    except OSError:
        return None, (
            f"{rel}: the records at {ref!r} could not be read "
            "— git itself could not be run on this machine, so "
            "the base's records cannot anchor the judgement."
        )
    texts: list[tuple[str, str]] = []
    at = 0
    for name in names:
        problem = (
            f"{rel}: the record {name} stands at {ref} "
            "but could not be read from it, so the base's "
            "records cannot anchor the judgement."
        )
        try:
            nl = out.index(b"\n", at)
            header = out[at:nl].split()
            if header[-1:] == [b"missing"]:
                return None, problem
            size = int(header[2])
            text = out[nl + 1 : nl + 1 + size].decode("utf-8", "replace")
        except (ValueError, IndexError):
            return None, problem
        texts.append((Path(name).name, text))
        at = nl + 1 + size + 1
    return texts, ""


def records_stand_at_ref(root: Path, rel: str, ref: str) -> bool:
    """Whether decision records stand for the baseline at a
    git ref. An unreadable ref reads as no records — the
    callers that judge on the answer read the fold itself,
    whose read names an unreadable ref as the problem it
    is."""
    texts, problem = _record_texts_at_ref(root, rel, ref)
    return not problem and texts is not None


def is_claim(record) -> bool:
    """Whether a record stands in the claim form: the
    decision (baseline, kind, key, entry) with no "after" —
    a bank's move carried unchained, written by a save
    in-branch and chained only at the landing (issue
    #2027's decoupling: generation is allocated at the
    serializing point, never in-branch against a moving
    base). A claim's identity is its digest like any
    record's, so the same decision claimed on two
    branches is the same file and merges by standing
    beside itself."""
    return isinstance(record, dict) and "after" not in record


def record_digest(record: dict) -> str:
    """A record's identity: the sha256 of its canonical
    form. One decision carries one digest however it is
    formatted on disk, so identity never rides on a
    filename, a clock, or a counter."""
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _slug(key: dict) -> str:
    """A filename-safe form of an entry's key name, with a
    short hash of the whole key so two names that sanitise
    alike still name different files."""
    name = next((key[k] for k in _KEY_NAMES if k in key), "entry")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-")[:40].strip("-")
    hashed = hashlib.sha256(
        json.dumps(key, sort_keys=True).encode("utf-8")
    ).hexdigest()[:8]
    return f"{slug or 'entry'}--{hashed}"


def record_filename(record: dict) -> str:
    """The filename a record stands under: its entry's slug
    and its own digest. The same decision recorded twice —
    on two branches, say — is the same file, so the two
    copies merge as one; a different decision is a
    different file, so decisions never collide."""
    return f"{_slug(record.get('key') or {})}--{record_digest(record)[:16]}.json"
