## 5. Where DepthDriver begins

DepthDriver is the content pipeline — the generative side:
DepthDriver generates and processes the game's content, and
GameRight is the harness around the repo that content lands
in. The boundary, plainly: GameRight never vendors
DepthDriver, and the DepthDriver submodule pin belongs to each
game repo, not to GameRight. GameRight's media group keeps
only the non-generative half of the demo's old media pipeline
(clip edits, placeholder SFX); the generative half is
DepthDriver's remit. Setting DepthDriver itself up is
DepthDriver's own documentation's job, not this page's.
