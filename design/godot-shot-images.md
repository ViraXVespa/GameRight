# Shot post-capture image work

Status: current plan
Read when: the shot group's image work after capture — and why it stands on its own PNG codec

Once a capture exists, the shot group's image work (`shot diff`, `crop`, `inspect`, `zoom`, `ocr`, `review`, `show`) operates on PNGs and launches no Godot. `ocr` reads text through local Tesseract and rates its own read (ok / weak / fail) rather than presenting a guess as a fact. `review` stages PNGs with a job file and runs an external reviewer over them; `show` stages picture sheets and opens the first.

## The codec decision

This half stands on the package's own stdlib PNG codec (`pngimg`) and the shared image operations over it (`imgops`: resize, paste, the 3×5 text font, labeled montages). **The duplication of imglib is deliberate**: the img toolset carries the full Pillow/numpy/OpenCV library, and the shot group does not import it. Shot stays dependency-light — standard library plus gameright-core — because its work begins on machines and in runs where the capture must not wait on a heavy imaging stack, and because post-capture evidence work (diffing, cropping, inspecting the PNG the game wrote) needs a codec, not a keying library. The step-4 img split examined the overlap and left the duplication in place on purpose.

The boundary is symmetric: imglib does not serve shot, and shot's codec does not leak into the library's terrain. The two stacks answer to different contracts — shot's to the evidence verdicts of the protocol, imglib's to the sprite pipeline's tuned behaviour (see [img.md](img.md)).
