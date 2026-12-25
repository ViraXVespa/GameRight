"""prove rules — the umbrella's selection as per-repo data (issue #277).

Split out of ``prove.py`` along the check boundaries (issue
#307); semantics unchanged.
"""
from __future__ import annotations

from pathlib import Path

from gameright.core.found import Found, _subset_scan_problem, parse_routes

from .docssize import DOCS_SIZE_BYTES
from gameright.core.doclayout import tree_path


# --------------------------------------------------------------------------
# prove rules — the umbrella's selection as per-repo data (issue #277)
# --------------------------------------------------------------------------

PROVE_RULES_FILE = "design/prove_rules.yaml"

# The failure classes a check's failures can carry (demo:
# check_prove's DRIFT / CLAIM / STALE). They are verdict vocabulary,
# not severities — they say what *kind* of disagreement a failure is,
# so a reader (or another agent's procedure) can key on the kind:
#
#   drift  a derived surface no longer matches the source it derives
#          from: generated files stale against the registry, routes
#          naming docs that are not in the tree, the CLI parser
#          missing a registered command.
#   claim  a doc's claim about itself disagrees with its own record:
#          a lifecycle declared not-started over a body carrying a
#          settled decision, a status word outside the vocabulary
#          the tree's indexes declare.
#   stale  a surface goes on naming a thing that has been superseded
#          or retired: docs invoking a ``gameright`` command that
#          no longer exists.
#
# A check whose failures are none of these — the size caps, the
# tree's own selftests, the runtime gate — carries no class: its
# failures are plain failures, and dressing them in a class would
# claim a semantics they do not have.
#
# The diff-semantic checks (issue #546) carry the classes in the
# demo's original diff sense, one class each: diff-drift's
# removed name still named in the tree is drift, diff-claim's
# new comment naming an untouched module is claim, diff-stale's
# untouched dependent repeating changed prose is stale. The two
# senses share the words because they share the shape — a
# surface disagreeing with its record — judged over different
# surfaces: the tree's derived surfaces above, the diff itself
# there.
FAILURE_CLASSES = ("drift", "claim", "stale")

# The checks the umbrella can select, in its long-standing run order.
# script-cap and gd-load live on the Godot side; the umbrella reaches
# them by name, so the ruleset names them too.
PROVE_CHECK_NAMES = (
    "script-cap",
    "gd-load",
    "file-cap",
    "floor-check",
    "word-ban",
    "load-graph",
    "docs-size",
    "contracts",
    "catalogs",
    "mcp-parity",
    "diff-drift",
    "diff-claim",
    "diff-stale",
    "selftests",
)

# The system that implements each check — the code-map row the
# check's verdicts answer to (issue #1008). The split is the one
# prove.py's header states: the generic half lives in this
# package; script-cap and gd-load live on the Godot side. The
# umbrella reads the tree's row→door join (design/routes.yaml's
# `systems:` lists, via doorjoin) over this table to stamp each
# verdict line with its owning door. This table names only
# which row a check is — whose it is stays the tree's
# stated form, read at emission, never guessed here.
CHECK_SYSTEMS = {
    "script-cap": "gameright-godot",
    "gd-load": "gameright-godot",
    "file-cap": "gameright-prove",
    "floor-check": "gameright-prove",
    "word-ban": "gameright-prove",
    "load-graph": "gameright-prove",
    "docs-size": "gameright-prove",
    "contracts": "gameright-prove",
    "catalogs": "gameright-prove",
    "mcp-parity": "gameright-prove",
    "diff-drift": "gameright-prove",
    "diff-claim": "gameright-prove",
    "diff-stale": "gameright-prove",
    "selftests": "gameright-prove",
}

