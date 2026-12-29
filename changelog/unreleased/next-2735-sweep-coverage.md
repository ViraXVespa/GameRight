bump: patch
ship: yes
kind: changed

The platform sweep now runs the ship engine tests, the `prove release` tests, and a check that a Windows drive file URL resolves to that drive's path (issues #2735, #2736). The ship engine tests lay their pinned Godot installs in the running platform's own layout.
