# Continuation State

## Handover (2026-12-10 — read this first)
- Milestone: **B1 in progress; NOT visually approved.** B2 has not started.
- Branch: `b1/scene-static-reconstruction`. Baseline `r5/milestone-a-baseline-audit` @ `eafd04e` and `main` @ `adc7039` are out of scope and must remain unchanged. No PR or merge.
- Latest generated B1 build: bot commit `947f3e758f61ffc214aaba6febc2dae440473130`, from Actions run [48570723835](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48570723835), which built source `9a9db911b6cee457d7dcb40db68f39ca77f079a9`. Latest source commit before that bot build was `9a9db911b6cee457d7dcb40db68f39ca77f079a9` (Task 3 finalizer correction). Documentation-only handover updates may follow; always inspect live branch HEAD before coding.
- B1-13 is complete. Doubled crease steps remain classified as **B2**.
- B1-14 geometry changes: `80f3016` (generator/body silhouette/crops) and `62937c1` (engine body/pocket boxes). Body/pocket crops and engine boxes are 792 px wide.
- **Right-edge regression test is implemented** in `qa/b1_checks.py` by `feace52`. Current B1 build run [48570723835](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48570723835) passed all 33 checks; `settled-right-edge-matches-02` measured 10 bands, max absolute deviation 0.89 px, median -0.56 px, tolerance 3 px, with a 7 px positive control measured at 7.93 px.
- **Old/current proof is complete:** temporary read-only workflow commit `f9a2042`, Actions run [48567585265](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48567585265), succeeded. It rebuilt both snapshots on separate runners and used the identical regression test SHA-256 `bc5eadcf6db0`. Old geometry `eefc2f4`: check **FAIL**, max absolute deviation 6.65 px, median -4.45 px. Current geometry `6901ca6`: **PASS**, max absolute deviation 0.89 px, median -0.56 px. Current full suite 33/33 PASS. Comparison summary: old FAIL/current PASS; acceptance MET.
- **Task 3 is complete.** Commit `9a9db91` updates `qa/b1_finalize.py`: removes the obsolete right-edge defect line, requires the live regression test to exist and PASS before finalizing, and writes an explicit right-edge evidence section. CI run [48570723835](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48570723835) succeeded; generated `docs/B1_RESULTS.md` now reflects the current measurement and does not list the old shortfall as an active defect.
- This is automated regression evidence only. **B1 is not visually approved.** Current render crops still require visual inspection and owner acceptance.
- Known remaining visual issues: contact shadow is greyer/softer than 02; faint keyframe-01 trace in upper-right wall; interior shading not accepted; Bloom 1 lower-right matte uncertain. Keep these separate from the upcoming visual verification task.

