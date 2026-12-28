bump: major
ship: yes
kind: security

Surface authentication uses one GitHub App, `gameright-signal`, and reads every surface's identity from the layer's new `surfaces` table (issue #2322, the Author's single-App ruling). The table stands four rows: `muse`, `grok-cli` (the local surface), `grok-build` (the cloud agent) and `grok-bot`. `gameright signal surface app` configures the App on the deployment's host. `gameright signal surface-setup` signs a surface in and generates its verifier in a 0600 file; `gameright signal surface enroll --verifier-hash` stores only the hash on the surface's row. The serve checks GitHub's owner attestation first, then the declared surface's row, and takes the desk from that row. Grok Build keeps its OIDC identity token. The local Grok driver and its setup guide now carry the Grok CLI name.
