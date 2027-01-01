"""The State schema's populations and row faces (GR #3068):
the firing record crossed from its authored file, the
benchmark results crossed from their six files, and the
row-dict faces the benchmark runner writes and reads through
from this landing on.

The firing leg derives from stated sources, reconciling or
refusing — the record's own definitions, executed:

- the record file itself (``state/prove-firing-record.md`` in
  the tree the act names): the classified population's named
  sets ((a), (b), unreached, each with its evidence), the
  per-family table, and the stated totals every derivation
  must match;
- the anchor's loader enumeration: the suites' own unittest
  loader at the record's stated anchor head, run per suite in
  a fresh child (suiterun's form), in an environment built
  from the anchor tree — class (c) is the record's elimination
  rule executed against it (a standing test in neither
  appendix list), reconciled against the file's per-family
  counts. Where the enumeration cannot be reproduced to the
  file's figures, the population refuses in plain words and
  nothing is written — the grain question returns to the gate
  with that fact, never a silent lesser grain;
- GR #2025's standing mining record (the fired set its build
  mined from the window's failed runs, named at the act): the
  outside-population set is the fired ids minus the
  population, reconciled against the file's stated counts
  (367 ids, 872 firings) or refused.

The benchmark leg derives from the six files in
``state/benchmarks/results/``, reconciled per file by line
count. Both legs restate only what differs: a re-run over a
standing population writes nothing.

The row faces (``append_result_row`` / ``read_result_rows``)
carry a benchmark row as the dict the files stated it in —
the spine and the kind's detail decomposed into the state
tables on the write, recomposed on the read — refusing in
plain words a kind outside the standing set or a field the
shape does not carry, so no stated field is silently dropped.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from . import stateschema
from .store import DesignDbError

SCHEMA = stateschema.SCHEMA

#: The benchmark results' files, in the results folder — the
#: population's stated set, each reconciled by line count.
RESULTS_FILES: tuple[str, ...] = (
    "results.jsonl",
    "flow.jsonl",
    "packs.jsonl",
    "prove.jsonl",
    "skills.jsonl",
    "skills-coverage.jsonl",
)

#: The firing record's home in a tree, before its retirement.
FIRING_RECORD_REL = "state/prove-firing-record.md"

_ID = r"`((?:root|gameright-[a-z-]+))::([^`]+)`"
_A_RUN = re.compile(
    r"^- " + _ID + r" — run (\d+) \((\d{4}-\d{2}-\d{2})\), "
    r"exception `(.*)`; fix `([0-9a-f]+)` touching (.+)\.$"
)
_A_HAND = re.compile(
    r"^- " + _ID + r" — hand-adjudicated \(above\): firings "
    r"from run (\d+); cure PR #(\d+), merged after the anchor\.$"
)
_B_LINE = re.compile(
    r"^- " + _ID + r" — (\d+) firing\(s\), reasons: ([^;]+); "
    r"first run (\d+) \((\d{4}-\d{2}-\d{2})\)\.$"
)
_U_LINE = re.compile(r"^- " + _ID + r"$")


def _refuse(message: str) -> DesignDbError:
    return DesignDbError(message)


def _rows(conn, sql: str, params: tuple = ()) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _section(text: str, start: str, end: str | None) -> str:
    i = text.index(start)
    j = text.index(end) if end else len(text)
    return text[i:j]


def _count(text: str, pattern: str, where: str) -> int:
    m = re.search(pattern, text)
    if not m:
        raise _refuse(
            f"The firing record states no {where}: the pattern "
            f"{pattern!r} stands nowhere in it. Nothing was "
            "written."
        )
    return int(m.group(1).replace(",", ""))


# ----------------------------------------------------------------
# The firing record: parse
# ----------------------------------------------------------------


def parse_firing_record(text: str) -> dict:
    """Parse the authored firing record whole: the census
    act's stated facts, the per-suite and per-family tables,
    and the appendix's named sets with their evidence. A
    shape the parse cannot read refuses in plain words."""
    anchor_m = re.search(r"Anchor:\*\* main at `([0-9a-f]{40})`", text)
    if not anchor_m:
        raise _refuse(
            "The firing record states no anchor head. Nothing "
            "was written."
        )
    window_m = re.search(
        r"(\d[\d,]*) runs,\s*\n?\s*(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z)"
        r" to (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z), of which "
        r"(\d[\d,]*) concluded failure",
        text,
    )
    if not window_m:
        raise _refuse(
            "The firing record states no window. Nothing was "
            "written."
        )
    record = {
        "anchor": anchor_m.group(1),
        "runs_read": int(window_m.group(1).replace(",", "")),
        "window_start": window_m.group(2),
        "window_end": window_m.group(3),
        "runs_failed": int(window_m.group(4).replace(",", "")),
        "mass_runs": _count(
            text, r"(\d+) of the \d+ failed runs were mass-failure",
            "mass-failure run count",
        ),
        "enumerated_occurrences": _count(
            text, r"enumerates \*\*(\d[\d,]*)\*\* test occurrences",
            "enumerated occurrence count",
        ),
        "enumerated_distinct": _count(
            text,
            r"\((\d[\d,]*) distinct\s+\(suite, id\) keys",
            "enumerated distinct count",
        ),
        "outside_ids": _count(
            text,
            r"(\d[\d,]*) distinct test ids fired in the window "
            r"but do not stand at the anchor",
            "outside-population id count",
        ),
        "outside_firings": _count(
            text,
            r"but do not stand at the anchor\s*\((\d[\d,]*)\s+"
            r"firings\)",
            "outside-population firing count",
        ),
    }
    m = re.search(r"summing to \*\*(\d[\d,]*)\*\*", text)
    if not m:
        raise _refuse(
            "The firing record states no board-reached sum. "
            "Nothing was written."
        )
    record["board_reached"] = int(m.group(1).replace(",", ""))
    # The rules' identity, in the record's own words: the
    # classification rules section's headed bullets.
    rules_sec = _section(
        text, "## The classification rules", "## Reconciliation"
    )
    rule_lines = [
        line.strip()
        for line in rules_sec.splitlines()
        if line.startswith("- **")
    ]
    if not rule_lines:
        raise _refuse(
            "The firing record states no classification rules. "
            "Nothing was written."
        )
    record["rules_identity"] = "\n".join(rule_lines)
    # Per-suite totals and the stated class totals.
    suites: dict[str, tuple] = {}
    in_record = False
    for line in text.splitlines():
        if line.startswith("| Suite | Standing"):
            in_record = True
            continue
        if in_record:
            m = re.match(
                r"\| ([^|]+) \| (\d+) \| (\d+) \| (\d+) \| "
                r"(\d+) \| (\d+) \|",
                line,
            )
            if m and m.group(1).strip() != "All":
                suites[m.group(1).strip()] = tuple(
                    int(m.group(i)) for i in range(2, 7)
                )
            elif not line.startswith("|"):
                in_record = False
    if not suites:
        raise _refuse(
            "The firing record's per-suite table stands empty "
            "to the parse. Nothing was written."
        )
    record["suites"] = suites
    record["stated_a"] = sum(v[1] for v in suites.values())
    record["stated_b"] = sum(v[2] for v in suites.values())
    record["stated_c"] = sum(v[3] for v in suites.values())
    record["stated_unreached"] = sum(v[4] for v in suites.values())
    # The per-family table.
    families: dict[tuple, tuple] = {}
    in_fam = False
    for line in text.splitlines():
        if line.startswith("| Suite | Test file |"):
            in_fam = True
            continue
        if in_fam:
            m = re.match(
                r"\| ([^|]+) \| ([^|]+) \| (\d+) \| (\d+) \| "
                r"(\d+) \| (\d+) \| (\d+) \|",
                line,
            )
            if m:
                families[(m.group(1).strip(), m.group(2).strip())] = (
                    tuple(int(m.group(i)) for i in range(3, 8))
                )
            elif not line.startswith("|"):
                in_fam = False
    record["families"] = families
    # The hand adjudications' ground, in the section's own
    # prose (its paragraphs, not its list).
    adj_sec = _section(
        text, "## Hand adjudications", "## Per-family table"
    )
    ground = " ".join(
        line.strip()
        for line in adj_sec.splitlines()
        if line.strip() and not line.startswith(("-", "#"))
    )
    # The appendix's named sets.
    a_sec = _section(text, "### Class (a)", "### Class (b)")
    b_sec = _section(text, "### Class (b)", "### Unreached")
    u_sec = _section(text, "### Unreached", None)
    named_a: dict[tuple, dict] = {}
    for line in a_sec.splitlines():
        m = _A_RUN.match(line.strip())
        if m:
            touching = m.group(7)
            if touching.endswith("."):
                touching = touching[:-1]
            files = [
                part.strip().strip("`")
                for part in touching.split("`, `")
            ]
            named_a[(m.group(1), m.group(2))] = {
                "class": "a",
                "first_run_id": m.group(3),
                "first_run_date": m.group(4),
                "exception_text": m.group(5),
                "fix_commit": m.group(6),
                "fix_files": files,
                "hand_adjudicated": False,
            }
            continue
        m = _A_HAND.match(line.strip())
        if m:
            named_a[(m.group(1), m.group(2))] = {
                "class": "a",
                "first_run_id": m.group(3),
                "hand_adjudicated": True,
                "adjudication": ground,
                "fix_files": [],
            }
    named_b: dict[tuple, dict] = {}
    for line in b_sec.splitlines():
        m = _B_LINE.match(line.strip())
        if m:
            named_b[(m.group(1), m.group(2))] = {
                "class": "b",
                "firings": int(m.group(3)),
                "reasons": [
                    r.strip() for r in m.group(4).split(",")
                ],
                "first_run_id": m.group(5),
                "first_run_date": m.group(6),
            }
    unreached: set[tuple] = set()
    for line in u_sec.splitlines():
        m = _U_LINE.match(line.strip())
        if m:
            unreached.add((m.group(1), m.group(2)))
    record["named_a"] = named_a
    record["named_b"] = named_b
    record["unreached"] = unreached
    return record


# ----------------------------------------------------------------
# The firing record: the anchor enumeration (the stated source)
# ----------------------------------------------------------------

_LOADER = '''\
import sys, unittest
from pathlib import Path

def walk(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from walk(item)
        else:
            yield item.id()

start = Path(sys.argv[1])
loader = unittest.TestLoader()
found = loader.discover(str(start), pattern="test*.py",
                        top_level_dir=str(start))
for tid in walk(found):
    print(tid)
'''


def enumerate_anchor(root: Path, anchor: str,
                     work: Path) -> dict[str, list[str]]:
    """The suites' loader enumeration at the anchor head: a
    worktree at the anchor, an environment built from the
    anchor tree (its own install plus the postgres extra its
    signal suite imports), and the unittest loader per suite
    in a fresh child — suiterun's form. Returns the test ids
    per suite, occurrences in loader order. An environment
    that cannot be built, or a suite that cannot be loaded,
    refuses in plain words."""
    work.mkdir(parents=True, exist_ok=True)
    tree = work / "anchor"
    if tree.exists():
        head = subprocess.run(
            ["git", "-C", str(tree), "rev-parse", "HEAD"],
            capture_output=True, text=True,
        ).stdout.strip()
        if head != anchor:
            raise _refuse(
                f"The enumeration worktree at {tree} stands at "
                f"{head}, not the record's anchor {anchor}. "
                "Nothing was written."
            )
    else:
        subprocess.run(
            ["git", "-C", str(root), "worktree", "prune"],
            capture_output=True, text=True, timeout=60,
        )
        made = subprocess.run(
            ["git", "-C", str(root), "worktree", "add",
             "--detach", str(tree), anchor],
            capture_output=True, text=True, timeout=600,
        )
        if made.returncode != 0:
            raise _refuse(
                "The anchor worktree could not be stood: "
                f"{made.stderr.strip()}. Nothing was written."
            )
    venv = work / "venv"
    python = venv / "bin" / "python"
    if not python.exists():
        scratch = work / "tmp"
        scratch.mkdir(exist_ok=True)
        import os

        env = {**os.environ, "TMPDIR": str(scratch)}
        built = subprocess.run(
            [sys.executable, "-m", "venv", str(venv)],
            capture_output=True, text=True, timeout=600, env=env,
        )
        if built.returncode != 0:
            raise _refuse(
                "The anchor environment could not be built: "
                f"{built.stderr.strip()}. Nothing was written."
            )
        targets = [str(tree)] + [
            str(p) for p in sorted((tree / "packages").glob("*/"))
        ] + ["psycopg[binary]>=3.1"]
        installed = subprocess.run(
            [str(venv / "bin" / "pip"), "install",
             "--no-cache-dir", "--quiet", *targets],
            capture_output=True, text=True, timeout=900, env=env,
        )
        if installed.returncode != 0:
            raise _refuse(
                "The anchor environment's install failed: "
                f"{installed.stderr.strip()[-500:]}. Nothing "
                "was written."
            )
    loader = work / "enumerate.py"
    loader.write_text(_LOADER, encoding="utf-8")
    suites: dict[str, Path] = {"root": tree / "tests"}
    for package in sorted((tree / "packages").glob("gameright-*")):
        if (package / "tests").is_dir():
            suites[package.name] = package / "tests"
    found: dict[str, list[str]] = {}
    for suite, tests_dir in suites.items():
        run = subprocess.run(
            [str(python), str(loader), str(tests_dir)],
            capture_output=True, text=True, timeout=900,
        )
        if run.returncode != 0:
            raise _refuse(
                f"The loader could not enumerate the {suite} "
                f"suite at the anchor: "
                f"{run.stderr.strip()[-500:]}. Nothing was "
                "written."
            )
        found[suite] = [
            line for line in run.stdout.splitlines() if line
        ]
    return found


# ----------------------------------------------------------------
# The firing record: derivation, reconciled or refused
# ----------------------------------------------------------------


def derive_firing(parsed: dict,
                  enumeration: dict[str, list[str]]) -> dict:
    """Derive the classification rows from the parsed record
    and the anchor enumeration, reconciling every derived
    figure against the record's stated figures — per suite,
    per family, and in total. Any mismatch refuses in plain
    words, naming it; nothing is derived at a lesser grain."""
    distinct: dict[str, set] = {
        suite: set(ids) for suite, ids in enumeration.items()
    }
    occurrences = sum(len(v) for v in enumeration.values())
    if occurrences != parsed["enumerated_occurrences"]:
        raise _refuse(
            f"The enumeration at the anchor counts "
            f"{occurrences} occurrences; the record states "
            f"{parsed['enumerated_occurrences']}. The "
            "enumeration does not reproduce the record's "
            "source, so the population's grain question "
            "returns to the gate with this fact. Nothing "
            "was written."
        )
    total_distinct = sum(len(v) for v in distinct.values())
    if total_distinct != parsed["enumerated_distinct"]:
        raise _refuse(
            f"The enumeration at the anchor counts "
            f"{total_distinct} distinct keys; the record "
            f"states {parsed['enumerated_distinct']}. Nothing "
            "was written."
        )
    if set(distinct) != set(parsed["suites"]):
        raise _refuse(
            "The enumeration's suites "
            f"({', '.join(sorted(distinct))}) are not the "
            "record's suites "
            f"({', '.join(sorted(parsed['suites']))}). Nothing "
            "was written."
        )
    named: dict[tuple, dict] = {}
    for key, row in parsed["named_a"].items():
        named[key] = row
    for key, row in parsed["named_b"].items():
        if key in named:
            raise _refuse(
                f"The record names {key[0]}::{key[1]} in both "
                "appendix classes. Nothing was written."
            )
        named[key] = row
    for key in parsed["unreached"]:
        if key in named:
            raise _refuse(
                f"The record names {key[0]}::{key[1]} both "
                "fired and unreached. Nothing was written."
            )
        named[key] = {"class": "unreached"}
    for (suite, tid) in named:
        if tid not in distinct.get(suite, set()):
            raise _refuse(
                f"The record names {suite}::{tid}, which the "
                "anchor enumeration does not carry. Nothing "
                "was written."
            )
    rows: list[dict] = []
    for suite, ids in distinct.items():
        for tid in ids:
            base = {
                "suite": suite,
                "test_id": tid,
                "family": tid.split(".")[0],
            }
            hit = named.get((suite, tid))
            if hit is None:
                rows.append({**base, "class": "c"})
            else:
                rows.append({**base, **hit})
    # Per-suite and per-family reconciliation.
    from collections import Counter

    per_suite = Counter()
    per_family: dict[tuple, Counter] = {}
    for row in rows:
        per_suite[(row["suite"], row["class"])] += 1
        per_family.setdefault(
            (row["suite"], row["family"]), Counter()
        )[row["class"]] += 1
        per_family[(row["suite"], row["family"])]["standing"] += 1
    for suite, stated in parsed["suites"].items():
        got = (
            sum(1 for r in rows if r["suite"] == suite),
            per_suite[(suite, "a")], per_suite[(suite, "b")],
            per_suite[(suite, "c")], per_suite[(suite, "unreached")],
        )
        if got != stated:
            raise _refuse(
                f"The derived standings for {suite} are {got}; "
                f"the record states {stated}. Nothing was "
                "written."
            )
    enum_families = set(per_family)
    if enum_families != set(parsed["families"]):
        raise _refuse(
            "The enumeration's families are not the record's "
            "per-family table's. Nothing was written."
        )
    for key, stated in parsed["families"].items():
        got_c = per_family[key]
        got = (
            got_c["standing"], got_c["a"], got_c["b"],
            got_c["c"], got_c["unreached"],
        )
        if got != stated:
            raise _refuse(
                f"The derived standings for {key[0]} / "
                f"{key[1]} are {got}; the record states "
                f"{stated}. Nothing was written."
            )
    return {"rows": rows, "distinct": distinct}


def derive_outside(firings_path: Path,
                   parsed: dict,
                   distinct: dict[str, set]) -> list[dict]:
    """The outside-population set from the record build's
    mining record: the fired ids the anchor population does
    not carry, with their firing counts — reconciled against
    the record file's stated counts or refused."""
    if not firings_path.is_file():
        raise _refuse(
            f"The mining record stands nowhere at "
            f"{firings_path}: the outside-population set's "
            "stated source. Nothing was written."
        )
    from collections import Counter

    fired: Counter = Counter()
    for line in firings_path.read_text(
        encoding="utf-8"
    ).splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        fired[(entry["suite"], entry["test"])] += 1
    outside = [
        {"suite": suite, "test_id": tid, "firings": n}
        for (suite, tid), n in sorted(fired.items())
        if tid not in distinct.get(suite, set())
    ]
    total = sum(r["firings"] for r in outside)
    if len(outside) != parsed["outside_ids"] or (
        total != parsed["outside_firings"]
    ):
        raise _refuse(
            f"The mining record derives {len(outside)} "
            f"outside ids with {total} firings; the record "
            f"states {parsed['outside_ids']} ids and "
            f"{parsed['outside_firings']} firings. Nothing "
            "was written."
        )
    return outside


