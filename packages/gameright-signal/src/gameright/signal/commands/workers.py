from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found
from ..setup import load_deployment
from .common import _emit


def wake_script_cmd(ctx) -> tuple[str, dict]:
    """Generate one desk's wake hook (GR #1565): the generic
    script and the worker instruction, from the desk's
    registry entry in the typed store. The desk must stand
    registered with its chat — the hook's delivery field
    addresses that chat, and a hook for an unregistered desk
    would wake nobody, so the command refuses rather than
    generating a silent one."""
    from ..deliveries import wake_prompt, wake_script
    from ..typedstore import open_typed_store

    desk = str(getattr(ctx.args, "desk", "") or "").strip()
    if not desk:
        return _emit(ctx, Found(lines=["name the desk (--desk)"],
                                status="FAIL", fields={"ok": False}))
    deployment = getattr(ctx.args, "deployment", None)
    config: dict = {}
    store_ref = None
    if deployment:
        config = load_deployment(deployment)
        # The store's home is the deployment's database: the
        # domain record names it under "domain" (GR #2037).
        store_ref = config.get("domain")
    if not store_ref:
        return _emit(ctx, Found(
            lines=["name a deployment (--deployment DIR): the desk "
                   "registry stands in the deployment's domain layer"],
            status="FAIL", fields={"ok": False}))
    store = open_typed_store(store_ref)
    chat_id = store.desk_chat(desk)
    store.close()
    if not chat_id:
        return _emit(ctx, Found(
            lines=[f"the desk registry names no chat for {desk} — register the desk "
                   "in the typed store (typed_desks) before generating its wake hook"],
            status="FAIL", fields={"ok": False, "desk": desk}))
    endpoint = (getattr(ctx.args, "endpoint", None)
                or config.get("wake_endpoint")
                or "http://127.0.0.1:18790")
    token_file = getattr(ctx.args, "token_file", None)
    if not token_file and deployment:
        token_file = str(Path(deployment) / "orchestrator.token")
    if not token_file:
        return _emit(ctx, Found(
            lines=["name the token file the script reads (--token-file)"],
            status="FAIL", fields={"ok": False, "desk": desk}))
    script = wake_script(desk, endpoint, token_file)
    prompt = wake_prompt(desk)
    lines = [
        f"wake hook for {desk}: delivery addressed to chat {chat_id}",
        "--- hook script (the hook's script field) ---",
        *script.splitlines(),
        "--- worker instruction (the hook's prompt field) ---",
        prompt,
    ]
    return _emit(ctx, Found(lines=lines, status="PASS",
                            fields={"desk": desk, "chat_id": chat_id,
                                    "endpoint": endpoint}))
