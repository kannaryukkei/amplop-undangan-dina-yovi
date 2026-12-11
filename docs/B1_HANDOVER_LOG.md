# B1 handover log

## 2026-12-11 Phase 0 (QA reliability)
Base: 511aeaee80df80f784c5bf55bad626478274bdec. Committed with [skip ci]: no CI run has validated this yet.

Done
- build_standalone.py: added the missing `sealCoin` asset (cause of the disabled Open button / baseline crash).
- Baseline runner: waits for real ready state, replaces obsolete objectAngle invariant, writes a report even on crash,
  exits non-zero on failure, never writes R5 files, validates the MP4 (24 fps, 10.5-15 s).
- CI evidence goes to qa/evidence/b1-runs/<run_id>-<attempt>/; qa/evidence/b1/ is no longer touched.

Known state (local Chromium, not CI)
- Baseline runner passes. b1_checks fails only card-exposure-centerline-matches-06 (17 px), so CI stays red until Phase 3.
- Local MP4: h264, 24/1 fps, 262 frames, 10.92 s, but only 60 frames were actually captured (resampling duplicates the rest).
  Do not judge motion smoothness (Phase 2) from it without checking `captured_frames` in the report.
- assets/dz-seal-coin.webp is not committed; run prepare_assets_b1.py before serving the page.
- qa/b1-results.json, qa/b1-run-status.json and docs/B1_RESULTS.md still describe run 48625651182 (source 044f6e2).
- Run 48639848500 (source 511aeae) failed. Reported by the operator: ChatGPT independently inspected its logs and evidence and
  found the missing `sealCoin` dependency and Ref06's 17 px mismatch; Ref03 and Ref05 passed. Claude did not inspect that
  artifact itself; its local reproduction gave the same findings.

## Phase 4 (CI failure status)
- qa/ci_publish.py publishes status from a clean worktree of the branch tip (no rebase, no force, retries a rejected push).
- Failure commits hold status, current or "not_produced" b1-results.json, text logs and a FAILED banner; no images or assets.
- Any failed job step is recorded, not only QA. Not covered: a cancelled or timed-out job records nothing.
- Local tests: python qa/test_ci_publish.py
- The result of the first real CI run is in qa/b1-run-status.json.

## Phase 1A (attached seal calibration) - commit 30be0bdecd0d8f214d16567e83331bbd3fca192a
- src/engine.js: SEAL_SETTLED (scale 1.0658, offset +1,+1) is read by both the settle path and the attached path so they agree at t=0.78. Ref02 area ratio 0.880 -> 0.999.
- CI run 48680306674 failed only on the known Ref06 check; failure status published in 6ab8d56a556005962a8aa794f6cff9ab2e30a89b.

## Phase 1B (Ref02 QA gate + boundary diagnostic) - commit 961398a9ab8b4516c3319481bf88956173bde899
Base: 6ab8d56a556005962a8aa794f6cff9ab2e30a89b (verified live). Previous unpushed local work was unavailable and was not assumed.

Changed
- qa/b1_checks.py only (additive, 0 deletions): new gate `seal-attached-pose-matches-ref02` (t=0.78 vs Ref02: bbox-center <= 2 px, max bbox size <= 2 px, pixel-centroid <= 2 px, measured at run time) and a diagnostic block `seal_boundary_t0.78` in qa/b1-results.json.
- docs/B1_RESULTS.md, docs/B1_HANDOVER_LOG.md. src/engine.js, existing gates/thresholds, Ref06, release/fall/landing, flap and card are untouched.

Tests (local Chromium and CI run 48683163550, identical)
- B1: 45 PASS, 1 FAIL (known `card-exposure-centerline-matches-06`, end error 17 px). Baseline 6/6, viewports 5/5.
- Ref02 gate PASS: center 0.50 px, max size 1 px, centroid 0.14 px, area ratio 0.999. Ref01, Ref03, Ref05 gates still PASS with unchanged numbers.
- Evidence images inspected locally: seal_roi_reference02.png vs seal_roi_engine_0.78.png, boundary_diff_*_x16.png.

Findings to carry forward
- The engine's settle -> attached render-path switch is at t* = 0.778941 (settle < 1 - 1e-8), not at 0.78. Times 0.7799-0.7801 are all on the attached path. The diagnostic bisects t* at run time.
- Across t*: the seal is continuous (centroid 0.098 px, same bbox, area +0.07%); its max pixel difference is 11 levels on 113 rim pixels. The larger discontinuity (max 33 levels, 250 px) is on the envelope outline/top lip and a faint mesh grid, from the settling mesh vs direct envelope rendering. Not fixed (out of scope; src/engine.js not touched).
- Visual difference noticed but not gated: engine attached seal shows a darker burgundy backing disc around the gold rim and a different flap crease than Ref02.
- CONTINUATION.md and docs/B1_CHECKPOINT_LOG.md were not updated because the Phase 1B scope limited changes to three files.

## Next (do not start without operator approval)
Phase 2 release velocity. Phase 3 Ref06. No tolerance changes. (Phase 1 seal calibration, Ref02 gate and boundary diagnostic are done.)
