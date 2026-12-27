# The context packet

Status: current plan
Read when: `look context`'s design — the bounded packet that replaces assembling routing docs by hand

`gameright look context <target>` assembles a bounded context packet for an area, system, or keyword — the rebuild of the demo's `slice.py` packet idea as one call instead of a multi-step ritual. It replaces assembling ~152 KB of routing docs by hand with a packet of a few KB.

## Sources

The declared sources are `design/routes.yaml`, `design/codemap.md` (or `design/code-map.md`), `generated/catalog.md`, `README.md`, `CONVENTIONS.md`, and every other Markdown file under `design/`, read from the resolved root — the project tree the working directory is in, or the tree `--root` names. A source that is absent is named in the packet header, never an error: the packet states what it could not read as part of its answer.

## Shape

The packet lists, in priority order: matching commands from the live registry, matching route entries (with their parent keys), matching codemap rows, matching doc sections, and file names containing the target. Per-section caps and a ~12 KB overall cap keep the packet small; the contract budget then shows the best of it on stdout and writes the full packet to the `_logs/look-context/` detail file named in the truncation note. Priority order is the design: when the cap cuts, what survives is the registry and the routes — the tree's own routing — before prose.

A target with no matches, or a root that does not exist, still returns a plain-words packet explaining what was searched and what was missing, with status INFO and exit 0 — the group's degradation rule, applied to the packet itself.

## The two packets

This is the keyword packet. The structured packet for the adopted door/row triage — one code-map row's door card, code-map row, and buildable queue, assembled from the declared row→door join — is `gameright doc roadmap batch --row <system>`, in the doc group. The two are not merged: the keyword packet answers "what touches this word anywhere in the tree's routing", the structured packet answers "what is this row's declared work", and each is bounded against its own question.