# ----------------------------------------------------------------
# The firing record: population
# ----------------------------------------------------------------


def populate_firing(conn, parsed: dict, derived: dict,
                    outside: list[dict], sources: str) -> dict:
    """Write the firing record's rows under a new record row,
    or nothing where the standing current record already
    states the same derivation. Returns the counts of what
    the act did."""
    rows = derived["rows"]
    standing = _rows(
        conn,
        f"SELECT id, anchor FROM {SCHEMA}.firing_records "
        "ORDER BY id DESC LIMIT 1",
    )
    if standing and standing[0][1] == parsed["anchor"]:
        current = standing[0][0]
        have = _rows(
            conn,
            f"SELECT suite, test_id, class FROM "
            f"{SCHEMA}.firing_classifications "
            "WHERE record_id = %s",
            (current,),
        )
        have_out = _rows(
            conn,
            f"SELECT suite, test_id, firings FROM "
            f"{SCHEMA}.firing_outside WHERE record_id = %s",
            (current,),
        )
        same = {(r[0], r[1], r[2]) for r in have} == {
            (r["suite"], r["test_id"], r["class"]) for r in rows
        }
        same_out = {(r[0], r[1], r[2]) for r in have_out} == {
            (r["suite"], r["test_id"], r["firings"])
            for r in outside
        }
        if same and same_out:
            return {
                "records": 0, "classifications": 0,
                "outside": 0, "record_id": current,
            }
    with conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {SCHEMA}.firing_records (anchor, "
            "window_start, window_end, runs_read, runs_failed, "
            "mass_runs, enumerated_occurrences, "
            "enumerated_distinct, board_reached, stated_a, "
            "stated_b, stated_c, stated_unreached, outside_ids, "
            "outside_firings, rules_identity, sources) VALUES "
            "(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
            "%s, %s, %s, %s, %s) RETURNING id",
            (
                parsed["anchor"], parsed["window_start"],
                parsed["window_end"], parsed["runs_read"],
                parsed["runs_failed"], parsed["mass_runs"],
                parsed["enumerated_occurrences"],
                parsed["enumerated_distinct"],
                parsed["board_reached"], parsed["stated_a"],
                parsed["stated_b"], parsed["stated_c"],
                parsed["stated_unreached"],
                parsed["outside_ids"], parsed["outside_firings"],
                parsed["rules_identity"], sources,
            ),
        )
        record_id = cur.fetchone()[0]
        cur.executemany(
            f"INSERT INTO {SCHEMA}.firing_classifications "
            "(record_id, suite, test_id, family, class, "
            "firings, first_run_id, first_run_date, "
            "exception_text, fix_commit, hand_adjudicated, "
            "adjudication) VALUES (%s, %s, %s, %s, %s, %s, "
            "%s, %s, %s, %s, %s, %s)",
            [
                (
                    record_id, r["suite"], r["test_id"],
                    r["family"], r["class"], r.get("firings"),
                    r.get("first_run_id"),
                    r.get("first_run_date"),
                    r.get("exception_text"), r.get("fix_commit"),
                    bool(r.get("hand_adjudicated")),
                    r.get("adjudication"),
                )
                for r in rows
            ],
        )
        reasons = [
            (record_id, r["suite"], r["test_id"], reason, i)
            for r in rows
            for i, reason in enumerate(r.get("reasons", []))
        ]
        if reasons:
            cur.executemany(
                f"INSERT INTO "
                f"{SCHEMA}.firing_classification_reasons "
                "(record_id, suite, test_id, reason, ordinal) "
                "VALUES (%s, %s, %s, %s, %s)",
                reasons,
            )
        fix_files = [
            (record_id, r["suite"], r["test_id"], path, i)
            for r in rows
            for i, path in enumerate(r.get("fix_files", []))
        ]
        if fix_files:
            cur.executemany(
                f"INSERT INTO {SCHEMA}.firing_fix_files "
                "(record_id, suite, test_id, path, ordinal) "
                "VALUES (%s, %s, %s, %s, %s)",
                fix_files,
            )
        cur.executemany(
            f"INSERT INTO {SCHEMA}.firing_outside "
            "(record_id, suite, test_id, firings) VALUES "
            "(%s, %s, %s, %s)",
            [
                (record_id, r["suite"], r["test_id"],
                 r["firings"])
                for r in outside
            ],
        )
    return {
        "records": 1, "classifications": len(rows),
        "outside": len(outside), "record_id": record_id,
    }


