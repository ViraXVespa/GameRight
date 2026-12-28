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
- Each further surface signs in with
  `gameright signal surface-setup` and enrols at its
  first verified presentation — the serve stores its
  verifier hash from the presentation itself, and no
  host act enrols it.
  `gameright signal surface revoke` removes one. An outside agent on its own machine,
  with no session files the house can read, joins by
  the publish door alone — its walk is
  [signal-grok-self-setup.md](../signal-grok-self-setup.md).
  A Grok CLI desk, sessions on this machine under
  `~/.grok/sessions`, follows
  [signal-grok-cli-setup.md](../signal-grok-cli-setup.md)
  instead.
- The reference for everything this walk stood up —
  the envelope, the event registry, the derivations,
  the runtime path a deployment grows next — is
  [signal.md](../../design/signal.md).
