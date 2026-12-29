bump: patch
ship: yes
kind: fixed

`gameright setup starter` finishes on macOS: a tree recording the `macos` platform generates CI on `macos-latest`, with Godot installed as its `Godot.app` bundle and the declared external programs installed with Homebrew (issue #2295). A starter run whose posture generates CI refuses a platform with no stated runner form before it writes any files.
