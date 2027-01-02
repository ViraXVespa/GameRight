from __future__ import annotations
import re
import time
from gameright.core.found import Found
from ..doorresolve import resolve_stated_door
from ..envelope import (
    FLAG_CLEARANCES,
    FLAG_SPECIES,
    LINE_WORD_LIMIT,
    OWNER_WORD_GIVEN,
    PHASES,
    assignment_refusal,
    door_refusal,
    line_word_count,
)
from ..sources import WorkerRecord


_ACTS = ("started", "finished", "flag-stopped", "flag-cleared")

#: The course form a worker id carries (GR #2790):
#: a desk prefix, then the course — the card's number
#: opening a slugged name (``gr-2790-worktree-queue-feed``
#: carries the course ``2790-worktree-queue-feed``, the
#: standing convention the queue's taken rows record).
#: An id carrying no such form — a desk's standing
#: workers, the runtime's own ids — derives nothing.
_COURSE_FORM = re.compile(r"^[A-Za-z]+-(\d+(?:-[a-z0-9]+)+)$")


def _course_from_worker(worker_id: str) -> str:
    """The course a started emission's worker id
    carries, where it carries one (GR #2790): the
    design's claim form — the claim flags the need —
    read off the claim the desk already makes, so the
    dispatch take fires on the standing dispatch form
    and no dispatcher restates the course beside it.
    An explicit course always wins; this derivation
    stands only where none is named."""
    match = _COURSE_FORM.match(worker_id or "")
    return match.group(1) if match else ""


