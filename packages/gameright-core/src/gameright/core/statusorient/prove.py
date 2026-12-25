from __future__ import annotations
import json
from pathlib import Path
from ..cisetup import BASELINE_RECORDS_REL, baseline_records_stand
from ..found import FILE_CAP_BYTES, _root, _subset_scan_problem, parse_routes
from ..statuslanding import LANDING_REL, parse_declaration
from ..statuspacket import _iso, load_config, resolve_watch
from ..statusreport import _resolve
from ..doclayout import tree_path, tree_rel


RULESET_REL = "design/prove_rules.yaml"


FILE_CAP_BASELINE_REL = "design/file-cap-baseline.json"


DOCS_BASELINE_REL = "design/docs-baseline.json"


CASES_REL = "design/prove_cases.yaml"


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
