bump: patch
ship: yes
kind: fixed

The NOTIFY channels gain a single source of truth (GR #2292, emergency). Five channels stand in the code — `gameright_domain`, `gameright_presentation`, `gameright_claims`, `gameright_relay`, `gameright_wake` — each defined in its own module, the design corpus naming four of them in passing and the presentation channel nowhere, so every surface improvised the vocabulary at its own boundary. The wake-surface piece now carries the registry whole: every channel with what fires it, who listens, the payload's form, and its purpose in one place, the journal generation's retired channel named as retired, and drift stated as its check — a channel in the code with no row, or a row with no channel, is drift against the code's five definitions.