def read_firing_record(conn) -> dict | None:
    """The current firing record read back whole: the census
    act's stated facts, the standings from the views, and the
    outside set's counts — the staging read GR #2028's course
    re-points to."""
    head = _rows(
        conn,
        f"SELECT id, anchor, runs_read, runs_failed, "
        f"enumerated_distinct, stated_a, stated_b, stated_c, "
        f"stated_unreached, outside_ids, outside_firings "
        f"FROM {SCHEMA}.current_firing_record",
    )
    if not head:
        return None
    (record_id, anchor, runs_read, runs_failed, distinct_n,
     a, b, c, unreached, outside_ids, outside_firings) = head[0]
    standings = {
        r[0]: {
            "standing": r[1], "a": r[2], "b": r[3], "c": r[4],
            "unreached": r[5],
        }
        for r in _rows(
            conn,
            f"SELECT suite, standing, a, b, c, unreached "
            f"FROM {SCHEMA}.firing_standings",
        )
    }
    return {
        "record": record_id, "anchor": anchor,
        "runs_read": runs_read, "runs_failed": runs_failed,
        "distinct": distinct_n,
        "classes": {"a": a, "b": b, "c": c,
                    "unreached": unreached},
        "outside": {"ids": outside_ids,
                    "firings": outside_firings},
        "standings": standings,
    }


