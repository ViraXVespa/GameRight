# Repository lookup
Skill: lookup
Version: 1
Applies when: about to search the tree, find a symbol, list declarations, or read one function instead of a whole file
Summary: Search and read declarations through the repository lookup commands instead of grep, tree listings or whole-file reads.
Routes: local, cloud

Do not use grep or rg on the project's source and doc folders. When the repository MCP is connected, use its lookup operation (`xref`, `names`, `func`), asking for the whole result when you need it. Otherwise use the commands below. Use `--help` for flags, not tool source.

- Index of hits (file, count, first line): `gameright look xref PATTERN --path <folder>`.
- Every hit inside specific files, after the index: add `--expand FILE` only for the files whose body you need.
- Declaration names in one file or folder: `gameright look scripts --names --path <file-or-folder>`.
- One declaration: `gameright look func PATH NAME`. Prefer this over reading an entire live script when you only need one or a few declarations. Batch related declarations from the same system in one command.
- Routes and jobs: `gameright look route --door D` or `--job door.job`. An unknown door or job is refused: it names a new or undocumented system, so plan it and ask the owner; never guess.

Rules:
- Start with an index-style call.
- Use a regex only when the pattern is a real regex. Do not use it to inventory every declaration.
- Narrow with `--path` when you know the area.
- Read the printed index. If only a RESULT line prints, read the run with `gameright look summary JOB`. Never open `_logs/` with a file read. Do not re-run the same search in one slice.
- If you need the whole file or are about to edit it, a file read is fine. Otherwise stay with the lookup.
