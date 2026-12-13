# Continuation State

## Handover — Owner Visual Acceptance Iteration (`fix/owner-visual-acceptance`), 2026-12-14
- **Repository:** `kannaryukkei/amplop-undangan-dina-yovi`
- **Working Branch:** `fix/owner-visual-acceptance` (branched from `finalization/release-candidate` `186e0d300313be7c65927a518ac7c7e6356f4c59`). `main`, `finalization/release-candidate`, and `kannaryukkei/undangan-dina-yovi` remain untouched.
- **Five Owner Criticisms (`DEF-013`..`DEF-017`) — All `VERIFIED`:**
  - `DEF-013`: Decontaminated burgundy edge bleed from `assets/dz-seal.webp` and `assets/dz-seal-coin.webp` via `qa/clean_seal_assets.py`.
  - `DEF-014`: Replaced abrupt `8.00–8.05s` `holdRim` fadeout with `1 - push` blend across `pushIn`, added foreground plant bokeh (`blur(2.5*s.push px)`), and preserved `Ref 08` anchor registration at `t=10.80s`.
  - `DEF-015`: Replaced piecewise stop-start `cardOffset` at `t=6.38s` with a `C¹` cubic Hermite spline (`hermite(...)`) and ramped `holdRim` smoothly over `6.40–7.14s`.
  - `DEF-016`: Preserved `flapOutline` rounded shoulder fillet (`rf=100`) when `push > 0` in `_drawFlap`.
  - `DEF-017`: Gentle `smoothStep5` `pushIn` onset from `7.55–10.80s` (`t=7.15`/`7.20` remain exact `Ref 07`).
- **Evidence & Report:** `docs/OWNER_VISUAL_CORRECTION_REPORT.md`, `qa/evidence/owner-visual-correction/review.html`, `playback_after_30fps.mp4`, `contact_sheet_after.png`, `cmp_def013_seal.png`, `cmp_def014_zoom.png`, `cmp_def015_shading_diff.png`, `cmp_def016_corner.png`.
- **QA Results:** `qa/m4_interaction_checks.py` **10/10 PASS**; B1 retargeted suite **84 PASS / 5 expected non-PASS** (only `OD-1` + the 4 gates directly tied to the intentional `DEF-013`..`017` fixes); `qa/mobile_performance_audit.py` run on `fix/owner-visual-acceptance`.
- **Next:** Owner visual sign-off on `qa/evidence/owner-visual-correction/review.html` and physical Android check (`docs/ANDROID_DEVICE_TEST_CHECKLIST.md`) before merge/integration.

---

## Handover — Finalization Release Candidate (M0–M8), 2026-12-14
- **Repository:** `kannaryukkei/amplop-undangan-dina-yovi`
- **Active Working Branch:** `finalization/release-candidate` (branched from `experiment/mobile-staged-loading-cache` `a2c621da54c66d6177592c182bad79fa96324dac`). `main`, `b1/scene-static-reconstruction`, `b2/cp2-rounded-apex`, and `kannaryukkei/undangan-dina-yovi` remain untouched.
- **Engine (`src/engine.js` blob `8f71f7b92cae6fe00a201b8e4d28451c0e0c3e0e`):**
  - Integrated `_bgCache` (eliminates per-frame `blur(24px)` on covered viewports and caches pillarbox backdrop) — verified **0 changed pixels** across `941×1672`, `412×915`, and `1280×800`.
  - Integrated `stagedSceneLoading` (`scene-preview-80.webp` + non-blocking `scene-static.webp` upgrade, without clearing `_ref08FlapBlend`), clean deferred error handling, and full surface/timer cleanup in `destroy()`.
