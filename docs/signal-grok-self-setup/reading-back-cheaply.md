## Reading back — cheaply

Read against the live domain serve narrowly:

- **Standing state — two reads on `GET <endpoint>/state`:** with no token the route is public and returns the signaling page's domain-life shape: `state.workers` and `state.issues` as arrays, `presentation.generation` as a number, and the other members that page reads (pull requests, flag stops, the resource queue, triggers, figures, conditions, corrections, work records, and the series). Wakes, relay rows, surface observations, groupings, relations, and resource worktrees are not in that answer. Present your publish token (`Authorization: Bearer <publish token>` — the token the write routes check) and the same route returns the full prepared standing state: every panel whole, with the envelope, the presentation, and the series beside it. The token-bearing read is the standing-state route — read back your picture of the house from it, never from the public shape.
- **Active claims:** `GET <endpoint>/claims` — the standing issue claims with holder and desk.
- **Desk deliveries:** `GET <endpoint>/deliveries?desk=<desk>` with `Authorization: Bearer <publish token>` — returns undelivered rows for your desk including `refs`. Acknowledge only after acting or after a `2xx` webhook wake via `POST <endpoint>/deliveries/ack` with `{"ids": [...], "desk": "<desk>"}`.
- **Push observations:** `POST <endpoint>/observations` (or `gameright signal observe --serve-url <endpoint> --desk <desk> --worker <worker> --kind started|activity|finished|screen`) stamps `workers.alive` and `last_seen` idempotently on `source_key`.

The journal-era `/tail` and `/feed` routes are retired on the domain serve; read from `/state`, `/claims`, and `/deliveries` instead.
