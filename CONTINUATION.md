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

### Exact next task — ONE TASK ONLY
**Task 4: visual verification of the current B1 render.**
1. Read the live remote branch, this handover, and `docs/B1_RESULTS.md`.
2. Inspect actual rendered evidence from the latest successful build (`qa/evidence/b1/` and/or its Actions artifact). Do not infer visual correctness from numerical tests.
3. Inspect the agreed key moments: `t=0`, `t=0.78`, `t=1.9`, and `t=2.4`, especially the envelope right-edge crops against references 01–04.
4. Record observed visual differences objectively. Separate PASS/FAIL/needs-owner-review; do not silently fix defects during this inspection task.
5. If the required PNGs are unavailable in the repository, retrieve the exact artifact from run 48570723835. Do not substitute older images or regenerate assets unless necessary and authorized.
6. Add the visual inspection findings and evidence references to `docs/B1_CHECKPOINT_LOG.md` and `CONTINUATION.md`.
7. Commit and push the documentation/evidence checkpoint, verify remote SHA, then STOP.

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