def run_emit(args) -> Found:
    kind = str(getattr(args, "kind", "") or "")
    if kind not in _ACTS:
        return Found(
            lines=[f"name the act: started, finished, flag-stopped "
                   f"or flag-cleared (got {kind!r})"],
            status="FAIL", fields={"ok": False})
    worker_id = str(getattr(args, "worker", "") or "")
    if not worker_id:
        return Found(
            lines=["name the worker (--worker ID)"],
            status="FAIL", fields={"ok": False})
    line = str(getattr(args, "line", "") or "")
    if not line.strip():
        return Found(
            lines=["refused: this emission carries no viewer line — a wrapper "
                   "emission without its line is incomplete (#951). Write the "
                   "line in plain words (at most "
                   f"{LINE_WORD_LIMIT}) and emit again."],
            status="FAIL", fields={"ok": False, "reason": "no viewer line"})
    phase = str(getattr(args, "phase", "") or "")
    if phase and phase not in PHASES:
        return Found(
            lines=[f"refused: a worker's phase is one of "
                   f"{', '.join(PHASES)}; this one names {phase!r}. State "
                   "the step the work stands in, or state none."],
            status="FAIL", fields={"ok": False, "reason": "phase not stated", "phase": phase})
    assignment = str(getattr(args, "assignment", "") or "")
    if assignment:
        refusal = assignment_refusal(assignment)
        if refusal:
            return Found(
                lines=[f"refused: {refusal}."],
                status="FAIL", fields={"ok": False, "reason": "assignment refused", "assignment": assignment})
    assignment_routing = str(
        getattr(args, "assignment_routing", "") or "")
    door = str(getattr(args, "door", "") or "")
    door_note = ""
    if door:
        refusal = door_refusal(door)
        if refusal:
            return Found(
                lines=[f"refused: {refusal}."],
                status="FAIL", fields={"ok": False, "reason": "door refused", "door": door})
        stated = door
        door, refusal, door_note = resolve_stated_door(
            stated, str(getattr(args, "root", "") or ""))
        if refusal:
            return Found(
                lines=[f"refused: {refusal}."],
                status="FAIL", fields={"ok": False, "reason": "door unresolved", "door": stated})
    words = line_word_count(line)
    if words > LINE_WORD_LIMIT:
        return Found(
            lines=[f"refused: a viewer line is at most {LINE_WORD_LIMIT} words; "
                   f"this one carries {words}. Shorten it in your own words — "
                   "the line is never trimmed for you."],
            status="FAIL", fields={"ok": False, "reason": "line over limit", "words": words})

    flag: dict = {}
    if kind == "flag-stopped":
        species = str(getattr(args, "species", "") or "")
        if species not in FLAG_SPECIES:
            return Found(
                lines=[f"refused: a flag stop states the flag's species — "
                       f"one of {', '.join(FLAG_SPECIES)}; this one names "
                       f"{species!r}. The species is the whole of what the "
                       "record states about the flag — never its text."],
                status="FAIL", fields={"ok": False, "reason": "species not stated", "species": species})
        act_blocked = str(getattr(args, "act_blocked", "") or "")
        if not act_blocked.strip():
            return Found(
                lines=["refused: a flag stop names the act the flag blocked "
                       "(--act-blocked), in plain words — the read, the push, "
                       "the install it stopped. A stop that does not say "
                       "what it stopped is the silence this act exists to end."],
                status="FAIL", fields={"ok": False, "reason": "act not stated"})
        tree = str(getattr(args, "tree", "") or "")
        if not tree.strip():
            return Found(
                lines=["refused: a flag stop names the tree the seat stood "
                       "in (--tree) — a stop with no tree cannot be found "
                       "again to be cleared."],
                status="FAIL", fields={"ok": False, "reason": "tree not stated"})
        flag = {"species": species, "act_blocked": act_blocked, "tree": tree}
    elif kind == "flag-cleared":
        clearance = str(getattr(args, "clearance", "") or "")
        if clearance not in FLAG_CLEARANCES:
            return Found(
                lines=[f"refused: a clearance states its form — one of "
                       f"{', '.join(FLAG_CLEARANCES)}; this one names "
                       f"{clearance!r}. A stop closes only on a clearance "
                       "the record holds."],
                status="FAIL", fields={"ok": False, "reason": "clearance not stated", "clearance": clearance})
        flag = {"clearance": clearance}
        owner_word = str(getattr(args, "owner_word", "") or "")
        if owner_word:
            if owner_word != OWNER_WORD_GIVEN:
                return Found(
                    lines=[f"refused: the record of the owner's word "
                           f"states it only as {OWNER_WORD_GIVEN!r} — "
                           f"that her word was given, the authority the "
                           f"clearance answers to; this one names "
                           f"{owner_word!r}."],
                    status="FAIL", fields={"ok": False, "reason": "owner word not stated", "owner_word": owner_word})
            flag["owner_word"] = owner_word

    if getattr(args, "file", None):
        # The file route stands retired (GR #2820): an
        # emission no longer appends to a deployment's
        # emissions file for a poller to carry — the act
        # publishes through the serve's signed route in
        # the act itself, below. The named file is the
        # retired route's signpost, refused in plain
        # words, and nothing is written to it.
        return Found(
            lines=["refused: the emissions file route stands retired "
                   "(GR #2820) — an emission publishes through the "
                   "serve's signed route in the act itself; name no "
                   "--file. The deployment's emissions file carries "
                   "nothing, and no poller reads it."],
            status="FAIL", fields={"ok": False,
                                   "reason": "file route retired"})

    now = time.time()
    started_at = float(getattr(args, "started_at", 0.0) or now)
    finished_at = None
    if kind == "finished":
        finished_at = float(getattr(args, "finished_at", 0.0) or now)
    worker = WorkerRecord(
        worker_id=worker_id,
        sub_contact=str(getattr(args, "desk", "") or ""),
        issue_ref=str(getattr(args, "issue", "") or ""),
        state="finished" if kind == "finished" else "running",
        started_at=started_at,
        last_heartbeat=started_at,
        finished_at=finished_at,
        line=line,
        label=str(getattr(args, "label", "") or "") if kind == "started" else "",
        phase=phase,
        door=door,
        assignment_steps=assignment if kind == "started" else "",
        assignment_routing=(
            assignment_routing if kind == "started" else ""),
        parent=str(getattr(args, "parent", "") or ""),
        readonly=bool(getattr(args, "readonly", False)) if kind == "started" else False,
        agent_id=str(getattr(args, "agent_id", "") or "") if kind == "started" else "",
        private=bool(getattr(args, "private", False)) if kind == "started" else False,
    )
    record = {"act": kind, "worker": worker.record_dict(),
              "proof_ref": str(getattr(args, "proof", "") or "") if kind == "finished" else ""}
    if kind in ("flag-stopped", "flag-cleared"):
        record["flag"] = flag
        record["at"] = now
    course = str(getattr(args, "course", "") or "")
    derived = False
    if kind == "started" and not course and not worker.readonly:
        # The course the worker id carries (GR #2790):
        # the desk's standing dispatch names the worker
        # and the issue, and the take fires on that
        # claim as it stands. A read-only worker — the
        # Audit form, which takes no tree — derives
        # nothing, as it names no course.
        course = _course_from_worker(worker_id)
        derived = bool(course)
    tree = None
    if kind == "started" and course:
        tree, refusal = _dispatch_tree(args, course, worker_id, now)
        if refusal is not None:
            if derived:
                refusal = (
                    f"the course {course} stands derived "
                    f"from the worker id (GR #2790): "
                    f"{refusal}")
            return Found(
                lines=[refusal], status="FAIL",
                fields={"ok": False,
                        "reason": "dispatch tree refused",
                        "course": course})
    landed, refusal = _publish(args, record, now)
    if refusal is not None:
        return Found(
            lines=[refusal], status="FAIL",
            fields={"ok": False, "reason": "publish refused",
                    "kind": kind, "worker": worker_id})
    lines = [f"emitted {kind}: {worker_id} ({worker.issue_ref}) "
             f"-> {landed['serve']}"]
    if door_note:
        lines.append(door_note)
    lines.append(landed["line"])
    fields = {"ok": True, "kind": kind, "worker": worker_id,
              "serve": landed["serve"], "door": door,
              "writes": landed["writes"]}
    if tree is not None:
        slot = str(tree.get("slot") or "")
        tree_role = str(tree.get("role") or "")
        tree_routing = str(tree.get("routing") or "")
        lines.append(
            f"dispatch tree: {tree['path']} on {tree['branch']} "
            f"({'created' if tree['created'] else 'standing, read back'})"
            f"{' — the pool\'s prepared tree, bound to the course' if tree.get('took') else ''}"
            f"{f' — slot {slot}' if slot else ''}"
            f"{f' — cut to the {tree_role} role' if tree_role else ''}"
            f"{f' — routing {tree_routing} stands on the row' if tree_routing else ''}"
            f"{' — session documents prepared' if tree.get('session') else ''}"
            f"{' — the merge-beneath flag stands on the row' if tree.get('merge_beneath') else ''}"
            f" — the queue row records the take")
        fields = {**fields, "course": course,
                  "tree": tree["path"], "branch": tree["branch"],
                  "created": tree["created"],
                  "took": bool(tree.get("took")),
                  "slot": slot, "role": tree_role,
                  "merge_beneath": bool(tree.get("merge_beneath")),
                  "routing": tree_routing,
                  "session": bool(tree.get("session"))}
    return Found(
        lines=lines,
        status="PASS", fields=fields,
    )