# The job, within a check's governing door, that the check's
# verdicts answer to (issue #1227) — the job half of the
# door.job address the verdict lines carry, beside the door
# the join above states. The division is prove's own, the
# one the prove manual's headings state: the engine-free
# checks of its static-checks section (contracts, catalogs,
# mcp-parity, load-graph, docs-size, file-cap, selftests), with
# floor-check beside them, are that job's; the diff-semantic
# detectors judge the
# change set itself, which is the selection's own surface;
# script-cap is the Godot door's job of its own name, and
# gd-load stands among its runtime gates. Like CHECK_SYSTEMS,
# this table names only which job a check is — whether the
# address stands is the map's stated form: doorjoin stamps
# door.job only where the joined door actually carries the
# named job, and the door alone where it does not, so a tree
# whose doors divide their work differently keeps the door
# stamp it declares and no guessed job.
CHECK_JOBS = {
    "script-cap": "script-cap",
    "gd-load": "runtime-gates",
    "file-cap": "static-checks",
    "floor-check": "static-checks",
    "word-ban": "static-checks",
    "load-graph": "static-checks",
    "docs-size": "static-checks",
    "contracts": "static-checks",
    "catalogs": "static-checks",
    "mcp-parity": "static-checks",
    "diff-drift": "selection",
    "diff-claim": "selection",
    "diff-stale": "selection",
    "selftests": "static-checks",
}

# The default ruleset: what a tree with no design/prove_rules.yaml
# gets. The triggers stay the built-in conditions in prove_diff
# (they are conditions on the change set's shape, not data); the
# data here is each check's failure classes and, for docs-size, its
# limit and its tiers. A tree's ruleset overrides entries per
# check — it can disable a check, replace its trigger with `when`
# path patterns, reclass its failures, retune the docs-size
# limit, declare docs-size tiers (issue #279), state a
# check always-run (issue #747: the tree's always-run set — the
# check runs on every change set, its trigger no longer deciding),
# declare docs-size components for the size checks'
# component tier (issue #748; file-cap's components live in
# design/routes.yaml, beside its file types), and stand a
# size check's gate down (issue #1751: `gate: off` on
# docs-size, file-cap or script-cap — the check measures and
# reports in full, and its failure fails no run, on every
# surface the declaration reaches).
DEFAULT_PROVE_RULES: dict[str, dict] = {
    "script-cap": {"classes": ()},
    "gd-load": {"classes": ()},
    "file-cap": {"classes": ()},
    "floor-check": {"classes": ()},
    "load-graph": {"classes": ("claim", "drift")},
    "docs-size": {
        "classes": (),
        "limit": DOCS_SIZE_BYTES,
        "tiers": (),
        "components": (),
    },
    "contracts": {"classes": ("drift",)},
    "catalogs": {"classes": ("drift",)},
    "mcp-parity": {"classes": ("drift",)},
    "diff-drift": {"classes": ("drift",)},
    "diff-claim": {"classes": ("claim",)},
    "diff-stale": {"classes": ("stale",)},
    "word-ban": {"classes": ("stale",)},
    "selftests": {"classes": ()},
}

_RULE_ENTRY_KEYS = (
    "enabled",
    "when",
    "classes",
    "limit",
    "tiers",
    "allow",
    "always",
    "components",
    "baseline-base",
    "change-base",
    "gate",
)

# The checks whose ruleset entry may carry a `baseline-base`
# ref (issue #828): the three checks that take the flag
# standalone (#472) — docs-size, file-cap and script-cap each
# judge their standing size baseline against its version at
# the ref. No other check takes the flag, so a declaration
# on any other check is refused, in the allow/tiers shape.
# The same three checks carry a `change-base` declaration
# (issue #873): the ref their change judgement anchors on,
# the pull-request form's anchor. And the same three carry
# a `gate` declaration (issue #1751): the size checks are
# the checks a tree can stand down as gates — `gate: off`
# leaves the check measuring and reporting in full, and
# takes only its power to fail a run, everywhere the check
# gates (the umbrella's tally, the standalone command's
# verdict, the baselines read's member verdicts, and the
# generated CI jobs the generator wires from the same
# declaration). No other check carries a gate declaration:
# a general failure-silencer is not the setting's shape.
_BASELINE_BASE_CHECKS = ("docs-size", "file-cap", "script-cap")

# The checks whose ruleset entry may carry an `allow` list
# (issue #546): diff-drift's confessed file|symbol pairs — a
# surviving naming the tree knows is deliberate (a test fixture
# naming the old form to reject it) and does not report. The
# demo carried the same confession as drift_allow in its rules
# file.
_ALLOW_CHECKS = ("diff-drift",)


def _prove_rules_problem(text: str) -> str:
    """The first line of prove-rules text the subset parser cannot
    use, or ''. The shared subset scan (found._subset_scan_problem)
    under prove-rules' own noun and clipping: parse_routes skips
    lines it cannot use, so a present-but-unreadable ruleset would
    otherwise read as a partial selection and the umbrella would
    run checks the tree never declared, over a file it never read.
    The scan used to be this file's hand copy of the routes scan;
    the copy is gone, the wording is unchanged."""
    return _subset_scan_problem(text, "prove-rules", lambda line: line[:80])


