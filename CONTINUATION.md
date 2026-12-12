# Continuation State

## Handover — authoritative, 2026-12-11
- Repository: `kannaryukkei/amplop-undangan-dina-yovi`.
- Active branch: `b1/scene-static-reconstruction` only. No PR, no merge. Do not touch `main`, `r5/milestone-a-baseline-audit`, or the production invitation repository.
- Current milestone: B1 is in progress and **NOT VISUALLY APPROVED** overall. The t=0 initial-pose correction remains verified. Task 7 (card exposure / front-pocket geometry) is implemented on this branch; the latest project pipeline passes 39/39 checks and ref05/ref06/ref07 centerline exposure guards pass. Remaining visual issues are still open; B2 has not started.
- Latest branch HEAD before this handover update: `76026d291fcdbecc70be7258897611ac622f5903` (Actions-generated asset/evidence commit). Inspect the live branch HEAD before any further changes.
- Latest successful B1 project pipeline: [run 48611928898](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48611928898), attempt 1 **SUCCESS**, all 39/39 B1 checks passed. It built source `63b517d151b541177d1c0d5930082bd9b90dc6d4`; Actions then committed regenerated assets/evidence as `76026d2`. Initial-pose implementation commits remain `1670cc6`, `ce22759`, `c11697c`, `2f9f26e`.
- Current implementation files: `src/engine.js` blob `21b13319`, `prepare_assets_b1.py` blob `663eed20`, `qa/b1_checks.py` blob `7b250535`, regenerated `assets/front-pocket.webp` blob `d1347a07`. Initial-pose implementation commits remain `1670cc6`, `ce22759`, `c11697c`, `2f9f26e`.
- New numeric guards: t=0 envelope quad vs ref01 max absolute corner-coordinate deviation **0.49 px**; seal center error **0.21 px**, gold area ratio **1.029**. The tests are `initial-envelope-pose-matches-01` and `initial-seal-matches-01`.
- Visual review: Task 7 comparison run [48610528360](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48610528360), artifact ID `16435472455`, captures ref05/ref06/ref07 comparisons and frames at t=2.40, 6.38, and 7.15. Latest QA evidence artifact ID `16437551067` from run 48611928898. t=0.00/0.45/0.78 prior visual inspection remains valid.
- Task 7 implementation: generator now stores the full pocket silhouette; engine clips the pocket mouth dynamically (V → horizontal at t=2.40/ref05 → shallow center dip at t=6.38/ref06 → V at t=7.15/ref07). Card offset is staged 238 px → 116 px → 0 px. Regression results: ref05 bounds y=802–884 vs engine 803–889 (1/5 px edge error; 1.155 visible-pixel ratio); ref06 676–936 vs 676–935 (0/1 px; 1.056 ratio); ref07 563–1162 vs 560–1157 (3/5 px; 0.996 ratio). All three tests PASS. Implementation and evidence are detailed in `docs/B1_T2_40_CARD_DIAGNOSIS.md` and `docs/B1_CHECKPOINT_LOG.md`. Remaining issues include contact-shadow appearance, faint upper-right plate trace/interior shading, t=1.90 without matched-keyframe verdict, and pale cream strips beside the card near t=7.2/10.8.
- Task 6 implementation scope stayed isolated to the initial closed pose (0–0.78s). It uses a homography-driven mesh for the closed envelope layers, interpolates back to the original settled pose, and maps the attached seal independently. The later flap/card/seal peel/fall timeline remains on the existing renderer. Mesh seam bleed removes triangle antialias hairlines.
- No changes to production invitation repo, `main`, baseline branch, PRs, or merges. Nothing was merged.
- Detailed implementation/evidence history is in `docs/B1_CHECKPOINT_LOG.md`; generated check details are in `docs/B1_RESULTS.md` and `qa/b1-results.json`.

## Exact next task
**Next task:** continue B1 visual review of the remaining open issues recorded in `docs/B1_RESULTS.md`, beginning with the t=1.90 flap-opening comparison against its correct keyframe and the pale cream strips near t=7.2/10. Keep B2 out of scope and do not open a PR or merge.
<!-- B1-AUTO-BEGIN -->
<!-- B1-LATEST-RUN-BEGIN -->
> **Latest B1 run FAILED**: https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48913950417 (source `4a93767ea60a41ef9de545cde3cfee6f7d8a4718`). Any PASS text below describes an EARLIER run. See `qa/b1-run-status.json`.
<!-- B1-LATEST-RUN-END -->

## B1 status: IMPLEMENTED, all 74 B1 checks and the project pipeline PASS (auto-generated)
- Actions run: https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48910810535 (source `2a8b17e773642bc1ce7ff0a74244355de482de8d`). Details: `docs/B1_RESULTS.md`, evidence `qa/evidence/b1-runs/48910810535-1/`.
- Rebuilt: `scene-static.webp`, `foreground-plants.webp`, `envelope-body-open.webp`, `front-pocket.webp`, `top-lip.webp` (generator `prepare_assets_b1.py`, helpers `b1_geometry.py`, tests `qa/b1_checks.py`).
- Not run: `prepare_assets_r5.py` (lossy plate). `run_baseline_checks.py` writes only B1 output (`qa/evidence/b1-runs/48910810535-1/baseline-results.json`, `B1-current-playback.mp4`); Milestone A baseline files are not touched.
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

Phase 0 (QA reliability) state and next steps: `docs/B1_HANDOVER_LOG.md`.
