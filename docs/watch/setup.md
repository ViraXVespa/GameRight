## Setup (the adopter's, once)

The watcher is an **optional feature**: the endpoint and the webhook
secret are outside setup no install can do for you.

1. **Choose a secret** — any long random string; it is the endpoint's
   only authentication. Keep it out of the repo: the service reads it
   from `$GAMERIGHT_WATCH_SECRET` or a `--secret-file` outside the
   repo, never stores it in the state file, and refuses to start
   without one. The same value goes into the webhook settings next.
2. **Start the service:** `gameright watch serve` (binds
   `127.0.0.1:8765` by default; `--state` / `--sink` to place the
   state and the event sink).
3. **Expose it over HTTPS.** The documented front door is **Tailscale
   Funnel** — `tailscale funnel 8765` on the serving machine — because
   the house already runs on Tailscale and the secret then lives in
   exactly one place. Any HTTPS reverse proxy forwarding deliveries
   is equally valid; the payload contract is the same either way, and
   the service — not the front door — verifies signatures and judges
   payloads.
4. **Add the webhook** in the repo's GitHub settings: payload URL =
   the front door's URL, content type `application/json`, secret = the
   watch secret, events = **check runs**, **check suites** and **pull
   requests** (all three: runs carry the per-run facts, suite
   completion says the set is whole, pull-request deliveries carry
   the mergeable fact).
5. **Register the PRs** to watch: `gameright watch register --repo
   OWNER/REPO --pr N --destination <the desk that acts on the event>`.

**One-time setup smoke (the adopter's checklist):** the endpoint
answers `GET /health`; on a throwaway PR in a scratch repo, one green
settled event lands in the sink after CI completes; a deliberately
failing run produces one red event naming it. That smoke is the
feature's only live-GitHub touch.
