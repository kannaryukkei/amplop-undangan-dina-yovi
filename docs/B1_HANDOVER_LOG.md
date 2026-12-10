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
- Run 48639848500 failed; its logs and artifact were not inspected.

Next (do not start without operator approval)
1. Phase 4: failure-status commit must survive a dirty tree (commit from a clean worktree of the branch tip) and must not
   leave an old all-pass qa/b1-results.json looking current. Push without [skip ci]; expect red on Ref06 only.
2. Phase 1 seal Ref02->Ref03 + Ref02 gate. Phase 2 release velocity. Phase 3 Ref06. No tolerance changes.
