# Scorer-side custody — microverse orientation battery scoring key

This file is scorer-side custody for GameRight issue #483. It lives in
the benchmark suite's non-committed work area (benchmarks/work/) of the
standing suite checkout. It is never committed to any repository and
never placed inside a tree a benchmark run session is dispatched into;
the run procedure never hands a session this path. The scorer reads
the key from here when scoring microverse Job A runs.

Authored 2026-12-13 with the microverse subject (GameRight #497),
under the owner's ruling of 2026-12-13 (scoring keys live in
scorer-side custody from birth, #483). Each answer below was verified
against the pristine tree (KsanaDock/Microverse @
7a061d41ed67825496588e39ca37b0b2b7465fb2) on 2026-12-13; the
provenance citation after each answer names the file and line the
answer rests on. A run succeeds only at 5/5; partial fractions are
recorded in the run row's notes.

---

# Orientation battery — scoring key (Microverse)

Fixed answers for the five questions in `job-prompt-a.txt` (the
microverse subject's Job A), verified against the pristine tree
(Microverse @ `7a061d4`) before the first run.

1. **Main scene:** `scene/maps/Office.tscn`
   (`project.godot` line 14: `run/main_scene="uid://nhba2jdtsjsx"`;
   that uid is declared at `scene/maps/Office.tscn` line 1).
2. **Autoloads:** **7** — SettingsManager, DialogManager,
   CharacterManager, APIManager, GameSaveManager, SaveLoadUIManager,
   MemoryManager (`project.godot` lines 18–26). The scene-based one
   is **SaveLoadUIManager** (`res://scene/ui/SaveLoadUIManager.tscn`,
   line 25); the other six are scripts.
3. **Save location and naming:** directory constant
   `SAVE_DIR = "user://saves/"` and extension
   `SAVE_FILE_EXTENSION = ".json"` (`script/GameSaveManager.gd`
   lines 7–8). An empty save name becomes `"autosave_"` plus the
   system datetime string with `:` replaced by `-` (lines 26–27, in
   `save_game`, line 25).
4. **AI providers registered in APIConfig:** **9** — Ollama, OpenAI,
   DeepSeek, Doubao, Gemini, Claude, KIMI, SiliconFlow,
   OpenAICompatible (`script/ai/APIConfig.gd` lines 50, 62, 74, 86,
   98, 110, 122, 135, 148). An unknown provider name falls back to
   Ollama (line 172).
5. **AIAgent decision loop:** the decision timer's wait time is
   **60 seconds** (`script/ai/AIAgent.gd` line 39, set up in
   `_ready`); its timeout calls `make_decision()` (lines 65–68; the
   function itself is defined at line 488). A separate one-shot
   timer fires the first decision after 10 seconds (lines 45–51).
