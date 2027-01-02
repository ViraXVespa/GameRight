from __future__ import annotations
import time
from pathlib import Path
from gameright.core.found import Found
from .common import _emit
from .relay import _relay_dsn


def _pool_connect(ctx):
    """Open the worktree pool's acting connection, in
    populate's DSN form (a deployment declaring the
    domain layer first, then --dsn, then the domain
    DSN's environment variable; the value is never
    printed), or the plain-words refusal the command
    answers with: (connection, None) or (None, Found)."""
    from ..domaininit import names_domain_database
    from ..setup import DSN_ENV

    dsn = _relay_dsn(ctx)
    if not dsn or not names_domain_database(dsn):
        return None, Found(
            lines=["the worktree pool stands on the domain "
                   "layer's PostgreSQL: name its DSN (--dsn, a "
                   "deployment declaring the domain layer, or the "
                   f"{DSN_ENV} environment variable)"],
            status="FAIL", fields={"ok": False})
    try:
        import psycopg
    except ImportError:
        return None, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False})
    return psycopg.connect(dsn), None


def worktrees_cmd(ctx) -> tuple[str, dict]:
    """The worktree assignment pool (issues #1731,
    #1958): one act of the pool's fill — prepare,
    release, cycle — one of the phase choreography's
    worker acts (issue #2361: enter, advance, exit,
    moving a taken row's ready / in_use / job_phase
    flags through the write side; exit also stating
    the next phase's role where it runs under another,
    slice 3), its course-completion act (measure: the
    finishing worker states its course's token cost,
    standing on the routing measure's record, slice 6),
    its comparison read (measures: the routing
    measure read by routing, slice 6), or its
    standing state read off the
    domain layer's worktree_queue. The cycle also
    carries the merge-beneath turn (slice 5): a main
    merge beneath a flagged job is pulled in the act,
    its outcome named on the cycle's line. The fill acts run
    the git substrate and write what stands through
    the write side's bridge; the assignment itself is
    the draw's act (domainassign), not this command's.
    The list reads rows and touches nothing."""
    from dataclasses import replace as _replace

    from ..domainpool import DomainPool, read_routing_measures
    from ..worktreepool import PoolRefusal, load_config

    args = ctx.args
    action = getattr(args, "action", None) or "list"
    db, refusal = _pool_connect(ctx)
    if refusal is not None:
        return _emit(ctx, refusal)
    assert db is not None
    try:
        workspace = getattr(args, "workspace", None) \
            or str(Path.home() / "workspace")
        config = load_config(getattr(args, "config", None),
                             workspace)
        repo = getattr(args, "repo", None) or ""
        if repo and (getattr(args, "size", None)
                     or getattr(args, "seats", None)):
            key = config.resolve(repo)
            pool_repo = config.repo(key)
            config.repos[key] = _replace(
                pool_repo,
                size=int(getattr(args, "size", None)
                         or pool_repo.size),
                seats=int(getattr(args, "seats", None)
                          or pool_repo.seats),
            )
        pool = DomainPool(config, db)
        now = time.time()
        if action == "list":
            repos = [repo] if repo else sorted(config.repos)
            lines = []
            total_free = 0
            total_held = 0
            for name in repos:
                for row in pool.state(name):
                    if row["state"] == "taken":
                        total_held += 1
                        lines.append(
                            f"{row['repo']} {row['path']} — "
                            f"taken by {row['worker'] or 'a Job'}"
                            f" (job {row['job_id']}) — "
                            f"phase {row['job_phase']}, "
                            f"{'ready' if row['ready'] else 'awaiting prep'}, "
                            f"{'in use' if row['in_use'] else 'no worker in the tree'}"
                            f"{' — role ' + row['role'] if row['role'] else ''}"
                            f"{' — routing ' + row['routing'] if row['routing'] else ''}"
                            f"{' — merge-beneath' if row['merge_beneath'] else ''}"
                            f"{' — a main merge conflict stands: ' + row['beneath_conflict'] if row['beneath_conflict'] else ''}")
                    else:
                        total_free += 1
                        lines.append(
                            f"{row['repo']} {row['path']} — "
                            f"prepped, standing free")
            if not lines:
                lines = ["the pool's queue stands empty"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={
                    "trees": total_free + total_held,
                    "free": total_free,
                    "held": total_held,
                }))
        if action in ("enter", "advance", "exit"):
            from ..domainwrite import DomainWriter

            course = getattr(args, "course", None) or ""
            if not course:
                return _emit(ctx, Found(
                    lines=[f"the {action} act names its course "
                           f"(--course, the taken row's name)"],
                    status="FAIL", fields={"ok": False}))
            writer = DomainWriter(db)
            act = {
                "enter": writer.worktree_phase_entered,
                "advance": writer.worktree_phase_advanced,
                "exit": writer.worktree_phase_exited,
            }[action]
            next_role = getattr(args, "role", None) or ""
            if action == "exit":
                writes = writer.worktree_phase_exited(
                    course, next_role=next_role)
            else:
                writes = act(course)
            stood = {
                "worktree.phase_entered":
                    f"entered {course}: a worker stands "
                    f"in the tree",
                "worktree.phase_advanced":
                    f"advanced {course}: the job's phase "
                    f"stands incremented",
                "worktree.phase_exited":
                    f"exited {course}: the phase boundary "
                    f"stands — in_use and ready cleared, "
                    f"the phase incremented, the queue's "
                    f"prep woken"
                    f"{f' — the next phase runs under the role {next_role}, declared on the row' if next_role else ''}",
            }.get(writes[0] if writes else "")
            if stood is not None:
                return _emit(ctx, Found(
                    lines=[stood], status="PASS",
                    fields={"writes": writes, "course": course}))
            miss = {
                "worktree.phase_no_take":
                    f"no taken row stands under the course "
                    f"{course}: the act names a course the "
                    f"dispatch bound",
                "worktree.phase_not_ready":
                    f"{course}'s tree does not stand ready: "
                    f"no worker enters before the queue's "
                    f"prep stands it ready",
                "worktree.phase_in_use":
                    f"a worker already stands in "
                    f"{course}'s tree",
                "worktree.phase_not_in_use":
                    f"no worker stands in {course}'s tree: "
                    f"the {action} act is a standing "
                    f"worker's own movement",
            }.get(writes[0] if writes else "",
                  f"the {action} act did not stand for "
                  f"{course}")
            return _emit(ctx, Found(
                lines=[miss], status="FAIL",
                fields={"ok": False, "writes": writes}))
        if action == "measures":
            measures = read_routing_measures(db, repo)
            lines = []
            for m in measures:
                grain = (
                    f"{m['routing']}" if m["unit"] is None
                    else f"{m['routing']} / {m['unit']}")
                if m["token_rows"]:
                    head = (
                        f"{grain}: {m['jobs']} completed "
                        f"job(s), {m['token_cost']} tokens, "
                        f"{m['cost_per_job']:g} per completed "
                        f"job")
                else:
                    head = (
                        f"{grain}: {m['jobs']} completed "
                        f"job(s), no total stated")
                kinds = []
                for label, total_key, rows_key in (
                        ("cached input", "cached_input_tokens",
                         "cached_input_rows"),
                        ("input", "input_tokens", "input_rows"),
                        ("output", "output_tokens",
                         "output_rows"),
                        ("reasoning", "reasoning_tokens",
                         "reasoning_rows")):
                    if m[rows_key]:
                        kinds.append(
                            f"{label} {m[total_key]}"
                            f" (over {m[rows_key]} row(s))")
                if kinds:
                    head += "; " + "; ".join(kinds)
                lines.append(head)
            lines = lines or [
                "no routing measure stands on the record"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"measures": measures}))
        if action == "measure":
            from ..domainwrite import DomainWriter

            course = getattr(args, "course", None) or ""
            if not course:
                return _emit(ctx, Found(
                    lines=["the measure act names its course "
                           "(--course, the taken row's name)"],
                    status="FAIL", fields={"ok": False}))
            cost = getattr(args, "cost", None)
            kinds = {}
            for arg_name, key in (
                    ("cached_input", "cached_input"),
                    ("input", "input"),
                    ("output", "output"),
                    ("reasoning", "reasoning")):
                value = getattr(args, arg_name, None)
                if value is not None:
                    kinds[key] = int(value)
            unit = getattr(args, "unit", None) or None
            figures = [
                v for v in [cost, *kinds.values()]
                if v is not None]
            if not figures:
                return _emit(ctx, Found(
                    lines=["the measure act states a figure "
                           "(--cost, the course's token total, "
                           "or one of the kind figures "
                           "--cached-input / --input / "
                           "--output / --reasoning, each as "
                           "its surface reports it)"],
                    status="FAIL", fields={"ok": False}))
            if any(int(v) < 0 for v in figures):
                return _emit(ctx, Found(
                    lines=[f"a course's token figures are "
                           f"non-negative counts; this one "
                           f"states {figures}"],
                    status="FAIL", fields={"ok": False}))
            if unit is not None and unit not in (
                    "D", "U", "C", "T", "A", "P", "E", "R",
                    "I", "G"):
                return _emit(ctx, Found(
                    lines=[f"the unit the measure names "
                           f"({unit}) is not one of the ten "
                           f"letters (DUCTAPE RIG)"],
                    status="FAIL", fields={"ok": False}))
            writer = DomainWriter(db)
            writes = writer.worktree_routing_measured(
                course,
                int(cost) if cost is not None else None,
                kinds=kinds or None, unit=unit)
            if writes == ["worktree.routing_measured"]:
                stated = []
                if cost is not None:
                    stated.append(f"{cost} tokens in total")
                for key in ("cached_input", "input",
                            "output", "reasoning"):
                    if key in kinds:
                        stated.append(
                            f"{key.replace('_', ' ')} "
                            f"{kinds[key]}")
                grain = (
                    f" at {unit}'s grain"
                    if unit is not None else "")
                return _emit(ctx, Found(
                    lines=[f"measured {course}{grain}: "
                           f"{', '.join(stated)} stand on "
                           f"the routing measure's record"],
                    status="PASS",
                    fields={"writes": writes, "course": course,
                            "cost": (int(cost)
                                     if cost is not None
                                     else None),
                            "kinds": kinds, "unit": unit}))
            miss = {
                "worktree.routing_no_take":
                    f"no taken row stands under the course "
                    f"{course}: the act names a course the "
                    f"dispatch bound",
                "worktree.routing_undeclared":
                    f"{course} runs under no declared "
                    f"routing: the measure is by routing, "
                    f"and an unrouted course accumulates "
                    f"none",
                "worktree.routing_measure_standing":
                    f"a measure already stands for "
                    f"{course} at the stated grain: one "
                    f"course completes once at each grain, "
                    f"and its measure is that completion's",
                "worktree.routing_bad_cost":
                    f"a course's token figures are "
                    f"non-negative counts; this one states "
                    f"{figures}",
                "worktree.routing_bad_unit":
                    f"the unit the measure names ({unit}) "
                    f"is not one of the ten letters",
                "worktree.routing_no_measure":
                    f"the measure act states no figure: a "
                    f"total or one of the kinds must stand",
            }.get(writes[0] if writes else "",
                  f"the measure act did not stand for "
                  f"{course}")
            return _emit(ctx, Found(
                lines=[miss], status="FAIL",
                fields={"ok": False, "writes": writes}))
        if not repo:
            return _emit(ctx, Found(
                lines=[f"the {action} act names its repo "
                       f"(--repo, the domain's full name)"],
                status="FAIL", fields={"ok": False}))
        if action == "prepare":
            acts = pool.prepare(repo, now)
            lines = [
                f"{a['action']}: {a['path']}" for a in acts
            ] or [f"{repo}'s slots already stand at "
                  f"their configured arrangement"]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={"acts": acts}))
        if action == "release":
            result = pool.release(
                repo, now,
                worker=getattr(args, "worker", None) or "",
                path=getattr(args, "path", None) or "",
            )
            return _emit(ctx, Found(
                lines=[
                    f"released {result['path']} — reset, "
                    f"verified, standing prepared",
                ],
                status="PASS", fields=result))
        if action == "cycle":
            result = pool.cycle(repo, now)
            lines = [
                f"reaped {len(result['reaped'])} finished "
                f"take(s); prepared "
                f"{len(result['prepared'])} tree(s); "
                f"main-pulled "
                f"{len(result['main_pulled'])} item(s); "
                f"merge-conflict "
                f"{len(result['merge_conflict'])} item(s); "
                f"merge-deferred "
                f"{len(result['merge_deferred'])} item(s); "
                f"phase-prepped "
                f"{len(result['phase_prepped'])} item(s); "
                f"cut-refused "
                f"{len(result['cut_refused'])} item(s); "
                f"session-refused "
                f"{len(result['session_refused'])} item(s); "
                f"routing-refused "
                f"{len(result['routing_refused'])} item(s); "
                f"{len(result['standing'])} standing",
            ]
            lines += [
                f"refused: {r['path']} — {r['refusal']}"
                for r in result["refused"]
            ]
            lines += [
                f"merge conflict: {r['path']} — main at "
                f"{r['head']} conflicts on "
                f"{', '.join(r['files'])}"
                for r in result["merge_conflict"]
            ]
            lines += [
                f"merge deferred: {r['path']} — "
                f"{r['refusal']}"
                for r in result["merge_deferred"]
            ]
            lines += [
                f"cut refused: {r['path']} — {r['refusal']}"
                for r in result["cut_refused"]
            ]
            lines += [
                f"session refused: {r['path']} — "
                f"{r['refusal']}"
                for r in result["session_refused"]
            ]
            lines += [
                f"routing refused: {r['path']} — "
                f"{r['refusal']}"
                for r in result["routing_refused"]
            ]
            return _emit(ctx, Found(
                lines=lines, status="PASS",
                fields={
                    "reaped": len(result["reaped"]),
                    "prepared": len(result["prepared"]),
                    "main_pulled": len(result["main_pulled"]),
                    "merge_conflict":
                        len(result["merge_conflict"]),
                    "merge_deferred":
                        len(result["merge_deferred"]),
                    "phase_prepped": len(result["phase_prepped"]),
                    "cut_refused": len(result["cut_refused"]),
                    "session_refused":
                        len(result["session_refused"]),
                    "routing_refused":
                        len(result["routing_refused"]),
                    "refused": len(result["refused"]),
                    "standing": len(result["standing"]),
                }))
        return _emit(ctx, Found(
            lines=[
                f"no pool act is named {action!r}: the acts "
                f"are prepare, release, cycle, list, the "
                f"phase acts enter, advance, exit, the "
                f"completion act measure, and the read "
                f"measures — "
                f"the assignment itself is the draw's act "
                f"(domainassign), not the pool's",
            ],
            status="FAIL", fields={"ok": False}))
    except PoolRefusal as refusal:
        return _emit(ctx, Found(
            lines=[str(refusal)], status="FAIL",
            fields={"ok": False}))
    finally:
        db.close()
