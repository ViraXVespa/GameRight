from __future__ import annotations

"""The standing landing act (issue #2188): a pull
request standing settled green lands as a standing
act — every PR, as machinery.

The build opened on the emergency lane: a
critical-marked PR standing settled green waited on
a hand — PR #2187 stood fully green and clean for an
hour and landed only when the Author's prod put
main's hand in the path. The Author widened it on
the build's own PR (2026-12-27, verbatim: "Why don't
all PRs resolve as machinery?"): the mark's case
stands as the first application and its specimen,
and the default is the general form — every
settled-green PR lands as machinery, and hands enter
only on the exceptions machinery cannot perform (a
conflict needing judgment, a red needing a cure),
each itself a build's act, not a landing's. The
closest existing art was read firsthand before the
build and stands refused on its facts: GitHub
auto-merge (``allow_auto_merge`` reads false on this
repo) lands any armed PR, reads no cure standing,
and its arming is a hand act on every PR — the hand
the machinery exists to remove, kept.

The watcher's standing boundary holds: the verdict
core surfaces and never merges, the landing queue
(issue #745) states an order and lands nothing, the
reconcile course (issue #1929) carries a PR to green
and never lands the PR it serves. What none of them
holds is the landing itself. This act is that leg:
the watcher's hands beside the reconcile act,
judging one PR and, on a whole pass, landing it.

The judgment, every leg read from the board at act
time (the course's posture — the board is the act's
only eye):

- **Open and standing.** The PR stands open and is
  not a draft.
- **Settled green.** The head's check runs settle
  green under the verdict core, and every required
  context in the base branch's protection — read live
  at act time, never restated here — stands among the
  head's runs completed with a green conclusion.
- **Mergeable.** The PR read's mergeable condition
  is clean, or behind with the flag standing true:
  GitHub has computed the merge and found it
  takeable. Any other word refuses, naming the word.
- **No cure standing.** No reviewer's standing
  decision is a change request, neither of the
  sweep's labels stands on the PR — the block label
  and the cure label, read from the sweep's own
  settings file in the PR's repo at act time, never
  restated here — and no composition refusal stands
  on the PR's face for the standing head (GR
  #2884): the composition act's refusal is a cure
  standing in the machinery's own form, its
  statement marker-headed and naming the head it
  refused, read through the act's face read — not
  prose a hold hides in. A hold stated only in
  prose is not a cure this act can read; the
  design record states that limit rather than
  pretending past it.

The emergency mark is read for the record, not as a
gate: a card the PR names on its ``Refs``/``Closes``
lines standing open with its Priority field standing
at ``critical`` — or the PR carrying
``priority:critical`` itself — names the landing's
emergency form on its face, and the emergency lane's
transfer stands on that form. The two legs read
differently since GR #3187, on the platform's own
facts: a card's mark is its field standing, read at
the asking through the fields' GraphQL face (the
labels retired as the triage record); a pull
request carries no field standing — the platform's
fields stand on issues only — so the PR's own mark
remains its label, the one leg the label still
governs, until the platform carries fields on pull
requests or the mark's form is restated. An
unmarked landing carries the act's ordinary
statement.

On a whole pass the act posts its statement on the
PR's face — the head, the judged contexts with their
conclusions, the mergeable read, the mark where one
stands — and merges by merge commit through the
caller's GitHub access, naming the judged head so a
head that moved under the act refuses the merge
itself. A refusal is posted with its ground, once
per head: the refusal is the exception's signal, the
point where a hand is genuinely needed. A wait
(unsettled, mergeable unread, a draft) posts
nothing. The act is idempotent per head — its own
standing statement for a head is read before any
second act over that head.

The crank is the domain layer's LandingConsumer
(``gameright.signal.domainconsume``): it re-reads
standing open PR rows, gates cheaply on the read
layer's verdict, and invokes this command once per
standing head. This module is the judgment; the
board seams stand in :mod:`.landingboard`, the act
and its command in :mod:`.landingact`.
"""
import re

from .. import watchverdict