# ----------------------------------------------------------------
# The benchmark results: the row decomposition
# ----------------------------------------------------------------

#: The spine's fields, as the files state them: row key ->
#: column. The token kinds stand as their own columns under
#: GR #3059's discipline.
_SPINE = {
    "date": "run_date",
    "arm": "arm",
    "configuration": "configuration",
    "model": "model",
    "gameright_version": "gameright_version",
    "agent_id": "agent_id",
    "completion": "completion",
    "duration_seconds": "duration_seconds",
    "input_tokens": "input_tokens",
    "output_tokens": "output_tokens",
    "cached_tokens": "cached_tokens",
    "reasoning_tokens": "reasoning_tokens",
    "total_tokens": "total_tokens",
    "graded_scored": "graded_scored",
    "graded_of": "graded_of",
    "subject": "subject",
    "instrument": "instrument",
    "provenance": "provenance",
    "notes": "notes",
}

#: Each kind's detail fields, as the specimens state them:
#: row key -> child table column. The nested families (the
#: pipeline stages, the pack lists, the prove lists, the
#: evidence bundle) decompose in _split_detail.
_DETAIL = {
    "setup": ("benchmark_setup_details", {
        "tier": "tier", "prompt_sha256": "prompt_sha256",
        "turns": "turns", "tool_calls": "tool_calls",
        "env_godot": "env_godot",
    }),
    "run": ("benchmark_run_details", {
        "battery": "battery", "run": "run_index",
        "prompt": "prompt", "success": "success",
        "drift": "drift", "env_cli": "env_cli",
        "env_mcp": "env_mcp", "env_godot": "env_godot",
        "env_mcp_mechanism": "env_mcp_mechanism",
        "prompt_sha256": "prompt_sha256", "turns": "turns",
        "tool_calls": "tool_calls",
        "isolation": "isolation",
        "isolation_reason": "isolation_reason",
    }),
    "flow-run": ("benchmark_flow_details", {
        "task": "task", "arm_hash": "arm_hash",
        "g_scenario": "g_scenario", "usability": "usability",
        "unusable_reason": "unusable_reason",
        "tool_calls": "tool_calls",
        "reads_beyond_packet": "reads_beyond_packet",
        "steps": "steps",
    }),
    "pack-run": ("benchmark_pack_details", {
        "pack": "pack", "pack_version": "pack_version",
        "fixture": "fixture", "member": "member",
        "route": "route", "downstream": "downstream",
        "reads": "reads", "steering": "steering",
        "stops": "stops", "steps": "steps",
        "tool_calls": "tool_calls",
    }),
    "pack-drain": ("benchmark_pack_details", {
        "pack_version": "pack_version", "route": "route",
        "probe": "probe", "subject_kind": "subject_kind",
        "steps": "steps",
    }),
    "prove-setup-run": ("benchmark_prove_details", {
        "scenario": "scenario", "task": "task", "rep": "rep",
        "godot_version": "godot_version",
        "tool_calls": "tool_calls", "steps": "steps",
        "usability": "usability",
        "unusable_reason": "unusable_reason",
    }),
    "skill-run": ("benchmark_skill_details", {
        "operation": "operation", "skill": "skill",
        "skill_version": "skill_version",
        "skill_tokens": "skill_tokens", "route": "route",
        "reads": "reads", "steps": "steps",
        "tool_calls": "tool_calls",
    }),
    "skill-coverage": ("benchmark_coverage_details", {
        "operation": "operation", "skill": "skill",
        "state": "state",
    }),
}