def _dispatch_tree(args, course: str, worker_id: str,
                   now: float) -> tuple[dict | None, str | None]:
    """The dispatch emission's tree leg (GR #2246):
    the course's branch and tree, born in the act,
    the queue row recording the take. Returns
    (standing, None) or (None, the refusal's line).
    The DSN's value is never printed."""
    from ..domaininit import names_domain_database
    from ..domaindispatch import (
        DispatchRefusal, create_course_tree, dispatch_dsn,
    )

    repo = str(getattr(args, "repo", "") or "")
    if not repo:
        issue = str(getattr(args, "issue", "") or "")
        repo = issue.partition("#")[0]
    if not repo:
        return None, (
            "refused: the dispatch names its repo "
            "(--repo, or an issue ref that carries it) "
            "— a course's tree is born in its repo's clone")
    dsn = dispatch_dsn(str(getattr(args, "deployment", "") or ""))
    if not dsn or not names_domain_database(dsn):
        return None, (
            "refused: the dispatch tree stands on the "
            "domain layer's PostgreSQL: name its DSN (a "
            "deployment declaring the domain layer, "
            "the GAMERIGHT_DOMAIN_DSN environment "
            "variable, or the deployment's env file in "
            "its standing places)")
    try:
        import psycopg
    except ImportError:
        return None, (
            "refused: psycopg is not installed — the "
            "postgres extra is the cure "
            "(gameright-signal[postgres])")
    db = psycopg.connect(dsn)
    try:
        tree = create_course_tree(
            db, repo=repo, course=course,
            worker=worker_id, at=now,
            workspace=str(getattr(args, "workspace", "") or ""),
            role=str(getattr(args, "role", "") or ""),
            address=str(getattr(args, "door", "") or ""),
            merge_beneath=bool(
                getattr(args, "merge_beneath", False)),
            routing=str(getattr(args, "routing", "") or ""))
    except DispatchRefusal as refusal:
        db.rollback()
        return None, f"refused: {refusal}"
    finally:
        db.close()
    return tree, None


