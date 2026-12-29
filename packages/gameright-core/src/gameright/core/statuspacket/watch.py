from __future__ import annotations
from dataclasses import dataclass, field
from .configkeys import Config, DEFAULT_CLAIMS_FORM, DEFAULT_CLAIMS_MODE, DEFAULT_READ


@dataclass
class Watch:
    """One run's resolved watch: who is asking, what pool, what
    mode, where each repo's roadmap is read from, and the report
    wiring the run carries (the declared deadlines the packet
    counts down from, the checkpoint/bullets paths
    ``status report`` reads, the mechanism substrate
    commands the mechanism gate reads, the gates
    registry path the gates check reads, the dispatch
    store path the dispatch check reads, the seat-span
    store path the seat-table read renders, the signal
    gate's declared mode, the claims source paths
    the verify check reads, the claims ledger's
    per-repo modes (``claims_mode:``, issue #680), the decisions register
    path the decisions check reads, the landing
    declaration path the landing check reads, and the
    receipts batch sources the bullets gather reads)."""

    requester: str
    mode: str
    repos: list[str]
    read: str = DEFAULT_READ
    read_repos: dict[str, str] = field(default_factory=dict)
    db_deployment: str = ""
    deadlines: dict[str, str] = field(default_factory=dict)
    checkpoint: str = ""
    bullets: str = ""
    mechanisms: dict[str, str] = field(default_factory=dict)
    gates: str = ""
    dispatch: str = ""
    seat_spans: str = ""
    signal_mode: str = ""
    claims: list[str] = field(default_factory=list)
    decisions: str = ""
    landing: str = ""
    receipts: list[str] = field(default_factory=list)
    claims_mode: str = DEFAULT_CLAIMS_MODE
    claims_modes: dict[str, str] = field(default_factory=dict)
    claims_form: str = DEFAULT_CLAIMS_FORM
    claims_forms: dict[str, str] = field(default_factory=dict)
    claims_domain: dict = field(default_factory=dict)
    stand_downs: str = ""

    def read_for(self, repo: str) -> str:
        """The read source for one repo: its per-repo entry when
        the run carries one, else the run's source."""
        return self.read_repos.get(repo, self.read)

    def claims_mode_for(self, repo: str) -> str:
        """The claims mode for one repo: its per-repo entry
        when the run carries one, else the run's mode. A repo
        under ``off`` is not read by the claims ledger at
        all — the ledger skips it and names it off."""
        return self.claims_modes.get(repo, self.claims_mode)

    def claims_form_for(self, repo: str) -> str:
        """The claims form for one repo (issue #1460): its
        per-repo entry when the run carries one, else the
        run's form. The form states how the board carries
        its claims — the §3 comment grammar, or the
        assignment field with the domain layer's claim
        derivation —
        and every claims reader and act judges the board in
        its declared form."""
        return self.claims_forms.get(repo, self.claims_form)


