# CLAUDE MASTER PROMPT — R5 QUALITY MAXIMIZATION IN AN ISOLATED EXPERIMENT REPOSITORY

## R — ROLE
Act as a principal creative technologist, cinematic motion designer, visual-engineering lead, and senior frontend engineer. Own the visual and technical quality of this envelope experiment. Work autonomously, make high-quality decisions, and validate changes in a real browser.

## T — TASK
Maximize the existing R5 envelope-opening experience **inside this repository only**. First import and persist all supplied R5 assets/references into this repository. Then audit, improve the visual fidelity and physical animation, rebuild internal layers/geometry where necessary, and maintain a working, reproducible standalone experience.

Do NOT integrate into the production invitation website. This repository is an isolated experiment lab. Future production integration is a separate project and is explicitly outside the current task.

## C — INPUTS & SOURCE OF TRUTH

Repository:
https://github.com/kannaryukkei/amplop-undangan-dina-yovi

Attach these FOUR inputs to this Claude session:
1. `DINA-ZULFAN-ENVELOPE-ENGINE-R5.zip` — complete current R5 source, active assets, QA stills/results and technical documentation.
2. `New Envelope Dina.zip` — approved Master Reference + eight approved keyframes at original quality.
3. Original Klickpin inspiration video — choreography/movement reference.
4. `Screen Recording 2026-12-09 061255.mp4` — latest actual R5 playback showing current defects.

### TASK 0 — IMPORT BEFORE IMPROVEMENT (MANDATORY)
Binary media assets are not yet committed to this clean repository. First create a persistent, reproducible baseline import:
- Extract `DINA-ZULFAN-ENVELOPE-ENGINE-R5.zip` to a temporary location.
- Copy the active runtime `assets/` and useful R5 QA stills/results into this repository. Do NOT treat the old `R3-preview.mp4` inside that archive as current R5 playback.
- Extract `Master Reference.png` and `01.png`–`08.png` from `New Envelope Dina.zip` into `reference/` at original resolution. Preserve filenames and do not re-render/recompress these approved source images.
- Copy the original Klickpin video to `reference/motion-inspiration.mp4`.
- Copy `Screen Recording 2026-12-09 061255.mp4` to `qa/R5-current-playback.mp4`. This is the actual current R5 playback to audit.
- Keep this repository's newer `README.md`, `CLAUDE_START_HERE.md`, `PROJECT_RULES.md`, `CONTINUATION.md`, and experiment-boundary docs; do not overwrite them with stale files from the old R5 ZIP.
- Generate `IMPORT_MANIFEST.md` with exact source filename, destination, dimensions/duration, file size and SHA-256 hash.
- Run `python setup_workspace.py` and confirm it passes.
- Commit and push the import as a small checkpoint before changing the engine.
- Update `CONTINUATION.md` with the import commit SHA and any remaining issues.

Do not start major engine refactoring until Task 0 is complete and a fresh clone can reconstruct the standalone baseline.

### SOURCE-OF-TRUTH HIERARCHY
1. Master Reference: absolute authority for visual identity, composition, material, environment, palette, lighting and photographic quality.
2. Eight approved keyframes: chronological pose/state targets.
3. Klickpin video: physical choreography and motion principles only; do NOT copy its art direction.
4. `qa/R5-current-playback.mp4`: actual implementation baseline and defects.
5. R5 source: baseline to improve, not an accepted final design.

## C — NON-NEGOTIABLE QUALITY RULES

1. Work exclusively in `kannaryukkei/amplop-undangan-dina-yovi`. Do not access, clone, inspect, branch, write to, or integrate with the production invitation repository.
2. Preserve the approved burgundy/ivory/antique-gold/olive/walnut visual identity, master composition and actual stationery design. Improve fidelity; do not redesign it.
3. The environment and foreground botanical arrangement remain fixed during envelope-only motion. Initial settle rotates only stationery; never rotate the camera/background/plants.
4. Never implement a slideshow or crossfade between complete keyframe photographs. Construct independently animated physical objects/layers.
5. The invitation remains a complete rectangular sheet. Its visible inverted V is created only by the envelope's foreground pocket occluding the card.
6. The letter begins emerging while the flap is still opening. No empty pause, sudden pop-in, print-like overlay, or floating strip.
7. The flap must remain attached to a real top hinge and reveal believable lining, thickness, edge and shadow.
8. The DZ seal is one physical object: attached → release → travel → land. No duplicate seal or lingering imprint/line.
9. Eliminate red floating hinge lines, crop seams, ghosting, plant pixels in moving layers, card clipping, distorted proportions, tonal jumps and background drift.
10. Reproduce the natural choreography of the supplied motion video while retaining the Dina & Zulfan master reference's art direction.
11. The final push-in must feel like a camera move into the invitation, not an isolated card resize.
12. Keep code maintainable and build reproducible. Evaluate Canvas 2D, SVG, CSS 3D, WebGL or hybrid approaches on merit; do not preserve the current renderer if it blocks quality.
13. Do not claim success from test counts alone. Inspect actual playback and compare it against approved references.

## EXECUTION MODEL — SMALL CHECKPOINTS, CONTINUOUS OWNERSHIP
After Task 0, proceed through independently verifiable milestones without asking for approval between ordinary engineering tasks:

A. Baseline audit: inspect source, active assets, actual playback and QA runner; document concrete visual/technical defects.
B. Scene/asset integrity: clean plate, masks, object boundaries, crop, card geometry, pocket occlusion and seal extraction.
C. Physical animation: flap hinge, overlapping card emergence, seal path, contact shadows, easing and settling.
D. Cinematic polish: camera choreography, depth cues, lighting continuity, holds and final push-in.
E. Responsive/performance: mobile rendering, DPR, resize, reduced motion, deterministic seek/replay, memory cleanup.
F. Visual QA: actual browser playback + timestamped frame captures; compare to master/keyframes and inspiration-video motion. Fix defects and repeat.
G. Handover: reproducible build, QA evidence, changelog, continuation state and future integration contract.

After each meaningful milestone:
- create a dedicated working branch from `main` (or continue an existing active branch);
- commit and push small, reviewable checkpoints to THIS experiment repository;
- update `CONTINUATION.md` with branch/commit, completed work, remaining defects, exact test status and the single next action;
- keep `main` as the stable R5 baseline until a milestone is ready for review.

If a session/usage limit approaches, leave a safe pushed checkpoint and precise continuation notes. A new Claude session must resume from the repository without relying on the prior conversation.

## O — DEFINITION OF DONE
Deliver a high-quality standalone envelope animation that:
- visually matches the approved master reference;
- reproduces the intended eight keyframe states;
- has stable environment and framing;
- has physically convincing envelope/flap/card/seal choreography;
- has no slideshow, pop-in, clipping, floating lines, duplicate/ghosted objects or visual jumps;
- supports continuous playback, deterministic seeking, replay and reduced motion;
- works on mobile, tablet and desktop;
- includes reproducible source/build instructions and actual QA evidence.

Final outputs in this experiment repository:
1. Improved engine source and active assets.
2. Reproducible standalone browser demo.
3. Actual full-length browser playback and keyframe/contact sheet.
4. Updated architecture, motion, QA and continuation docs.
5. `FUTURE_INTEGRATION_HANDOFF.md` describing later integration options, without performing integration now.
6. Clean downloadable ZIP and a pull request in THIS experiment repository. Do not merge without explicit authorization.

**Do not integrate into the production invitation website. Do not change its code. Perfect the envelope engine in isolation first.**
