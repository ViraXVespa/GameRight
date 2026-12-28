import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))







def job_steps(workflow: str) -> dict[str, list[str]]:
    """{job: [step text, ...]} for a generated workflow, in
    order — an indentation-based structural parse, like
    job_names: job keys at two spaces under `jobs:`, a step
    opens with six spaces and a dash.
    """
    lines = workflow.splitlines()
    start = lines.index("jobs:")
    jobs: dict[str, list[list[str]]] = {}
    job: str | None = None
    step: list[str] | None = None
    for line in lines[start + 1 :]:
        if line and not line.startswith(" "):
            break
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 2 and line.rstrip().endswith(":"):
            job = line.strip()[:-1]
            jobs[job] = []
            step = None
        elif indent == 6 and line.startswith("      - ") and job is not None:
            step = [line.strip()]
            jobs[job].append(step)
        elif indent > 6 and step is not None:
            step.append(line.strip())
    return {
        name: ["\n".join(parts) for parts in steps] for name, steps in jobs.items()
    }


def step_kind(step: str) -> str:
    """The ordering class of one emitted step: checkout /
    setup-python / cache / install are the setup prefix, in
    dependency-rank order; anything else is a work step.

    The install kind is the setup prefix's own install step,
    named — since issue #502 the prove job's fallback step
    also runs a pip install (the tree build's, into its
    scratch venv), and it is a work step, not the prefix.
    """
    if "actions/checkout@" in step:
        return "checkout"
    if "actions/setup-python@" in step:
        return "setup-python"
    if "actions/cache@" in step:
        return "cache"
    if "name: Install gameright (latest)" in step:
        return "install"
    return "work"


# The work steps the generator emits, duration-classified
# (issue #259). Classes are seconds, as orders of magnitude:
# each command is a local scan or validation, complete in
# seconds in this repo's own CI. A work step matching no
# entry here is unclassified, and the ordering tests fail.
WORK_STEP_CLASSES = {
    "pip show gameright": 5,  # the resolved-version report (issue #392)
    "Fetch the base ref for the diff": 10,  # the diff-driven jobs' base-ref fetch step, named by its step name (issue #337): since issue #2203 the prove step's own script also carries a git fetch (its push-form deepen loop), so the command text no longer names this step alone
    "gameright doc changelog check": 60,  # reads the PR diff, validates its entries
    "gameright doc roadmap check": 30,
    "gameright doc code-map check": 30,
    "gameright prove contracts --help": 5,  # a prove job's carry probe (issue #902): one --help against the installed build
    "run: |\ngameright prove contracts": 30,  # the contracts command stands alone as its step's script, so the needle names the run block — the probe's --help line cannot match it (issue #902)
    "gameright prove load-graph --help": 5,  # a prove job's carry probe (issue #902)
    "gameright prove load-graph --root": 30,
    "gameright doc task check": 30,
    "gameright prove file-cap --help": 5,  # a prove job's carry probe (issue #902)
    "gameright prove file-cap --root": 60,  # walks every file under the code roots
    "gameright prove script-cap --help": 5,  # a prove job's carry probe (issue #902)
    "gameright prove script-cap --root": 30,
    "gameright prove prove": 60,  # selects from the diff, then runs the selected checks
    "gameright prove affected-tests --help": 5,  # the affected-tests job's carry probe (issue #902): one --help against the installed build
    "$ImageVersion": 5,  # the affected-tests job's apt-cache key step (issue #907): names the runner image the cache key reads
    "godotengine/godot/releases": 60,  # the affected-tests job's Godot provisioning (issue #907): the pinned release fetch, checksum-verified
    "apt-get install": 120,  # the affected-tests job's declared-deps provisioning (issue #907): apt update plus the derived package set
    "pip install -r requirements.txt": 120,  # the affected-tests job's requirements provisioning (issue #1435): one pip install of the tree's declared file — a cold install of a suite's real requirements, the apt set's order
    "gameright prove affected-tests --root": 600,  # selects from the diff, then runs the selected tests themselves
    "Classify the changed paths": 10,  # the changes job's classification step (issue #1734): a diff read and a path walk
    "stands down on the classification": 600,  # the gated job's stood-down report step (issue #1734): stands in the run's place at the job's end, so it carries the run's class
    "gameright setup verify": 600,  # the generated-surfaces job's read (issue #1307): renders every declared surface twice in scratch worktrees
    "prove-tree-venv": 600,  # the prove job's registry-divergence fallback (issue #502): a venv build, a full tree install, then the umbrella again
}
