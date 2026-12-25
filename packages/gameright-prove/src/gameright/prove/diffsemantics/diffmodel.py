from __future__ import annotations
import re
from pathlib import Path
from gameright.core.found import Found, _git, _missing_root
from .scope import _Change, _DiffProblem, _in_scope


class _Diff:
    """One reading of a change set: its changes, and the old and
    new text of the files it touches, plus the new tree's file
    list and texts for the survivor scan. ``head`` None is the
    working tree; ``base`` is the rev the diff is taken against."""

    def __init__(self, root: Path, range_spec: str | None):
        self.root = root
        self.base, self.head = self._resolve(range_spec)
        self.changes = self._read_changes()
        self._old: dict[str, str | None] = {}
        self._new: dict[str, str | None] = {}
        self._files: list[str] | None = None
        if self.head is not None:
            self._preload(self.head, self._new)

    def _preload(self, rev: str, store: dict) -> None:
        """Read every in-scope file of a revision in one
        cat-file batch (the demo's preload): the survivor scan
        touches the whole tree, and a git-show per file would
        make a range run on a real tree take minutes. Working-
        tree texts need no preload — they read from disk."""
        import subprocess

        want = [p for p in self.files if _in_scope(p)]
        if not want:
            return
        data = "".join(f"{rev}:{p}\n" for p in want).encode()
        out = subprocess.run(
            ["git", "cat-file", "--batch"],
            cwd=self.root,
            input=data,
            capture_output=True,
        ).stdout
        i = 0
        for path in want:
            nl = out.index(b"\n", i)
            header = out[i:nl].split()
            if header[-1:] == [b"missing"]:
                store[path] = None
                i = nl + 1
                continue
            size = int(header[2])
            store[path] = out[nl + 1 : nl + 1 + size].decode(
                "utf-8", "replace"
            )
            i = nl + 1 + size + 1

    def _resolve(self, range_spec: str | None) -> tuple[str, str | None]:
        if not range_spec:
            return "HEAD", None
        if "..." in range_spec:
            left, right = range_spec.split("...", 1)
            code, out, _ = _git(self.root, "merge-base", left, right)
            return (out.strip() if code == 0 and out.strip() else left), right
        if ".." in range_spec:
            left, right = range_spec.split("..", 1)
            return left, right
        return range_spec, None

    def _args(self) -> list[str]:
        return [self.base, self.head] if self.head else [self.base]

    def _read_changes(self) -> list[_Change]:
        code, out, _ = _git(
            self.root, "diff", "--name-status", "-M", *self._args()
        )
        if code != 0:
            raise _DiffProblem(
                f"git could not read the change set against {self.base!r} "
                f"in {self.root}: the diff the detectors judge could "
                "not be taken."
            )
        by_path: dict[str, _Change] = {}
        for line in out.splitlines():
            parts = line.split("\t")
            status = parts[0][0]
            change = _Change(
                parts[-1], status, parts[1] if status == "R" else parts[-1]
            )
            by_path[change.path] = change
        code, out, _ = _git(self.root, "diff", "-U0", "-M", *self._args())
        if code != 0:
            raise _DiffProblem(
                f"git could not read the diff against {self.base!r} "
                f"in {self.root}: the diff the detectors judge could "
                "not be taken."
            )
        current: _Change | None = None
        new_no = old_no = 0
        for line in out.splitlines():
            if line.startswith("+++ "):
                current = by_path.get(line[6:]) if line[4:6] == "b/" else None
            elif line.startswith("@@"):
                match = re.match(r"@@ -(\d+)\S* \+(\d+)", line)
                if match:
                    old_no, new_no = int(match.group(1)), int(match.group(2))
            elif current is not None and line.startswith("+"):
                current.added.append((new_no, line[1:]))
                new_no += 1
            elif current is not None and line.startswith("-"):
                current.removed.append((old_no, line[1:]))
                old_no += 1
        if self.head is None:
            code, out, _ = _git(
                self.root, "ls-files", "--others", "--exclude-standard"
            )
            if code == 0:
                for path in out.splitlines():
                    if path and path not in by_path:
                        change = _Change(path, "A", path)
                        text = self._worktree_text(path)
                        if text is not None:
                            change.added = list(
                                enumerate(text.splitlines(), 1)
                            )
                        by_path[path] = change
        return sorted(by_path.values(), key=lambda c: c.path)

    def _worktree_text(self, path: str) -> str | None:
        target = self.root / path
        if not target.is_file():
            return None
        try:
            return target.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            return None

    def _show(self, rev: str, path: str) -> str | None:
        try:
            code, out, _ = _git(self.root, "show", f"{rev}:{path}")
        except UnicodeDecodeError:
            # A blob that is not UTF-8 text (a font, an image)
            # has no nameable text content: the detectors judge
            # the change set on the text it does carry, so the
            # read stands down instead of raising (issue #830).
            return None
        return out if code == 0 else None

    def old_text(self, path: str) -> str | None:
        if path not in self._old:
            self._old[path] = self._show(self.base, path)
        return self._old[path]

    def new_text(self, path: str) -> str | None:
        if path not in self._new:
            if self.head is not None:
                self._new[path] = self._show(self.head, path)
            else:
                self._new[path] = self._worktree_text(path)
        return self._new[path]

    @property
    def files(self) -> list[str]:
        """The new tree's files (the survivors a name can live in)."""
        if self._files is None:
            if self.head is not None:
                code, out, _ = _git(
                    self.root, "ls-tree", "-r", "--name-only", self.head
                )
                self._files = (
                    [p for p in out.splitlines() if p] if code == 0 else []
                )
            else:
                code, out, _ = _git(
                    self.root,
                    "ls-files", "--cached", "--others", "--exclude-standard",
                )
                listed = out.splitlines() if code == 0 else []
                self._files = [
                    p for p in dict.fromkeys(listed)
                    if p and (self.root / p).is_file()
                ]
        return self._files

    @property
    def changed_paths(self) -> set[str]:
        return {c.path for c in self.changes} | {c.old for c in self.changes}
