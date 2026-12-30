from __future__ import annotations

"""The composition act's judgment (DD #3095 slice 2;
the build's card is GR #2511): the landing
composition — the changelog assignment, the
baselines chaining, the growth assembly, the ledger
render, the fingerprint assignment — executed by
machinery on the PR's arming trigger, over the head
merged to the current main tip, composed always
from the pre-composition head.

The design stands settled in DepthDriver's documents
(issue #3095, its statement (2)): every landing
generation is machinery output by construction, and
the claims are the work's only authored inputs to a
landing. Slice 1 landed the judgment that makes the
composition unavoidable — a head containing the
current tip is judged as a landing head in every
landing context, each output claimed only on exact
recomputation agreement — so an armed PR standing
uncomposed against the tip reads red naming the
composition owed. This act is the machinery that
owes it: where slice 1's judgment names the debt,
this act pays it, unattended, and a PR merged by any
hand — the Author's, auto-merge's — carries its
composition because the composition stood on its
head before the merge could take it.

The executor's seat stood unsettled in the design;
the slice's ruling (DD #3095, comment 8163353098)
settles it from the record: the house's landing
worker — this act in the watcher's hands beside
`gameright watch land`, cranked by the domain
layer's CompositionConsumer — because the trigger
surface and the push identity already stand there,
and the form needs no act only the Author can take.
The design's form is executor-agnostic; the ruling
binds this build.

The judgment, pure over the facts the board and the
checkout reads gather (this module judges; the
performance stands in :mod:`.composeact`):

- **Served repo.** The executor composes
  DepthDriver landings — the five functions are that
  repo's protocol's standing order. Any other repo
  stands down: its composition step set is its own
  course to settle, and its landings keep the
  crossing form meanwhile (the ruling names the
  remainder).
- **Open and standing.** The PR stands open and is
  not a draft.
- **Armed.** GitHub auto-merge stands armed on the
  PR, read live at act time: the arming is the
  trigger the design names — a seat arms the PR and
  performs no other landing act.
- **Not already composed.** The head carries the
  machinery's composition against the standing tip —
  the composition commit the act pushed, composed
  against this tip — or, carrying no landing surface
  of its own, the head contains the tip and stands
  composed in substance: nothing the functions would
  move stands in its change.

Where every leg passes, the composition is owed and
the performance performs it. The waits and
stand-downs (not open, draft, out of scope, unarmed,
already composed) post nothing — the ground moves on
its own and the next crank re-judges. A refusal —
the merge conflicting on the work's own files, a
function refusing a claim it cannot chain, work
standing over a composition that cannot be re-stood
— is the performance's outcome, posted on the PR's
face with its ground, once per standing ground (the
pre-composition head and the tip it was judged
against): the refusal is the exception's signal, the
point where a hand is genuinely needed, and nothing
pushes behind it. A merge conflicting only on the
generated baseline surfaces is no refusal (GR
#2540): the merge step folds them over the merged
claims — the standing baseline rule, no side taken
whole — and the chaining step re-derives the folded
baselines over the merged tree. And a tip that does
not stand in the act's checkout refuses under its
own ground, never as a merge conflict: no merge was
attempted over it.

A refusal holds the landing it names (GR #2884):
in the refusal's own act the act disarms the PR's
auto-merge, so the platform's hand cannot take the
refused head, and the house's landing act reads
the standing refusal as a cure standing and stands
down on it — the refusal is a gate, not advisory
text, and its statement states the hold as it
stands (a disarm that itself refuses leaves the
refusal advisory against the platform's hand,
named in its own text). The cure's signal is a
hand's re-arm once the cure stands on the branch;
the moved head re-fires the act in the ordinary
course.

A size verdict is no refusal (GR #2932): the
chaining step performs the landing derivation
under the act's own raise pair, so a landing's
growth beyond the recorded claims is carried to
the weekly consolidation act as recorded raises
on the derived entries — never a refusal, never
a disarm, and no course is told to bank a raise
in its own course. No size check runs in a
landing course (GR #2868's confinement); the
refusals that stand are the work's own (its
files, its claims' form, a derivation that
cannot compute), and the hold above is theirs.

The act's limit stands stated, as the landing act's
does: the consumer's crank record is a cycle's
memory, and a ground the act answered by standing
down leaves no face record — a PR armed after its
ground was cranked unarmed is re-judged on the next
movement of its head, its tip, or its checks, not on
the arming alone. The board stays loud meanwhile:
the uncomposed armed head reads red in the landing
contexts naming the composition owed.
"""

#: The one repo this build serves: the five functions
#: are DepthDriver protocol's standing order (the
#: ruling's stated scope; GR #2511).
SERVED_REPO = "ViraXVespa/DepthDriver"

#: The act's face statement opens with this line; the
#: ground it names — the pre-composition head and the
#: tip — is the dedupe: a statement standing for a
#: ground ends any second act over that ground.
STATEMENT_HEAD = "Composition act (DD #3095)"