def _publish(args, record: dict, now: float):
    """The emission's carriage (GR #2820): the record
    derives in the act, through the shipped deriver —
    the intake's single conversion point, the same
    conversion the retired poller ran over the file —
    and the derived event publishes through the
    serve's signed ``/events`` route under the
    emitting surface's credential, the carriage the
    deliveries ride. Returns (standing, None) or
    (None, the refusal's line): standing carries the
    serve the write landed on, the answer's line, and
    its writes. A publish that cannot stand fails the
    act in plain words and writes nothing on the
    emitting side — no file, no queue, no silent hold.
    Where the carriage eats the serve's answer
    (GR #3095), the refusal says so and claims
    nothing about the write: the layer dedupes on
    the event's source_key, so an act re-fired after
    an uncertain outcome derives the same key and
    lands once, and the publish client re-fires
    within its carriage attempts before refusing."""
    from ..runtimeadapter import RuntimeAdapter, derive_emission
    from ..runtimeadapter.flags import EmissionRefused

    try:
        _desk, event = derive_emission(record, now, RuntimeAdapter())
    except EmissionRefused as refusal:
        return None, f"refused: {refusal}"
    from gameright.core import surfacecredential as cred

    try:
        config, signed = cred.signed_headers(
            str(getattr(args, "surface", "") or "") or None)
    except cred.CredentialProblem as exc:
        return None, f"refused: the surface credential cannot sign the emission: {exc}"
    base = str(getattr(args, "serve_url", "") or "") or str(
        config.get("serve_url") or "")
    if not base:
        return None, (
            "refused: no serve stands named for the emission — the "
            "surface configuration names no serve_url, and no "
            "--serve-url stands beside it")
    from ..publish import publish_event

    try:
        result = publish_event(base, signed, event.to_dict())
    except Exception as exc:
        return None, (
            f"refused: the emission did not stand at {base}: {exc}")
    if not isinstance(result, dict) or "writes" not in result:
        keys = (", ".join(sorted(result)) if isinstance(result, dict)
                else type(result).__name__)
        return None, (
            f"refused: the publish answer from {base} is not a domain "
            f"write ({keys})")
    writes = [str(item) for item in result.get("writes") or []]
    unmapped = [str(item) for item in result.get("unmapped") or []]
    line = ("published: " + ", ".join(writes)) if writes \
        else "published: no domain write"
    if unmapped:
        line += "; unmapped: " + ", ".join(unmapped)
    return {"serve": base.rstrip("/"), "line": line,
            "writes": ", ".join(writes)}, None
