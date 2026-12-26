from __future__ import annotations
from gameright.core.registry import Arg, Command, Registry
from .standup import _cmd


def _register_4(registry: Registry) -> None:
    registry.register(_cmd(
        "staffing",
        "The pool-staffing signal (issue #1056): one evaluation — fire when a pool's open worker set stands below its standing order with buildable work unstaffed.",
        "staffing_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its journal, inbox, and staffing_pools)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("pools", help="Pools record file (JSON); default: the deployment's staffing_pools."),
            Arg("state", help="Episode state file (default: staffing-state.json beside the deployment or journal)."),
            Arg("inbox", help="Signal inbox JSONL (default: the deployment's)."),
            Arg("board", help="Board source: journal (the typed store — the evaluation derives from the chain's own record at zero GitHub calls; the default, or the deployment's staffing_board) or live (the boards read fresh through the CLI source)."),
        ),
    ))
    registry.register(_cmd(
        "wake-script",
        "Print the generic event-to-chat wake hook for one desk (issue #1565): the platform hook's script and worker instruction, generated from the desk's registry entry — the script asks the serve for the desk's undelivered delivery rows and wakes with them; delivery state stands in the store, never in a cursor file.",
        "wake_script_cmd",
        args=(
            Arg("deployment", help="Deployment directory (reads its journal for the desk registry, and its endpoint)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("desk", help="The desk to generate the wake hook for."),
            Arg("endpoint", help="The serve's base URL (default: the deployment's, else http://127.0.0.1:18790)."),
            Arg("token-file", help="The token file the script reads its publish token from (default: the deployment's orchestrator token)."),
        ),
    ))
    registry.register(_cmd(
        "handover",
        "Generate a seat's handover brief from the records alone.",
        "handover_cmd",
        args=(
            Arg("repos", help="Comma-separated repos to read."),
            Arg("deployment", help="Deployment directory (for the journal)."),
            Arg("journal", help="Journal path (without --deployment)."),
            Arg("sub-contact", help="The desk/sub-contact the brief is for."),
            Arg("worker", help="The worker the brief is for."),
            Arg("gates", help="Gates registry file to read gates from."),
        ),
    ))
    registry.register(Command(
        name="capture-review", group="signal",
        help="Capture the signaling page's review set: its named views — the scene at its three depths, a worker's flyout, the panel standing, every trigger's card, the panel expanded — photographed in one run at the Author's screen target (720x1600 device px), stamped with the build they are of, filed as one set with its manifest (issue #1238).",
        handler="gameright.signal.capturereview:capture_review",
        args=(
            Arg("set", required=True, help="The set's name: its folder under --out, swapped in whole when the run completes."),
            Arg("build", required=True, help="The build head (or state name) the captures are of: stamped on every capture and the set's manifest. With --root, a head given as a sha must match the tree's HEAD."),
            Arg("url", help="The page to capture (default: the published signaling page)."),
            Arg("root", help="A local build tree instead of a URL: its site/ is served on a loopback port and its signaling page captured, against the same live feed the page itself reads."),
            Arg("out", help="The review folder the sets land in (default: ~/workspace/gameright-chat, the desk's standing capture folder)."),
            Arg("target", default="720x1600", help="The capture target in device pixels, WxH (default: 720x1600, the Author's screen target)."),
            Arg("dpr", type="int", default=2, help="The device pixel ratio the target is photographed at (default: 2); the target must divide by it exactly."),
            Arg("wait", type="int", default=700, help="Milliseconds to let the page settle after each state change before its capture (default: 700)."),
        ),
    ))
    registry.register(_cmd(
        "token",
        "List or revoke the deployment's one publish token. issue refuses: one token per deployment; surfaces share that bearer and name themselves with --desk and --worker.",
        "token_cmd",
        args=(
            Arg("action", kind="positional", help="issue | revoke | list."),
            Arg("agent", help="Agent name (for issue/revoke)."),
            Arg("tokens", help="Token file path."),
            Arg("deployment", help="Deployment directory (reads its token file)."),
        ),
    ))
    registry.register(_cmd(
        "queue-resources",
        "List the resource queue system's config entries (issue #1726): each resource, its cap, its setting, and the classes it accepts.",
        "queue_resources_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries — the GPU and heavy-CPU resources)."),
        ),
    ))
    registry.register(_cmd(
        "queue-submit",
        "Submit one job to a resource's queue (issue #1726). The payload stands complete at entry or the submit refuses, naming the bad value; --wait waits on the job and reports its outcome.",
        "queue_submit_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries)."),
            Arg("resource", required=True, help="The resource entry's name, e.g. gpu or heavy-cpu."),
            Arg("title", required=True, help="The job's title — the work the queue is holding."),
            Arg("by", required=True, help="The submitter the record names."),
            Arg("job-class", required=True, help="The job's declared class; the entry's config names the classes it accepts."),
            Arg("job-command", help="The job's command, run through the platform shell. (Named job-command: the CLI's own grammar holds the bare word.)"),
            Arg("cwd", help="The job's working directory; it must stand at submit."),
            Arg("issue", help="The issue the job serves, e.g. DepthDriver#2340."),
            Arg("door", help="The door the job serves — the job's address is its door.job."),
            Arg("priority", type="int", default=0, help="A higher number admits ahead of lower ones (default 0: strict submission order)."),
            Arg("wait", kind="flag", help="Admit and wait on the job, reporting its outcome and exit code."),
            Arg("timeout", type="float", help="The wait's bound in seconds (default: no bound)."),
        ),
    ))
    registry.register(_cmd(
        "queue-status",
        "A resource queue's face (issue #1726): its setting stated, its tenant and waiting named — or, with --job, one job's record.",
        "queue_status_cmd",
        args=(
            Arg("config", help="Queue config JSON (default: the packaged entries)."),
            Arg("resource", required=True, help="The resource entry's name."),
            Arg("job", help="One job id: read its record instead of the queue's face."),
        ),
    ))
