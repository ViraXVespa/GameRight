bump: minor
ship: yes
kind: changed

The runtime poller's retirement: emissions take the serve route (issue #2820). `signal emit` no longer appends its record to a deployment's emissions file for a poller to carry. The wrapper derives the record's event in the act, through the shipped deriver, and publishes it through the serve's signed `/events` route under the emitting surface's credential — the carriage the deliveries ride. The act reports the serve's answer, or fails in plain words having written nothing; a named `--file` is refused as the retired route's signpost, and `--serve-url` / `--surface` name the route's terms where the surface configuration's standing form does not. The design documents and the setup steps describe the carriage as it stands.
