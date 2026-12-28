bump: minor
ship: yes
kind: fixed

The domain serve's reads carry a time bound (GR #1642, the door-silence cure). Every statement on a connection the serve's read seam hands out — the state, series, verdict, claims, and deliveries reads, the health probe, and the acts riding them — now runs under a thirty-second `statement_timeout` set at the connection's opening. A statement that runs past the bound, as a composing read at a busy head once held the journal serve's door without limit, is cancelled by the store and answered through the routes' standing named refusal: a 503 with the state named, inside the bound, while `/health` and the serve's other paths keep answering. The presentation refresher's ear stands outside the bound — its poll is a driver wait, and the composition it drives is bounded by its own cycle forms.