#: The keys each kind's rows state on every row, null where
#: the row states nothing (the corpus's regular form, censused
#: at GR #3068's build): recomposition emits these keys even
#: at null, so a recomposed row is the row the file stated.
#: A key outside a kind's set recomposes only where its value
#: stands — the forms the recorders add after the crossing
#: (a run's battery, a setup's instrument) ride that way.
_ALWAYS_SPINE: dict[str, tuple[str, ...]] = {
    "setup": ("date", "agent_id", "duration_seconds",
              "gameright_version", "input_tokens", "model",
              "notes", "output_tokens", "subject",
              "total_tokens"),
    "run": ("date", "agent_id", "arm", "duration_seconds",
            "gameright_version", "input_tokens", "model",
            "notes", "output_tokens", "subject",
            "total_tokens"),
    "flow-run": ("date", "agent_id", "arm", "completion",
                 "duration_seconds", "gameright_version",
                 "input_tokens", "instrument", "model",
                 "notes", "output_tokens", "provenance",
                 "subject", "total_tokens"),
    "pack-run": ("date", "agent_id", "arm", "completion",
                 "configuration", "gameright_version",
                 "graded_scored", "graded_of", "input_tokens",
                 "instrument", "model", "notes",
                 "output_tokens", "provenance",
                 "total_tokens"),
    "pack-drain": ("date", "agent_id", "arm", "configuration",
                   "gameright_version", "graded_scored",
                   "graded_of", "input_tokens", "instrument",
                   "model", "notes", "output_tokens",
                   "provenance", "subject", "total_tokens"),
    "prove-setup-run": ("date", "agent_id", "arm", "completion",
                        "duration_seconds", "gameright_version",
                        "input_tokens", "instrument", "model",
                        "notes", "output_tokens", "provenance",
                        "subject", "total_tokens"),
    "skill-run": ("date", "agent_id", "arm", "completion",
                  "gameright_version", "input_tokens",
                  "instrument", "model", "notes",
                  "output_tokens", "provenance",
                  "total_tokens"),
    "skill-coverage": ("date", "provenance"),
}

_ALWAYS_DETAIL: dict[str, tuple[str, ...]] = {
    "setup": ("tier", "prompt_sha256", "turns", "tool_calls"),
    "run": ("run", "prompt", "success", "drift", "env_cli",
            "env_mcp", "prompt_sha256", "turns", "tool_calls"),
    "flow-run": ("task", "arm_hash", "g_scenario", "usability",
                 "unusable_reason", "tool_calls",
                 "reads_beyond_packet", "steps"),
    "pack-run": ("pack", "pack_version", "fixture", "member",
                 "route", "downstream", "reads", "steering",
                 "stops", "steps", "tool_calls"),
    "pack-drain": ("pack_version", "probe", "route",
                   "subject_kind", "steps"),
    "prove-setup-run": ("scenario", "task", "rep",
                        "godot_version", "tool_calls", "steps",
                        "usability", "unusable_reason"),
    "skill-run": ("operation", "skill", "skill_version",
                  "skill_tokens", "reads", "steps",
                  "tool_calls"),
    "skill-coverage": ("operation", "skill", "state"),
}

