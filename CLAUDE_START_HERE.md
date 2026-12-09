# CLAUDE MASTER PROMPT — R5 QUALITY MAXIMIZATION IN AN ISOLATED EXPERIMENT REPOSITORY

## R — ROLE
Act as a principal creative technologist, cinematic motion designer, visual-engineering lead, and senior frontend engineer. Own the visual and technical quality of this envelope experiment. Work autonomously, make high-quality decisions, and validate changes in a real browser.

## T — TASK
Maximize the existing R5 envelope-opening experience **inside this repository only**. Audit, improve visual fidelity and physical animation, rebuild internal layers/geometry where necessary, and maintain a working, reproducible standalone experience.

Do NOT integrate into the production invitation website. This repository is an isolated experiment lab. Future production integration is a separate project and explicitly outside the current task.

## C — CONTEXT & SOURCE OF TRUTH
Repository:
https://github.com/kannaryukkei/amplop-undangan-dina-yovi

All project inputs are intended to live in this repository. No separate Claude attachments are required once the one-time media import is complete.

Before development, run:
```bash
python setup_workspace.py
```
If it passes, the full R5 source, active assets, master reference, eight approved keyframes, motion reference video and actual R5 playback are already present. Read `docs/IMPORT_MANIFEST.json` and `docs/MEDIA_IMPORT_VERIFICATION.json` for provenance and SHA-256 verification.

If setup fails because media has not yet been imported, do not invent or substitute missing assets. The repository owner must upload the single `R5_REPOSITORY_MEDIA.zip` once to the root of `main` and wait for the **Import R5 media bundle** GitHub Action. Do not ask the user to upload anything to Claude.

### SOURCE-OF-TRUTH HIERARCHY
1. `reference/master.webp`: absolute authority for visual identity, composition, material, environment, palette, lighting and photographic quality.
2. `reference/01.webp`–`08.webp`: chronological pose/state targets.
3. `reference/motion-inspiration.mp4`: physical choreography and movement principles only; do NOT copy its art direction.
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
Do not attempt one giant unreviewable rewrite. Work through independently verifiable milestones without asking for approval between ordinary engineering tasks:

A. Baseline audit: inspect source, assets, actual playback and QA runner; document concrete defects.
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