- **Packaging (`build_standalone.py`, `assets/`):** Fixed `DEF-001` by embedding `cardShadow` (`invitation-card-shadow.webp`) and `holdRim` (`hold-rim-ref07.webp`) and committing the deterministic D2/D3/preview `.webp` assets (`assets/invitation-card-rect.webp`, `assets/invitation-card-shadow.webp`, `assets/hold-rim-ref07.webp`, `assets/scene-preview-80.webp`).
- **Final Verification Results (all run after final edit):**
  - `qa/b2_d2_checks.py`: `PASS_WITH_ACCEPTED_DEVIATION` (`34 PASS / 0 FAIL / 1 ACCEPTED_DEVIATION OD-1`; retargeted B1 `88 PASS / 1 ACCEPTED_DEVIATION`).
  - `qa/m4_interaction_checks.py`: **10/10 PASS, 0 FAIL**.
  - `qa/m5_verify_optimization.py`: **5/5 PASS, 0 FAIL**.
  - `qa/mobile_performance_audit.py` (Chromium mobile emulation `412×915`, DPR `2.625`): Standard preview `91.0 ms`, ready `224.9 ms`, `13.89–14.36 FPS` (`ADEQUATE`, 150–156 samples); Constrained (`4× CPU + Slow 4G`) preview `5,698.0 ms` (-34.3%), ready `6,464.3 ms` (-41.5%). Physical Android validation remains required (`docs/ANDROID_DEVICE_TEST_CHECKLIST.md`).
- **Key Finalization Docs:**
  - `docs/FINALIZATION_BASELINE_AUDIT.md`
  - `docs/FINALIZATION_PROGRESS.md`
  - `docs/FINALIZATION_DEFECT_REGISTER.md`
  - `docs/FINALIZATION_INTEGRATION_COMPATIBILITY.md`
  - `docs/ANDROID_DEVICE_TEST_CHECKLIST.md`
  - Visual Review Package: `qa/evidence/finalization-m1/review.html`
- **Pending Owner Decisions:** Consolidated visual review of `DEF-002`..`DEF-008` (`t=8.00–8.05` hold-rim fadeout & `t=10.80` push-in, `t=0.78` upper-right plate trace / closed-flap crease / contact shadow, and B1-C7 Option A early reveal), plus explicit approval for physical Android sign-off, PR/merge, and `kannaryukkei/undangan-dina-yovi` integration.

---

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
## B1 status: IMPLEMENTED, all 89 B1 checks and the project pipeline PASS (auto-generated)
- Actions run: https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48965364051 (source `86829e9d9d8de5ed516d871ddb60e0189abeab91`). Details: `docs/B1_RESULTS.md`, evidence `qa/evidence/b1-runs/48965364051-1/`.
- Rebuilt: `scene-static.webp`, `foreground-plants.webp`, `envelope-body-open.webp`, `front-pocket.webp`, `top-lip.webp` (generator `prepare_assets_b1.py`, helpers `b1_geometry.py`, tests `qa/b1_checks.py`).
- Not run: `prepare_assets_r5.py` (lossy plate). `run_baseline_checks.py` writes only B1 output (`qa/evidence/b1-runs/48965364051-1/baseline-results.json`, `B1-current-playback.mp4`); Milestone A baseline files are not touched.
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


## D3 Option B — active handover (2026-12-13)
- Active branch: `b2/d3-hold-rim-option-b`. Exact base is D2 final commit `38fae684324229783cef805b4d9d4daf78dd6b46`. The earlier diagnosis-only branch `b2/d3-hold-rim-diagnosis` remains preserved separately.
- Owner approved Option B: a Ref07-derived rim patch used only for the Ref07 hold. Do not modify the two source textures `front-pocket.webp` / `envelope-body-open.webp`; their older rim remains valid for Ref04–06.
- Current implementation candidate: generated full-scene `assets/hold-rim-ref07.webp` from Ref07's own cream-paper edge and pocket pixels; runtime draws it after `_drawPocket`. Fade-in 7.10–7.14, full hold through 8.00, fade-out 8.00–8.05. Exact overlay region is central x=300..641; it begins below the detected card paper edge.
- Files added/changed: `qa/build_d3_hold_rim.py`, `qa/b2_d3_checks.py`, `src/engine.js` (preload + time-weighted draw helper only), `.github/workflows/b2-d3-qa.yml`, `forensics/b2/envelope/D3_OPTION_B_IMPLEMENTATION.md`.
- D3 base QA must compare against `38fae684324229783cef805b4d9d4daf78dd6b46`, not the older D1 or D2 intermediate checkpoints. It checks exact D2 frames outside the hold, confines active changes to the overlay alpha mask, verifies Ref07 pixels in the opaque core, and includes shifted-rim / abrupt-transition positive controls.
- Current D3 implementation commit chain:
  - `afb1dd6` overlay builder
  - `cb47eb1` initial engine hold overlay
  - `15fba3b` expose exact timing weight for QA
  - `107138f` D3 visual/transition QA runner
  - `89b000d` near-zero final fade frame classification
  - `21f415d` Ref07 notch registration gate
  - `63b866c` D3 Actions workflow
  - `5841b9a` implementation specification
