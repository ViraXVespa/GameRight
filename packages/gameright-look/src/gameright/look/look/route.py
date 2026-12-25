from __future__ import annotations
from gameright.core.protocolsrc import configured_owner
from pathlib import Path
from gameright.core.found import (
    Found,
    _clip,
    _git,
    _missing_root,
    _rel,
    _root,
    _routes_data,
    _walk,
    code_roots,
    git_stand_down,
    read_routes,
    routes_jobs,
)
from gameright.core.doclayout import tree_path
from .emit import _emit


def _doc_digest(root: Path, rel_path: str, headings: bool) -> list[str]:
    """One doc's Status / Read when lines, and (optionally) its headings."""
    target = root / rel_path
    if not target.is_file():
        return [f"{rel_path}\t(missing)"]
    out = [rel_path]
    sections = 0
    read_when = ""
    in_fence = False
    for number, line in enumerate(
        target.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1
    ):
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("##"):
            sections += 1
        if headings and (line.startswith("#") or line.startswith(("Status:", "Read when:"))):
            out.append(f"  L{number}\t{_clip(line.strip(), 110)}")
        elif not headings and line.startswith("Read when:"):
            read_when = _clip(line.strip(), 110)
    if not headings:
        out = [f"{rel_path}\t{read_when or 'Read when: (none)'}\t{sections} sections"]
    return out


def route_card(
    root: Path,
    *,
    door: str | None = None,
    job: str | None = None,
    digest: bool = False,
    gates: bool = False,
) -> Found:
    """Print one door or job card from design/routes.yaml."""
    routes_path = tree_path(root, 'design') / "routes.yaml"
    if not root.is_dir():
        return _missing_root(root, "a route card")
    if not routes_path.exists():
        return Found(
            lines=[
                f"No routes file at design/routes.yaml under {root}.",
                "Route cards need a tree that carries design/routes.yaml "
                "(the game repos do; this tools repo does not).",
            ],
            fields={"found": 0},
        )
    if not routes_path.is_file():
        return Found(
            lines=[
                "design/routes.yaml is a directory, not a file: no routes were read.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
    data, problem = read_routes(routes_path)
    if problem:
        return Found(
            lines=[
                f"{problem}.",
                "Route cards read the routes mapping; fix the file so it "
                "parses as routes before asking for a card.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    smokes = data.get("smokes") if isinstance(data.get("smokes"), dict) else {}
    flows = data.get("shot_flows") if isinstance(data.get("shot_flows"), dict) else {}

    def gate_lines() -> list[str]:
        gate_map = data.get("gates") if isinstance(data.get("gates"), dict) else {}
        parts = []
        for name, spec in gate_map.items():
            if isinstance(spec, dict):
                stem = str(spec.get("file") or "").removeprefix("design/").removesuffix(".md")
                parts.append(f"{stem}={spec.get('when') or ''}" if gates else stem)
        if not parts:
            return []
        if gates:
            return ["gates\tdesign/<name>.md, open only when its when matches: " + " ".join(parts)]
        return [
            f"gates\t{len(parts)} gate docs, open one only when its trigger applies; "
            "--gates lists names and triggers"
        ]

    if job:
        door_name, _, job_name = job.partition(".")
        spec = doors.get(door_name) if isinstance(doors.get(door_name), dict) else None
        jobs, jobs_problem = routes_jobs(spec)
        if jobs_problem:
            return Found(
                lines=[
                    f'routes.yaml door "{door_name}": {jobs_problem}.',
                    "Job cards read the jobs mapping; write jobs as name: doc pairs.",
                ],
                status="FAIL",
                fields={"found": 0},
            )
        if not job_name or job_name not in jobs:
            owner = configured_owner(root)
            return Found(
                lines=[
                    f'error: unknown job "{job}" in routes.yaml.',
                    f"No job card = a new or undocumented area: plan it and ask {owner}, never guess.",
                ],
                status="FAIL",
                fields={"found": 0},
            )
        if digest:
            return Found(
                lines=_doc_digest(root, str(jobs[job_name]), headings=True),
                status="PASS",
                fields={"found": 1, "job": job},
            )
        lines = [
            f"door\t{door_name}\t{spec.get('file') or ''}",
            f"job\t{job}\t{jobs[job_name]}",
        ]
        lines.extend(gate_lines())
        smoke_key = job if job in smokes else door_name
        lines.append(f"smokes\t{smokes.get(smoke_key, 'none')}")
        lines.append(f"flows\t{flows.get(job) or flows.get(door_name) or 'none'}")
        lines.append(f"read\t{jobs[job_name]} now (this job's doc)")
        siblings = [j for j in jobs if j != job_name]
        if siblings:
            lines.append(
                "also\tsibling jobs only if the task names them: "
                + ", ".join(f"{door_name}.{s}" for s in siblings)
            )
        return Found(lines=lines, status="PASS", fields={"found": 1, "job": job})

    if not door:
        lines = ["# doors in design/routes.yaml"]
        for name, spec in sorted(doors.items()):
            when = spec.get("read_when", "") if isinstance(spec, dict) else ""
            lines.append(f"door\t{name}\t{when}")
        lines.append("next\tpass --door NAME for a door card, or --job door.job for a job card")
        return Found(lines=lines, fields={"doors": len(doors)})

    spec = doors.get(door)
    if not isinstance(spec, dict):
        owner = configured_owner(root)
        return Found(
            lines=[
                f'error: unknown door "{door}" in routes.yaml.',
                f"No door = a new or undocumented system: plan it and ask {owner}, never guess.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
    jobs, jobs_problem = routes_jobs(spec)
    if jobs_problem:
        return Found(
            lines=[
                f'routes.yaml door "{door}": {jobs_problem}.',
                "Job cards read the jobs mapping; write jobs as name: doc pairs.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
    if digest:
        lines = _doc_digest(root, str(spec.get("file") or ""), headings=False)
        for job_path in jobs.values():
            lines.extend(_doc_digest(root, str(job_path), headings=False))
        return Found(lines=lines, status="PASS", fields={"found": 1, "door": door})
    lines = [
        f"door\t{door}\t{spec.get('file') or ''}",
        f"read_when\t{spec.get('read_when') or ''}",
    ]
    if jobs:
        for job_name, job_path in jobs.items():
            lines.append(f"job\t{door}.{job_name}\t{job_path}")
    else:
        lines.append("job\t(none)")
    lines.extend(gate_lines())
    lines.append(f"smokes\t{smokes.get(door, 'none')}")
    lines.append(f"flows\t{flows.get(door) or 'none'}")
    if len(jobs) >= 2:
        lines.append(
            f"read\tsurvey of several jobs: `gameright look route --digest --door {door}` "
            "(one line per doc); open a job doc only once its unit is chosen"
        )
    else:
        lines.append("read\topen the one job doc whose read_when matches the task; not its siblings")
    return Found(lines=lines, status="PASS", fields={"found": 1, "door": door})


def route(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        route_card(
            _root(ctx),
            door=getattr(ctx.args, "door", None),
            job=getattr(ctx.args, "job", None),
            digest=bool(getattr(ctx.args, "digest", False)),
            gates=bool(getattr(ctx.args, "gates", False)),
        ),
    )