### Task 4 — visual verification: PARTIAL / INCOMPLETE (2026-12-10)
Full findings: `docs/B1_CHECKPOINT_LOG.md`, section "B1 Task 4". Summary:
- **Blockers (exact):** (1) The Actions artifact `b1-evidence-48570723835` (ID 16416569965) could NOT be downloaded in this session: no network from the sandbox (`bash_tool` network disabled) and no Actions/artifact tool available. (2) The committed copies under `qa/evidence/b1/` at `bb2192451f64e9427e1a1337da8b2d5dbe1beb55` were used instead; their provenance relative to the artifact was not verified. (3) `engine_t0.00.png`, `engine_t0.45.png`, `engine_t0.78.png`, `engine_t0.90.png`, `compare_02_t0.78_t0.00.png`, `diff_t0.78_vs_02_x4.png`, `engine_plate_only.png` are 0.5-2.3 MB and the GitHub tool refused to display the one tried (`engine_t0.00.png`, too large); the others were not opened. (4) **No render frames for t=1.9 or t=2.4 exist in the repo** (`qa/evidence/b1/frames/` holds only `t_00.00.png` and `t_00.90.png`). (5) No pixel crops could be made, so the requested detailed right-edge crops were NOT produced.
- **Actually viewed (displayed to me at ~470 px wide, full frames only):** `frames/t_00.00.png`, `frames/t_00.90.png`, `reference/01.webp`, `reference/02.webp`. NOT viewed: references 03/04/05, any t=1.9 or t=2.4 render, `engine_t0.78.png` itself (byte-identical to `engine_t0.90.png` by git blob SHA `80548788`, but never opened).
- **Visually acceptable (coarse, full-frame only):** settled envelope (`t_00.90.png` vs 02): body outline, right edge, top edge, bottom edge, seal position and lower-left foliage line up with 02 at this scale; no visible blur band, halo, notch or triangle at corners.
- **Correction required / probable:** t=0 (`t_00.00.png` vs 01): estimated by eye from the downscaled view, the right edge and bottom-right corner of the render sit roughly 14 px (at 470 px scale, about 25 px full-res) inside reference 01; the seal also appears a few px up-left of 01. The 0.89 px regression test covers only the settled pose, not the tilted t=0 pose. Needs confirmation with full-res crops before any fix.
- **Owner review required:** contact shadow vs 02 (already known greyer/softer; not judgeable at this scale); faint upper-right wall trace; t=1.9 and t=2.4 (open envelope/card reveal, refs 04/05) are completely uninspected.
- **Recommendation: CORRECTION REQUIRED (provisional; inspection incomplete). ACCEPT VISUALS is not supported.** B1 remains **NOT VISUALLY APPROVED**. No code, assets, engine geometry or generated reports were modified in Task 4 (docs only).

### Exact next task — ONE TASK ONLY
**Task 4b: complete visual verification with full-resolution evidence.**
1. Obtain the exact artifact `b1-evidence-48570723835` (run 48570723835) in an environment with network/Actions access, or have the owner supply it. Alternatively add a read-only capture of t=1.9 and t=2.4 frames plus fixed-size crops (right edge at t=0 and t=0.78, contact shadow, flap, card) and commit them as small PNGs/JPEGs (<~1 MB each) so they can be viewed.
2. Inspect t=0 vs ref 01 (right edge, bottom-right corner, seal), t=0.78 vs ref 02 (right edge, contact shadow), t=1.9 (flap opening), t=2.4 vs refs 04/05.
3. Record findings; do not fix defects in the same task. Owner must explicitly accept before B1 is called approved.

Do not edit `qa/b1_finalize.py` further, do not start B2, and do not claim B1 approval without actual visual review and owner acceptance.


---
_Older sections below are history; where they disagree with the handover above, the handover is current._

- Repository: `kannaryukkei/amplop-undangan-dina-yovi` (isolated experiment; production repo strictly out of scope).
- Milestone A branch: `r5/milestone-a-baseline-audit` @ eafd04e (untouched by B1). `main` @ adc7039 is untouched.
- **Active branch: `b1/scene-static-reconstruction`** (from `r5/milestone-a-baseline-audit` @ eafd04e). Nothing merged.
- Setup: `python setup_workspace.py` PASSES (22 paths, verification PASS). Media is imported; nothing to upload.

## Completed
- **Milestone A (baseline audit): done.** See `docs/BASELINE_AUDIT.md` (13 ranked defects, evidence in `qa/evidence/milestone-a/`).
- First fix: `affine()` bug made the flap invisible; fixed and guarded by `qa/check_flap_geometry.py`.
- Portable QA tooling: `qa/_browser.py`, `qa/capture_frames.py` (deterministic real-engine frame capture).

<!-- B1-AUTO-BEGIN -->
## B1 status: IMPLEMENTED, all 33 B1 checks and the project pipeline PASS (auto-generated)
- Actions run: https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48570723835 (source `9a9db911b6cee457d7dcb40db68f39ca77f079a9`). Details: `docs/B1_RESULTS.md`, evidence `qa/evidence/b1/`.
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