- Pending: validate script compilation and GitHub Actions run; inspect the uploaded full-frame and enlarged crop artifact manually. Do not call D3 visually accepted until the hold looks natural and no rim pop/texture seam is visible.
- No D1, B1, D2 source assets, D2 branch, `main`, or production repo were modified. No merge/release authorized.


### D3 side-boundary refinement — latest
- First verified candidate run: `49051482478`, SHA `01a1cb72cadc166b00c9c743af6b2e2f4ea9fdf6`, 45 PASS / 0 FAIL. Main hold rim moved to Ref07; exact D2 outside-window identity and the 7.10–8.05 timing gates passed.
- Manual D2-vs-D3 visual review found a visible vertical seam at the initial overlay's hard x=300/642 cutoffs. Do not accept that version.
- Builder now extends the patch to scene x=252..689, keeps the full-strength central core at x=300..641, and adds 48 px smoothstep horizontal feathering at left/right edges.
- QA adds edge-alpha smoothness assertions plus enlarged left/right boundary crops. Runner update: `3d476651b1566361fb57a112e87aaee97d7a47e1`; builder update: `1b6f4820a66226b43888d2821f1d938f697938af`.
- Next: run fresh CI; visually inspect the separate boundary crops and confirm the seam is gone before D3 is considered review-ready.


