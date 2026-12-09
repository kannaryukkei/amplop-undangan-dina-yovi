# Continuation State

- Repository: `kannaryukkei/amplop-undangan-dina-yovi` (isolated experiment; production repo strictly out of scope).
- Active branch: `r5/milestone-a-baseline-audit` (from `main` @ adc7039). `main` is untouched.
- Setup: `python setup_workspace.py` PASSES (22 paths, verification PASS). Media is imported; nothing to upload.

## Completed
- **Milestone A (baseline audit): done.** See `docs/BASELINE_AUDIT.md` (13 ranked defects, evidence in `qa/evidence/milestone-a/`).
- First fix: `affine()` bug made the flap invisible; fixed and guarded by `qa/check_flap_geometry.py`.
- Portable QA tooling: `qa/_browser.py`, `qa/capture_frames.py` (deterministic real-engine frame capture).

## Exact test status (this branch)
- `python qa/check_flap_geometry.py` -> PASS (FAILS on original engine, confirming the guard works).
- `python qa/capture_frames.py out 0,0.9,2.4,6.5,10.8` -> 0 page/console errors.
- `python build_standalone.py && python qa/run_baseline_checks.py` -> all_pass True (NOTE: this suite is arithmetic-only and
  passed on the broken engine; do not treat it as visual validation).
- Visual QA vs. master/keyframes: NOT passing yet (see open defects).

## Open defects (priority order)
1. Scene plate does not match master/keyframes (#4). 2. Plant pixels baked into body/pocket -> ghosting (#5).
3. Mask holes / stray triangle, card edge band (#6, #7). 4. Card pop-in strip, narrow card (#8). 5. Seal path/landing (#9).
6. Closed-flap lit fold, flap thickness (#10, #12). 7. Push-in is a rigid scale (#11).

## Single next action
**Milestone B1:** rebuild `assets/scene-static.webp` from the approved keyframes (composite uncovered pixels from
`reference/01.webp` [rotated pose] and `reference/02.webp` [straight pose] using the envelope silhouette masks; inpaint only
the always-covered interior), and rebuild `foreground-plants.webp` to own ALL foliage that overlaps the envelope; remove
plant pixels from `envelope-body-open.webp` and `front-pocket.webp`. Validate with `qa/capture_frames.py` at t=0, 0.9 and
a pixel-diff of the empty-scene region against `reference/02.webp`.
