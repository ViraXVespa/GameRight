from __future__ import annotations
import subprocess
from pathlib import Path


class Git:
    """The act's git hands, over one checkout of the
    PR's branch. Every method is a thin subprocess
    call; tests drive the real thing over local trees
    (a local bare remote stands in for the host)."""

    def __init__(self, checkout) -> None:
        self.root = Path(checkout).expanduser()

    def _run(self, *args: str) -> tuple[int, str, str]:
        proc = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout, proc.stderr

    def rev_parse(self, ref: str) -> str:
        rc, out, _ = self._run("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        return out.strip() if rc == 0 else ""

    def fetch(self) -> bool:
        rc, _, _ = self._run("fetch", "origin")
        return rc == 0

    def checkout(self, ref: str) -> bool:
        rc, _, _ = self._run("checkout", ref)
        return rc == 0

    def current_branch(self) -> str:
        rc, out, _ = self._run("rev-parse", "--abbrev-ref", "HEAD")
        return out.strip() if rc == 0 else ""

    def dirty(self) -> bool:
        _, out, _ = self._run("status", "--porcelain")
        return bool(out.strip())

    def diff_names(self, a: str, b: str) -> list[str]:
        _, out, _ = self._run("diff", "--name-only", f"{a}...{b}")
        return [line for line in out.splitlines() if line]

    def diff_name_status(self, a: str, b: str) -> str:
        _, out, _ = self._run("diff", "--name-status", f"{a}...{b}")
        return out

    def merge(self, ref: str) -> tuple[bool, list[str]]:
        rc, _, _ = self._run("merge", "--no-edit", ref)
        if rc == 0:
            return True, []
        return False, sorted(self.conflicted())

    def merge_base(self, a: str, b: str) -> str:
        rc, out, _ = self._run("merge-base", a, b)
        return out.strip() if rc == 0 else ""

    def conflicted(self) -> dict[str, set[int]]:
        """Conflicted paths with the stages standing for
        each: {1 base, 2 ours, 3 theirs}; an add/add
        conflict stands as {2, 3} with no stage 1."""
        _, out, _ = self._run("ls-files", "-u")
        found: dict[str, set[int]] = {}
        for line in out.splitlines():
            meta, _, path = line.partition("\t")
            parts = meta.split()
            if len(parts) >= 3 and path:
                found.setdefault(path, set()).add(int(parts[2]))
        return found

    def stage_text(self, path: str, stage: int) -> str | None:
        rc, out, _ = self._run("show", f":{stage}:{path}")
        return out if rc == 0 else None

    def write(self, rel: str, text: str) -> None:
        target = self.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def add(self, *paths: str) -> None:
        if paths:
            self._run("add", "--", *paths)

    def add_all(self) -> None:
        self._run("add", "-A")

    def remove_file(self, rel: str) -> None:
        target = self.root / rel
        if target.exists():
            target.unlink()
        self._run("add", "-A", "--", rel)

    def commit_no_edit(self) -> bool:
        rc, _, _ = self._run("commit", "--no-edit")
        return rc == 0

    def commit(self, message: str) -> bool:
        rc, _, _ = self._run("commit", "-m", message)
        return rc == 0

    def abort_merge(self) -> None:
        self._run("merge", "--abort")

    def push(self, ref: str) -> tuple[bool, str]:
        rc, _, err = self._run("push", "origin", ref)
        return rc == 0, err.strip()
