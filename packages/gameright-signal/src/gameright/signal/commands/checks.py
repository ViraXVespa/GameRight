from __future__ import annotations
from gameright.core.found import Found
from ..setup import load_deployment
from .common import _emit, _split


def gh_access_cmd(ctx) -> tuple[str, dict]:
    """The GitHub access token's standing read (GR #1586,
    ghaccess.py): the setup route's verification act for the
    token component — the host's access classified from
    `gh auth status` plus one bounded read per watched repo
    (the deployment's declared repos, or --repos). The named
    state stands in the output whatever the host's standing;
    the token's value is never read — the account login is
    the most the read names."""
    from ..ghaccess import read_access, render_access

    deployment = getattr(ctx.args, "deployment", None)
    if deployment:
        config = load_deployment(deployment)
        repos = [str(repo) for repo in config.get("repos", [])]
    else:
        repos = _split(getattr(ctx.args, "repos", ""))
    read = read_access(repos)
    return _emit(ctx, Found(
        lines=render_access(read),
        status="PASS" if read.state == "standing" else "FAIL",
        fields={
            "state": read.state,
            "account": read.account,
            "repos_read": list(read.read_back),
            "repos_unreadable": list(read.unreadable),
            "ok": read.state == "standing",
        },
    ))