def _rules_entry(name: str, spec: object) -> tuple[dict | None, str]:
    """One check's merged ruleset entry, or a plain-words problem.

    Starts from the check's default entry and applies the declared
    overrides; anything the format cannot carry is refused here, in
    words, rather than ignored in silence downstream."""
    entry = {
        "enabled": True,
        "when": None,
        "classes": tuple(DEFAULT_PROVE_RULES[name].get("classes", ())),
        "limit": DEFAULT_PROVE_RULES[name].get("limit"),
        "tiers": tuple(DEFAULT_PROVE_RULES[name].get("tiers", ())),
        "allow": (),
        "always": False,
        "components": tuple(DEFAULT_PROVE_RULES[name].get("components", ())),
        "baseline_base": None,
        "change_base": None,
        "gate": "on",
    }
    if not isinstance(spec, dict):
        return None, (
            f"{PROVE_RULES_FILE}: the entry for check {name!r} is "
            f"{spec!r}, not a mapping of settings — write it as a "
            "mapping (enabled / when / classes / limit / tiers / "
            "allow / always / components / baseline-base / "
            "change-base / gate), or as "
            "an empty entry to keep the defaults"
        )
    for key in spec:
        if key not in _RULE_ENTRY_KEYS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares "
                f"{key!r}, which is not a prove-rules setting (the "
                "settings are enabled, when, classes, limit, tiers, "
                "allow, always, components, baseline-base, change-base, "
                "gate)"
            )
    if "enabled" in spec:
        raw = str(spec["enabled"]).strip().lower()
        if raw not in ("true", "false"):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets enabled "
                f"to {spec['enabled']!r} — write true or false"
            )
        entry["enabled"] = raw == "true"
    if "always" in spec:
        raw = str(spec["always"]).strip().lower()
        if raw not in ("true", "false"):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets always "
                f"to {spec['always']!r} — write true or false"
            )
        entry["always"] = raw == "true"
    if "when" in spec:
        when = spec["when"]
        if not isinstance(when, list) or not all(
            isinstance(item, str) and item.strip() for item in when
        ):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets when to "
                f"{when!r} — write a list of path patterns "
                '(e.g. when: ["*.gd", "scripts/*"])'
            )
        entry["when"] = tuple(when)
    if "classes" in spec:
        classes = spec["classes"]
        if not isinstance(classes, list) or not all(
            isinstance(item, str) for item in classes
        ):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets classes "
                f"to {classes!r} — write a list of failure classes "
                f"(any of: {', '.join(FAILURE_CLASSES)}), or [] for none"
            )
        lowered = tuple(item.strip().lower() for item in classes)
        for item in lowered:
            if item not in FAILURE_CLASSES:
                return None, (
                    f"{PROVE_RULES_FILE}: check {name!r} names "
                    f"failure class {item!r}, which is not one of "
                    f"the classes ({', '.join(FAILURE_CLASSES)})"
                )
        entry["classes"] = lowered
    if "limit" in spec:
        if "limit" not in DEFAULT_PROVE_RULES[name]:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets a limit, "
                "but docs-size is the only check with a limit the "
                "ruleset tunes (the caps' limits live in "
                "design/routes.yaml's file_types)"
            )
        raw = str(spec["limit"]).strip()
        if not raw.isdigit():
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets limit "
                f"to {spec['limit']!r} — write a whole number of bytes"
            )
        entry["limit"] = int(raw)
    if "allow" in spec:
        if name not in _ALLOW_CHECKS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares an "
                "allow list, but diff-drift is the only check with "
                "surviving namings to confess — its allow list "
                "carries the file|symbol pairs it does not report"
            )
        allow = spec["allow"]
        if not isinstance(allow, list) or not all(
            isinstance(item, str) and "|" in item for item in allow
        ):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets allow "
                f"to {allow!r} — write a list of file|symbol "
                'pairs (e.g. allow: ["tests/test_x.py|old_name"]), '
                "each naming the file whose naming of the symbol "
                "is deliberate"
            )
        entry["allow"] = tuple(item.strip() for item in allow)
    if "tiers" in spec:
        if "tiers" not in DEFAULT_PROVE_RULES[name]:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares "
                "tiers, but docs-size is the only check with "
                "tiered budgets — its tiers live beside its limit "
                "here; the caps' second tier lives in "
                "design/routes.yaml's file_types, as `band`"
            )
        tiers, tiers_problem = _rules_tiers(spec["tiers"])
        if tiers_problem:
            return None, tiers_problem
        entry["tiers"] = tiers
    if "components" in spec:
        if "components" not in DEFAULT_PROVE_RULES[name]:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares "
                "components, but docs-size is the only check "
                "whose components live here, beside its tiers; "
                "file-cap's components live in "
                "design/routes.yaml's file_components, beside "
                "its file types"
            )
        components, components_problem = _rules_components(spec["components"])
        if components_problem:
            return None, components_problem
        entry["components"] = components
    if "baseline-base" in spec:
        if name not in _BASELINE_BASE_CHECKS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares a "
                "baseline-base, but only docs-size, file-cap and "
                "script-cap take --baseline-base — their standing "
                "size baselines are the ones judged against the "
                "ref; move the declaration to one of those checks"
            )
        raw = spec["baseline-base"]
        if not isinstance(raw, str) or not raw.strip() or len(raw.strip().split()) != 1:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets "
                f"baseline-base to {raw!r} — write one git ref "
                '(e.g. baseline-base: "origin/main"), the ref the '
                "standing baseline is judged against"
            )
        entry["baseline_base"] = raw.strip()
    if "change-base" in spec:
        if name not in _BASELINE_BASE_CHECKS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares a "
                "change-base, but only docs-size, file-cap and "
                "script-cap take --change-base — their size "
                "baselines are the ones a change is judged "
                "against at the ref; move the declaration to "
                "one of those checks"
            )
        raw = spec["change-base"]
        if not isinstance(raw, str) or not raw.strip() or len(raw.strip().split()) != 1:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets "
                f"change-base to {raw!r} — write one git ref "
                '(e.g. change-base: "origin/main"), the ref '
                "whose baselines the change is judged against"
            )
        entry["change_base"] = raw.strip()
    if "gate" in spec:
        if name not in _BASELINE_BASE_CHECKS:
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} declares a "
                "gate, but only docs-size, file-cap and "
                "script-cap carry a gate the configuration can "
                "stand down — their size verdicts are the ones "
                "a tree can declare measured-not-blocking; move "
                "the declaration to one of those checks"
            )
        raw = str(spec["gate"]).strip().lower()
        if raw not in ("on", "off"):
            return None, (
                f"{PROVE_RULES_FILE}: check {name!r} sets gate "
                f"to {spec['gate']!r} — write on or off (off: "
                "the check still measures and reports in full, "
                "and its failure no longer fails a run)"
            )
        entry["gate"] = raw
    return entry, ""


