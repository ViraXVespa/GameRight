"""The read-only posture's stated forms for the prove, lint, shot, media, img, ship, doc and setup groups."""
from __future__ import annotations

from .forms import (
    READ,
    READ_FORM,
    STAND_DOWN,
    GATE,
    HANDLER,
    DEFERRED,
    Entry,
    _form,
    _down,
    _handler,
    _DRY,
    _NO_SAVE,
    _SAVE_FORM,
    _DRY_FORM,
    _ACTION_DRY_FORM,
)


EARLY: dict[str, Entry] = {
    # prove — the baseline savers write only on a save run; the
    # read form is the check itself with the save argument
    # cleared. affected-tests writes only its CI emission.
    "prove affected-tests": _form(
        (("emit_ci", None),), "the judgement, without the CI emission"
    ),
    "prove baselines": _form((("save", False),), "the baselines read, unsaved"),
    "prove conditional-deps": _form(
        (("exercise", False),), "the declaration judged, unexercised"
    ),
    "prove docs-size": _form(_NO_SAVE, _SAVE_FORM),
    "prove file-cap": _form(_NO_SAVE, _SAVE_FORM),
    "prove script-cap": _form(_NO_SAVE, _SAVE_FORM),
    "prove warnscan": _form(_NO_SAVE, _SAVE_FORM),
    # lint — the GDScript hygiene writers; each has a read-only
    # mode (a dry run; requal's is its check mode).
    "lint blanks": _form(_DRY, _DRY_FORM),
    "lint move": _form(_DRY, _DRY_FORM),
    "lint requal": _form((("check", True),), "the check mode"),
    "lint split": _form(_DRY, _DRY_FORM),
    "lint pysplit": _form(_DRY, _DRY_FORM),
    # shot — the capture and render writers stand down; the
    # argument-decided commands take their read forms. textsize's
    # transform clears its output image only: a call in its
    # capture form (no --from-dir) still writes after the
    # transform and stands down by the gate's re-judgement.
    "shot campaign": _form(_DRY, _DRY_FORM),
    "shot capture": _down("The shot capture surface", "its captures"),
    "shot crop": _down("The shot crop surface", "its image writes"),
    "shot diff": _form(
        (("out", None),), "the report, without the output image"
    ),
    "shot flow": _down("The shot flow surface", "its flow captures"),
    "shot fullmap": _down("The shot fullmap surface", "its map writes"),
    "shot movie": _form(_DRY, _DRY_FORM),
    "shot protocol-emit": _down(
        "The shot protocol-emit surface", "its protocol writes"
    ),
    "shot review": _down("The shot review surface", "its review writes"),
    "shot show": _down("The shot show surface", "its writes"),
    "shot textsize": _form(
        (("out", None),),
        "the measurement report, without the output image",
        what="The shot textsize surface",
        act="its capture",
    ),
    "shot timeline": _form(_DRY, _DRY_FORM),
    "shot tutorial": _form(
        (("run", False),), "the manifest check, without the capture"
    ),
    "shot zoom": _down("The shot zoom surface", "its image writes"),
    # media — the renders write files; sfx takes its dry run;
    # clip's writing ops and composite's build have no argument
    # transform that reaches a read (composite's --verify names
    # an image the caller supplies — the gate invents no input),
    # so their writing forms stand down.
    "media animatic": _down("The media animatic surface", "its film writes"),
    "media book": _down("The media book surface", "its book writes"),
    "media capture-review-media": _down(
        "The capture-review-media surface", "its capture writes"
    ),
    "media clip": _down("The media clip surface", "its clip writes"),
    "media composite": _down(
        "The media composite surface", "its composite build"
    ),
    "media frames": _down("The media frames surface", "its frame writes"),
    "media letter": _down("The media letter surface", "its lettering writes"),
    "media seqextract": _down(
        "The media seqextract surface", "its still writes"
    ),
    "media sfx": _form(_DRY, _DRY_FORM),
    # img — key and remap write images; compare writes only its
    # heatmap, so its read form is the report without it.
    "img compare": _form(
        (("heatmap", None),), "the report, without the heatmap"
    ),
    "img key": _down("The img key surface", "its image writes"),
    "img keytest": _form((( "make_truth", False),), "the golden-set check, truths kept"),
    "shot bake": _form((( "list", True),), "the step listing, nothing run"),
    "prove unused": _form((( "plan_out", None),), "the chunk view, no plan block written"),
    "prove chunk-finish": _form((( "plan_out", None),), "the chunk finish phases, no plan block written"),
    "img remap": _down("The img remap surface", "its image writes"),
    # ship — exports and publishing write; mips reads in its
    # check mode.
    "ship export": _down("The ship export surface", "its export"),
    "ship mips": _form((("check", True),), "the check mode"),
    "ship notes": _down("The ship notes surface", "its notes writes"),
    "ship pages-hash": _form((( "out", None),), "the hash read, no stamp written"),
    "ship postexport": _down(
        "The ship postexport surface", "its post-export acts"
    ),
    # doc — the writers are action-polymorphic and every writer
    # honours --dry-run, so a writing action takes its dry run;
    # the roadmap's wiring stands in its handler (issue #944),
    # including — from this build — its diagnose --fix, which
    # applies the remedies the render performs and so stands
    # down with the acting actions; diagnose without --fix is
    # the handler's read form and proceeds.
    # The MCP server writes nothing itself: it serves, and its
    # calls re-enter dispatch and are governed call by call —
    # its read form is the serving itself, deferred at the gate.
    # mcp-verify launches a server and probes it: no read form
    # stands for the launch, so it stands down. mcp-providers'
    # enumerate writes the declaration file; its list and check
    # actions read and proceed per call.
    "doc changelog": _form(_DRY, _ACTION_DRY_FORM),
    "doc code-map": _form(_DRY, _ACTION_DRY_FORM),
    "doc mcp": Entry(READ_FORM, DEFERRED),
    # A refresh fast-forwards the checkout the serve named. The
    # read form clears that flag and only reads.
    "doc mcp-fresh": _form(
        (("refresh", False),), "the read, without a refresh"
    ),
    "doc mcp-providers": _down(
        "The mcp-providers surface",
        "the enumeration's write into the declaration file",
    ),
    "doc mcp-verify": _down(
        "The mcp-verify surface", "its launched-server probe"
    ),
    "doc new": _form(_DRY, _DRY_FORM),
    "doc patch": _form(_DRY, _DRY_FORM),
    "doc prune": _form((("apply", False),), "the prune listing, unapplied"),
    "doc roadmap": _handler(STAND_DOWN),
    "doc task": _form(_DRY, _ACTION_DRY_FORM),
    "doc tunable": _form(_DRY, _ACTION_DRY_FORM),
    # setup — ci's read form is its drift check, hooks' its
    # hook check, merge-driver's its listing, proof's its
    # unrecorded read. The starter is
    # wired in its handler (see the module docstring): its
    # classify and check forms read, a posture-naming run is
    # the change act, any other lay-down stands down.
    "setup ci": _form((("check", True),), "the drift check"),
    "setup consolidate": _down(
        "The consolidation surface", "its stamps, renders and commit"
    ),
    "setup generate": _down(
        "The pre-PR generation surface", "its pull, remake and staging"
    ),
    "setup hooks": _form((("check", True),), "the hook check"),
    "setup merge-driver": _form((("list", True),), "the driver listing"),
    "setup merge-render": _down(
        "The merge render surface", "its renders and the commit"
    ),
    "setup pretool": _form((("check", True),), "the hook check"),
    "setup proof": _form(
        (("record", False), ("run", False)), "the proof read, unrecorded"
    ),
    "setup starter": _handler(STAND_DOWN),
}
