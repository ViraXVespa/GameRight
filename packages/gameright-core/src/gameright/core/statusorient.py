"""The repo-orientation bundle (issue #615).

A worker grounding itself in a tree under GameRight
needs the tree's standing facts before it can act:
what version line the tree stands on and what its
changelog pool derives, which landing checks the tree
declares, and which prove rules are in force. Until
now those facts were assembled by hand — the witnessed
shape was a compound shell scrape (``head`` of a
baseline test, ``ls`` of changelog/unreleased/, ``cat``
of design/landing.yaml) whose output truncated in the
tool result. The GUIP programme (#552) measured what a
complete packet does to that behaviour: packet-fed
agents ran **0 reads beyond their packet** on all 18
flow runs. A worker hand-scraping orientation facts is
what an incomplete packet looks like in the wild.

``gameright status orient`` serves the bundle: one
read over one tree, at brief time, deriving every fact
fresh from the tree's own declared sources — never a
hand-maintained copy, which is the frozen-roadmap
failure mode — and naming each fact's source the way
the status packet names its provenance:

- **the version line and the changelog state**, from
  CHANGELOG.md and changelog/: the current line (the
  base the changelog machinery derives from), the
  declared mode (changelog/mode), the pending pool
  standing in changelog/unreleased/, and the version
  the pool derives — the label the next entry must be
  named against, derived the way ``next`` derives it:
  anchored to the discovered base ref's pool when a base
  stands (#783), with the derivation's scope line
  (#564) printed so the pool's blindness is named at
  the point of use, not discovered per PR.
- **the landing declaration's check set**, resolved
  exactly as ``status landing-check`` resolves it
  (--config, the status config's ``landing:`` path,
  design/landing.yaml) and parsed with the gate's own
  parser: the check names and their declared commands,
  in declaration order. The gate runs them; the bundle
  only serves the set.
- **the prove rules in force**, from the tree's own
  design records: the declared ruleset
  (design/prove_rules.yaml — which checks, enabled or
  not, their failure classes, the docs-size limit and
  tiers), the standing baselines (the file-cap cap and
  its banked entries in design/file-cap-baseline.json,
  the docs-size banked entries in
  design/docs-baseline.json), and the declared prove
  cases' count when design/prove_cases.yaml stands.
  A tree declaring no ruleset gets the fact named —
  the built-in default ruleset in gameright-prove
  stands — never a copied enumeration that could drift
  from it. The bundle reads the declarations' shape;
  ``gameright prove prove`` remains their judge.
- **the rulings governing the point of work**, from
  the tree's decision record (design/rulings.jsonl,
  read by ``gameright.core.rulings``): the standing
  rulings scoped to the paths and surfaces the caller
  names (--path / --surface; the whole tree when it
  names none), ranked most specific first, newest
  within a tie, served within a briefing budget whose
  overflow is named, with the rulings due for review
  — by movement in their governed files, or by a
  review date carried — named beside them. Proposed,
  retired and superseded rulings govern nothing and
  are counted, not served as rules.

Degradation follows the family's discipline: a source
the tree does not declare is a named absence in the
bundle (a tree with no landing declaration is a fact,
printed — no check set is served and none is
invented); a declared source that cannot be read is a
defect on the run's face and the verdict is FAIL —
the bundle never papers over a malformed declaration
with a partial read; and a tree carrying none of the
orientation sources at all is refused in plain words
— no vacuous PASS over an empty universe. The bundle
is derived at the instant of the run and written
nowhere: it is served, not stored.

The bundle carries facts about the repo, served from
the repo. Nothing else rides it: what a worker is
authorized to do reaches it through the dispatch
channel that briefed it, never through repo content.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status orient`` is a **read** — it reads the tree's
declared sources and writes nothing.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .changelog import (
    _base_pool,
    _derivation_scope,
    _discover_base_ref,
    base_from,
    chain_head,
    derive_version,
    git_tags,
)
from .changelogpool import EntryError, load_entries, read_mode
from .cisetup import BASELINE_RECORDS_REL, baseline_records_stand
from .found import FILE_CAP_BYTES, _root, _subset_scan_problem, parse_routes
from .rulings import ruling_line, rulings_section
from .statuslanding import LANDING_REL, parse_declaration
from .statuspacket import _iso, load_config, resolve_watch
from .statusreport import _resolve
from .doclayout import tree_path, tree_rel

CHANGELOG_REL = "CHANGELOG.md"
CHANGELOG_DIR_REL = "changelog"
UNRELEASED_REL = "changelog/unreleased"
MODE_REL = "changelog/mode"
RULESET_REL = "design/prove_rules.yaml"
FILE_CAP_BASELINE_REL = "design/file-cap-baseline.json"
DOCS_BASELINE_REL = "design/docs-baseline.json"
CASES_REL = "design/prove_cases.yaml"


# ---------------------------------------------------------------------------
# the changelog section: the version line and the pool's state.
# ---------------------------------------------------------------------------


def _changelog_section(root: Path) -> dict:
    changelog_dir = root / CHANGELOG_DIR_REL
    changelog_file = root / CHANGELOG_REL
    if not changelog_file.is_file() and not changelog_dir.is_dir():
        return {"state": "undeclared"}
    section: dict = {"state": "read", "problems": []}
    mode, mode_problem = read_mode(changelog_dir)
    section["mode"] = mode
    section["mode_source"] = (
        MODE_REL if (changelog_dir / "mode").is_file()
        else "the default (no changelog/mode stands)"
    )
    if mode_problem:
        section["problems"].append(mode_problem)
    entries, entry_problems = load_entries(
        root / UNRELEASED_REL, mode, require_kind=False
    )
    section["pending"] = [
        {
            "name": entry.name,
            "label": (
                str(entry.label)
                if entry.label is not None
                else "unassigned (versionless working entry; the "
                "landing step assigns its number)"
            ),
            "bump": entry.bump,
            "ship": entry.ship,
        }
        for entry in entries
    ]
    section["pending_count"] = len(entries)
    section["problems"].extend(entry_problems)
    text = ""
    if changelog_file.is_file():
        try:
            text = changelog_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            section["problems"].append(
                f"CHANGELOG.md cannot be read as UTF-8 text ({exc})"
            )
    # The derived figure states the label the next entry
    # must carry, so it reads the chain the way `next` and the
    # change check read it (#783): anchored to the discovered
    # base ref's pool, through the same batched base read, when
    # a base stands — never from this tree's pool alone while
    # the chain also stands at a remote. The pending list above
    # stays this tree's own pool, a fact about this tree; the
    # derivation's pool is the union the scope line names. A
    # remote with no discoverable base is an unreadable state
    # for the figure: it is named as a problem, not served from
    # the partial pool.
    base_ref, standalone, anchor_problem = _discover_base_ref(root)
    derive_entries = entries
    derive_text = text
    derive_problems = list(entry_problems)
    if anchor_problem:
        section["problems"].append(anchor_problem)
        derive_problems.append(anchor_problem)
    elif base_ref is not None:
        try:
            _names, base_entries, base_text, base_problems = _base_pool(
                root, base_ref
            )
        except EntryError as exc:
            section["problems"].append(str(exc))
            derive_problems.append(str(exc))
        else:
            section["problems"].extend(base_problems)
            derive_problems.extend(base_problems)
            standing = {entry.name for entry in base_entries}
            derive_entries = [
                *base_entries,
                *[e for e in entries if e.name not in standing],
            ]
            derive_text = base_text
            section["base_ref"] = base_ref
    base = None
    try:
        base, base_source = base_from(git_tags(root), derive_text)
    except EntryError as exc:
        section["problems"].append(str(exc))
    if base is not None:
        section["current"] = str(base)
        section["current_source"] = (
            f"{base_source} at {base_ref}" if base_ref is not None
            else base_source
        )
        section["chain_head"] = str(chain_head(base, derive_entries))
        # The derived figure is served only over a pool and
        # a mode that both read clean: deriving from a
        # partial pool would fabricate the label the next
        # entry must carry.
        if not derive_problems and not mode_problem:
            derived = derive_version(base, derive_entries, mode)
            section["derived"] = (
                str(derived) if derived is not None else None
            )
        else:
            section["derived"] = None
    section["scope"] = _derivation_scope(mode, base_ref, standalone)
    section["sources"] = [CHANGELOG_REL, UNRELEASED_REL + "/", MODE_REL]
    if base_ref is not None:
        section["sources"].append(f"{base_ref}:{CHANGELOG_REL}")
    if section["problems"]:
        section["state"] = "unreadable"
    return section


# ---------------------------------------------------------------------------
# the landing section: the declared check set, unrun.
# ---------------------------------------------------------------------------


def _landing_section(
    root: Path, config_arg: str, requester: str
) -> dict:
    declared: Path | None = None
    if config_arg:
        declared = Path(config_arg).expanduser()
    else:
        config, problems = load_config(root)
        if problems:
            return {
                "state": "unreadable",
                "config": "design/status.yaml",
                "problems": problems,
            }
        watch = resolve_watch(config, requester, None, "", "")
        if watch.landing:
            declared = _resolve(root, watch.landing)
        elif (root / LANDING_REL).is_file():
            declared = root / LANDING_REL
    if declared is None:
        return {"state": "undeclared"}
    shown = str(declared)
    if not declared.is_file():
        return {
            "state": "unreadable",
            "config": shown,
            "problems": ["the path is not a file"],
        }
    try:
        text = declared.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return {
            "state": "unreadable",
            "config": shown,
            "problems": ["the file cannot be read as UTF-8 text"],
        }
    entries, _direct, problems = parse_declaration(text)
    if problems:
        return {"state": "unreadable", "config": shown, "problems": problems}
    return {
        "state": "read",
        "config": shown,
        "checks": [
            {"name": entry["name"], "run": entry["run"]}
            for entry in entries
        ],
        "count": len(entries),
    }


# ---------------------------------------------------------------------------
# the prove section: the rules in force, from the design records.
# ---------------------------------------------------------------------------


def _baseline_fact(root: Path, rel: str) -> dict:
    path = root / rel
    if not path.is_file():
        if baseline_records_stand(root, rel):
            # The records form (issue #1747): the baseline
            # stands as its decision records; the JSON is
            # their fold and need not stand in the tree.
            name = rel.rsplit("/", 1)[-1]
            if name.endswith(".json"):
                name = name[: -len(".json")]
            folder = tree_path(root, f"{BASELINE_RECORDS_REL}/{name}")
            return {
                "state": "records",
                "source": tree_rel(root, f"{BASELINE_RECORDS_REL}/{name}"),
                "records": len(list(folder.glob("*.json"))),
            }
        return {"state": "absent", "source": rel}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"state": "unreadable", "source": rel, "problem": str(exc)}
    if not isinstance(data, list):
        return {
            "state": "unreadable",
            "source": rel,
            "problem": "the baseline is not a list of entries",
        }
    return {"state": "read", "source": rel, "banked": len(data)}


def _prove_section(root: Path) -> dict:
    section: dict = {"state": "default", "problems": []}
    ruleset_path = tree_path(root, RULESET_REL)
    if ruleset_path.is_file():
        try:
            text = ruleset_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            section["problems"].append(
                f"{RULESET_REL} cannot be read as UTF-8 text ({exc})"
            )
            text = ""
        scan = (
            _subset_scan_problem(text, "prove-rules", lambda line: line[:80])
            if text
            else ""
        )
        if scan:
            section["problems"].append(
                f"the ruleset is not readable: {scan}"
            )
        elif text:
            data = parse_routes(text)
            raw_checks = data.get("checks")
            if raw_checks is not None and not isinstance(raw_checks, dict):
                section["problems"].append(
                    f"{RULESET_REL}: checks must be a mapping of "
                    "check name to its entry"
                )
            else:
                checks = []
                docs_size: dict = {}
                for name, spec in (raw_checks or {}).items():
                    spec = spec if isinstance(spec, dict) else {}
                    entry = {
                        "name": str(name),
                        "enabled": str(spec.get("enabled", "true"))
                        .strip()
                        .lower()
                        != "false",
                        "classes": list(spec.get("classes") or []),
                    }
                    checks.append(entry)
                    if name == "docs-size":
                        if spec.get("limit") is not None:
                            docs_size["limit"] = int(str(spec["limit"]))
                        tiers = spec.get("tiers")
                        if isinstance(tiers, dict):
                            docs_size["tiers"] = {
                                str(tier): int(str(body.get("limit")))
                                for tier, body in tiers.items()
                                if isinstance(body, dict)
                                and body.get("limit") is not None
                            }
                section["ruleset"] = {
                    "source": RULESET_REL,
                    "checks": checks,
                    "count": len(checks),
                    "docs_size": docs_size,
                }
                section["state"] = "read"
    baselines = {
        "file_cap": _baseline_fact(root, FILE_CAP_BASELINE_REL),
        "docs_size": _baseline_fact(root, DOCS_BASELINE_REL),
    }
    baselines["file_cap"]["cap_bytes"] = FILE_CAP_BYTES
    section["baselines"] = baselines
    for fact in baselines.values():
        if fact["state"] == "unreadable":
            section["problems"].append(
                f"{fact['source']}: {fact['problem']}"
            )
    cases_path = tree_path(root, CASES_REL)
    if cases_path.is_file():
        try:
            data = parse_routes(cases_path.read_text(encoding="utf-8"))
            raw_cases = data.get("cases")
            count = (
                len(raw_cases)
                if isinstance(raw_cases, (dict, list))
                else 0
            )
            section["cases"] = {"source": CASES_REL, "count": count}
        except (OSError, UnicodeDecodeError) as exc:
            section["problems"].append(
                f"{CASES_REL} cannot be read as UTF-8 text ({exc})"
            )
    if section["problems"]:
        section["state"] = "unreadable"
    return section


# ---------------------------------------------------------------------------
# the bundle.
# ---------------------------------------------------------------------------


def build_bundle(
    root: Path,
    config_arg: str = "",
    requester: str = "default",
    moment: datetime | None = None,
    paths: tuple[str, ...] = (),
    surfaces: tuple[str, ...] = (),
) -> dict:
    """The orientation bundle for one tree, derived fresh
    from its declared sources. Each section stands on its
    own: read, undeclared (a named absence), or unreadable
    (its problems named). The bundle's own state is
    ``served`` when at least one section read and none is
    unreadable, ``defective`` when a declared source
    could not be read, and ``empty`` when the tree
    declares none of the orientation sources at all."""
    moment = moment or datetime.now(timezone.utc)
    changelog = _changelog_section(root)
    landing = _landing_section(root, config_arg, requester)
    prove = _prove_section(root)
    rulings = rulings_section(
        root, paths, surfaces, today=moment.date().isoformat()
    )
    prove_facts = (
        prove["state"] == "read"
        or prove["baselines"]["file_cap"]["state"] == "read"
        or prove["baselines"]["docs_size"]["state"] == "read"
        or "cases" in prove
    )
    any_read = (
        changelog["state"] == "read"
        or landing["state"] == "read"
        or prove_facts
        or rulings["state"] == "read"
    )
    any_unreadable = "unreadable" in (
        changelog["state"],
        landing["state"],
        prove["state"],
        rulings["state"],
    )
    if any_unreadable:
        state = "defective"
    elif not any_read:
        state = "empty"
    else:
        state = "served"
    return {
        "tree": str(root),
        "at": _iso(moment),
        "state": state,
        "changelog": changelog,
        "landing": landing,
        "prove": prove,
        "rulings": rulings,
    }


def _changelog_lines(section: dict) -> list[str]:
    if section["state"] == "undeclared":
        return [
            "changelog: no CHANGELOG.md and no changelog/ "
            "stand in this tree — no version line is served, "
            "and none is invented."
        ]
    if section["state"] == "unreadable":
        lines = ["changelog: the declared sources could not be read:"]
        lines.extend(f"- {p}" for p in section["problems"])
        return lines
    lines = [
        f"version: the current line is {section['current']} "
        f"(base from {section['current_source']})",
        f"changelog: mode {section['mode']} (declared by "
        f"{section['mode_source']}); {section['pending_count']} "
        f"entr{'y' if section['pending_count'] == 1 else 'ies'} "
        f"pending in {UNRELEASED_REL}/",
    ]
    if section["derived"] is not None:
        if section["mode"] == "pooled":
            lines.append(
                f"the pool derives {section['derived']} — name "
                f"the next entry {section['derived']}-<slug>.md "
                f"in {UNRELEASED_REL}/, carrying the label every "
                "pending entry carries"
            )
        else:
            lines.append(
                f"the pool derives {section['derived']} — the "
                "chain's end, which the next entry renumbers"
            )
    elif section["mode"] == "pooled":
        lines.append(
            "the pool is empty, so no next label is derived: "
            f"the next entry's label is the current line "
            f"{section['current']} raised by its own bump"
        )
    else:
        lines.append(
            f"the chain stands at {section['chain_head']}: a "
            "new entry's label is the chain head raised by "
            "its own bump"
        )
    lines.append(f"  {section['scope']}")
    return lines


def _landing_lines(section: dict) -> list[str]:
    if section["state"] == "undeclared":
        return [
            "landing: no landing declaration stands in this "
            "tree — no landing: path in design/status.yaml, "
            f"and no {LANDING_REL}; no check set is served, "
            "and none is invented."
        ]
    if section["state"] == "unreadable":
        lines = [
            f"landing: the declaration at {section['config']} "
            "could not be read:"
        ]
        lines.extend(f"- {p}" for p in section["problems"])
        return lines
    lines = [
        f"landing: {section['count']} declared check(s) "
        f"({section['config']}), in declaration order — "
        "`gameright status landing-check` runs them:"
    ]
    lines.extend(
        f"- {check['name']}: {check['run']}"
        for check in section["checks"]
    )
    return lines


def _prove_lines(section: dict) -> list[str]:
    if section["state"] == "unreadable":
        lines = ["prove: a declared prove source could not be read:"]
        lines.extend(f"- {p}" for p in section["problems"])
        return lines
    lines: list[str] = []
    if section["state"] == "read":
        ruleset = section["ruleset"]
        lines.append(
            f"prove: the tree's ruleset stands at "
            f"{ruleset['source']} — {ruleset['count']} check(s) "
            "declared:"
        )
        for check in ruleset["checks"]:
            state = "enabled" if check["enabled"] else "DISABLED"
            classes = (
                f" (failures carry: {', '.join(check['classes'])})"
                if check["classes"]
                else ""
            )
            lines.append(f"- {check['name']}: {state}{classes}")
        docs_size = ruleset["docs_size"]
        if docs_size:
            parts = []
            if "limit" in docs_size:
                parts.append(f"limit {docs_size['limit']} bytes")
            for tier, limit in docs_size.get("tiers", {}).items():
                parts.append(f"tier {tier} {limit}")
            lines.append(f"  docs-size: {'; '.join(parts)}")
    else:
        lines.append(
            f"prove: no ruleset stands at {RULESET_REL} — the "
            "built-in default ruleset in gameright-prove "
            "stands; the bundle names its home rather than "
            "copying an enumeration that could drift from it."
        )
    baselines = section["baselines"]
    file_cap = baselines["file_cap"]
    if file_cap["state"] == "read":
        lines.append(
            f"  file-cap: cap {file_cap['cap_bytes']} bytes, "
            f"{file_cap['banked']} banked entries "
            f"({file_cap['source']})"
        )
    docs = baselines["docs_size"]
    if docs["state"] == "read":
        lines.append(
            f"  docs-size: {docs['banked']} banked entries "
            f"({docs['source']})"
        )
    if "cases" in section:
        lines.append(
            f"  prove cases: {section['cases']['count']} "
            f"declared ({section['cases']['source']})"
        )
    return lines


def _rulings_lines(section: dict) -> list[str]:
    if section["state"] == "undeclared":
        return [
            "rulings: no design/rulings.jsonl stands in this "
            "tree — no decision record is served, and none "
            "is invented."
        ]
    if section["state"] == "unreadable":
        lines = ["rulings: the declared record could not be read:"]
        lines.extend(f"- {p}" for p in section["problems"])
        return lines
    counts = section["counts"]
    query = section["query"]
    if query["paths"] or query["surfaces"]:
        scope = ", ".join(query["paths"] + query["surfaces"])
        head = (
            f"rulings: {len(section['governing'])} standing "
            f"ruling(s) govern {scope} "
            f"({section['source']}), ranked most specific "
            "first, newest within a tie:"
        )
    else:
        head = (
            f"rulings: {len(section['governing'])} standing "
            f"ruling(s) govern this tree "
            f"({section['source']}), ranked most specific "
            "first, newest within a tie:"
        )
    lines = [head]
    by_id = {r["id"]: r for r in section["governing"]}
    lines.extend(ruling_line(by_id[i]) for i in section["served"])
    if section["overflow"]:
        lines.append(
            f"  {len(section['overflow'])} more standing "
            f"ruling(s) stand beyond the briefing budget of "
            f"{section['budget_bytes']} bytes, named, never "
            f"silently cut: {', '.join(section['overflow'])} — "
            "narrow the point of work with --path / --surface "
            "to bring them into the briefing."
        )
    standing_elsewhere = counts["standing"] - len(section["governing"])
    if standing_elsewhere > 0:
        lines.append(
            f"  {standing_elsewhere} standing ruling(s) govern "
            "other paths and surfaces, not this point of work."
        )
    if counts["proposed"]:
        lines.append(
            f"  {counts['proposed']} proposed ruling(s) govern "
            "nothing until they are stood."
        )
    if counts["retired"] or counts["superseded"]:
        lines.append(
            f"  the record also carries {counts['retired']} "
            f"retired and {counts['superseded']} superseded "
            "ruling(s); they govern nothing, and their why "
            "and chains stand in the record."
        )
    for due in section["review_due"]:
        lines.append(
            f"  review due: [{due['id']}] — {due['reason']}."
        )
    if section["movement"] == "unavailable" and any(
        r["paths"] for r in section["governing"]
    ):
        lines.append(
            "  the movement read behind review stands "
            "unavailable (no git history could be read), so "
            "no ruling is cleared of review by movement — "
            "the absence is named, not read as stillness."
        )
    return lines


def bundle_lines(bundle: dict) -> list[str]:
    lines = [
        f"orientation bundle for {bundle['tree']} "
        f"(derived at {bundle['at']})"
    ]
    lines.extend(_changelog_lines(bundle["changelog"]))
    lines.extend(_landing_lines(bundle["landing"]))
    lines.extend(_prove_lines(bundle["prove"]))
    lines.extend(_rulings_lines(bundle["rulings"]))
    lines.append(
        "provenance: every fact above was derived fresh at "
        "this run from the tree's declared sources, named "
        "beside each fact; the bundle is served, not "
        "stored — it is written nowhere."
    )
    return lines


# ---------------------------------------------------------------------------
# the handler.
# ---------------------------------------------------------------------------


def orient(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status orient``."""
    args = ctx.args
    root = _root(ctx)
    bundle = build_bundle(
        root,
        config_arg=str(getattr(args, "config", "") or ""),
        requester=str(getattr(args, "requester", "") or "default"),
        paths=tuple(getattr(args, "path", None) or ()),
        surfaces=tuple(getattr(args, "surface", None) or ()),
    )
    changelog = bundle["changelog"]
    landing = bundle["landing"]
    prove = bundle["prove"]
    rulings = bundle["rulings"]
    fields = {
        "state": bundle["state"],
        "version": changelog.get("current", ""),
        "mode": changelog.get("mode", ""),
        "pending": changelog.get("pending_count", 0),
        "derived": changelog.get("derived") or "",
        "landing_checks": landing.get("count", 0),
        "prove_checks": (
            prove["ruleset"]["count"] if prove["state"] == "read" else 0
        ),
        "rulings": (
            len(rulings["governing"])
            if rulings["state"] == "read"
            else 0
        ),
        "rulings_due": (
            len(rulings["review_due"])
            if rulings["state"] == "read"
            else 0
        ),
    }
    if bundle["state"] == "defective":
        fields["error"] = "declared-source-unreadable"
    if getattr(args, "json", False):
        ctx.out.extend(
            json.dumps(bundle, indent=2).splitlines()
        )
        if bundle["state"] == "empty":
            fields["error"] = "no-orientation-sources"
    elif bundle["state"] == "empty":
        ctx.out.extend(
            [
                "orientation refused — this tree declares "
                "none of the orientation sources: no "
                "CHANGELOG.md or changelog/, no landing "
                f"declaration, no prove records under "
                "design/, and no rulings record at "
                "design/rulings.jsonl. The bundle serves "
                "no verdict over an empty universe; there "
                "is nothing here to orient by."
            ]
        )
        return "FAIL", {**fields, "error": "no-orientation-sources"}
    else:
        ctx.out.extend(bundle_lines(bundle))
    status = "PASS" if bundle["state"] == "served" else "FAIL"
    if bundle["state"] == "defective":
        fields["error"] = "declared-source-unreadable"
    return status, fields