def _rules_components(spec: object) -> tuple[tuple | None, str]:
    """docs-size's declared components, validated, or a
    plain-words problem. Each component is (name, patterns)
    in declaration order: a named subsystem — a package or
    directory set of docs — whose total size the component
    tier banks and judges as a whole (issue #748). A
    component carries no limit: its budget is the total
    banked in the size baseline, under the baseline's raise
    discipline, so the declaration is only the name and the
    path patterns that claim its docs."""
    if not isinstance(spec, dict) or not spec:
        return None, (
            f"{PROVE_RULES_FILE}: docs-size declares components "
            f"as {spec!r} — write a mapping of component names "
            "to their settings (when), or no components key at "
            "all for no component tier"
        )
    components = []
    for name, comp_spec in spec.items():
        if not isinstance(name, str) or not name.strip():
            return None, (
                f"{PROVE_RULES_FILE}: docs-size declares a "
                f"component named {name!r} — write each "
                "component's name as a plain word (e.g. manuals, "
                "guides, records)"
            )
        name = name.strip()
        if not isinstance(comp_spec, dict):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size component "
                f"{name!r} is {comp_spec!r}, not a mapping of "
                "settings — write it as a mapping (when)"
            )
        for key in comp_spec:
            if key != "when":
                return None, (
                    f"{PROVE_RULES_FILE}: docs-size component "
                    f"{name!r} declares {key!r}, which is not a "
                    "component setting (the only setting is "
                    "when — a component's budget is the total "
                    "banked in the size baseline, not a number "
                    "declared here)"
                )
        when = comp_spec.get("when")
        if (
            not isinstance(when, list)
            or not when
            or not all(isinstance(item, str) and item.strip() for item in when)
        ):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size component "
                f"{name!r} sets when to {when!r} — write a "
                "non-empty list of path patterns naming the "
                'docs the component totals (e.g. when: '
                '["docs/*.md"]); a component that names no '
                "paths totals no docs"
            )
        components.append((name, tuple(item.strip() for item in when)))
    return tuple(components), ""


