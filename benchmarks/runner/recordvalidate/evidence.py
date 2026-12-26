from __future__ import annotations
import json


def _validate_evidence(parser, raw: str, mechanism) -> None:
    """The evidence bundle's own shape: a JSON object naming the
    server, a non-empty catalog, the surface shape the catalog
    showed, the dispatched call, a successful round-trip, and the
    same mechanism the row names. Anything less is not evidence
    of the corrected bar's three legs."""
    try:
        evidence = json.loads(raw)
    except ValueError:
        parser.error("--env-mcp-evidence is not valid JSON — "
                     "record the bundle check-env printed, "
                     "unedited")
        return
    if not isinstance(evidence, dict):
        parser.error("--env-mcp-evidence must be the JSON object "
                     "check-env printed")
        return
    if not evidence.get("server_command"):
        parser.error("attach evidence names no server command "
                     "(server_command) — record the bundle "
                     "check-env printed, unedited")
    count = evidence.get("catalog_count")
    if not isinstance(count, int) or isinstance(count, bool) \
            or count < 1:
        parser.error("attach evidence shows no discoverable "
                     "catalog (catalog_count) — record the bundle "
                     "check-env printed, unedited")
    if not evidence.get("call_tool"):
        parser.error("attach evidence names no dispatched call "
                     "(call_tool) — record the bundle check-env "
                     "printed, unedited")
    # The bundle names the surface shape it ran against (#524):
    # the probe derives it from the catalog it held, and a bundle
    # without it would pool rows across the flat and restored
    # eras the summary cannot tell apart — the #482 instrument
    # rule's shape, applied to the surface. Rows already in the
    # record predate the field and are not rewritten.
    shape = evidence.get("surface_shape")
    if shape not in ("flat", "roots-actions"):
        parser.error("attach evidence names no surface shape "
                     "(surface_shape) — record the bundle "
                     "check-env printed, unedited")
    elif shape == "roots-actions":
        if not evidence.get("call_op"):
            parser.error("attach evidence on the roots-actions "
                         "surface names no dispatched op "
                         "(call_op) — record the bundle "
                         "check-env printed, unedited")
        roots = evidence.get("surface_roots")
        if not isinstance(roots, list) or not roots:
            parser.error("attach evidence on the roots-actions "
                         "surface names no roots (surface_roots) "
                         "— record the bundle check-env printed, "
                         "unedited")
    if not evidence.get("call_result") \
            or not evidence.get("call_result_sha256"):
        parser.error("attach evidence shows no successful "
                     "round-trip (call_result and "
                     "call_result_sha256) — record the bundle "
                     "check-env printed, unedited")
    if evidence.get("mechanism") != mechanism:
        parser.error(
            "attach evidence names mechanism "
            f"{evidence.get('mechanism')!r} but the row names "
            f"{mechanism!r} — the evidence and the mechanism on "
            "a verified row must be the same attach")