#: The composition commit's subject: the marker the
#: act reads its own standing composition by, on the
#: head's first-parent chain. Its trailers carry the
#: ground: Composed-Against (the tip) and
#: Pre-Composition-Head (the head the composition
#: was composed from).
COMPOSITION_SUBJECT = "watch compose: the landing composition (DD #3095)"

#: Reasons that are waits or stand-downs, not
#: refusals: the ground moves on its own (a draft is
#: readied, a PR is armed, main moves, a composition
#: lands) and the next crank re-judges. Nothing is
#: posted for any of them.
STAND_DOWN_REASONS = (
    "not-open", "draft", "out-of-scope", "unarmed",
    "already-composed",
)


def judge_composition(facts: dict) -> dict:
    """The composition judgment, pure over the
    gathered facts: ``{compose, reason, legs}``. The
    legs judge in the order the outcome names — the
    first failing leg is the stated reason."""
    legs: dict = {}

    def stand_down(reason: str) -> dict:
        return {"compose": False, "reason": reason,
                "legs": legs}

    if str(facts.get("repo") or "") != SERVED_REPO:
        legs["repo"] = str(facts.get("repo") or "")
        return stand_down("out-of-scope")
    if str(facts.get("state") or "") != "open":
        return stand_down("not-open")
    if facts.get("draft"):
        return stand_down("draft")
    if not facts.get("armed"):
        return stand_down("unarmed")
    tip = str(facts.get("tip_sha") or "")
    composed_against = facts.get("composition_tip")
    if composed_against and tip and composed_against == tip:
        legs["composition"] = "the machinery's composition " \
                              "against this tip stands on the head"
        return stand_down("already-composed")
    if facts.get("contains_tip") and not facts.get("surfaces_stand") \
            and not composed_against:
        legs["composition"] = "the head contains the tip and " \
                              "carries no landing surface of its " \
                              "own — composed in substance"
        return stand_down("already-composed")
    legs["owed"] = "the head stands uncomposed against the tip"
    return {"compose": True, "reason": "composition-owed",
            "legs": legs}


def statement(facts: dict, outcome: dict) -> str:
    """The act's statement on the PR's face, posted in
    the same act as the push: the ground it composed
    (the pre-composition head and the tip), the new
    head the composition stands at, and the standing
    order it performed — the composition readable from
    the record."""
    lines = [
        f"**{STATEMENT_HEAD} — head {facts.get('pre_head', '')} "
        f"at tip {facts.get('tip_sha', '')}: composed.**",
        "",
        f"- the composition: the pre-composition head merged "
        f"to the current main tip, the five functions in "
        f"DepthDriver protocol's standing order (changelog "
        f"land; baselines chaining; growth assembly; ledger "
        f"render; fingerprint land) performed by the "
        f"machinery, and the composition pushed to this "
        f"branch under the machinery's identity — the new "
        f"head stands at {outcome.get('new_head', '')}",
        "- no seat composed this landing: the board judges "
        "the composed head whole, and the merge takes the "
        "judged tree (DD #3095).",
    ]
    return "\n".join(lines)


def refusal(facts: dict, outcome: dict) -> str:
    """The refusal's statement on the PR's face: the
    ground that held, stated once per standing ground
    — the exception's signal, the point where a hand
    is genuinely needed. Nothing was pushed.

    The refusal holds the landing (GR #2884): where
    the act's disarm stands, the statement says so —
    the pull request's auto-merge was disarmed in
    the refusal's own act, so neither the platform's
    hand nor the house's landing act (which reads
    this refusal as a cure standing) takes the PR
    while the refusal stands; where the disarm does
    not stand, the statement says that instead, in
    the open — the refusal then stands advisory
    against the platform's hand, never dressed as a
    gate it is not."""
    lines = [
        f"**{STATEMENT_HEAD} — head {facts.get('pre_head', '')} "
        f"at tip {facts.get('tip_sha', '')}: the act refuses.**",
        "",
        f"- the ground: {outcome.get('ground', outcome['reason'])}",
    ]
    if outcome.get("disarmed"):
        lines += [
            "- the hold: the act has disarmed this pull "
            "request's auto-merge in the refusal's own "
            "act — the landing stands held while this "
            "refusal stands. The cure is the work's own "
            "act on the branch; a hand re-arms once the "
            "cure stands, and the re-arm is the cure's "
            "signal (GR #2884).",
        ]
    elif "disarm_error" in outcome:
        lines += [
            "- the hold attempted and refused: the act "
            "could not disarm this pull request's "
            f"auto-merge ({outcome.get('disarm_error', '')}) "
            "— this refusal stands advisory against the "
            "platform's auto-merge, not as its gate "
            "(GR #2884).",
        ]
    lines += [
        "",
        "Nothing was pushed — the branch stands at its "
        "pre-composition head, and main carries no residue. "
        "The cure is the work's own act on the branch; the "
        "moved head re-fires the act, which composes from "
        "the pre-composition head, never from its own "
        "partial output (DD #3095; GR #2511).",
    ]
    return "\n".join(lines)