def _rules_tiers(spec: object) -> tuple[tuple | None, str]:
    """docs-size's declared tiers, validated, or a plain-words
    problem. Each tier is (name, limit, patterns) in declaration
    order — the order is the semantics: a doc is judged under
    the first tier whose patterns match it, so a specific tier
    is declared before a broad one it carves out of. A tier is
    a budget for a kind of doc (the demo's door / sibling /
    hard-stop budgets, issue #279): it carries its own byte
    limit and the path patterns that claim its docs."""
    if not isinstance(spec, dict) or not spec:
        return None, (
            f"{PROVE_RULES_FILE}: docs-size declares tiers as "
            f"{spec!r} — write a mapping of tier names to their "
            "settings (limit / when), or no tiers key at all for "
            "the flat limit"
        )
    tiers = []
    for name, tier_spec in spec.items():
        if not isinstance(name, str) or not name.strip():
            return None, (
                f"{PROVE_RULES_FILE}: docs-size declares a tier "
                f"named {name!r} — write each tier's name as a "
                "plain word (e.g. door, guide, reference)"
            )
        name = name.strip()
        if name == "default":
            return None, (
                f"{PROVE_RULES_FILE}: docs-size declares a tier "
                "named 'default' — that name is taken: the "
                "default tier is the one the ruleset's limit "
                "sets, judging every doc no declared tier claims. "
                "Name the tier for the kind of doc it budgets"
            )
        if not isinstance(tier_spec, dict):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} is "
                f"{tier_spec!r}, not a mapping of settings — "
                "write it as a mapping (limit / when)"
            )
        for key in tier_spec:
            if key not in ("limit", "when"):
                return None, (
                    f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                    f"declares {key!r}, which is not a tier "
                    "setting (the settings are limit, when)"
                )
        if "limit" not in tier_spec:
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                "sets no limit — a tier is a budget: write its "
                "byte limit"
            )
        raw = str(tier_spec["limit"]).strip()
        if not raw.isdigit():
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                f"sets limit to {tier_spec['limit']!r} — write "
                "a whole number of bytes"
            )
        when = tier_spec.get("when")
        if (
            not isinstance(when, list)
            or not when
            or not all(isinstance(item, str) and item.strip() for item in when)
        ):
            return None, (
                f"{PROVE_RULES_FILE}: docs-size tier {name!r} "
                f"sets when to {when!r} — write a non-empty list "
                "of path patterns naming the docs the tier "
                'claims (e.g. when: ["docs/*.md"]); a tier that '
                "names no paths claims no docs"
            )
        tiers.append((name, int(raw), tuple(when)))
    return tuple(tiers), ""


def gate_off(root: Path, name: str) -> bool:
    """Whether the tree's ruleset stands check ``name``'s gate
    down (issue #1751): the entry's declared `gate: off`, read
    through the one ruleset reader. A tree with no ruleset
    stands no gate down, and a ruleset that cannot be read
    stands none down either — the declaration must read clean
    to take a gate off, so a broken declaration fails toward
    blocking, never toward silence (the umbrella refuses over
    an unreadable ruleset outright; the standalone surfaces
    that consult this helper keep their standing verdicts
    and simply never stand a gate down they cannot read)."""
    if name in SIZE_CHECKS:
        from .surfacegate import surface_enforces

        enforces = surface_enforces(Path(root))
        if enforces is not None:
            # Per-surface enforcement (issue #1942): the
            # surface_config declaration decides, and the
            # tree-wide gate key stands only where no
            # surface_config is declared.
            return not enforces
    rules, problem = prove_ruleset(root)
    if problem or rules is None:
        return False
    entry = rules.get(name)
    return bool(entry and entry.get("gate") == "off")


SIZE_CHECKS = ("file-cap", "docs-size", "script-cap")


