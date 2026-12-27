from __future__ import annotations
import io
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "gameright-core" / "src"))

from gameright.core.registry import load_registry  # noqa: E402




ROOT = Path(__file__).resolve().parents[1]


SELF = "tests/commandcoveragekit.py"  # the split moved the named reasons here


#: Root-suite files whose job is pinning a distribution's shape —
#: their id lists prove registration, not behaviour.
GUARD_FILES = {
    "tests/test_metapackage.py",
    "tests/test_gameright_core_package.py",
    "tests/test_gameright_doc_package.py",
    "tests/test_gameright_godot_package.py",
    "tests/test_gameright_godot_shot_package.py",
    "tests/test_gameright_img_package.py",
    "tests/test_gameright_look_package.py",
    "tests/test_gameright_media_package.py",
    "tests/test_gameright_prove_package.py",
}


#: Guard-only commands and where their behaviour is in fact carried.
#: Each reason names the carrying suite and what it drives; the
#: command's handler is in every case a thin adapter from argv to
#: the named surface, and its registration is pinned by the guard
#: named in the map. A reason is a claim a reader can check in the
#: named file — keep it that way when adding one.
NAMED_REASONS: dict[str, str] = {
    "signal adopt-schema": (
        "gameright-signal's test_domainschema_1.py tests the adoption "
        "machinery directly (apply_schema under its advisory lock, the "
        "schema_standings fingerprint). The handler adapts argv to that "
        "machinery, and its standing proof is the deployment's live "
        "adoption cycle (GR #2048)."
    ),
    "look facade": (
        "gameright-godot's test_look.py tests the facade survey directly "
        "(test_facade_cluster_collects_folder_and_loose_helpers and the "
        "scenes/inventory tests around it). The handler adapts argv to "
        "that survey."
    ),
    "look scripts": (
        "gameright-godot's test_look.py tests the scripts inventory "
        "directly (test_inventory_lists_funcs_largest_first, "
        "test_gd_funcs_sizes). The handler adapts argv to that inventory."
    ),
    "look stat": (
        "gameright-look's test_look.py tests the stat reading directly "
        "(test_stat_reports_shape_without_a_body). The handler adapts "
        "argv to that reading."
    ),
    "prove build": (
        "gameright-godot's test_gates_*.py files drive build_gate directly, "
        "including the relative-root case "
        "(test_build_relative_root_passes). build_cmd adapts argv to "
        "build_gate."
    ),
    "prove extract": (
        "gameright-godot's test_extract_*.py files drive the extract engine "
        "(extract.run) and its gate (extract_check) over fixture trees, "
        "refusals included. extract_cmd adapts argv to that engine."
    ),
    "prove gd-load": (
        "gameright-godot's test_gates_*.py files drive gd_load directly — "
        "good, broken, all-files, and changed cases "
        "(test_gd_load_good_and_broken, test_gd_load_all_and_changed). "
        "gd_load_cmd adapts argv to gd_load."
    ),
    "prove selftests": (
        "Discovery and verdict classification are unit-tested in "
        "gameright-prove's test_prove.py (SelftestsTests, including the "
        "malformed-output refusal), and the generated CI workflow's "
        "prove-prove run composes selftests over this tree on every PR. "
        "The handler adapts argv to the runner."
    ),
    "prove word-ban": (
        "gameright-prove's test_wordban.py tests the census directly "
        "(test_clean_tree_passes, test_planted_specimen_in_judged_text_fails, "
        "test_hit_names_never_carry_the_string, "
        "test_reported_ground_is_censused_not_failed, "
        "test_excluded_ground_is_never_read). word_ban_cmd adapts argv "
        "to that census."
    ),
}


def _test_files() -> list[Path]:
    files = sorted(ROOT.glob("tests/*.py"))
    files += sorted(ROOT.glob("packages/*/tests/**/*.py"))
    return [p for p in files if "__pycache__" not in p.parts]


def _patterns(commands):
    ids = sorted((c.id for c in commands), key=len, reverse=True)
    id_alt = "|".join(re.escape(i) for i in ids)
    id_re = re.compile(r"""["'](""" + id_alt + r""")["']""")
    pair_alt = "|".join(
        r"""["']""" + re.escape(c.group) + r"""["']\s*,\s*["']""" + re.escape(c.name) + r"""["']"""
        for c in commands
    )
    pair_re = re.compile(pair_alt)
    pair_group = {}
    for c in commands:
        pair_group.setdefault(c.group, {})[c.name] = c.id
    root_alt = "|".join(
        re.escape("gameright_" + group)
        for group in sorted({c.group for c in commands})
    )
    root_re = re.compile(r"\b(" + root_alt + r")\b")
    op_re = re.compile(r"""["']op["']\s*:\s*["']([^"']+)["']""")
    return id_re, pair_re, root_re, op_re, pair_group


def build_map() -> dict[str, dict[str, list[str]]]:
    """command id -> {"suite": [files], "guard": [files]}."""
    commands = load_registry().commands()
    id_re, pair_re, root_re, op_re, pair_group = _patterns(commands)
    found: dict[str, dict[str, set[str]]] = {
        c.id: {"suite": set(), "guard": set()} for c in commands
    }
    for path in _test_files():
        rel = str(path.relative_to(ROOT))
        if rel == SELF:
            continue
        kind = "guard" if rel in GUARD_FILES else "suite"
        text = path.read_text(encoding="utf-8")
        hits: set[str] = set()
        hits.update(m.group(1) for m in id_re.finditer(text))
        for m in pair_re.finditer(text):
            # Resolve the matched pair by its two literals.
            lits = re.findall(r"""["']([^"']*)["']""", m.group(0))
            if len(lits) == 2 and lits[0] in pair_group and lits[1] in pair_group[lits[0]]:
                hits.add(pair_group[lits[0]][lits[1]])
        # The MCP root+op form: the file names a group's root tool
        # and an op literal; the pair names the command.
        groups_named = {
            m.group(1).removeprefix("gameright_")
            for m in root_re.finditer(text)
        }
        ops_named = {m.group(1) for m in op_re.finditer(text)}
        for group in groups_named:
            for name in ops_named:
                if name in pair_group.get(group, {}):
                    hits.add(pair_group[group][name])
        for cid in hits:
            found[cid][kind].add(rel)
    return {
        cid: {"suite": sorted(v["suite"]), "guard": sorted(v["guard"])}
        for cid, v in sorted(found.items())
    }


def render_map(mapping: dict[str, dict[str, list[str]]]) -> str:
    out = io.StringIO()
    out.write(f"per-command test-coverage map: {len(mapping)} commands\n")
    for cid, refs in mapping.items():
        suite, guard = refs["suite"], refs["guard"]
        if suite:
            state = f"suite-referenced ({len(suite)} file(s))"
            detail = ", ".join(suite)
        elif cid in NAMED_REASONS:
            state = "guard-only — named reason"
            detail = NAMED_REASONS[cid]
        else:
            state = "guard-only — NO REASON"
            detail = ""
        out.write(f"\n{cid}\n  {state}\n")
        if guard:
            out.write(f"  guard: {', '.join(guard)}\n")
        if detail:
            out.write(f"  {detail}\n")
    return out.getvalue()
