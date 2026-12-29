from __future__ import annotations
from ..cisteps import _run_lines
from .read import Provisioning


def provisioning_note(provisioning: Provisioning | None) -> str | None:
    """The setup report's line for the provisioning, in the
    surface notes' voice — or None when the tree's
    aggregate declares nothing the job provisions or
    leaves unprovisioned, in which case there is nothing
    to say."""
    if provisioning is None:
        return None
    carried = []
    if provisioning.apt_packages:
        if provisioning.platform == "windows":
            carried.append(
                "verified standing on the runner, no apt "
                "form: " + ", ".join(provisioning.apt_packages)
            )
        elif provisioning.platform == "macos":
            carried.append(
                "Homebrew: " + ", ".join(provisioning.apt_packages)
            )
        else:
            carried.append(
                "apt: " + ", ".join(provisioning.apt_packages)
            )
    if provisioning.godot_version:
        carried.append(
            f"Godot {provisioning.godot_version} by the pinned fetch"
        )
    if (
        not carried
        and not provisioning.unprovisioned
        and not provisioning.requirements
    ):
        return None
    named = []
    if carried:
        named.append(
            "the external programs this tree's deps declarations "
            "name (" + "; ".join(carried) + ")"
        )
    if provisioning.requirements:
        named.append(
            "the tree's declared Python requirements "
            f"({provisioning.requirements})"
        )
    if named:
        line = "affected-tests: the job provisions " + " and ".join(named)
    else:
        # Only unprovisioned declarations stand (an
        # optional program no recipe covers): the lead
        # stands as it always has, the suffix names them.
        line = (
            "affected-tests: the job provisions the external "
            "programs this tree's deps declarations name"
        )
    if provisioning.requirements:
        line += (
            " before the selection runs, so the run exercises "
            "the suites in the environment they declare instead "
            "of failing on a bare runner (issues #907, #1435)"
        )
    else:
        line += (
            " before the selection runs, so the run exercises the "
            "suites' external-program tail instead of failing it on "
            "a bare runner (issue #907)"
        )
    if provisioning.unprovisioned:
        line += (
            ". Declared without a provisioning recipe, and not "
            "provisioned: "
            + ", ".join(provisioning.unprovisioned)
            + " — their commands degrade as their declarations say"
        )
    return line + "."


def _conditioned(
    step: list[str], condition: str | None
) -> list[str]:
    """A step under a condition: the condition line stands
    after the step's name line, the generated workflows'
    own placement (the carry probe's conditioned steps)."""
    if condition is None:
        return step
    return [step[0], condition, *step[1:]]


def provisioning_head(
    provisioning: Provisioning, condition: str | None = None
) -> list[str]:
    """The provisioning block's head: the runner-image step
    the apt archive cache's key reads. It stands only when
    apt packages stand — it serves the cache, and a job
    provisioning no apt package has no cache to key. Its
    duration class is the version report's (issue #259), so
    it stands with the job's other seconds-fast steps,
    ahead of the fetch it has no dependency on either way.
    """
    if not provisioning.apt_packages:
        return []
    if provisioning.platform in ("windows", "macos"):
        # The head serves the apt archive cache; the
        # windows form installs nothing by apt and the
        # macOS form installs with Homebrew, so no cache
        # stands and no head stands (issues #946, #2295).
        return []
    return _conditioned(
        [
            "      - name: Name the runner image (for the apt cache key)",
            "        id: runner-image",
            *_run_lines(
                'echo "version=$ImageVersion" >> "$GITHUB_OUTPUT"'
            ),
        ],
        condition,
    )