#: The emergency mark on a pull request's own face:
#: the ``priority:critical`` label (the Author's
#: ruling, 2026-12-26: priority work is marked
#: critical). A card's mark is not this label since
#: GR #3187 — it is the card's Priority field
#: standing at ``critical`` (MARK_FIELD_VALUE), read
#: by the board through the fields' GraphQL face;
#: the label leg stands only for the PR itself,
#: which carries no field standing on the platform.
MARK_LABEL = "priority:critical"

#: The emergency mark on a card: its Priority field
#: standing at this value (GR #3187).
MARK_FIELD = "Priority"
MARK_FIELD_VALUE = "critical"

#: The act's face statement opens with this line; the
#: head it names is the dedupe — a statement standing
#: for the standing head ends any second act over it.
STATEMENT_HEAD = "Standing landing act (issue #2188)"

_REF_LINE = re.compile(r"^(?:Refs|Closes|Ref|Close)\b.*$", re.M)
_CARD_REF = re.compile(r"#(\d+)")


def named_cards(body: str) -> list[int]:
    """The cards a PR body names, in its standing
    reference lines (``Refs #2188, #2165`` — the house
    form: a standalone Refs line, no closing keywords
    doing the naming). Numbers elsewhere in the body
    — a title's, a sentence's — name nothing here."""
    cards: list[int] = []
    for line in _REF_LINE.finditer(body or ""):
        for digits in _CARD_REF.findall(line.group(0)):
            number = int(digits)
            if number not in cards:
                cards.append(number)
    return cards


def standing_changes_requested(reviews: list[dict]) -> bool:
    """A change request stands when some reviewer's
    latest submitted review is a change request: an
    approval after it clears it, a dismissal clears
    the reviewer's slate, and a comment states
    nothing."""
    latest: dict[str, str] = {}
    for review in reviews or []:
        state = str(review.get("state") or "")
        if state in ("COMMENTED", "PENDING"):
            continue
        login = str((review.get("user") or {}).get("login") or "")
        if not login:
            continue
        if state == "DISMISSED":
            latest.pop(login, None)
        else:
            latest[login] = state
    return "CHANGES_REQUESTED" in latest.values()


#: The composition act's refusal statement, as it
#: stands on a pull request's face (DD #3095's
#: statement head, in .compose's form): the head it
#: names is the pre-composition head it refused —
#: the head the branch still stands at, nothing
#: having been pushed.
_COMPOSITION_REFUSAL = re.compile(
    r"Composition act \(DD #3095\) — head (\S+) at tip "
    r"\S+: the act refuses\.")


def composition_refusal_head(bodies: list) -> str:
    """The head a standing composition refusal names,
    read from a pull request's face statements (GR
    #2884): the refusal is a cure standing in the
    machinery's own form, and the landing act reads
    it as one — a refusal naming the standing head
    holds that head's landing; a refusal naming an
    older head was answered by the head's movement
    and stands as history. Returns the named head,
    or "" where no composition refusal stands."""
    for body in bodies or []:
        match = _COMPOSITION_REFUSAL.search(str(body or ""))
        if match:
            return match.group(1)
    return ""


def _mark_line(outcome: dict, *, refusal: bool) -> str:
    """The statement's mark line, in the form the mark
    stands in: the PR's own label, or a named card's
    Priority field standing at critical (GR #3187)."""
    number = outcome["mark_card"]
    tail = (" — this PR stands in the emergency lane"
            if not refusal else
            " — this PR stands in the emergency lane, and"
            " its refusal stands on its face")
    if (outcome.get("legs") or {}).get("mark_form") == "field":
        return (f"- the mark: GR #{number}'s Priority field"
                f" stands at `{MARK_FIELD_VALUE}`, the card"
                f" standing open{tail}")
    return (f"- the mark: GR #{number} carries "
            f"`{MARK_LABEL}` standing open{tail}")


