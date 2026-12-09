# Dina & Zulfan — Envelope Experiment Lab

An isolated workspace for reverse-engineering and improving the R5 cinematic wedding-envelope animation.

## Repository boundary
This repository is the only development workspace for the envelope experiment. The production invitation website is strictly out of scope. Do not access, clone, inspect, branch, edit, commit to, or integrate with the production invitation repository.

## One-time media setup
The R5 source and documentation are already seeded here. To make the repo fully self-contained, upload the **2.3 MB** `R5_REPOSITORY_MEDIA.zip` from the handover to the repository root on `main`.

The GitHub Action **Import R5 media bundle** automatically validates the archive, extracts nine runtime layers, imports the approved master and eight keyframes, imports the choreography reference and actual R5 playback, writes SHA-256 verification, commits all media into permanent folders, and removes the temporary ZIP.

Wait for the Action to pass. After that, no ZIP or other attachments are needed for Claude. All working context is stored in this repository.

## Run locally
```bash
python setup_workspace.py
python build_standalone.py
python -m http.server 8000
```
Open `http://localhost:8000/`. Use `?debug=1` for timeline seek controls, `?t=4.4` to inspect a specific time and `?autoplay=1` to start automatically.

## Source-of-truth hierarchy
1. `reference/master.webp`: visual identity and art-direction authority.
2. `reference/01.webp`–`08.webp`: approved chronological pose targets.
3. `reference/motion-inspiration.mp4`: choreography and physical movement reference only.
4. `qa/R5-current-playback.mp4`: actual R5 implementation baseline and defects.
5. Current R5 source: baseline to improve, not an accepted final design.

## Repository map
- `src/engine.js` — Canvas 2D engine baseline.
- `src/styles.css`, `index.html` — standalone experiment UI.
- `assets/` — active runtime artwork layers.
- `reference/` — master, eight keyframes and motion reference.
- `qa/` — current playback, evidence and reproducible checks.
- `docs/` — architecture, motion, QA and import verification.
- `CLAUDE_START_HERE.md` — primary Claude handover prompt.
- `CONTINUATION.md` — checkpoint state for cross-session continuation.

## Known R5 baseline limitations
The flap is a perspective-projected Canvas plane rather than a full 3D mesh. Seal movement is deterministic path animation rather than rigid-body physics. The scene clean plate is a reconstruction rather than pixel-identical inpainting from the master. These are opportunities for improvement, not constraints that must be preserved.
