# Continuation State

## Handover — authoritative, 2026-12-11
- Repository: `kannaryukkei/amplop-undangan-dina-yovi`.
- Active branch: `b1/scene-static-reconstruction` only. No PR, no merge. Do not touch `main`, `r5/milestone-a-baseline-audit`, or the production invitation repository.
- Current milestone: B1 is in progress and **NOT VISUALLY APPROVED** overall. The t=0 initial-pose correction is implemented and visually/automatically verified. The t=2.40 card-exposure mismatch has now been diagnosed; its proposed asset/pose correction is pending separate owner authorization. Other visual review items remain. B2 has not started.
- Task 7 began from branch HEAD `5fd82e4a06b55d6eeaca115ad674b57510e475e6`; diagnosis documentation commits follow. Inspect the live branch HEAD before any further changes.
- Latest successful B1 project pipeline: [run 48593224149](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48593224149), attempt 2 **SUCCESS**, all 35/35 B1 checks passed. It built source `2d414edf7232e3afb809b5bca1f8da7cea22b961`; changes since the prior visual build were documentation only. Initial-pose implementation and regression-test commits remain `1670cc6`, `ce22759`, `c11697c`, `2f9f26e`.
- Initial-pose implementation commits: `1670cc6` (perspective settle composite), `ce22759` (mesh seam overlap), `c11697c` (actual rendered contour calibration), `2f9f26e` (initial pose + seal regression tests). Latest source files are `src/engine.js` blob `b75245cc` and `qa/b1_checks.py` blob `48c6e9f1`.
- New numeric guards: t=0 envelope quad vs ref01 max absolute corner-coordinate deviation **0.49 px**; seal center error **0.21 px**, gold area ratio **1.029**. The tests are `initial-envelope-pose-matches-01` and `initial-seal-matches-01`.
- Visual review: latest artifact `b1-evidence-48593224149` (attempt 2), ID `16426768055` (13.45 MB; expires 2027-01-09). ZIP downloaded/extracted; inspected current `engine_t0.00.png`; the matching source visual artifact run `48590386516` was also opened at t=0.45 and t=0.78. Initial pose matches ref01 visually; mesh seams are absent; the pose returns smoothly to the settled pose at t=0.78. Plants/background remain stationary during settle per QA.
- Task 7 has diagnosed the t=2.40 vs ref05 mismatch: the generated `front-pocket.webp` uses a V-shaped alpha boundary (y=850 at the sides to y=1158 at center), while ref05 shows a shallow horizontal card-retaining lip. The card pose is also approximately 45–55 px too low. Evidence, calculations, and the proposed minimum correction are in `docs/B1_T2_40_CARD_DIAGNOSIS.md`. The shadow appearance/softness and upper-right wall/interior shading remain separate review items. t=1.90 still has no matched-keyframe verdict.
- Task 6 implementation scope stayed isolated to the initial closed pose (0–0.78s). It uses a homography-driven mesh for the closed envelope layers, interpolates back to the original settled pose, and maps the attached seal independently. The later flap/card/seal peel/fall timeline remains on the existing renderer. Mesh seam bleed removes triangle antialias hairlines.
- No changes to production invitation repo, `main`, baseline branch, PRs, or merges. Nothing was merged.
- Detailed implementation/evidence history is in `docs/B1_CHECKPOINT_LOG.md`; generated check details are in `docs/B1_RESULTS.md` and `qa/b1-results.json`.

## Exact next task
**Next action — pending owner authorization:** implement and visually validate the proposed ref05 front-pocket matte and initial card-pose correction in `docs/B1_T2_40_CARD_DIAGNOSIS.md`. Until separately authorized, do not change source/assets. Keep the t=0 settle correction isolated and keep B2 out of scope.
<!-- B1-AUTO-BEGIN -->
## B1 status: IMPLEMENTED, all 35 B1 checks and the project pipeline PASS (auto-generated)
- Actions run: https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48593224149 (source `2d414edf7232e3afb809b5bca1f8da7cea22b961`). Details: `docs/B1_RESULTS.md`, evidence `qa/evidence/b1/`.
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
