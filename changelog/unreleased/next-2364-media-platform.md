bump: patch
ship: yes
kind: fixed

Media commands work with macOS fonts and current ffmpeg builds. Default fonts are found in macOS's font folders, and a missing `fc-match` no longer crashes captioning (issue #2364). On an ffmpeg without `drawtext`, clip text is drawn with Pillow and overlaid (issue #2365). Frame extraction uses `-fps_mode`, which current ffmpeg accepts (issue #2366).
