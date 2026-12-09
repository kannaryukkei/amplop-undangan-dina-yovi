# Dina & Zulfan — Envelope Experiment Lab

An isolated workspace for reverse-engineering and improving the R5 cinematic wedding-envelope animation.

## Repository boundary
This repository is the only development workspace for the envelope experiment. The production invitation website is strictly out of scope. Do not access, clone, inspect, branch, edit, commit to, or integrate with the production invitation repository.

## First task: import the supplied R5 package and references
The source code and engineering documentation are already seeded here. Binary art/runtime assets are supplied to Claude as attachments, not yet committed to this repository.

At the start of the first Claude session:
1. Extract the attached `DINA-ZULFAN-ENVELOPE-ENGINE-R5.zip` in a temporary directory.
2. Import the active `assets/` and useful `qa/` stills/results from it into this repository. Do NOT treat its old `R3-preview.mp4` as the current R5 playback.
3. Import the approved Master + eight keyframes from the attached `New Envelope Dina.zip` at original resolution into `reference/`.
4. Import the supplied Klickpin inspiration video into `reference/motion-inspiration.mp4`.
5. Import the latest user recording `Screen Recording 2026-12-09 061255.mp4` into `qa/R5-current-playback.mp4`. This is the actual R5 playback to audit.
6. Verify dimensions/duration, file hashes, and archive contents. Create `IMPORT_MANIFEST.md` with source filename, destination, dimensions/duration and SHA-256.
7. Run `python setup_workspace.py` and commit/push this import as a small checkpoint before changing the engine.

## Run the baseline after import
```bash
python build_standalone.py
python -m http.server 8000
```
Open `http://localhost:8000/`. Use `?debug=1` for timeline seek controls, `?t=4.4` to inspect a specific time and `?autoplay=1` to start automatically.

## Source-of-truth hierarchy
1. Approved Master Reference: absolute visual/art-direction authority.
2. Eight approved keyframes: object poses and chronological visual targets.
3. Klickpin reference video: choreography and physical motion reference only.
4. `qa/R5-current-playback.mp4`: actual current implementation and defects.
5. Current R5 source: baseline to improve, not an accepted final design.

## Repository map
- `src/engine.js` — Canvas 2D engine baseline.
- `src/styles.css`, `index.html` — standalone experiment UI.
- `assets/` — active runtime artwork (import on first Claude task).
- `reference/` — approved master/keyframes and motion video (import from attachments).
- `qa/` — current playback, contact sheets, results, and reproducible checks.
- `docs/` — architecture, motion, QA and experiment boundaries.
- `CLAUDE_START_HERE.md` — primary Claude handover prompt.
- `CONTINUATION.md` — checkpoint state for cross-session continuation.

## Known R5 baseline limitations
The flap is a perspective-projected Canvas plane rather than a full 3D mesh. Seal movement is deterministic path animation rather than rigid-body physics. The scene clean plate is a reconstruction rather than pixel-identical inpainting from the master. These are opportunities for improvement, not constraints that must be preserved.
