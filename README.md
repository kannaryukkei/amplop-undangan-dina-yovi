# Dina & Zulfan — Envelope Experiment Lab (R5 baseline)

A clean, isolated workspace for improving the cinematic wedding-envelope animation.

## Scope boundary
- This repository is the only writable project workspace for envelope experiments.
- The production invitation repository `kannaryukkei/undangan-dina-yovi` must remain untouched during this experiment.
- Nothing in this repository is integrated into the production invitation yet. Integration happens only after the envelope engine is visually approved and explicitly authorized.

## Run the current R5 baseline
```bash
python -m http.server 8000
```
Open `http://localhost:8000/`. Use `?debug=1` to enable timeline seek controls, `?t=4.4` to inspect a specific time and `?autoplay=1` to start automatically.

Build the self-contained demo with `python build_standalone.py`.

## Visual authority
1. `reference/master.webp` is the visual source of truth.
2. `reference/01.webp`–`08.webp` define approved poses and sequence.
3. `reference/motion-inspiration.mp4` informs movement and choreography only, not art direction.
4. R5 source is the baseline to improve, not a design authority.

## Repository map
- `src/engine.js` — Canvas 2D engine and timeline.
- `src/styles.css`, `index.html` — standalone experiment UI.
- `assets/` — active R5 scene and independent envelope/card/flap/seal layers.
- `reference/` — master, eight approved keyframes, and choreography video.
- `qa/` — baseline screenshots, contact sheet, actual playback recording and test runners.
- `docs/` — architecture, motion, QA and experiment boundaries.
- `CLAUDE_START_HERE.md` — primary Claude handover prompt.

## Known R5 baseline limitations
The flap is a perspective-projected Canvas plane rather than a full 3D mesh. Seal movement is deterministic path animation rather than rigid-body physics. The scene clean plate is a reconstruction rather than pixel-identical inpainting from the master. These are opportunities for improvement, not constraints that must be preserved.
