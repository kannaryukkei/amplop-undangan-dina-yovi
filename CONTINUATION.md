# Continuation State

## Handover (2026-12-10 — authoritative; read this first)
- Repository: `kannaryukkei/amplop-undangan-dina-yovi`.
- Active branch: `b1/scene-static-reconstruction` only. No PR, no merge. Do not touch `main`, `r5/milestone-a-baseline-audit`, or the production invitation repository.
- Current milestone: **B1 in progress; NOT VISUALLY APPROVED.** B2 has not started.
- Latest known branch HEAD before this documentation checkpoint: `c42bb5f5f9b8a22c681f571841eddb58f5116e90` (temporary read-only visual evidence workflow). This checkpoint changes documentation only; inspect live HEAD before any further work.
- Latest successful B1 build pipeline: run [48584552181](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48584552181), **SUCCESS**; build job and project pipeline passed, all 33 B1 checks passed. It built source `b43a9a514981eb17805341308b7286b0aec1d2ba` (code/assets unchanged from the prior build). The later Task 5 commits are documentation-only; no source or assets changed after that run.
- Right-edge regression check `settled-right-edge-matches-02` is implemented (commit `feace52`). Old/current proof [run 48567585265](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48567585265): old geometry FAIL (max absolute deviation 6.65 px, median -4.45 px), current geometry PASS (max 0.89 px, median -0.56 px), same test SHA; current suite 33/33 PASS. The 7 px positive control measured 7.93 px.
- Task 3 finalizer correction is complete (source commit `9a9db91`); run [48570723835](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48570723835) succeeded and generated report `docs/B1_RESULTS.md`. Automated checks do not confer visual approval.
- **Task 4b visual capture and inspection is complete.** Workflow run [48581181071](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48581181071) succeeded. Artifact `b1-visual-review-48581181071`, ID `16423130536` (10.9 MB; expires 2027-01-09), contains real-engine 941×1672 frames at t=0.00, 0.78, 1.90, 2.40 and comparison crops. The ZIP was downloaded, extracted and all listed frames/crops were opened for visual inspection.
- **Visual findings:** (1) t=0 vs ref 01: initial pose/tilt and right/bottom-right boundary are visibly misregistered; seal slightly displaced — CORRECTION REQUIRED. (2) t=0.78 vs ref 02: main envelope silhouette/right edge broadly align; contact-shadow appearance/softness remains unresolved. (3) t=1.90: frame/crop inspected, but ref03 is not established as time-matched; no verdict. (4) t=2.40 vs ref05: current render exposes substantially more card, and card/front-pocket boundary relation differs; visible mismatch, root cause not diagnosed. Upper-right wall trace/interior shading remain un-cleared.
- Disposition: **CORRECTION REQUIRED; B1 NOT VISUALLY APPROVED.** Do not state ACCEPT VISUALS. Owner acceptance has not been given. Doubled crease steps stay in B2.
- No source/assets/engine changes were made during Task 4b. The earlier Task 4 partial note below in the checkpoint log is superseded by the later Task 4b addendum for artifact availability and visual findings.

## Exact next task — OWNER REVIEW REQUIRED
**Task 5 diagnosis is complete; no source changes were made.** Read the new Task 5 section in `docs/B1_CHECKPOINT_LOG.md`.

Recommended narrowly scoped implementation, pending owner authorization:
- Replace the t=0 rotation-only pose with a perspective-capable transform that maps the body/pocket silhouette toward ref01 and interpolates smoothly to the existing settled geometry at t=0.78.
- Calibrate the seal anchor independently; do not assume it is fixed by the body warp.
- Preserve the existing settled pose, seal peel/fall timing, flap opening, card extraction, and all later timeline states.
- Add a t=0 comparison/regression check and visually inspect the same reference-01 crops.

**Do not implement this correction until the owner explicitly authorizes source/asset changes.** Once authorized, keep it isolated to the initial-pose task. The t=2.40 card-exposure/front-pocket mismatch is a separate later task; B2 remains out of scope.
<!-- B1-AUTO-BEGIN -->
## B1 status: IMPLEMENTED, all 33 B1 checks and the project pipeline PASS (auto-generated)
- Actions run: https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48585722970 (source `4ef56f5a93eccc78aa5629a8a0b2433c3ca9b126`). Details: `docs/B1_RESULTS.md`, evidence `qa/evidence/b1/`.
- Rebuilt: `scene-static.webp`, `foreground-plants.webp`, `envelope-body-open.webp`, `front-pocket.webp`, `top-lip.webp` (generator `prepare_assets_b1.py`, helpers `b1_geometry.py`, tests `qa/b1_checks.py`).
- Not run: `prepare_assets_r5.py` (lossy plate). Milestone A baseline files were restored after `run_baseline_checks.py`; the B1 copy is `qa/evidence/b1/baseline-results.json`.
- Remaining defects: see `docs/B1_RESULTS.md`.
- Nothing merged and no PR exists. Do not open a PR or merge without the owner's explicit authorization.
<!-- B1-AUTO-END -->

## B1 history (superseded by the block above)
- Done: capability check, asset inventory, layer-ownership analysis, reconstruction spec, reproducible audit script.
  See `docs/B1_CAPABILITY_AND_SPEC.md` and `python qa/analyze_b1_inputs.py`.
- Blocked: the authoring environment can read and process the binaries but cannot (a) commit binary WebP files to the repo
  or (b) run Chromium for `qa/capture_frames.py`. Fabricating or re-encoding assets was deliberately avoided.
- Smallest unblock: a repo-scoped push credential + a Chromium binary, OR a branch-scoped (`b1/**`) GitHub Actions workflow
  that runs the generator, captures frames and commits assets back. Either needs explicit approval.
- Key findings: keyframes are registered but drift in exposure (gain 1.04-1.16 vs 02); current plate vs 02 edge-corr 0.053
  (keyframe-to-keyframe is 0.56-0.80); body alpha hole = hard-coded `[27:54,40:748]=0` in `prepare_assets_r5.py`;
  `body_mask` in that script is dead code (foliage never removed from the body); plant mask = hand-drawn polygons.
- Do NOT run `prepare_assets_r5.py` for B1: it re-encodes `scene-static.webp` lossy.

## Exact test status (this branch)
- `python qa/check_flap_geometry.py` -> PASS on the Milestone A fix (not re-run in B1: no browser available).
- `python qa/analyze_b1_inputs.py` -> runs, reproduces the B1 numbers.
- `python build_standalone.py && python qa/run_baseline_checks.py` -> all_pass True (arithmetic-only; not visual validation).
- Visual QA vs. master/keyframes: NOT passing yet (see open defects).

## Open defects (priority order)
1. Scene plate does not match master/keyframes (#4). 2. Plant pixels baked into body/pocket -> ghosting (#5).
3. Mask holes / stray triangle, card edge band (#6, #7). 4. Card pop-in strip, narrow card (#8). 5. Seal path/landing (#9).
6. Closed-flap lit fold, flap thickness (#10, #12). 7. Push-in is a rigid scale (#11).

## Single next action
Unblock write + browser (see B1 status), then implement `prepare_assets_b1.py` per section 5 of
`docs/B1_CAPABILITY_AND_SPEC.md`: rebuild `assets/scene-static.webp` (gain-matched 01/02 composite, smooth interior fill,
clean seal-landing patch), rebuild `foreground-plants.webp` from a real foliage matte, strip foliage from body/pocket/flap-front,
repair the body alpha hole and edge notches. Validate with `qa/capture_frames.py` at t=0 and 0.9 and a plate-only render
compared to `reference/02.webp` outside the envelope silhouette with the calibrated tolerance.
