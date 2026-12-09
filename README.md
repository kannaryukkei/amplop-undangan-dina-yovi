# Dina & Zulfan — Envelope Experiment Lab (R5 baseline)

A clean, isolated workspace for improving the cinematic wedding-envelope animation.

## Scope boundary
- This repository is the only writable project workspace for envelope experiments.
- The production invitation repository is strictly out of scope and must not be accessed or modified during this experiment.
- Nothing in this repository is integrated into the production invitation yet. Integration happens only after the envelope engine is visually approved and explicitly authorized.

## First-time setup

```bash
python setup_workspace.py
python build_standalone.py
```

Then run a local server:

```bash
python -m http.server 8000
```

Open `http://localhost:8000/`. Use `?debug=1` for timeline seek controls, `?t=4.4` to inspect a specific time and `?autoplay=1` to start automatically.

## Visual authority
1. `reference/master.webp` is the visual source of truth.
2. `reference/01.webp`–`08.webp` define approved poses and sequence.
3. The original Klickpin motion video must be attached to the Claude session; it informs movement/choreography only, not art direction.
4. R5 source is the baseline to improve, not a design authority.

## Repository map
- `src/engine.js` — Canvas 2D engine and timeline.
- `src/styles.css`, `index.html` — standalone experiment UI.
- `artifacts/payload/` — compact, ordered media-payload parts for the runtime assets, approved references/motion video, and QA evidence. `setup_workspace.py` decodes and extracts them.
- `setup_workspace.py` — reconstructs, validates, and extracts all three media bundles into the expected paths.
- `build_standalone.py` — builds the offline single-file preview after setup.
- `prepare_assets_r5.py` — rebuilds moving layers from approved references.
- `docs/` — architecture, motion, QA and experiment boundaries.
- `CLAUDE_START_HERE.md` — primary Claude handover prompt.

## Known R5 baseline limitations
The flap is a perspective-projected Canvas plane rather than a full 3D mesh. Seal movement is deterministic path animation rather than rigid-body physics. The scene clean plate is a reconstruction rather than pixel-identical inpainting from the master. These are opportunities for improvement, not constraints that must be preserved.