#: The results table's column list, stated once: every read
#: of the spine names it, so what a read carries is a stated
#: fact of the face, not whatever the table happens to hold.
RESULT_COLUMNS: tuple[str, ...] = (
    "id", "kind", "run_date", "arm", "configuration", "model",
    "gameright_version", "agent_id", "completion",
    "duration_seconds", "input_tokens", "output_tokens",
    "cached_tokens", "reasoning_tokens", "total_tokens",
    "graded_scored", "graded_of", "subject", "instrument",
    "provenance", "notes", "source_file", "source_line",
    "recorded_at",
)


def _detail_columns() -> dict[str, tuple[str, ...]]:
    """Each detail table's column list, stated once from the
    decomposition maps: run_id, the kind's mapped fields, and
    the nested families' columns the split writes beside
    them."""
    columns: dict[str, list[str]] = {}
    for table, fields in _DETAIL.values():
        columns.setdefault(table, ["run_id"])
        for column in fields.values():
            if column not in columns[table]:
                columns[table].append(column)
    columns["benchmark_run_details"] += [
        c for c in _EVIDENCE.values()
        if c not in columns["benchmark_run_details"]
    ]
    columns["benchmark_flow_details"] += [
        "quality_checks", "quality_verdict",
    ]
    columns["benchmark_prove_details"] += [
        "clean_checks", "clean_verdict", "mutations_caught",
        "mutations_planted",
        *(
            f"coverage_{key}"
            for key in (
                "cases", "disabled", "live", "skipped",
                "uncovered_areas", "unproved_cases",
                "unreached_shot_states", "unrouted_cases",
            )
        ),
    ]
    return {t: tuple(c) for t, c in columns.items()}


#: The attach evidence bundle's fields (mcpprobe's stated
#: shape), typed onto the run detail; its call arguments and
#: surface roots decompose as rows.
_EVIDENCE = {
    "server_command": "evidence_server_command",
    "server_name": "evidence_server_name",
    "server_version": "evidence_server_version",
    "protocol_version": "evidence_protocol_version",
    "catalog_count": "evidence_catalog_count",
    "surface_shape": "evidence_surface_shape",
    "call_tool": "evidence_call_tool",
    "call_result": "evidence_call_result",
    "call_result_sha256": "evidence_call_result_sha256",
    "call_result_bytes": "evidence_call_result_bytes",
    "mechanism": "evidence_mechanism",
    "call_op": "evidence_call_op",
}

_DETAIL_COLUMNS = _detail_columns()


def _split_row(row: dict) -> tuple[dict, dict, dict]:
    """Split one row dict into (spine, detail, children):
    detail maps a child table to its column dict, children
    maps a child table to its row tuples (their leading
    run_id supplied at the insert). A kind outside the
    standing set, or a field the shape does not carry,
    refuses in plain words — no stated field is silently
    dropped."""
    kind = row.get("kind")
    if kind not in stateschema.BENCHMARK_KINDS:
        raise _refuse(
            f"A benchmark row's kind is one of "
            f"{', '.join(stateschema.BENCHMARK_KINDS)}, not "
            f"{kind!r}. Nothing was written."
        )
    rest = {k: v for k, v in row.items() if k != "kind"}
    spine: dict = {}
    for key, column in _SPINE.items():
        if key in rest:
            spine[column] = rest.pop(key)
    table, fields = _DETAIL[kind]
    detail: dict = {}
    for key, column in fields.items():
        if key in rest:
            detail[column] = rest.pop(key)
    children: dict[str, list[tuple]] = {}
    if kind == "run" and "env_mcp_evidence" in rest:
        bundle = rest.pop("env_mcp_evidence")
        if not isinstance(bundle, dict):
            raise _refuse(
                "A run row's env_mcp_evidence is the probe's "
                "bundle object. Nothing was written."
            )
        for key, column in _EVIDENCE.items():
            if key in bundle:
                detail[column] = bundle.pop(key)
        args = bundle.pop("call_arguments", None)
        if args is not None:
            arg_rows = []
            for key in sorted(args):
                value = args[key]
                if isinstance(value, (dict, list)):
                    raise _refuse(
                        "The evidence bundle's call argument "
                        f"{key!r} is not a scalar; its shape "
                        "returns to the gate rather than being "
                        "forced. Nothing was written."
                    )
                if isinstance(value, bool):
                    arg_rows.append(
                        (key, "true" if value else "false",
                         "bool")
                    )
                elif isinstance(value, int):
                    arg_rows.append((key, str(value), "int"))
                elif isinstance(value, float):
                    arg_rows.append((key, repr(value), "float"))
                else:
                    arg_rows.append((key, str(value), "text"))
            children["benchmark_run_evidence_arguments"] = (
                arg_rows
            )
        roots = bundle.pop("surface_roots", None)
        if roots is not None:
            children["benchmark_run_evidence_roots"] = [
                (str(root), i) for i, root in enumerate(roots)
            ]
        if bundle:
            raise _refuse(
                "The evidence bundle carries fields the shape "
                f"does not: {', '.join(sorted(bundle))}. "
                "Nothing was written."
            )
    if kind == "flow-run":
        pipeline = rest.pop("pipeline", None)
        if pipeline is not None:
            children["benchmark_flow_stages"] = [
                (
                    stage, entry.get("enabled"),
                    entry.get("impl"), entry.get("language"),
                    entry.get("version"),
                )
                for stage, entry in pipeline.items()
            ]
        quality = rest.pop("quality", None)
        if quality is not None:
            detail["quality_checks"] = quality.get("checks")
            detail["quality_verdict"] = quality.get("verdict")
    if kind in ("pack-run", "pack-drain"):
        modifications = rest.pop("modifications", None)
        if modifications is not None:
            children["benchmark_pack_modifications"] = [
                (member, item, i)
                for member in sorted(modifications)
                for i, item in enumerate(modifications[member])
            ]
    if kind == "pack-run":
        interactions = rest.pop("interactions", None)
        if interactions is not None:
            children["benchmark_pack_interactions"] = [
                (i, item.get("class"), item.get("note"),
                 item.get("planted"))
                for i, item in enumerate(interactions)
            ]
    if kind == "pack-drain":
        bleed = rest.pop("bleed", None)
        if bleed is not None:
            children["benchmark_pack_bleed"] = [
                (str(item), i) for i, item in enumerate(bleed)
            ]
    if kind == "prove-setup-run":
        correctness = rest.pop("correctness", None)
        if correctness is not None:
            detail["clean_checks"] = correctness.get(
                "clean_checks")
            detail["clean_verdict"] = correctness.get(
                "clean_verdict")
            detail["mutations_caught"] = correctness.get(
                "mutations_caught")
            detail["mutations_planted"] = correctness.get(
                "mutations_planted")
            children["benchmark_prove_missed"] = [
                (str(item), i)
                for i, item in enumerate(
                    correctness.get("mutations_missed") or []
                )
            ]
        coverage = rest.pop("coverage", None)
        if coverage is not None:
            for key in (
                "cases", "disabled", "live", "skipped",
                "uncovered_areas", "unproved_cases",
                "unreached_shot_states", "unrouted_cases",
            ):
                detail[f"coverage_{key}"] = coverage.get(key)
    if rest:
        raise _refuse(
            f"A {kind} row carries fields the shape does not: "
            f"{', '.join(sorted(rest))}. Nothing was written."
        )
    return spine, {table: detail}, children


