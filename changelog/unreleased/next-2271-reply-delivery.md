bump: patch
ship: yes
kind: changed

The reply is a delivery (issue #2271, slice 3): the
delivery write gains the reply form — a return addressed
to the original delivery's sender, derived from its row
by the write and resolved through the standing address
path, carrying the original delivery's id in its refs
under the reply_to key. `signal deliver` takes the form
through --reply-to; an original standing as no row, an
original standing sender-less, and an address named
beside the reply that disagrees with the derived address
each refuse the write whole. The egress's pending relay
gains the address-keyed read beside its desk read, so a
routine takes the deliveries addressed to its persona in
the persona's own name.
