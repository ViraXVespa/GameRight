"""A surface registry over a fake GitHub, for serve tests."""
from __future__ import annotations

import base64
import io
import json
import urllib.error
from pathlib import Path

from gameright.core import surfacecredential as cred
from gameright.signal.surfaceauth import SurfaceRegistry


class FakeGitHub:
    def __init__(self):
        self.tokens: dict[str, tuple[str, str]] = {}
        self.calls = 0

    def __call__(self, request, timeout=None):
        self.calls += 1
        client_id = request.full_url.split("/")[-2]
        basic = base64.b64decode(request.get_header("Authorization").split()[1]).decode()
        token = json.loads(request.data)["access_token"]
        app, login = self.tokens.get(token, ("", ""))
        if app != client_id or basic != f"{client_id}:secret-{client_id}":
            raise urllib.error.HTTPError(request.full_url, 404, "nf", {}, None)
        return io.BytesIO(json.dumps({"app": {"client_id": app}, "user": {"login": login}}).encode())


def registry(root, *surfaces, desk: str = ""):
    """(registry, {surface: signed headers})."""
    github = FakeGitHub()
    reg = SurfaceRegistry(Path(root) / "surfaces.json", opener=github)
    signed = {}
    for name in surfaces or ("gameright",):
        client_id = f"Iv1.{name}"
        reg.enroll(name, {"shape": "cloud", "desk": desk or name, "credential": cred.GITHUB_DEVICE,
                          "client_id": client_id, "client_secret": f"secret-{client_id}", "owner": "Owner"})
        token = f"ghu_{name}"
        github.tokens[token] = (client_id, "owner")
        signed[name] = cred.headers({"surface": name}, token)
    reg.github = github
    return reg, signed


def signed_in(root, surface: str = "gameright", serve_url: str = "http://127.0.0.1:8790",
              desk: str = "") -> str:
    """A signed-in surface configuration; returns its path."""
    path = Path(root) / f"{surface}.json"
    cred.write_private(path, {"surface": surface, "shape": "cloud", "desk": desk or surface,
                              "serve_url": serve_url, "credential": cred.GITHUB_DEVICE,
                              "client_id": f"Iv1.{surface}"})
    cred.write_private(cred.credential_path(path), {"access_token": f"ghu_{surface}"})
    return str(path)

# A throwaway RSA key used only to sign test identity tokens.
TEST_N = int(
    "adb7b1bedd16aeb4dbb567a3e916786d1e2806019fa756a340e7107f0821564f"
    "6df10314f83f99f96420fa93d28365b1ea684ae1bfca0756a250b67b50e2318a"
    "c6b0d6dd1cbbe0ffe305df54bf06458ed1c3c6d00b562554a1b8e2288b10a3f3"
    "ee3e5c1380b60b03779e94f22a23e95a0775b789dc9a66f8235c2e9404fec0d6"
    "dc8027ddcd947242ee4bda35de2aa411dcfdca73ffd682e7a00ab7729afc668f"
    "dbd0d8d0bb842527ca6b592ba4487d2f0805b93d93a7dc78dcbe3bd968a762d2"
    "a43f9925a75bc7cd5aaf202c40330ffe345ed30df0d53cdf8c0b5cb9d11f1b5a"
    "2b94d8eb48805b995b8b2f4ee803b9fa5d593e4df8191a7671cf3a0bff3f2f3d", 16)
TEST_D = int(
    "03a4b3232422ea261be789956bf98f2c06b26331dc85d770d4172486ed863977"
    "b0001a86f18fefec4597d5798d3439494a77c67e4695f7a26f040f57b5c210b4"
    "eee6dd92c49c02238bc0df46b93ce9ef8d61b4453fbf9e47d09e7e8bc822e0b5"
    "687d41541d627407ae1612dca35a9e75c76b461eab94476d93dc4693cf2902a5"
    "561fcfeea0587fdac8bc159ae8f71aa37718365d720fc627463389a16b6ca7af"
    "308d334ed07680a660005af28643bea2950d3a930c41306c38c3965a95630ca8"
    "d2e22850de5057503fe763f5520e5b1f21a5d5cbdf7abc6405d63160b0ec6aa5"
    "866eb6f84f84558f57c3263662c084039376be02e9677d6ead4a5d03282a1817", 16)