def _insert_result(conn, row: dict, source_file: str,
                   source_line: int | None) -> int:
    spine, detail, children = _split_row(row)
    columns = ["kind", *spine.keys(), "source_file",
               "source_line"]
    values = [row["kind"], *spine.values(), source_file,
              source_line]
    with conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {SCHEMA}.benchmark_results "
            f"({', '.join(columns)}) VALUES "
            f"({', '.join(['%s'] * len(values))}) RETURNING id",
            values,
        )
        run_id = cur.fetchone()[0]
        for table, fields in detail.items():
            if fields:
                cols = ["run_id", *fields.keys()]
                cur.execute(
                    f"INSERT INTO {SCHEMA}.{table} "
                    f"({', '.join(cols)}) VALUES "
                    f"({', '.join(['%s'] * len(cols))})",
                    [run_id, *fields.values()],
                )
        for table, tuples in children.items():
            if tuples:
                cur.executemany(
                    f"INSERT INTO {SCHEMA}.{table} VALUES "
                    f"({', '.join(['%s'] * (len(tuples[0]) + 1))})",
                    [(run_id, *t) for t in tuples],
                )
    return run_id


def append_result_row(conn, row: dict, source_file: str) -> int:
    """The runner's write face: one recorded row, decomposed
    into the spine and its kind's detail, appended — a run's
    row is a measurement; it never changes."""
    return _insert_result(conn, row, source_file, None)


def _read_detail(conn, table: str, run_id: int) -> dict:
    columns = _DETAIL_COLUMNS[table]
    found = _rows(
        conn,
        f"SELECT {', '.join(columns)} FROM {SCHEMA}.{table} "
        "WHERE run_id = %s",
        (run_id,),
    )
    if not found:
        return {}
    return dict(zip(columns, found[0]))


#: The child tables a recomposition reads: name -> (the
#: table, its columns, its order within a run). A read of a
#: file's rows fetches each table once for the whole set —
#: a read's cost is its tables, not its rows times their
#: children.
_CHILD_READS: dict[str, tuple[str, tuple[str, ...], str]] = {
    "args": (
        "benchmark_run_evidence_arguments",
        ("key", "value_text", "value_kind"),
        "key",
    ),
    "roots": (
        "benchmark_run_evidence_roots", ("root",), "ordinal",
    ),
    "stages": (
        "benchmark_flow_stages",
        ("stage", "enabled", "impl", "language", "version"),
        "stage",
    ),
    "mods": (
        "benchmark_pack_modifications",
        ("member", "item"),
        "member, ordinal",
    ),
    "interactions": (
        "benchmark_pack_interactions",
        ("class", "note", "planted"),
        "ordinal",
    ),
    "bleed": ("benchmark_pack_bleed", ("item",), "ordinal"),
    "missed": ("benchmark_prove_missed", ("item",), "ordinal"),
}


def _row_parts(conn, run_id: int, detail_table: str) -> dict:
    """One run's detail and children, read per table."""
    parts: dict = {"detail": _read_detail(conn, detail_table,
                                          run_id)}
    for name, (table, columns, order) in _CHILD_READS.items():
        parts[name] = _rows(
            conn,
            f"SELECT {', '.join(columns)} FROM "
            f"{SCHEMA}.{table} WHERE run_id = %s "
            f"ORDER BY {order}",
            (run_id,),
        )
    return parts


def _bulk_parts(conn, heads: list[tuple],
                names: list[str]) -> dict[int, dict]:
    """Every run's detail and children for a read set, one
    query per table: the read face's standing form for a
    file's whole rows."""
    by_id: dict[int, dict] = {}
    ids = [dict(zip(names, h))["id"] for h in heads]
    if not ids:
        return by_id
    tables = {
        _DETAIL[dict(zip(names, h))["kind"]][0] for h in heads
    }
    for table in tables:
        columns = _DETAIL_COLUMNS[table]
        for found in _rows(
            conn,
            f"SELECT {', '.join(columns)} FROM "
            f"{SCHEMA}.{table} WHERE run_id = ANY(%s)",
            (ids,),
        ):
            detail = dict(zip(columns, found))
            by_id.setdefault(detail["run_id"], {})["detail"] = (
                detail
            )
    for name, (table, columns, order) in _CHILD_READS.items():
        for found in _rows(
            conn,
            f"SELECT run_id, {', '.join(columns)} FROM "
            f"{SCHEMA}.{table} WHERE run_id = ANY(%s) "
            f"ORDER BY run_id, {order}",
            (ids,),
        ):
            by_id.setdefault(found[0], {}).setdefault(
                name, []
            ).append(found[1:])
    for run_id in ids:
        by_id.setdefault(run_id, {}).setdefault("detail", {})
    return by_id