def judge_landing(facts: dict) -> dict:
    """The landing judgment, pure over the board's
    facts: ``{land, reason, mark_card, legs}``. The
    legs judge in the order the outcome names — the
    first failing leg is the stated reason, so a
    refusal names the ground that actually held."""
    legs: dict = {}
    mark_card = None

    def fail(reason: str) -> dict:
        return {"land": False, "reason": reason,
                "mark_card": mark_card, "legs": legs}

    if str(facts.get("state") or "") != "open":
        return {"land": False, "reason": "not-open",
                "mark_card": None, "legs": legs}
    if facts.get("draft"):
        return {"land": False, "reason": "draft",
                "mark_card": None, "legs": legs}
    labels = set(facts.get("labels") or [])
    if MARK_LABEL in labels:
        mark_card = int(facts.get("number") or 0) or None
        legs["mark"] = "the PR itself carries the mark"
        legs["mark_form"] = "label"
    else:
        for number in named_cards(str(facts.get("body") or "")):
            card = (facts.get("cards") or {}).get(number) or {}
            if (str(card.get("state") or "") == "open"
                    and str(card.get("priority") or "")
                    == MARK_FIELD_VALUE):
                mark_card = number
                legs["mark"] = f"GR #{number} carries the mark"
                legs["mark_form"] = "field"
                break
    runs = facts.get("runs") or []
    verdict = watchverdict.verdict_for_runs(runs)
    if not verdict["settled"]:
        return fail("unsettled")
    if verdict["verdict"] != "green":
        legs["failing"] = [run["name"] for run in verdict["failing"]]
        return fail("red")
    legs["runs"] = len(runs)
    by_name = {str(run.get("name") or ""): run for run in runs}
    missing, not_green = [], []
    for context in facts.get("required") or []:
        run = by_name.get(context)
        if run is None:
            missing.append(context)
        elif str(run.get("status") or "") != "completed" or \
                run.get("conclusion") not in \
                watchverdict.GREEN_CONCLUSIONS:
            not_green.append(context)
    if missing:
        legs["missing"] = missing
        return fail("required-missing")
    if not_green:
        legs["not_green"] = not_green
        return fail("required-not-green")
    mergeable = watchverdict.mergeable_from_pr(facts)
    word = str(facts.get("mergeable_state") or "")
    if mergeable == "conflicting":
        return fail("conflicting")
    if mergeable == "unknown":
        return fail("mergeable-unread")
    if word not in ("clean", "behind"):
        legs["mergeable_state"] = word
        return fail("mergeable-state")
    legs["mergeable"] = word
    if facts.get("composition_refused"):
        legs["composition_refusal"] = \
            "a composition refusal stands on the PR's " \
            "face for the standing head"
        return fail("composition-refused")
    if facts.get("changes_requested"):
        return fail("changes-requested")
    sweep = facts.get("sweep_labels") or {}
    if sweep.get("block") and sweep["block"] in labels:
        legs["label"] = sweep["block"]
        return fail("blocked-label")
    if sweep.get("cure") and sweep["cure"] in labels:
        legs["label"] = sweep["cure"]
        return fail("cure-label")
    return {"land": True, "reason": "settled-green",
            "mark_card": mark_card, "legs": legs}


def statement(facts: dict, outcome: dict) -> str:
    """The act's statement on the PR's face, posted in
    the same act as the merge: the judged head, the
    settled-green evidence, the mergeable read, the
    mark where one stands — the landing readable from
    the record. A marked landing carries the emergency
    form; an unmarked one the act's ordinary form."""
    legs = outcome["legs"]
    lines = [
        f"**{STATEMENT_HEAD} — head {facts.get('head_sha', '')}.**",
        "",
    ]
    if outcome["mark_card"] is not None:
        lines.append(_mark_line(outcome, refusal=False))
    lines += [
        f"- settled green: the head's whole settled set stands "
        f"green ({legs.get('runs', 0)} runs); the base protection's "
        "required contexts stand green among them: "
        + ", ".join(facts.get("required") or []),
        f"- mergeable: {legs.get('mergeable', '')}",
        "- no cure standing: no reviewer's standing decision is "
        "a change request; neither of the sweep's labels stands "
        "on the PR; no composition refusal stands on the PR's "
        "face for this head",
        "",
        "Landed as a standing act in the same act as this "
        "statement — every settled-green PR resolves as "
        "machinery, and no desk's or main's hand stands in "
        "the path (GR #2188).",
    ]
    return "\n".join(lines)


