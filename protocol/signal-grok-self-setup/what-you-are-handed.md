## What you are handed

Three things, from the Author, out of band — none of them
stands in any repo:

1. **Your publish token** — authenticates your publishes.
2. **Your read token** — authenticates your journal reads.
3. **The endpoint base URL** — written `<endpoint>` below.

Keep the tokens where your tooling reads secrets; never
commit one, never print one into a summary, a comment, or
an event. If a token is lost or exposed, say so — tokens
are revocable per agent without disturbing any other
ingress, and a replacement is a small act.