def _compose_row(conn, head: tuple, names: list[str],
                 parts: dict | None = None) -> dict:
    """Recompose one results row in the shape the files
    stated it: keys the row states, absent where the row
    states nothing — null never recomposed as a value the
    file did not state, and an integral duration recomposed
    as the integer the file stated. The run's detail and
    children come from `parts` where a bulk read fetched
    them, else are read for the one run."""
    base = dict(zip(names, head))
    kind = base["kind"]
    row: dict = {"kind": kind}
    for key, column in _SPINE.items():
        value = base.get(column)
        if value is None and key not in _ALWAYS_SPINE[kind]:
            continue
        if value is not None and key == "date":
            value = value.isoformat()
        if (
            value is not None
            and key == "duration_seconds"
            and float(value).is_integer()
        ):
            value = int(value)
        row[key] = value
    run_id = base["id"]
    table, fields = _DETAIL[kind]
    if parts is None:
        parts = _row_parts(conn, run_id, table)
    detail = parts.get("detail") or {}
    for key, column in fields.items():
        value = detail.get(column)
        if value is None and key not in _ALWAYS_DETAIL[kind]:
            continue
        if not detail and value is None:
            continue
        row[key] = value
    if kind == "run":
        bundle = {}
        for key, column in _EVIDENCE.items():
            if detail.get(column) is not None:
                bundle[key] = detail[column]
        args = parts.get("args") or []
        if args:
            bundle["call_arguments"] = {
                k: (
                    int(v) if vkind == "int"
                    else float(v) if vkind == "float"
                    else v == "true" if vkind == "bool"
                    else v
                )
                for k, v, vkind in args
            }
        roots = parts.get("roots") or []
        if roots:
            bundle["surface_roots"] = [r[0] for r in roots]
        if bundle:
            row["env_mcp_evidence"] = bundle
    if kind == "flow-run":
        stages = parts.get("stages") or []
        if stages:
            row["pipeline"] = {
                stage: {
                    "enabled": enabled, "impl": impl,
                    "language": language, "version": version,
                }
                for stage, enabled, impl, language, version
                in sorted(stages)
            }
        if (detail.get("quality_checks") is not None
                or detail.get("quality_verdict") is not None):
            row["quality"] = {
                "checks": detail.get("quality_checks"),
                "verdict": detail.get("quality_verdict"),
            }
    if kind in ("pack-run", "pack-drain"):
        grouped: dict[str, list] = {}
        for member, item in parts.get("mods") or []:
            grouped.setdefault(member, []).append(item)
        row["modifications"] = grouped
    if kind == "pack-run":
        row["interactions"] = [
            {"class": c, "note": n, "planted": p}
            for c, n, p in parts.get("interactions") or []
        ]
    if kind == "pack-drain":
        row["bleed"] = [
            r[0] for r in parts.get("bleed") or []
        ]
    if kind == "prove-setup-run":
        row["correctness"] = {
            "clean_checks": detail.get("clean_checks"),
            "clean_verdict": detail.get("clean_verdict"),
            "mutations_caught": detail.get("mutations_caught"),
            "mutations_missed": [
                r[0] for r in parts.get("missed") or []
            ],
            "mutations_planted": detail.get("mutations_planted"),
        }
        row["coverage"] = {
            key: detail.get(f"coverage_{key}")
            for key in (
                "cases", "disabled", "live", "skipped",
                "uncovered_areas", "unproved_cases",
                "unreached_shot_states", "unrouted_cases",
            )
        }
    return row


def read_result_rows(conn, source_file: str | None = None,
                     ) -> list[dict]:
    """The runner's read face: the recorded rows recomposed
    in the files' shape, in standing order — one source
    file's rows, or every row where none is named. The read
    fetches each table once for the whole set."""
    sql = (
        f"SELECT {', '.join(RESULT_COLUMNS)} FROM "
        f"{SCHEMA}.benchmark_results"
    )
    params: tuple = ()
    if source_file is not None:
        sql += " WHERE source_file = %s"
        params = (source_file,)
    sql += " ORDER BY source_file, source_line, id"
    heads = _rows(conn, sql, params)
    names = list(RESULT_COLUMNS)
    bulk = _bulk_parts(conn, heads, names)
    return [
        _compose_row(
            conn, head, names,
            bulk.get(dict(zip(names, head))["id"]),
        )
        for head in heads
    ]


# ----------------------------------------------------------------
# The benchmark results: population
# ----------------------------------------------------------------


def populate_benchmarks(conn, root: Path) -> dict:
    """Cross the six results files into rows, reconciled per
    file by line count: a line not standing is appended; a
    standing row whose content differs from its line refuses
    in plain words (a run's row never changes — a changed
    line after the crossing is a defect to name, not a
    rewrite to make). Returns the counts of what the act
    did, per file."""
    results_dir = root / "state" / "benchmarks" / "results"
    counts: dict[str, dict] = {}
    for name in RESULTS_FILES:
        path = results_dir / name
        if not path.is_file():
            raise _refuse(
                f"The benchmark results file {name} stands "
                f"nowhere under {results_dir}. Nothing was "
                "written."
            )
        lines = [
            (i + 1, json.loads(line))
            for i, line in enumerate(
                path.read_text(encoding="utf-8").splitlines()
            )
            if line.strip()
        ]
        standing_rows = read_result_rows(conn, name)
        standing_lines = {
            r[0]
            for r in _rows(
                conn,
                f"SELECT source_line FROM "
                f"{SCHEMA}.benchmark_results "
                "WHERE source_file = %s "
                "AND source_line IS NOT NULL",
                (name,),
            )
        }
        # read_result_rows orders by source_line: the
        # standing rows pair with the file's lines in order.
        standing = dict(zip(sorted(standing_lines),
                            standing_rows))
        written = 0
        for line_no, row in lines:
            if line_no in standing:
                if standing[line_no] != row:
                    raise _refuse(
                        f"The standing row for {name} line "
                        f"{line_no} differs from the file's "
                        "line; a run's row never changes. "
                        "Nothing was written."
                    )
                continue
            _insert_result(conn, row, name, line_no)
            written += 1
        counts[name] = {"lines": len(lines), "written": written}
    return counts

