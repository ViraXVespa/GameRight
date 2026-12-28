"""The gist: the route's condensation in the design's
form (GR #2422, slice B) — one constrained call per
message, one line out, length-capped, standing inside
the route's discipline (screen in, the flag check on
the input, the gist, screen out). The raw input stands
whole at its origin; the gist is a rendering for
display, never the record.

Two condensers stand in this module:

- **The extractive clause condenser** (:func:`clause_gist`)
  — the route's standing form. TextRank over clauses
  under the word cap: the message's own clauses,
  ranked by their word overlap, taken whole in
  original order. It is the experiment's strongest
  standing candidate (GR #2422's record): over the
  test set in her register it held the cap on every
  specimen at ~zero cost and invented nothing — an
  extract cannot fabricate; its failures are cuts.
  It runs anywhere, deterministically, on the
  standard library alone.
- **The model condenser** (:class:`ModelGist`) — the
  design's small local model, called in the
  experiment's cured form: the fixed prompt, greedy
  decoding, the token cap, two torch threads (thread
  oversubscription on this CPU class is a thrash,
  priced on the experiment's record). It stands
  built and is engaged only where a caller names a
  model — the receive names one by its ``--gist-model``
  flag. Neither experiment candidate cleared the
  design's bar on the card's specimens (flan-t5-small
  fails outright; flan-t5-base is a truncating copier
  with fabrications standing on the record), and the
  model choice is the Author's, her eyeball the bar:
  this module carries the form, not the verdict. A
  named model that cannot load or run fails loudly
  at the call — no silent fallback stands in the
  route; the extractive form is the route's standing
  condenser, not a fallback the model drops to.

The line form is the route's, enforced here on every
condenser's output (:func:`gist_line`): one line,
within the word cap — so no condenser, present or
future, lands an over-cap or multi-line body in the
store.
"""
from __future__ import annotations
import math
import re


#: The gist's fixed prompt — the experiment's own
#: (GR #2422), verbatim: the design's call shape is a
#: fixed instruction, one per message, and the prompt
#: is part of the call's form, not a caller's choice.
GIST_PROMPT = (
    "Condense this message into one short line for viewers watching "
    "a work livestream. Say what is happening, plainly, in at most "
    "15 words.\n\nMessage: {text}"
)


#: The gist line's declared cap, in words: the line
#: the route stores and the page displays stands
#: within it, whoever condensed it — the design's
#: length cap, enforced by the route on every
#: condenser's output.
GIST_WORD_CAP = 15


#: The model call's output cap, in tokens — the
#: experiment's form, standing beside the word cap:
#: the call is bounded in tokens, the stored line in
#: words.
GIST_TOKEN_CAP = 32


#: The model call's torch thread count — the
#: experiment's cured form. The library's default
#: thread count oversubscribes this CPU class into a
#: thrash; two threads completed the experiment's
#: runs, and the count is part of the call's price,
#: not a detail.
MODEL_THREADS = 2


#: The clause condenser's stop words — the
#: experiment's set, verbatim: the words the ranking
#: ignores when it weighs a clause's overlap.
_STOP_WORDS = frozenset(
    "the a an and or but of to in on for with is are was were be been "
    "it its this that these those you your we i so too just now also "
    "really".split()
)


def _segment_clauses(text: str) -> list[str]:
    """The experiment's segmentation, whole: sentences
    split at their enders, clauses at commas,
    semicolons, colons, em dashes, and around
    parenthetical groups — each parenthetical its own
    clause, in sequence."""
    text = " ".join(text.split())
    pieces: list[str] = []
    pos = 0
    for match in re.finditer(r"\([^)]*\)", text):
        pieces.append(text[pos:match.start()])
        pieces.append(match.group(0))
        pos = match.end()
    pieces.append(text[pos:])
    clauses: list[str] = []
    for piece in pieces:
        for part in re.split(
                r"(?<=[.!?])\s+|(?<=[,;:])\s+|\s+—\s+|\s+--\s+", piece):
            part = part.strip().strip(",;:").strip()
            if part:
                clauses.append(part)
    return clauses


def _content_words(clause: str) -> list[str]:
    words = re.findall(r"[a-z0-9']+", clause.lower())
    return [word for word in words if word not in _STOP_WORDS]


def _clause_scores(clauses: list[str]) -> list[float]:
    """TextRank over the clauses: word-overlap
    similarity, PageRank at damping 0.85, iterated to
    convergence — the experiment's scoring form."""
    count = len(clauses)
    if count == 1:
        return [1.0]
    sets = [set(_content_words(clause)) for clause in clauses]
    lens = [max(len(_content_words(clause)), 1) for clause in clauses]
    sim = [[0.0] * count for _ in range(count)]
    for i in range(count):
        for j in range(count):
            if i == j:
                continue
            common = len(sets[i] & sets[j])
            if common:
                sim[i][j] = common / (
                    math.log(lens[i]) + math.log(lens[j]) + 1e-9)
    scores = [1.0 / count] * count
    for _ in range(100):
        new = []
        for i in range(count):
            rank = 1 - 0.85
            total = 0.0
            for j in range(count):
                denom = sum(sim[j])
                if denom > 0:
                    total += sim[j][i] / denom * scores[j]
            new.append(rank + 0.85 * total)
        if max(abs(new[i] - scores[i]) for i in range(count)) < 1e-5:
            scores = new
            break
        scores = new
    return scores