def measured_not_blocking(found: Found, name: str) -> Found:
    """``found`` with check ``name``'s gate stood down (issue
    #1751): the check's lines stand whole — the measurement
    is the record — and a closing line names the
    configuration that stands the gate down, so the green
    reads as off-by-configuration, never as a pass the check
    earned or a failure skipped by hand. The status becomes
    PASS and the fields carry the measured verdict beside
    the gate's state. A found that did not fail stands as it
    is: there is no failure for the gate to stand down. A
    refusal stands as it is too: an ``error`` field means
    the instrument never judged, and the setting stands
    down size verdicts, not the instrument — a check that
    cannot judge at all still fails."""
    if found.status != "FAIL" or "error" in found.fields:
        return found
    return Found(
        lines=[
            *found.lines,
            f"{name}: the failure above is measured, not "
            f"blocking — the tree's prove ruleset declares "
            f"gate: off for {name} ({PROVE_RULES_FILE}), so "
            "the check stands off by configuration, not "
            "skipped by hand; its measurements stand as "
            "reported.",
        ],
        status="PASS",
        fields={**found.fields, "gate": "off", "measured_status": "FAIL"},
    )


def prove_ruleset(root: Path) -> tuple[dict | None, str]:
    """(ruleset, problem) for a tree's design/prove_rules.yaml.

    The ruleset is the default ruleset with the file's per-check
    overrides merged over it, keyed by check name; each entry is
    {enabled, when, classes, limit, tiers, allow, always,
    components, baseline_base, change_base, gate} (when/limit/
    baseline_base/change_base
    None when the check or the file does not set them; gate is
    the check's gate state, "on" unless a size check (docs-size
    / file-cap / script-cap) declares `gate: off` (issue
    #1751) — off leaves the check measuring and reporting in
    full and takes only its power to fail a run; tiers is
    docs-size's declared tier tuple, empty when undeclared;
    allow is diff-drift's confessed file|symbol pairs, empty
    when undeclared; always is the check's always-run
    stated form, False unless the tree declares it — issue
    #747; components is docs-size's declared
    component tuple for the component tier, empty when
    undeclared; baseline_base is the ref a baseline check
    (docs-size / file-cap / script-cap) judges its standing
    baseline against, declared per check (issue #828), None
    when undeclared; change_base is the ref a baseline check
    judges the change against, declared per check (issue
    #873), None when undeclared). ruleset is None
    when the tree
    carries no ruleset file — the umbrella then runs the defaults
    with exactly its long-standing behaviour and output. A present
    but unreadable or malformed file gives ruleset None and a
    plain-words problem: the umbrella refuses over it rather than
    run a selection the tree did not declare."""
    path = tree_path(root, PROVE_RULES_FILE)
    if not path.exists():
        return None, ""
    if not path.is_file():
        return None, f"{PROVE_RULES_FILE} is a directory, not a file: no rules were read"
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"{PROVE_RULES_FILE} cannot be read: {exc.strerror or exc}"
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, f"{PROVE_RULES_FILE} is not readable UTF-8 text"
    problem = _prove_rules_problem(text)
    if problem:
        return None, f"{PROVE_RULES_FILE} is not readable prove rules: {problem}"
    data = parse_routes(text)
    for key in data:
        if key != "checks":
            return None, (
                f"{PROVE_RULES_FILE}: the top level declares {key!r} "
                "— the only top-level key is 'checks', the mapping "
                "of check names to their settings"
            )
    checks = data.get("checks")
    if not isinstance(checks, dict):
        return None, (
            f"{PROVE_RULES_FILE}: 'checks' is "
            f"{checks!r}, not a mapping of check names to settings"
            if "checks" in data
            else f"{PROVE_RULES_FILE}: no 'checks' mapping — the "
            "ruleset declares its checks under a top-level 'checks:' "
            "mapping of check names to their settings"
        )
    merged: dict[str, dict] = {}
    for name in PROVE_CHECK_NAMES:
        entry, problem = _rules_entry(name, checks.get(name, {}))
        if problem:
            return None, problem
        merged[name] = entry
    for name in checks:
        if name not in DEFAULT_PROVE_RULES:
            return None, (
                f"{PROVE_RULES_FILE}: 'checks' names {name!r}, which "
                "is not a prove check (the checks are "
                f"{', '.join(PROVE_CHECK_NAMES)})"
            )
    return merged, ""
