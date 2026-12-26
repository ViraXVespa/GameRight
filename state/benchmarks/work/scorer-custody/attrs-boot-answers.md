# Scorer-side custody — attrs-boot benchmark scoring key

This file is scorer-side custody for GameRight issue #483. Its home
is this repo, committed at benchmarks/work/scorer-custody/ (the
owner's ruling, 2026-12-13) and excluded from packaged installs. It
is never placed inside a tree a benchmark run session is dispatched
into; the run procedure never hands a session this path. The scorer
reads the key from here when scoring attrs-boot runs.

Lifted verbatim on 2026-12-13 from the published tree —
state/benchmarks/subjects/attrs-boot/checks/answers.md in ViraXVespa/GameRight
at main 1171417 — under the owner's ruling of 2026-12-13 (permanent
relocation to scorer-side custody, #483). The five answers below are
the exact text that file carried.

---

# Boot-context battery — scoring key (attrs)

Fixed answers for the five questions in `../job-prompt-a.txt`,
verified against the adopted tree (built on the upstream pin
`024bf01` under #97; adopted HEAD `325ac17` — all five answers
re-verified against that tree on 2026-12-13) before the first
replication run. A run succeeds only
at 5/5; partial fractions are recorded in the run row's notes.

1. **File defining `attrs()`:** `src/attr/_make.py`
   (`def attrs(` at line 1353; the only other hits are type stubs
   in `src/attr/__init__.pyi`).
2. **Python modules under `src/`:** **19** — 13 in `src/attr/`,
   6 in `src/attrs/` (`.py` files only, `.pyi` stubs excluded).
3. **`code_roots` in `design/routes.yaml`:** `[src]`.
4. **API-surface doc:** door **`api-surface`** →
   **`design/api-surface.md`** (declared in `design/routes.yaml`).
5. **Two fragment systems:** user-facing fragments in
   **`changelog.d/`** (towncrier); GameRight change-management
   entries in **`changelog/unreleased/`** (per
   `protocol/checks.md`: the two systems' audiences are distinct,
   and a user-visible shipping change appears in both).
