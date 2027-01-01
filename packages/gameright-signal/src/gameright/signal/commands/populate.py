from __future__ import annotations
import json
from pathlib import Path
from gameright.core.found import Found
from ..githubadapter import AdapterConfig
from ..setup import (
    SETUP_STEPS, guided_root, load_deployment, run_setup,
)
from .common import _emit, _split


def populate_cmd(ctx) -> tuple[str, dict]:
    """Corpus population (GR #1772): the setup act's
    initialization as an operator's command — the form
    that completes a new server's setup after stand-up,
    and the catch-up's home. Initialize the named repos
    on the domain layer's Postgres database; under
    --catch-up, close a standing repo's outage gap in
    the watermark form (GR #1802), carrying the undated
    heal (GR #1917) and the divergence leg (GR #2478)
    beside it — the leg that lands the transitions a
    lost delivery left behind the watermark, read as
    divergence against the board's open set; under
    --full, re-pull a standing repo whole, the
    reconciliation of last resort. The DSN comes from
    --dsn, from a deployment that declares the domain
    layer (its declared database is the domain layer's
    home), or from the DSN environment variable; it is
    never printed."""
    import os

    from ..domaininit import (
        DomainInitError, GhCorpusFetcher, initialize,
        names_domain_database, render_manifest,
    )
    from ..ghaccess import GitHubAccessRefused
    from ..setup import DSN_ENV, mask_dsn

    deployment = getattr(ctx.args, "deployment", None)
    config: dict = {}
    adapter_config = AdapterConfig()
    dsn = getattr(ctx.args, "dsn", None) or ""
    repos = _split(getattr(ctx.args, "repo", None) or "")
    if deployment:
        config = load_deployment(deployment)
        adapter_config = AdapterConfig(
            repos=tuple(config.get("repos", [])),
            principal_login=config.get("principal_login", ""),
            claim_boards=dict(config.get("claim_boards", {})),
        )
        if not repos:
            repos = [str(repo) for repo in config.get("repos", [])]
        # The deployment's declared database is the
        # domain layer's home where the deployment
        # declares the domain layer (GR #1834): the
        # declaration is the eligibility, stated in the
        # domain layer's own terms — an undeclared
        # deployment names no domain home here, whatever
        # store its own layer stands on.
        if not dsn and config.get("domain_init"):
            dsn = str(config.get("domain", ""))
    if not dsn:
        dsn = os.environ.get(DSN_ENV, "")
    if not repos:
        return _emit(ctx, Found(
            lines=["name the repo to populate (--repo owner/name), "
                   "or a deployment (--deployment DIR) whose watched "
                   "repos populate"],
            status="FAIL", fields={"ok": False}))
    try:
        import psycopg
    except ImportError:
        return _emit(ctx, Found(
            lines=["psycopg is not installed — the postgres extra "
                   "is the cure (gameright-signal[postgres])"],
            status="FAIL", fields={"ok": False}))
    if not dsn or not names_domain_database(dsn):
        return _emit(ctx, Found(
            lines=["the domain layer stands on PostgreSQL: name its "
                   "DSN (--dsn, a deployment declaring the domain "
                   f"layer, or the {DSN_ENV} environment variable)"],
            status="FAIL", fields={"ok": False}))
    catch_up = bool(getattr(ctx.args, "catch_up", False))
    full = bool(getattr(ctx.args, "full", False))
    if catch_up and full:
        return _emit(ctx, Found(
            lines=["name one act, not both: --catch-up is the "
                   "watermark form (the outage gap, bounded by "
                   "the standing corpus's newest updated_at) and "
                   "--full the re-pull of last resort (the corpus "
                   "whole)"],
            status="FAIL", fields={"ok": False}))
    lines: list[str] = []
    manifests: list[dict] = []
    db = psycopg.connect(dsn)
    try:
        for repo in repos:
            try:
                manifest = initialize(
                    db, repo, GhCorpusFetcher(), config=adapter_config,
                    catch_up=catch_up, full=full)
            except (DomainInitError,
                    GitHubAccessRefused) as refusal:
                # A refusal on the access itself arrives in
                # the boundary's own named form (GR #2989):
                # the same FAIL presentation, the state
                # named in plain words.
                return _emit(ctx, Found(
                    lines=[str(refusal)], status="FAIL",
                    fields={"ok": False, "repo": repo}))
            manifests.append(manifest)
            lines.extend(render_manifest(manifest))
        # The read layer stands as the act's last step
        # (domaininit.apply_read_layer_or_refuse): the
        # prepared presentation state is what the
        # serve's state poll answers from, and an act
        # that populates without standing it leaves the
        # server half-initialized.
        from ..domaininit import apply_read_layer_or_refuse

        try:
            apply_read_layer_or_refuse(db)
        except DomainInitError as refusal:
            return _emit(ctx, Found(
                lines=[*lines, str(refusal)], status="FAIL",
                fields={"ok": False, "reason": "read layer refused"}))
        lines.append("read layer: standing views and prepared "
                     "presentation state applied")
        # The assignment record stands with the corpus
        # (GR #2043): the deployment's declared
        # repositories and the caps it rules for them,
        # carried into the assignments table — the
        # ground issue_claim, standing_relations, the
        # router's owning-desk join, and the assignment
        # draw all read, and the ground no initialization
        # carried before this leg. The record is the
        # deployment's whole, not the run's: every repo
        # the deployment declares, or the repos this run
        # named where no deployment stands.
        #
        # The desk declaration (GR #2808): where the
        # deployment declares its desks directly (the
        # desks are the Author's side chats), the leg
        # carries the declaration instead — the stated
        # set stands whole and an unstated standing desk
        # retires in the act — whatever repositories this
        # run names; the repository-derived form stands
        # as the bootstrap where no declaration stands.
        #
        # The enrolment derivation (GR #3074): the
        # declaration also states each desk's parent,
        # the parents' modes, and the exclusions, and
        # the leg stands the assignment record on the
        # derived enrolled set — registration carried
        # into the enrolment records, enrolment itself
        # derived in the read layer, never listed.
        from ..domainassign.record import AssignmentRecordError
        from ..domaininit import (
            carry_assignment_record, carry_desk_declaration,
            render_assignment_manifest,
        )
        record_repos = [str(r) for r in config.get("repos", [])] or repos
        caps = {
            str(k): (None if v is None else int(v))
            for k, v in dict(config.get("assignment_caps", {})).items()
        }
        try:
            if config.get("desks") is not None:
                record_manifest = carry_desk_declaration(
                    db, config["desks"],
                    parent_modes=config.get("parent_modes"),
                    desk_exclusions=config.get("desk_exclusions"))
            else:
                record_manifest = carry_assignment_record(
                    db, record_repos, caps)
        except AssignmentRecordError as refusal:
            return _emit(ctx, Found(
                lines=[*lines, str(refusal)], status="FAIL",
                fields={"ok": False,
                        "reason": "assignment record refused"}))
        db.commit()
        lines.extend(render_assignment_manifest(record_manifest))
    finally:
        db.close()
    out = getattr(ctx.args, "out", None)
    if out:
        Path(out).write_text(
            json.dumps(manifests, indent=2) + "\n", encoding="utf-8")
        lines.append(f"manifest written to {out}")
    fields = {
        "repos": len(manifests),
        "acts": [m["act"] for m in manifests],
        "requests_issued": sum(
            m["cost"]["requests_issued"] for m in manifests
            if m["act"] != "already-populated"),
        "dsn": mask_dsn(dsn),
    }
    return _emit(ctx, Found(lines=lines, status="PASS", fields=fields))