def clause_gist(text: str, *, cap: int = GIST_WORD_CAP) -> str:
    """The extractive clause condenser: the message's
    clauses ranked by TextRank, taken whole in rank
    order under the cap and restored to their original
    order for display. A message standing within the
    cap returns whole. When the greedy pass leaves at
    most half the cap filled, one higher-ranked clause
    skipped for size alone is trimmed at a word
    boundary to the remaining budget — the standing
    extract's own form for an over-budget piece.
    Deterministic: the same input gists to the same
    line, every time, and every word of the line
    stands in the input — an extract cannot invent."""
    clauses = _segment_clauses(text)
    if sum(len(clause.split()) for clause in clauses) <= cap:
        return " ".join(text.split())
    scores = _clause_scores(clauses)
    order = sorted(range(len(clauses)), key=lambda i: -scores[i])
    chosen: set[int] = set()
    trimmed: dict[int, str] = {}
    used = 0
    for i in order:
        words = len(clauses[i].split())
        if used + words <= cap:
            chosen.add(i)
            used += words
    if used <= cap // 2:
        for i in order:
            if i not in chosen and len(clauses[i].split()) > cap - used:
                keep = cap - used
                if keep >= 3:
                    trimmed[i] = " ".join(clauses[i].split()[:keep])
                    chosen.add(i)
                    used += keep
                break
    parts = [trimmed.get(i, clauses[i]) for i in sorted(chosen)]
    gist = ""
    for k, part in enumerate(parts):
        if k == 0:
            gist = part
        elif parts[k - 1].endswith((".", "!", "?")):
            gist += " " + part
        else:
            gist += ", " + part
    if min(chosen) != 0 and gist and gist[0].islower():
        gist = gist[0].upper() + gist[1:]
    if gist and not gist.endswith((".", "!", "?")):
        gist += "."
    return gist


def cap_line(text: str, *, cap: int = GIST_WORD_CAP) -> str:
    """The line form, enforced: whitespace collapsed
    to one line, and a line over the cap trimmed at a
    word boundary to it. The cap is the route's
    contract, not each condenser's promise — a
    condenser that returns more is cut to the form,
    so the store never holds an over-cap body."""
    words = text.split()
    if len(words) <= cap:
        return " ".join(words)
    return " ".join(words[:cap])


def gist_line(text: str, condenser=None) -> str:
    """One message through the gist step: the named
    condenser, or the route's standing extractive
    clause condenser when none is named, its output
    brought to the line form. A condenser is any
    callable taking the screened input and returning
    a line; the cap stands over all of them."""
    condense = clause_gist if condenser is None else condenser
    return cap_line(condense(text))


def _load_model_runner(model_ref: str):
    """The model call's standing load: the experiment's
    apparatus form — the tokenizer and the
    sequence-to-sequence model from the named ref (a
    local directory, or a name the local cache
    carries), the thread count set before the load,
    greedy generation under the token cap. The model
    stack's imports stand inside this call: the route
    imports clean on a machine with no model stack at
    all, and a machine that names a model it cannot
    load hears the failure at the receive that
    engaged it, not at import."""
    try:
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    except ImportError as exc:
        raise RuntimeError(
            "the model stack is not installed on this machine: "
            "the model gist needs the gameright-signal[gist] "
            "extra (torch and transformers)") from exc

    torch.set_num_threads(MODEL_THREADS)
    tokenizer = AutoTokenizer.from_pretrained(model_ref)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_ref)
    model.eval()

    def run(prompt: str) -> str:
        inputs = tokenizer(
            prompt, return_tensors="pt", truncation=True, max_length=512)
        with torch.no_grad():
            ids = model.generate(
                **inputs, max_new_tokens=GIST_TOKEN_CAP,
                do_sample=False)
        return tokenizer.decode(ids[0], skip_special_tokens=True)

    return run


class ModelGist:
    """The model condenser: one constrained call per
    message to a small local model — the fixed
    prompt, one line out, the route's cap over the
    output. The model loads lazily at the first call
    and stands loaded for the condenser's life. A
    load or a call that fails raises, naming the
    model ref: the route carries no silent fallback,
    so a surface that names a model it cannot run
    hears so in plain words at its receive."""

    def __init__(self, model_ref: str, *, loader=None):
        self.model_ref = model_ref
        self._loader = _load_model_runner if loader is None else loader
        self._run = None

    def __call__(self, text: str) -> str:
        if self._run is None:
            try:
                self._run = self._loader(self.model_ref)
            except Exception as exc:
                raise RuntimeError(
                    f"the gist model {self.model_ref!r} could not "
                    f"be loaded: {exc}") from exc
        return self._run(GIST_PROMPT.format(text=text))
