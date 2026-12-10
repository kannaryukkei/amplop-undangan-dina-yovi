# Continuation State

- Repository: `kannaryukkei/amplop-undangan-dina-yovi` (isolated experiment; production repo strictly out of scope).
- Milestone A branch: `r5/milestone-a-baseline-audit` @ eafd04e (untouched by B1). `main` @ adc7039 is untouched.
- **Active branch: `b1/scene-static-reconstruction`** (from `r5/milestone-a-baseline-audit` @ eafd04e). Nothing merged.
- Setup: `python setup_workspace.py` PASSES (22 paths, verification PASS). Media is imported; nothing to upload.

## Completed
- **Milestone A (baseline audit): done.** See `docs/BASELINE_AUDIT.md` (13 ranked defects, evidence in `qa/evidence/milestone-a/`).
- First fix: `affine()` bug made the flap invisible; fixed and guarded by `qa/check_flap_geometry.py`.
- Portable QA tooling: `qa/_browser.py`, `qa/capture_frames.py` (deterministic real-engine frame capture).

<!-- B1-AUTO-BEGIN -->
## B1 status: IMPLEMENTED, all 30 B1 checks and the project pipeline PASS (auto-generated)
- Actions run: https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48547423948 (source `2d72200a24535be60cfcf664e67237300192f61f`). Details: `docs/B1_RESULTS.md`, evidence `qa/evidence/b1/`.
- Rebuilt: `scene-static.webp`, `foreground-plants.webp`, `envelope-body-open.webp`, `front-pocket.webp` (generator `prepare_assets_b1.py`, helpers `b1_geometry.py`, tests `qa/b1_checks.py`).
- Not run: `prepare_assets_r5.py` (lossy plate). Milestone A baseline files were restored after `run_baseline_checks.py`; the B1 copy is `qa/evidence/b1/baseline-results.json`.
- Remaining defects: see `docs/B1_RESULTS.md`.
- Nothing merged. Open PR targets `r5/milestone-a-baseline-audit`; never merge automatically.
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
