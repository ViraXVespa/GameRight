"""The prove command definitions: baselines."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, flag, read_form, stand_down

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register_baselines(registry: Registry) -> None:
    registry.register(
        Command(
            name="baselines",
            group="prove",
            help="Judge a tree's standing prove size baselines in one read (issue #725): for each baseline that stands — file-cap's, docs-size's (judged under the tree's prove-ruleset tiers) and script-cap's — run the owning check's own judgement and classify every entry: CURRENT (stands as recorded), BANKABLE (shrunk or vanished, none grew; a plain re-save banks them), RAISE (grew or unrecorded; a re-save refuses them without the raise pair), DEFECT (the check could not judge), UNJUDGED (the check examined nothing, or its toolset is not installed — named, never acquitted). With --save, perform the protocol: bankable baselines are re-saved through each owning check's own save, raise baselines only under --allow-raise/--raise-issue (without the pair the owning save runs so its own refusal is the report), and every saved baseline is re-judged before it is called banked. The save's form is named, never inferred (issue #2887): --save alone is the scoped form — each member's save judges against the claims standing in the change and writes only that change's records — and the whole-population form stands only under --whole-tree-save, the weekly consolidation act's chartered invocation, named as save_form in the report's fields and lines. With --save --landing-with REF the saves are landing derivations (issue #735): every judged baseline — even one whose working copy the merge left unreadable — is re-derived from the merged tree against the union of the two landings' recorded claims, on the ordinary landing path; beyond-claim growth refuses without the raise pair, or is recorded on its entries under it. A tree with no standing baselines is an INFO, never a vacuous PASS. The read's default body is the diff form (issue #2721): each member's head and count headers — the standing population as counts — and its change set as counts per movement kind; --all serves the whole record set, --check NAME one member's block whole, and neither combines with an act on the command. A growth ledger (design/baseline-growth.json, issue #760) declared by the tree adds two modes, each its own act: --ledger-base REF judges it against the ref; --assemble-ledger REF assembles its records at landing. No ledger, nothing owed.",
            handler="gameright.prove.baselinecmd:baselines_cmd",
            args=(
                prove_root,
                Arg("save", kind="flag", help="Also perform the re-saves: bank what is bankable through each owning check's own save, and re-judge every saved baseline before calling it banked."),
                Arg("whole-tree-save", kind="flag", help="With --save: the save's whole-population form (issue #2887) — every standing baseline's moves written in one pass, judged against the working baselines alone. This is the weekly consolidation act's chartered invocation and the only form that writes population-wide; a save without it is the scoped form, judged against the claims standing in the change. Without --save it selects nothing, and with --landing-with it names a second form over the derivation's own: both refuse."),
                Arg("landing-with", help="With --save: derive every judged baseline at landing instead of re-saving it (issue #735) — the named ref is the incoming side of the merge (a branch, origin/main, MERGE_HEAD while a merge stands uncommitted); each baseline is recomputed from the merged tree's measurements judged against the union of the two landings' recorded claims through its owning check's own save, verified idempotent before it writes, and re-judged before it is called banked. The ordinary landing path for the size baselines: a committed baseline differing from the derivation is the machinery's input, not the landing's defect."),
                Arg("render", kind="flag", help="With --save --landing-with: the derivation as a render invokes it (issue #1943) — the generated-surfaces render's form. A member whose owning check's gate the tree's prove ruleset stands down (gate: off) and whose derivation refuses on the raise alone is reported as a measurement in the read's gate_off form: nothing is written, the composed surface stands as the committed one stands, and the member reads measured, never refused. A defect or an unjudged member still fails, and a member whose gate stands on refuses as the save act refuses. Each refused member's refusal species stands named in the report's fields (issue #2841), so a reading consumer — the generated-surfaces verify read in its change form — can adjudicate a raise-alone refusal as measurement on its own face."),
                Arg("allow-raise", help="With --save: authorise a raise baseline's upward moves as deliberate; the reason is recorded on each raised entry beside its --raise-issue."),
                Arg("raise-issue", help="With --allow-raise: the issue authorising the deliberate raise, in the form #1234; recorded on each raised entry."),
                Arg("all", kind="flag", help="With the read: serve the whole record set — every standing member's per-record movement lines — instead of the diff form (issue #2721)."),
                Arg("check", help="With the read: serve one standing member's block whole — its head, count headers, every movement line and its prose — under the member's own verdict (issue #2721): file-cap, docs-size or script-cap; a name standing nowhere fails and names the standing set."),
                Arg("ledger-base", help="Judge the standing growth ledger (design/baseline-growth.json) against this git ref (issue #760): every upward baseline move since the ref must be covered by the ledger records added since the ref, chaining byte-exact from the value at the ref to the standing value; a record added with no move under it fails, and the records standing at the ref are append-only. A tree carrying no ledger owes nothing."),
                Arg("assemble-ledger", help="Assemble the growth ledger's records at landing against this git ref (issue #760) — the merge base the landing is read off: for every upward baseline move no standing record names, assemble the record from the verified move (baseline, path, from, to read off the ref and the standing tree) and the authored half (reason, issue) standing on the landed entry's raise records, and append it to design/baseline-growth.json. A move whose entry carries no covering record refuses the assembly, as does a standing record the adjudication refuses; nothing is written on a refusal. A tree carrying no ledger assembles nothing."),
            ),
            access=lambda a: flag(a, "save"),
            posture=read_form((("save", False),), "the baselines read, unsaved", specimens=({"save": True}, {})),
        )
    )
    registry.register(
        Command(
            name="baselines-cross",
            group="prove",
            help="Cross a tree's standing baseline populations into the baselines database (issue #2976): every record file a typed row in the tree's repo schema (baselines_gameright / baselines_depthdriver on the house's shared PostgreSQL, through GAMERIGHT_BASELINES_DSN or the domain DSN), every after-digest a link row, DepthDriver's growth ledger its typed rows. The crossing reads through the file form's own grammar and proves the loaded digest set against the files before it returns. The repo is read from the tree's git origin remote; --repo names it outright.",
            handler="gameright.prove.basedb.cmd:baselines_cross_cmd",
            access="write",
            args=(
                prove_root,
                Arg("repo", help="The repo schema to cross into (gameright / depthdriver; default: read from the tree's git origin remote)."),
            ),
            posture=stand_down(
                "The baselines-cross statement", "its record and growth writes to the baselines database"
            ),
        )
    )
    registry.register(
        Command(
            name="baselines-render",
            group="prove",
            help="Render a tree's fold files from the baselines database (issue #2976): each baseline's fold at its standing path, written from the fold views in the writers' byte form, and the growth ledger where the schema carries growth rows. The fold files are renders — the database is the record, the tree carries the carriage the judges read. A fold problem (a fork, a cycle, a stray chain, a claim conflict) refuses the render in the fold's own words and nothing is written.",
            handler="gameright.prove.basedb.cmd:baselines_render_cmd",
            access="write",
            args=(
                prove_root,
                Arg("repo", help="The repo schema to render from (gameright / depthdriver; default: read from the tree's git origin remote)."),
            ),
            posture=stand_down(
                "The baselines-render statement", "its fold-file writes into the tree"
            ),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_baselines
