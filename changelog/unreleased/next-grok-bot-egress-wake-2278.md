bump: patch
ship: yes
kind: changed

The Grok Bot driver design file now states the egress wake form (GR #2278): the house-side relay wakes on the `gameright_presentation` NOTIFY that the `domainread_notify` trigger on `deliveries` fires when a deliveries transaction commits, and `deliver_pending` is the read that wake triggers, never a poll. The one-shot drain on connect and reconnect, and the five-second reconnect backoff after an error, are named as what they are.
