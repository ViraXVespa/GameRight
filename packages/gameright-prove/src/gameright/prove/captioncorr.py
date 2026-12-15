"""caption-correspondence — rendered-vs-denominated text
equality over a built artefact, over the whole population.

Issue #640: no check compared rendered text against
denominated text over *every* presented card of a built
artefact; correspondence was sampled at tour positions, and
the defect class sampling misses — runs of blank cards (234
of 384 blank at one stop of the theoviralogy Session 8
pair-15 screening, found by a human count a pass late) — is
invisible to a sample by shape. The pair-16 remedy states
the check in terms: equality over the population.

A built artefact is one HTML file, or a directory whose
``.html`` files are all read. A *card* is an element carrying
the card attribute (``data-card`` by default; ``--card-attr``
names another): the attribute's value is the card's identity,
and the element's rendered text — its subtree's text, script
and style excluded and block boundaries read as word
boundaries, as rendering presents them — is what the card
presents. The denominations are a JSON file: a list of
``{"card": <id>, "text": <text>}`` entries, the artefact's
own record of what each card is denominated to say. Equality
is judged on the whitespace-collapsed form of both sides.

The population judged is every denominated card: each must
be presented, exactly once, with equal text. With
``--population`` the presented cards join the population, so
a card presented with no denomination is a mismatch too —
the build pipeline's shipping-gate mode, per the issue's
proposed shape. Mismatches are reported per card in five
shapes: ``blank`` (denominated non-empty, presented empty —
the pair-15 shape), ``mismatch`` (both texts shown),
``unpresented``, ``undenominated`` (population mode only)
and ``duplicate`` (an identity standing more than once on
either side). Any mismatch fails the gate. A run examining
no cards is INFO, never a vacuous PASS (issue #64); an
unreadable named input is refused in plain words as a FAIL.
The builder is pure; the handler in ``prove`` is the adapter.
"""
from __future__ import annotations

import json
from pathlib import Path

from gameright.core.found import Found, _clip

from .captionparse import _CardParser, _collapse


def _read_denominations(path: Path) -> tuple[list[tuple[str, str]], str]:
    """(entries, problem) — the denominations file as (card,
    text) pairs; an uncarried shape is a problem, never a guess."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        return [], f"the denominations file {path} could not be read: {exc}"
    except json.JSONDecodeError as exc:
        return [], f"the denominations file {path} is not JSON: {exc}"
    if not isinstance(data, list):
        return [], (f"the denominations file {path} holds a "
                    f"{type(data).__name__}, not the list of "
                    '{"card", "text"} entries the check reads')
    entries: list[tuple[str, str]] = []
    for i, item in enumerate(data):
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("card"), str)
            or not isinstance(item.get("text"), str)
        ):
            return [], (f"the denominations file {path} entry {i + 1} "
                        'is not a {"card", "text"} pair of strings')
        entries.append((item["card"], item["text"]))
    return entries, ""


def _read_presented(artefact: Path, card_attr: str):
    """(cards, problem) — every presented card as (identity,
    collapsed text, file)."""
    if not artefact.exists():
        return [], f"the artefact {artefact} does not exist"
    if artefact.is_dir():
        files = sorted(artefact.rglob("*.html"))
        if not files:
            return [], f"the artefact directory {artefact} holds no .html files"
    else:
        files = [artefact]
    cards: list[tuple[str, str, str]] = []
    for file in files:
        try:
            text = file.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            return [], f"the artefact file {file} could not be read: {exc}"
        parser = _CardParser(card_attr)
        parser.feed(text)
        parser.close()
        cards += [(card, shown, str(file)) for card, shown in parser.finish()]
    return cards, ""


def _refused(problem: str, error: str) -> Found:
    return Found(lines=[problem + ". Nothing was judged."], status="FAIL",
                 fields={"error": error})


def caption_correspondence(
    artefact: Path,
    denominations: Path,
    *,
    card_attr: str = "data-card",
    population: bool = False,
) -> Found:
    """Exhaustive rendered-vs-denominated equality over a
    built artefact (the module docstring is the contract)."""
    entries, problem = _read_denominations(denominations)
    if problem:
        return _refused(problem, "denominations-unreadable")
    presented, problem = _read_presented(artefact, card_attr)
    if problem:
        return _refused(problem, "artefact-unreadable")

    denom: dict[str, str] = {}
    denom_dupes: set[str] = set()
    for card, text in entries:
        if card in denom:
            denom_dupes.add(card)
        else:
            denom[card] = _collapse(text)
    shown: dict[str, tuple[str, str]] = {}
    shown_dupes: dict[str, str] = {}
    for card, text, where in presented:
        if card in shown:
            shown_dupes.setdefault(card, where)
        else:
            shown[card] = (text, where)

    lines: list[str] = []
    counts = dict.fromkeys(
        ("blank", "mismatch", "unpresented", "undenominated", "duplicate"), 0)

    def report(kind: str, line: str) -> None:
        counts[kind] += 1
        lines.append(line)

    for card in sorted(denom_dupes):
        report("duplicate", f"card {card}: denominated more than once")
    for card, where in sorted(shown_dupes.items()):
        report("duplicate", f"card {card}: presented more than once "
                            f"(again at {where})")
    for card, want in denom.items():
        if card in denom_dupes or card in shown_dupes:
            continue
        if card not in shown:
            report("unpresented", f"card {card}: denominated but never presented")
            continue
        got = shown[card][0]
        if got == want:
            continue
        if not got and want:
            report("blank", f"card {card}: presented blank — denominated "
                            f"\"{_clip(want)}\"")
        else:
            report("mismatch", f"card {card}: rendered differs — denominated "
                           f"\"{_clip(want)}\", rendered \"{_clip(got)}\"")
    if population:
        for card, (_text, where) in shown.items():
            if card not in denom and card not in shown_dupes:
                report("undenominated", f"card {card}: presented at {where}, "
                                        "no denomination")

    mismatches = sum(counts.values())
    judged = len(set(denom) | set(shown)) if population else len(denom)
    header = (f"caption-correspondence over {artefact}: {len(denom)} "
              f"denominated, {len(shown)} presented, {judged} in the population"
              + (" (population mode)" if population else ""))
    fields = {"artefact": str(artefact), "denominations": str(denominations),
              "population": population, "denominated": len(denom),
              "presented": len(shown), "cards": judged,
              "mismatches": mismatches,
              **{kind: n for kind, n in counts.items() if n}}
    if judged == 0 and mismatches == 0:
        return Found(lines=[header, "No cards on either side: nothing examined."],
                     status="INFO", fields=fields)
    if mismatches:
        lines.append(f"{mismatches} mismatch(es): " + ", ".join(
            f"{kind} {n}" for kind, n in counts.items() if n))
    else:
        lines.append("every card renders its denominated text")
    return Found(lines=[header] + lines,
                 status="FAIL" if mismatches else "PASS", fields=fields)
