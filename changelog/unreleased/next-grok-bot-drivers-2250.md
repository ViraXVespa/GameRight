bump: minor
ship: yes
kind: added

Added dedicated Grok Bot Surface Adapter drivers (`GrokBotIngestion` and `GrokBotRealization`, registered under surface `grok-bot`) and automatic setup tooling for future Grok Bot environments (issue #2250, refs #1955, #2006). The domain serve now exposes an authenticated `POST /observations` route writing through `DomainSurfaceSink` with idempotent `source_key` deduplication and worker liveness stamping, returns `refs` on `GET /deliveries`, and accepts optional `desk` scoping on `POST /deliveries/ack`. Added `gameright signal grok-bot-setup` (generating a `0600` HMAC secret file and `grok-bot-driver.json` bundle without printing secrets) and `gameright signal observe`, and updated `docs/signal-grok-self-setup/` to the live domain serve routes.
