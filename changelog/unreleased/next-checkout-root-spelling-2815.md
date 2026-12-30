bump: patch
ship: yes
kind: fixed

The standing landing act's checkout-root flag answers to the spelling its callers carry (issue #2815). The LandingConsumer cranks `watch land` with `--checkout-root`, and the act's own help prose carries the hyphenated spelling, but the registration stood as `checkout_root`, so argparse built `--checkout_root` and every wired crank refused at the parser — while the root stood wired, the landing act landed nothing (DD #3131's deployment course). The registration now carries the hyphenated name, the one spelling that stands: the underscore form is retired, not kept beside it, and no caller anywhere passes it — the consumer and the prose carry the hyphen, and the handler reads the parsed value by its attribute, which the parser derives from the hyphenated name unchanged. Specimens pin the standing form: the crank's help renders the hyphenated spelling alone, the consumer's exact invocation parses to the root it names, and the retired spelling refuses.
