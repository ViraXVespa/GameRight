"""The prove command definitions: selftests, cases, coverage, caption-correspondence."""

from __future__ import annotations

from gameright.core.registry import Arg, Command, Registry

from gameright.core.definitions import register_about

prove_root = Arg(
    "root",
    help="Tree to check (default: the project tree the working directory is in).",
)


def register_cases(registry: Registry) -> None:
    registry.register(
        Command(
            name="selftests",
            group="prove",
            help="Run a target repo's own selftests: its unittest suite and its --selftest scripts.",
            handler="gameright.prove.prove:selftests",
            args=(
                prove_root,
                Arg("timeout", type="int", default=120, help="Seconds allowed per selftest (default 120)."),
            ),
            access="read",
            coverage_reason="Discovery and verdict classification are unit-tested in gameright-prove's test_prove.py (SelftestsTests, including the malformed-output refusal), and the generated CI workflow's prove-prove run composes selftests over this tree on every PR. The handler adapts argv to the runner.",
        )
    )
    registry.register(
        Command(
            name="cases",
            group="prove",
            help="Show a tree's own prove cases as the routing table: the cases declared in design/prove_cases.yaml and the cases derived from the shot flows on disk (shot-<flow>, marked DERIVED) — every case with the areas it covers, its route (when patterns and status triggers), its judge kind and what runs, declared cases in declaration order, derived after them. A declared case of a derived case's name replaces it (the override) or skips it. A malformed declaration is refused in plain words; a tree with neither declaration nor flows is told so.",
            handler="gameright.prove.prove:cases_cmd",
            args=(prove_root,),
            access="read",
        )
    )
    registry.register(
        Command(
            name="coverage",
            group="prove",
            help="Count a tree's prove cases (declared in design/prove_cases.yaml, plus the cases derived from the shot flows on disk) against its code map and its verdict ledger: per area the live, skipped and disabled cases standing for it; the uncovered areas; the unrouted cases (no route that can fire in this tree); the unproved cases (never run, stale since their last verdict, or standing failed — a standing failure naming the failure classes its verdict carried); the judge kinds in use; and the shot states the tree declares — reached when a proved shot case's flow stands for them, skipped when a reason is recorded, unreached and named otherwise. Nothing runs: this is a read over the case universe, the ledger and the shot declarations.",
            handler="gameright.prove.prove:coverage_cmd",
            args=(prove_root,),
            access="read",
        )
    )
    registry.register(
        Command(
            name="caption-correspondence",
            group="prove",
            help="Exhaustive rendered-vs-stated text equality over a built artefact (issue #640): every card the stated forms file names must be presented exactly once in the artefact (an HTML file, or a directory whose .html files are all read) with equal text — a card is an element carrying the card attribute (--card-attr, default data-card), its rendered text its subtree's text — and every mismatch is reported with its card identity (blank, mismatch, unpresented, duplicate). With --population the artefact's presented cards join the population, so a presented card with no stated form is a mismatch too: the shipping-gate mode a build pipeline runs before a review pass. Equality is judged on the whitespace-collapsed form of both sides; a run examining no cards is INFO, never a vacuous pass.",
            handler="gameright.prove.prove:caption_correspondence_cmd",
            args=(
                Arg("artefact", required=True, help="The built artefact: one HTML file, or a directory whose .html files are all read."),
                Arg("card-texts", required=True, help="JSON file: a list of {\"card\": <id>, \"text\": <text>} entries — the artefact's own record of what each card is stated to say."),
                Arg("card-attr", default="data-card", help="The attribute carrying a card's identity in the artefact (default data-card)."),
                Arg("population", kind="flag", help="Judge the whole population: presented cards with no stated form are mismatches too."),
            ),
            access="read",
        )
    )