### D3 Option B — final verified checkpoint (2026-12-13)
- Final tested source SHA: `3d43faa75dcf825aec7ab65e15f176bcaa9233cc`.
- GitHub Actions [run #17 / 49052546072](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49052546072) is green. Artifact: `b2-d3-qa-49052546072` (30-day retention; uploaded and inspected).
- Result: **46 PASS / 0 FAIL**.
- 22 timestamps checked against D2 final `38fae684324229783cef805b4d9d4daf78dd6b46`. All 13 sampled timestamps outside the hold/fade interval are pixel-identical to D2; active-frame changes stay fully within the overlay alpha mask (0 changed pixels outside).
- Ref07 edge detector: y=1163.0; overlay opaque core covers both target rim y≈1166 and previous baked rim y≈1178. RGB is exact Ref07. Core Ref07 mismatch at t=7.15 is 0px; corresponding D2 mismatch was 10,289px.
- Hard vertical overlay cutoff was found in manual review and corrected. Final patch spans x=252..689 with 48px horizontal smoothstep feather; full-strength core x=300..642 inclusive. Left/right alpha sample sequences pass the smoothness gate; visual side crops no longer show the former hard seam.
- Timing: fade in 7.10–7.14, hold to 8.00, fade out by 8.05; Ref04–06 and Ref08 frames remain exactly at D2.
- The final full-frame, center-rim, left-edge and right-edge crops were downloaded and manually reviewed. No visible hard boundary seam remains in the enlarged boundary crops.
- D3 is ready for owner review as an isolated prototype. No merge into D2, `main`, or production was made. OD-1 remains separately OPEN.


## B2 D2 + D3 combined review checkpoint (2026-12-13)

- Active integration branch: `b2/d2-rectangular-card-prototype`.
- Tested code commit: `efa5aaceebfb89269c9f91a016a94c2f56d4634e`.
- Combined workflow [run #37 / 49056928780](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49056928780): success. Artifact `b2-d2-qa-49056928780` downloaded and inspected.
- Results: D2 aggregate 34 PASS / 0 FAIL; retargeted B1 88 PASS / 0 FAIL; OD-1 is 1 `ACCEPTED_DEVIATION`, not a PASS; no open owner decisions.
- D3 standalone workflow [run #17 / 49052546072](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49052546072): 46 PASS / 0 FAIL.
- Combined frames: all 13 sampled timestamps outside the D3 hold/fade interval are pixel-identical to D1; active changes are confined to the Ref07 overlay alpha mask. D2's normal composition preserves the D1 safety/occlusion silhouette. The no-pocket rectangle is only a diagnostic positive control.
- Manual spot review: normal composites at t=2.40 and t=7.15, D2 card preview, and enlarged t=7.15 rim crop inspected. No obvious seam in the reviewed normal composite. This is a spot review, not a complete playback sign-off.
- OD-1 disposition: retain D1 Ref07 V geometry and the current seal-fall timeline. The annotation discrepancy remains recorded; the 26 px diagnostic tolerance is unchanged and the Ref07 contour gate remains at 2 px. See `forensics/c7/OD1_DISPOSITION.md`.
- Draft review PR [#2](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/pull/2) opened from `b2/d2-rectangular-card-prototype` into `b2/cp2-rounded-apex`. It is review-only; it does not target `main` or production.
- `main` remains at `adc7039d3d6f19e739a72e45c438b408f4f5b7fc`. No production integration has occurred.

### Next action

Complete a full-speed visual playback review through the entire envelope sequence, with particular attention to seal detachment, paper extraction continuity, hold-rim transition (7.10–8.05), and the final push-in. Only after that review should PR #2 be considered for promotion into the B2 checkpoint. Do not merge this experiment into `main` or production as part of this checkpoint.


## B2 D2 + D3 playback review — completed (2026-12-13)

- Playback capture implementation: `qa/capture_b2_d2_playback.py`; workflow now records a deterministic `engine.render(t)` sequence from 0.0 to 10.8 seconds at 30 fps.
- Latest CI [run #38 / 49057827078](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49057827078): **success**. D2 regression, playback capture, summary and artifact upload all completed.
- Playback artifact files: `combined-envelope-playback-30fps.mp4`, `combined-envelope-playback-contact-sheet.jpg`, `PLAYBACK_CAPTURE.json`.
- Capture report: 325/325 frames, 30 fps, 941×1672 source, one-pixel right padding for the encoded 942×1672 MP4, no browser errors.
- Visual review covered the full sequence with contact-sheet sampling, plus dense 30 fps frame sheets around t=1.80–2.50 and t=7.00–8.10. The hold/fade side boundary shows no visible hard seam; no unexpected silhouette jump or missing frame was found in the reviewed sequence. Final push-in progresses consistently through t=10.80.
- **Limitation:** this is deterministic time-sampled rendering, not a real-time mobile/browser performance benchmark. It validates visual continuity of the engine timeline, not device FPS or loading latency.
- Review PR [#2](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/pull/2) is ready for review against `b2/cp2-rounded-apex`. It is not merged. `main` and production remain untouched.

### Current recommendation

Proceed with review of PR #2 as the combined B2 prototype. Keep it isolated from `main` and production until the B2 checkpoint review is accepted. No further geometry, seal timing, D2 backing, or D3 overlay changes are justified by this playback inspection.


## B2 prototype promotion — PR #2 MERGED (2026-12-13)

- PR [#2](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/pull/2) merged into `b2/cp2-rounded-apex` at `e7b10c5896cfd14e522c5ac3ba36ddc8b4628d74`.
- Integrated scope: D2 rectangular physical-card prototype, D3 Option B Ref07 hold-rim overlay, combined QA, 30 fps deterministic playback capture, and the related documentation.
- Last tested source commit: `5f1e4594582033da6af6d2b00b5b813b9bfd150d`; CI [run #38 / 49057827078](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49057827078) succeeded. The later PR-head commit `ec85005` and merge commit are documentation-only.
- Verified results: D2 aggregate 34 PASS / 0 FAIL; B1 retargeted 88 PASS / 0 FAIL; OD-1 is recorded as one `ACCEPTED_DEVIATION`, not PASS. D3 standalone remains 46 PASS / 0 FAIL.
- Playback evidence is in workflow artifact `b2-d2-qa-49057827078`: 325 frames, 30 fps, t=0–10.8 s, no browser errors. This is deterministic timeline rendering, not a mobile performance benchmark.
- `main` remains unchanged at `adc7039d3d6f19e739a72e45c438b408f4f5b7fc`; production has not been touched.
- **Current state:** B2 checkpoint integration complete. This does not authorize a merge to `main` or production. Any further promotion requires a separate release decision and mobile/device performance validation.