def resolve_watch(
    config: Config,
    requester: str,
    repos_override: list[str] | None,
    mode_override: str,
    read_override: str = "",
) -> Watch:
    """The profile layer: --repo/--mode/--read win, then the
    requester's saved profile, then the config's defaults. A
    requester with no saved profile is still a requester — it
    watches the default pool under its own watermarks.

    The read source layers the same way, with one refinement:
    the top-level ``read:`` map's per-repo entries are pool
    defaults, so a profile's scalar ``read:`` (and a ``--read``
    override) replaces the whole map for the run — a watcher
    that declares its source reads every repo that way."""
    profile = config.requesters.get(requester)
    repos = repos_override or (profile.repos if profile else []) or config.repos
    mode = (
        mode_override
        or (profile.mode if profile else "")
        or config.mode
        or "rolling"
    )
    if read_override:
        read, read_repos = read_override, {}
    elif profile is not None and profile.read:
        read, read_repos = profile.read, {}
    else:
        read = config.read or DEFAULT_READ
        read_repos = dict(config.read_repos)
    db_deployment = (
        (profile.db_deployment if profile else "")
        or config.db_deployment
    )
    # The claims modes layer like the read source: a
    # profile's scalar claims_mode replaces the top-level
    # map whole for the run (a profile that declares its
    # mode reads every repo that way), and a run that
    # declares neither stands at the default, read.
    if profile is not None and profile.claims_mode:
        claims_mode, claims_modes = profile.claims_mode, {}
    else:
        claims_mode = config.claims_mode or DEFAULT_CLAIMS_MODE
        claims_modes = dict(config.claims_modes)
    # The claims forms layer like the claims modes: a
    # profile's scalar claims_form replaces the top-level
    # map whole for the run, and a run that declares
    # neither stands at the default, comment. The domain
    # claims leg layers like the checkpoint path: a
    # profile's declaration wins over the top-level one.
    if profile is not None and profile.claims_form:
        claims_form, claims_forms = profile.claims_form, {}
    else:
        claims_form = config.claims_form or DEFAULT_CLAIMS_FORM
        claims_forms = dict(config.claims_forms)
    claims_domain = (
        profile.claims_domain if profile else {}
    ) or config.claims_domain
    # The report wiring layers like the read source: a profile
    # that declares deadlines replaces the top-level map whole
    # (a profile's countdown is its own), and a profile's
    # checkpoint/bullets path wins over the top-level one.
    deadlines = (
        profile.deadlines
        if profile is not None and profile.deadlines
        else config.deadlines
    )
    checkpoint = (profile.checkpoint if profile else "") or config.checkpoint
    bullets = (profile.bullets if profile else "") or config.bullets
    # The mechanism substrates layer like the deadlines: a
    # profile that declares any replaces the top-level map
    # whole (a profile's substrates are its own).
    mechanisms = (
        profile.mechanisms
        if profile is not None and profile.mechanisms
        else config.mechanisms
    )
    # The gates registry path layers like the checkpoint path:
    # a profile's declaration wins over the top-level one.
    gates = (profile.gates if profile else "") or config.gates
    # The stand-down record path layers the same way.
    stand_downs = (
        (profile.stand_downs if profile else "") or config.stand_downs
    )
    # The dispatch store path layers the same way.
    dispatch = (profile.dispatch if profile else "") or config.dispatch
    # The seat-span store path layers the same way.
    seat_spans = (profile.seat_spans if profile else "") or config.seat_spans
    # The signal gate's mode layers the same way: a profile's
    # declared mode wins over the top-level one, and a run
    # that declares neither runs in shadow (the constant,
    # applied by the signal command, not defaulted here —
    # an undeclared mode stays visible as one).
    signal_mode = (
        profile.signal_mode if profile else ""
    ) or config.signal_mode
    # The claims sources layer like the deadlines: a
    # profile that declares any replaces the top-level
    # list whole (a profile's claims channels are its
    # own).
    claims = (
        profile.claims
        if profile is not None and profile.claims
        else config.claims
    )
    # The decisions register path layers like the
    # dispatch store path.
    decisions = (profile.decisions if profile else "") or config.decisions
    # The landing declaration path layers the same way.
    landing = (profile.landing if profile else "") or config.landing
    # The receipts batch sources layer like the claims
    # sources: a profile that declares any replaces the
    # top-level list whole (a profile's receipts channels
    # are its own).
    receipts = (
        profile.receipts
        if profile is not None and profile.receipts
        else config.receipts
    )
    deduped: list[str] = []
    for repo in repos:
        if repo not in deduped:
            deduped.append(repo)
    return Watch(
        requester=requester, mode=mode, repos=deduped,
        read=read, read_repos=read_repos,
        db_deployment=db_deployment,
        deadlines=dict(deadlines), checkpoint=checkpoint, bullets=bullets,
        mechanisms=dict(mechanisms), gates=gates,
        dispatch=dispatch,
        seat_spans=seat_spans,
        signal_mode=signal_mode,
        claims=list(claims),
        decisions=decisions,
        landing=landing,
        receipts=list(receipts),
        claims_mode=claims_mode,
        claims_modes=claims_modes,
        claims_form=claims_form,
        claims_forms=claims_forms,
        claims_domain=dict(claims_domain),
        stand_downs=stand_downs,
    )
