from __future__ import annotations
from ..filecap import (
    FILE_CAP_BASELINE,
    FILE_CAP_BYTES,
    Found,
    Path,
    _baseline_fields,
    _baseline_lines,
    _baseline_split,
    _change_baseline_lines,
    _change_component_baseline_lines,
    _change_dupe_baseline_lines,
    _component_baseline_fields,
    _component_baseline_lines,
    _dupe_baseline_fields,
    _dupe_baseline_lines,
    _dupe_split,
    _load_cap_baseline,
    _missing_root,
    _raise_refusal_remedy,
    _rel,
    _typed_files,
    _write_cap_baseline,
    _write_cap_baseline_at_landing,
    band_floor,
    baseline_base_problems,
    change_baseline,
    code_roots,
    file_components,
    file_types,
    fnmatch,
    landing_claims,
    repo_files,
)


class _FileCapRunStage1:
    def _stage1(self) -> bool:
        if self.limit is not None and self.limit < 0:
            self.result = Found(
                lines=[
                    f"--limit must be 0 or more, got {self.limit}: a negative "
                    "cap puts every file over it. Nothing was checked."
                ],
                status="FAIL",
                fields={"error": "negative-limit", "limit": self.limit},
            )
            return True
        if self.limit is not None and not self.type_name:
            self.result = Found(
                lines=[
                    "--limit overrides one type's cap, but no --type "
                    "names which: each configured type carries its own "
                    "limit, so a bare override has nothing honest to "
                    "apply to. Name the type, e.g. "
                    "--type python --limit 12000. Nothing was checked."
                ],
                status="FAIL",
                fields={"error": "limit-without-type", "limit": self.limit},
            )
            return True
        if not self.root.is_dir():
            self.result = _missing_root(self.root, "files to cap-check")
            return True
        self.types, self.problem = file_types(self.root)
        if self.problem:
            self.result = Found(
                lines=[
                    "design/routes.yaml declares the file types file-cap "
                    f"checks, but they could not be read: {self.problem}",
                    "Fix the declaration (a top-level file_types mapping "
                    "of type name to extensions, limit and dupe scope) "
                    "or remove it to use the default types (python .py, "
                    f"gdscript .gd; {FILE_CAP_BYTES} bytes each). "
                    "Nothing was checked.",
                ],
                status="FAIL",
                fields={"error": "file-types-unreadable", "checked": 0},
            )
            return True
        self.roots, self.problem = code_roots(self.root)
        if self.problem:
            self.result = Found(
                lines=[
                    "design/routes.yaml declares the code roots file-cap "
                    f"checks under, but they could not be read: {self.problem}",
                    "Fix the declaration (a top-level code_roots list of "
                    "tree-relative directories) or remove it to use the "
                    "default roots (scripts/, tools/data/). Nothing was checked.",
                ],
                status="FAIL",
                fields={"error": "code-roots-unreadable", "checked": 0},
            )
            return True
        self.components, self.problem = file_components(self.root)
        if self.problem:
            self.result = Found(
                lines=[
                    "design/routes.yaml declares the components "
                    f"file-cap totals, but they could not be read: {self.problem}",
                    "Fix the declaration (a top-level file_components "
                    "mapping of component name to its path patterns) "
                    "or remove it to run without the component tier. "
                    "Nothing was checked.",
                ],
                status="FAIL",
                fields={"error": "file-components-unreadable", "checked": 0},
            )
            return True
        if self.type_name:
            self.selected = [entry for entry in self.types if entry.name == self.type_name]
            if not self.selected:
                self.known = ", ".join(entry.name for entry in self.types)
                self.result = Found(
                    lines=[
                        f"--type {self.type_name} names no configured file "
                        f"type: this tree configures {self.known}. Nothing "
                        "was checked."
                    ],
                    status="FAIL",
                    fields={"error": "unknown-type", "type": self.type_name},
                )
                return True
            self.types = self.selected
        if self.limit is not None:
            self.types = [entry._replace(limit=self.limit) for entry in self.types]

        self.lines: list[str] = []
        self.over_rows: list[tuple[int, str, str, int]] = []
        self.band_rows: list[tuple[int, str, str, int]] = []
        self.dupe_rows: list[tuple[str, str, list[str]]] = []
        self.sized: dict[str, int] = {}
        self.checked = 0
        for self.entry in self.types:
            self.files = _typed_files(self.root, self.roots, self.entry.extensions)
            self.checked += len(self.files)
            self.lines.append(
                f"{self.entry.name} ({', '.join(self.entry.extensions)}): "
                f"{len(self.files)} file(s), cap {self.entry.limit} bytes, "
                f"dupes {self.entry.dupes}"
            )
            self.floor = band_floor(self.entry)
            self.by_key: dict[tuple[str, str], list[str]] = {}
            for self.path in self.files:
                self.size = self.path.stat().st_size
                self.sized[_rel(self.root, self.path)] = self.size
                if self.size >= self.entry.limit:
                    self.over_rows.append((self.size, _rel(self.root, self.path), self.entry.name, self.entry.limit))
                elif self.size >= self.floor:
                    self.band_rows.append((self.size, _rel(self.root, self.path), self.entry.name, self.entry.limit))
                if self.entry.dupes == "off":
                    continue
                self.base = self.path.name.lower()
                if self.base in self.entry.dupe_allow:
                    continue
                # "roots" keys on the basename alone; "package" keys
                # on the directory too, so a basename only counts
                # against files beside it.
                self.key = (str(self.path.parent), self.base) if self.entry.dupes == "package" else ("", self.base)
                self.by_key.setdefault(self.key, []).append(_rel(self.root, self.path))
            for (self._where, self.base), self.paths in sorted(self.by_key.items()):
                if len(self.paths) > 1:
                    self.dupe_rows.append((self.base, self.entry.name, self.paths))
        if not self.checked:
            self.wanted = ", ".join(
                f"{entry.name} ({', '.join(entry.extensions)})" for entry in self.types
            )
            self.result = Found(
                lines=[
                    f"No files of the configured types ({self.wanted}) under "
                    f"the code roots ({', '.join(self.roots)}) in {self.root}.",
                    "File-cap examined nothing, so this is not a PASS: "
                    "point the tree's code_roots at its code, or declare "
                    "its file types in design/routes.yaml.",
                ],
                fields={"checked": 0, "roots": ",".join(self.roots)},
            )
            return True
        self.over_rows.sort(key=lambda row: (-row[0], row[1]))
        return False