def assignment_statement(facts: dict, assignment: dict) -> str:
    """The assignment's statement on the landed PR's
    face (DD #3131): the merge act ran on the merged
    tree as the landing's second half, and the
    numbers it assigned stand named — the landing
    readable whole from the record, its entry's
    number the machinery's output, no hand in it."""
    lines = [
        f"**{STATEMENT_HEAD} — head {facts.get('head_sha', '')}: "
        "the merge act's assignment.**",
        "",
        "- the merge act ran on the merged tree "
        f"({facts.get('merge_sha', '')}) and assigned, in "
        "landing order: "
        + ", ".join(assignment.get("assigned") or []),
    ]
    if assignment.get("commit"):
        lines.append(
            f"- its mechanical commit stands pushed to "
            f"{facts.get('base_ref') or 'the base branch'} at "
            f"{assignment['commit']}")
    lines += [
        "",
        "The assignment is the machinery's at the merge "
        "(DD #3131): the entry rode unnumbered, and no "
        "seat's hand numbered it.",
    ]
    return "\n".join(lines)


def assignment_refusal(facts: dict, assignment: dict) -> str:
    """The assignment refusal's statement on the
    landed PR's face (DD #3131): the merge stands —
    the landing is not undone — and the assignment
    the merge act could not perform stands named with
    its ground, owned from here by the landing
    consumer's post-merge leg, never by a seat's hand
    running the act to cure it."""
    lines = [
        f"**{STATEMENT_HEAD} — head {facts.get('head_sha', '')}: "
        "the merge act's assignment refused.**",
        "",
        f"- the ground: {assignment.get('ground', '')}",
        "",
        "The PR stands landed; its entry stands "
        "versionless in the pool on the base branch. "
        "The assignment is the landing consumer's "
        "post-merge leg's work item (DD #3131) — it "
        "runs the identical merge act over the merged "
        "tree in landing order — and no seat cures it "
        "by hand.",
    ]
    return "\n".join(lines)


def refusal(facts: dict, outcome: dict) -> str:
    """The refusal's statement on the PR's face: the
    ground that held, stated once per head — the
    exception's signal, the point where a hand is
    genuinely needed."""
    legs = outcome["legs"]
    ground = {
        "red": "the head stands settled red — failing: "
               + ", ".join(legs.get("failing") or []),
        "required-missing": "a required context stands missing "
                            "from the head's runs: "
                            + ", ".join(legs.get("missing") or []),
        "required-not-green": "a required context stands not "
                              "green: "
                              + ", ".join(legs.get("not_green") or []),
        "conflicting": "the PR stands conflicting against its base",
        "mergeable-state": "the mergeable state stands "
                           f"{legs.get('mergeable_state')!r}, "
                           "neither clean nor behind",
        "changes-requested": "a reviewer's standing decision is "
                             "a change request — a cure stands "
                             "outstanding on this PR",
        "composition-refused": "a composition refusal stands "
                               "on this PR for the standing "
                               "head — the composition act "
                               "refused this head and disarmed "
                               "its auto-merge; the landing "
                               "stands held until the cure "
                               "lands on the branch and a "
                               "hand re-arms (GR #2884)",
        "blocked-label": f"the sweep's block label "
                         f"({legs.get('label')}) stands on the PR",
        "cure-label": f"the sweep's cure label "
                      f"({legs.get('label')}) stands on the PR — "
                      "a cure stands outstanding",
    }.get(outcome["reason"], outcome["reason"])
    lines = [
        f"**{STATEMENT_HEAD} — head {facts.get('head_sha', '')}: "
        "the act refuses.**",
        "",
    ]
    if outcome["mark_card"] is not None:
        lines.append(_mark_line(outcome, refusal=True))
    lines += [
        f"- the ground: {ground}",
        "",
        "The PR stands unlanded — this is an exception, the "
        "point where a hand is genuinely needed, and the cure "
        "is a build's act, not a landing's. The refusal is "
        "stated once per head; a moved head is judged fresh "
        "(GR #2188).",
    ]
    return "\n".join(lines)
