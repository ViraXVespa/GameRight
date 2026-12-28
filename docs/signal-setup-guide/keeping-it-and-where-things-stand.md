## Keeping it, and where things stand

- The serve is the deployment's life: when it is not
  running, nothing publishes and nothing reads, and the
  journal simply waits — no event is lost by the serve
  being down, because an event exists only once the
  journal has taken it.
- The deployment is a directory of files. Back it up as
  one; restore it as one; a second `gameright signal
  setup` over it refuses rather than layering over a
  standing chain.
- Each further surface is enrolled with its own
  credential (`gameright signal surface enroll`) and signs
  in with `gameright signal surface-setup`.
  `gameright signal surface revoke` removes one. An outside agent on its own machine,
  with no session files the house can read, joins by
  the publish door alone — its walk is
  [signal-grok-self-setup.md](../signal-grok-self-setup.md).
  A Grok Build desk, sessions on this machine under
  `~/.grok/sessions`, follows
  [signal-grok-build-setup.md](../signal-grok-build-setup.md)
  instead.
- The reference for everything this walk stood up —
  the envelope, the event registry, the derivations,
  the runtime path a deployment grows next — is
  [signal.md](../../design/signal.md).
