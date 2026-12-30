"""The prove command definitions: word-ban, affected-tests, classify."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry, read_form, value

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register_selection(registry: Registry) -> None:
    registry.register(
        Command(
            name="word-ban",
            group="prove",
            help="Census a tree's hand text against the banned word classes it declares (issue #1900): the classes stand in design/word-ban.toml — a name plus needles, each a literal or a list of fragments joined at load, so a public tree carries a class without the literal standing in it. An occurrence in judged text fails; ground a class reports (a standing card's terrain) is censused and printed without failing; the config's excluded terrains (banked records, shipped history, benchmark records, generated surfaces) are never read. A hit names its class and file only, never the string. A tree declaring no classes stands INFO, never a vacuous pass. The default serve is the verdict form (issue #2725): a pass serves the verdict and its counts, a failure serves its hit lines whole, and the whole census stands behind --all. Reads only.",
            handler="gameright.prove.prove:word_ban_cmd",
            args=(
                prove_root,
                Arg("config", help="Banned-class config (default: design/word-ban.toml when it stands; a named config that cannot be read judges nothing)."),
                Arg("all", kind="flag", help="Serve the whole census body — every hit line, judged and reported — instead of the default verdict form: the verdict and its counts, with the reported ground's lines behind this flag (issue #2725)."),
            ),
            access="read",
        )
    )
    registry.register(
        Command(
            name="affected-tests",
            group="prove",
            help="Affected-test selection for adopter CI (issue #844), the coupled form of a tree's tools/affected_tests.py placeholder: select the tests a change set touches, derived from the tree's own import graph and its design/affected.yaml declaration, each selected test named with its derivation. Where the graph is silent the door keying answers (issue #1563): a file no test imports selects the suites of the doors it keys to in design/routes.yaml. A full trigger or an unmapped change selects the whole suite; --pr unions the always-run set and states the run plan at suite grain with its precision figure; --suites-out writes the plan's suites; --misses reads a main full run's failing suites against a range's selection and names the selection misses; --run runs the selection; --guard/--guards and --e2e-needed answer the gates; --emit-ci writes the generated CI workflow.",
            handler="gameright.prove.prove:affected_cmd",
            args=(
                prove_root,
                Arg("base", help="Diff base for the change set (default: the merge-base of HEAD with origin/main)."),
                Arg("files", help="Name the change set explicitly instead of reading it from git: comma-separated repo-relative paths."),
                Arg("pr", kind="flag", help="Select what the PR path runs: the affected tests plus the declaration's always-run set."),
                Arg("all", kind="flag", help="Select the whole suite."),
                Arg("run", kind="flag", help="Run the selected tests with unittest instead of only listing them."),
                Arg("guard", help="Print true/false: does the change touch this declared guard's inputs?"),
                Arg("guards", kind="flag", help="Print the guards the change can stale, one per line."),
                Arg("e2e-needed", kind="flag", help="Print true/false: does the change touch the declaration's e2e patterns?"),
                Arg("emit-ci", help="Write the generated CI workflow to this repo-relative path and stop."),
                Arg("suites-out", help="With --pr: also write the run plan's suite directories, one per line, to this path (repo-relative or absolute) — the list a board run then executes, so the PR runs its selection and nothing else (issue #1563)."),
                Arg("misses", kind="flag", help="The main-side miss read (issue #1563): with --base naming the last full run's head, read the merged range's PR selection and name the suites in --failed-suites that stand outside it — selection defects against the keying."),
                Arg("failed-suites", help="Comma-separated suite directories a main full run failed; read by --misses."),
                Arg("misses-out", help="With --misses: also write the miss suite directories, one per line, to this path (repo-relative or absolute)."),
            ),
            access=lambda a: bool(value(a, "emit_ci")),
            posture=read_form(
        (("emit_ci", None),), "the judgement, without the CI emission", specimens=({"emit_ci": "ci.yml"}, {})),
        )
    )
    registry.register(
        Command(
            name="classify",
            group="prove",
            help="The CI classify derivation (issues #1399, #1734, #1966): classify a pull request's changed paths once, in the tool — the tests class from the tree's affected declaration (design/affected.yaml over the derivation's defaults), the wheels class from the package paths, and the per-package independence set from the packages' declared dependencies — and emit the verdict as GitHub outputs (tests, wheels, wheelhouse, indep) when GITHUB_OUTPUT stands in the environment, with the classification as the step summary when GITHUB_STEP_SUMMARY stands. Every doubt stands the full run: a non-pull-request event, an underivable or empty change set, or a change to the gating's own inputs. Both of a tree's workflows invoke this one derivation; no copied class lists stand in YAML.",
            handler="gameright.prove.prove:classify_cmd",
            args=(
                prove_root,
                Arg("base", help="The base branch the change set diffs against (origin/<base>...HEAD); default: the BASE_REF environment variable."),
                Arg("event", help="The event name to classify under; default: the EVENT_NAME environment variable."),
                Arg("files", help="Name the change set explicitly instead of reading it from git: comma-separated repo-relative paths."),
            ),
            access="read",
        )
    )


def register_load_audit(registry: Registry) -> None:
    registry.register(
        Command(
            name="load-audit",
            group="prove",
            help="Audit one Build session's reads before its first ask, from its chat_history.jsonl (restored from the demo's check load-audit): the reads by kind, which of them the session never named again, and where the slice start and route listing ran. An advisory report that ends INFO; a missing log says so and audits nothing. Reads only.",
            handler="gameright.prove.loadaudit:load_audit_cmd",
            args=(
                Arg("session", help="Session folder holding chat_history.jsonl."),
                Arg("file", help="A chat_history.jsonl, named directly."),
            ),
            access="read",
        )
    )

def register(registry: Registry) -> None:
    """The definitions composition entry (GR #2460): this
    module's own register functions, in the order the retired
    chain called them."""
    register_selection(registry)
    register_load_audit(registry)

