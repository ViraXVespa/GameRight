from __future__ import annotations

from gameright.core.surfacecredential import GITHUB_DEVICE


class DomainHandlerBundle:
    """The credential-bundle route (GR #2464), composed
    into the domain handler beside the self-declaration:
    POST /surfaces/credential-bundle answers a verified
    github-device presentation with the one App's
    credential bundle — its client ID and its client
    secret — provisioned over the signed channel the
    presentation just proved.

    The supply is part of the install (the Author's
    ruling, 2026-12-29): the secret never ships in the
    package and never travels a record or a hand; it
    rides the enrolment the install already performs.
    The route rides the standing verification, so the
    presentation it answers is a verified presentation
    in the standing form — and where it is the
    instance's first, enrolment completes in that same
    act, before the bundle is composed. The bundle
    answers the presenting instance alone: the route
    takes no key in its path or body, so a bundle for
    another instance is not a request it can be given.
    """

    def _post_surface_credential_bundle(self) -> None:
        agent = self._agent()
        if agent is None:
            self._send(401, {"error": "a credential verifying the declared surface is required"})
            return
        if self._surface["credential"] != GITHUB_DEVICE:
            self._send(403, {
                "error": f"{agent} presents by {self._surface['credential']}:"
                         " the credential bundle provisions a github-device"
                         " surface's store, and the cloud-oidc method holds"
                         " no store and mints its tokens per request — there"
                         " is nothing for the App's secret to sustain"})
            return
        app = self.__class__._serve.surfaces.app()
        if app is None:
            self._send(503, {
                "error": "the serve holds no App configuration"
                         " to provision a credential bundle from"})
            return
        self._send(200, {"client_id": app["client_id"],
                         "client_secret": app["client_secret"]})
        return
