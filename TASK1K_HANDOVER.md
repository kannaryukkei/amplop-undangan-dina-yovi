# TASK 1K — HANDOVER (Ref04 / Ref05 envelope animation correction)

Repository: `kannaryukkei/amplop-undangan-dina-yovi`
Authorized branch: `b1/scene-static-reconstruction`
Production repo `kannaryukkei/undangan-dina-yovi`: STRICTLY OFF-LIMITS.

GitHub is the source of truth. Chat history and session memory are not.

**STATUS BANNER (2026-12-12, after Ref06/Ref07 contour check): C1 v2 is done; F2 contour detector is visually validated for Ref04/05 and its fallback selection was visually confirmed on Ref06/07 (details and caveat in section 16). Do NOT repeat C1 or the detector repair. The next task is C2. Read sections 14 and 16, then follow section 9.**

## 0. Verified repository state

| Item | Value | Status |
|---|---|---|
| C0 commit (this file, first version) | `ac9636107d9b0911ae388ee2ed24b633efc5deda` | VERIFIED |
| C0 parent | `044f4c6dfe07b0309d596bdbf81d26bf0803f714` (bot evidence commit, Actions run 48873458408) | VERIFIED |
| P1 stray commit | `a07ae8c272836745b39f10d63ff30a03bd3c109d` added `probes/.write-permission-check`; removed by `26734f70e42408bb956c3b112c9397166bd3b60c` | MISTAKE, cleaned |
| P1 probe script | `probes/task1k_probe.py` (first blob `925467802036af5cf278a3d57c1f9acea85078b0`) | VERIFIED |
| P1 workflow | `.github/workflows/b1-task1k-probe.yml` (`4de358431466d2eb5835582a2a2a87032ea96f63`), run 48889913234 | VERIFIED |
| P1 baseline evidence (bot) | `bb4e6561892f5f03a5628da3e47800e04a73361d`, `qa/evidence/task1k-probe/48889913234-1/` | VERIFIED |
| C1 source commit | `901e8eb829c51a10c11c876a851718bd04279108` (`src/engine.js`) | superseded by C1 v2 |
| C1 v2 source commit | `0f5985a3c801a3b91f07bba0afc99a621f059b94` (`src/engine.js`, blob `1e6b142dea77521b0134f865b4b01695565b380e`, +10/-6) | VERIFIED, pushed, CI reviewed |
| C1 v2 probe run | `48899863107`, evidence commit `c6d676d81407e088426715d70849e702e9afaa27` | SUCCESS |
| C1 v2 asset-build run | `48899863094`, failure-status commit `3bd45b9ba33612f5fa30f1516362ac1da58223c3` | exactly two expected B1 gates red (section 13) |
| Handover commit before the F2 repair session | `8e6b3b0c83216a31680bd6fc458c47518aab59ff` | VERIFIED branch tip at the start of the F2 repair session |
| F2 repair commits (all `probes/` only) | `a0135285468ee9a29e5ac603f755472a8f5124dc` (new `probes/task1k_contour.py`, `[skip ci]`), `2bc53096b4920520ffbfaa8bd4bbacd67b13cc29` (`probes/task1k_f2.py` v2), `b8fe7e232910e9a19abafac8839afa9edb1d280e` (helper v3), `1ec6a2c4f69818b204123a887dca7a66ac0c91a9` (helper v4, FINAL) | VERIFIED via the connector responses |
| F2 repair probe runs | `48901221989` (v2, leaky), `48901559789` (v3, curtain leak), `48901852129` (v4, VALID). Evidence under `qa/evidence/task1k-probe/<run>-1/` | VERIFIED: all `status ok`, `page_errors: []` |
| `src/engine.js` | still blob `1e6b142dea77521b0134f865b4b01695565b380e` (30,235 bytes at the last listing). Not touched in the F2 repair session | VERIFIED |
| Latest verified branch HEAD | `ded56f3d2c120db1a9dd203c03bd0e416c6b0568` (latest handover update) | VERIFIED by comparing against `b1/scene-static-reconstruction`; identical at this checkpoint |
| Latest probe evidence | run `48903131165`, evidence commit `02a07c686a2c5b213220c9107b8c207f620ce6af` | SUCCESS; Ref06/07 overlays and metrics documented in section 16 |
| Branch HEAD | moves with bot evidence commits (one per probe run). ALWAYS re-read the tip before pushing | do not trust a SHA written here |

## 1. Environment capabilities (verified by running them)

| Capability | Result |
|---|---|
| Sandbox network (F2 repair session) | DISABLED. `git clone` is impossible there; only the GitHub connector reaches the repo. A session with clone access is much better for C2 (see section 9). |
| Local Python (numpy/scipy/PIL) in the sandbox | works for pure-function tests on synthetic images; there are no reference images or engine render locally |
| Playwright + Chromium, FFmpeg, Node | present in CI; earlier sessions with a clone also had them locally |
| Viewing images | WORKS through `get_file_contents` for small JPEGs (up to about 40 KB tested). A 1.25 MB PNG does NOT |
| Reading large text | `f2_compact.json` is about 19 KB and costs about 14k tokens. Read `probe.json` only through a subagent or not at all |
| GitHub Actions | WORKS: renders and commits evidence. No tool here can trigger or read runs directly; only committed files are readable. Probe evidence appears about 80-110 s after a push to `probes/**` or `src/**` |
| GitHub write access | `create_or_update_file` WORKS: ONE file per commit, whole-file content only (no patch/str-replace), pass the current blob sha when updating. `push_files` is REFUSED. Consequence: every `src/engine.js` edit through the connector means re-sending the whole 30 KB file. |

Consequence: all rendering evidence must come from CI, committed back as small files.

## 2. Objective and reference mapping

Correct Ref04/Ref05: early card appearance, pocket-lip V-shaped reveal, open-flap geometry, Ref05 timeline mapping. Approved reference images are the source of truth.

Target mapping: Ref04 t=2.40; Ref05 candidate t about 2.70 (formerly t=2.40; evidence weak, see section 11); Ref06 t=6.38; Ref07 t=7.15 (7.20 identical); Ref08 t=10.80.

## 3. Findings

### Root causes (analytic evaluation of `src/engine.js`, partly confirmed by render)
- RC1 CONFIRMED. `_drawCard` starts at t>=1.92. `cardOffset` was 238.0 at t=1.92 and 237.4 at t=2.40 before C1.
- RC2 CONFIRMED. `_pocketLip`, t<2.4: sides 850->890, center 1158->890 over 1.92-2.40 (V shape) before C1.
- KEY: the original engine at t=2.40 already was the Ref05 state (Task 7, `docs/B1_T2_40_CARD_DIAGNOSIS.md`). Ref04 was never mapped to any time.
- RC3 CONFIRMED: front/back texture switch t=2.121174; draw-order switch (flap>=.52) t=2.129461.
- RC4 CORRECTED, NOT A DEFECT. Seal at exactly (474,1401) from t=2.40; gate `detached-seal-round-at-ref05` passes. Do not change the seal.
- RC5 CONFIRMED BY RENDER AND NOW MEASURED WITH A VALID METRIC (section 14): the open flap silhouette is smaller than Ref04/Ref05 (tip lower AND sides narrower), also when the flap parameter is 1.0. This is GEOMETRY, not timing. `_flapPoint` is also used by `_sealPose` (attached phase, t<=1.90) and by `_buildRef08FlapCache` (theta=.995pi). Any open-pose correction must not change `_flapPoint` for the closed/early phase or the Ref08 cache.

### Measurement reconciliation (the "73 vs 58,262" inconsistency)
All figures are different metrics. `qa/b1_checks.py::card_column_bounds` = 1-D count of cream pixels along column x=465, rows 760-1001 (Ref05 `[802,884,58]`, original engine t=2.40 `[805,889,73]`). 58,262 was a 2-D card area. Use `card_column_bounds` for centerline checks and name any 2-D metric separately.

### Offset target
Task 7 measured card top y=844 at offset 278.6. Ref04 needs top about 852, so offset about 286.6. C1 first used 287, C1 v2 uses 284 (section 13).

## 4. Existing QA definitions of Ref04/Ref05

| Item | Definition |
|---|---|
| `card-exposure-centerline-matches-05` | Ref05 vs engine t=2.40, tol 6. RED after C1 by design (only a hairline at t=2.40). Retarget is C3. |
| `detached-seal-round-at-ref05` | Ref05 Hough circle vs `_sealPose(2.40)`. PASS. |
| `ref05-ref06-ref07-pixel-identical-to-approved-baseline` | engine t2.40, t6.38, t7.15, t7.20 vs `qa/evidence/b1-runs/48828300009-1/engine_*.png` (directory must NOT be deleted). t2.40 intentionally changed (RED); t6.38/7.15/7.20 identical. |
| Ref04 | NO gate. `card_column_bounds` cannot measure Ref04 (sliver under the 10 px rule). Needs a NEW metric (F2 hairline rows are usable, section 11). Do not lower thresholds. |
| `run_baseline_checks.py::continuous-card-extraction` | cardOffset(1.92) > cardOffset(4.4) > cardOffset(6.38), strictly. |
| `card-tail-hidden-below-envelope` | t=2.0,2.2,2.4,2.6 pale px below envelope < 150 (29 px). |
| Ref08 gates | built on `_ref08FlapBase` from `_flapPoint(CX,.995pi)`: flap crest +-3, contour +-5, pocket profile +-4. Protect. |

Last full-green gate state: run 48873458408. After C1/C1 v2 exactly 2 gates are red by design.

## 5. How GitHub Actions renders and publishes

- `b1-asset-build.yml` triggers on push to this branch when changed paths match `src/**`, `assets/**`, `qa/**`, `reference/**`, `docs/B1_*.md`, `prepare_assets_b1.py`, `index.html` etc. Skipped for `github-actions[bot]` pushes and `[skip ci]` messages. A root `TASK1K_HANDOVER.md` change and `probes/**` changes do NOT trigger it.
- Pipeline: checkout, Python 3.12, FFmpeg, `pip install -r requirements-b1.txt`, `playwright install chromium`, `prepare_assets_b1.py`, `setup_workspace`, `analyze_b1_inputs`, `check_flap_geometry`, `capture_frames`, `build_standalone`, `run_baseline_checks`, `b1_checks`.
- Success: bot commit with assets, `qa/b1-results.json`, `docs/B1_RESULTS.md`, `CONTINUATION.md`, `qa/evidence/b1-runs/<run>-1/`. Failure: bot commit "ci(b1): failure status ... (no assets committed) [skip ci]" with text logs only.
- Publishing refuses to overwrite `SUCCESS_FILES` that changed on the branch after the run's source commit. Do not edit `CONTINUATION.md`, `docs/B1_RESULTS.md`, `qa/b1-results.json`, `qa/b1-generator-report.json` or `assets/*` by hand while a run is in flight.
- Latency: asset-build about 2-2.5 min; probe run about 80-110 s.
- `b1-visual-review.yml` only uploads an artifact (not readable here).
- `b1-task1k-probe.yml` triggers on `probes/**`, `src/**` and its own yml. An engine push starts BOTH the asset-build and a probe run; their bot commits can race and retry. Re-read the tip before every push. A probe-triggering commit message must NOT contain `[skip ci]`.

## 6. Protected checkpoints / constraints

- `FLAP_DEPTH`, closed-pose geometry, Ref01-03, seal anchor: unchanged.
- Ref06 (6.38), Ref07 (7.15 and 7.20 identical), Ref08 (10.80 including flap cache): any difference must be measured and justified.
- Never weaken thresholds. Retargeting a gate to a new timestamp is allowed only with the reason documented, tolerances unchanged.
- No force-push, no reset, no production repo, no PR/merge.
- A change to `_flapPoint` at theta=.995pi changes frames at t6.38/7.15/7.20/10.80. Apply any open-flap correction as a weighted term local to the opening window or to `_drawFlap`, never as a global change, unless measured and justified (see the open design question in section 14).

## 7. Implementation strategy (CI-only rendering)

1. Pre-flight in Node: run engine.js pure functions; assert new == old EXACTLY for every t outside the correction window (guarantees Ref06/07/08 frames stay pixel-identical).
2. Design rule: new = old + correction weighted by `w(t)` that is exactly 0 outside the window.
3. Probe: DONE (section 11), contour metric DONE (section 14).
4. Iterate: engine change, read the probe's compact output and panels from the branch, repeat.
5. C3 only: retarget the gates listed in section 4 and add a Ref04 gate at t=2.40 plus a monotonic-reveal gate, tolerances unchanged.
6. Re-read the branch tip before every push.

## 8. Current implementation status

| Checkpoint | Status |
|---|---|
| C0 handover | DONE |
| P1 probe infrastructure | DONE |
| C1 v2 Ref04 card and pocket correction | DONE: pushed `0f5985a`; two known legacy red gates remain for C3 |
| F2 hairline diagnostic | DONE (section 11) |
| F2 flap-contour detector | DONE and VALIDATED (section 14) |
| Ref06/Ref07 compatibility probe | DONE: run `48903131165` SUCCESS (section 16) |
| C2 open-flap geometry | IMPLEMENTED as `a2d88f5`; local checks and probe passed; asset-build reached only two documented legacy gate failures (section 17) |
| C3 Ref05 timeline and QA mapping | NEXT: replace obsolete/known-red gates with direct acceptance checks; do not weaken tolerances |
| C4 full regression | NOT STARTED |
| C5 CI and final verification | NOT STARTED |

## 9. Exact next action — C2 v2 implemented; C3 is next

1. Do NOT repeat C1, F2 detector repair, Ref06/Ref07 measurement, or C2 geometry exploration unless new C3 evidence exposes a real defect.
2. C2 v2 source commit: `a2d88f5afe5ebffedad17d2eb5cc8eec74b9e81c` (`src/engine.js` only). It builds on the earlier scale/axis correction and sets `OPEN_FLAP={scale:1.125, dx:3, tipRadius:88, shoulder:100, xl:80, xr:852, ...}`; the open-pose weight is limited to the opening angle and fades with push. The shadow uses the same outline. The curved-cache push path gets a rounded-tip sliver clip. Do NOT change global `FLAP_DEPTH`, closed pose, attached-seal behaviour, or the Ref08 cached hero pose.
3. Local C2 validation recorded in the commit: no pixel changes at sampled times t<=2.12 and t=10.80 versus `515d624`; tip crest remains 452 across push start; Ref08 push=1 remains byte-identical. The author also reported 62 local B1 checks passing, with only the pre-existing expected-red gates and a local-only favicon 404.
4. GitHub probe run `48906049835` on source `a2d88f5`: **SUCCESS**. Asset-build run `48906049802`: **FAILURE** only at two existing acceptance gates; the project pipeline, asset rebuild, geometry analysis, standalone build and baseline checks completed successfully. The run did not publish rebuilt assets; it published diagnostics and a failure-status commit.
5. Exact CI failures (see Section 17):
   - `card-exposure-centerline-matches-05`: known C1-era gate; reference bounds are [802,884,58], while the current engine detector returns null. C3 must replace/retarget this with a reliable Ref05 exposure metric without relaxing its intended tolerance.
   - `ref05-ref06-ref07-pixel-identical-to-approved-baseline`: obsolete after the intentional C2 open-flap correction. It reports 217,758 changed pixels at t=2.40, 70,551 at t=6.38, and 24,345 at t=7.15/t=7.20. Do NOT restore the old narrow flap merely to make this gate green. Replace it with direct flap-contour acceptance against Ref04/05/06/07 plus checks that unrelated regions remain unchanged.
6. C3 is the next task: retarget the Ref05 exposure check; add a Ref04 hairline check and monotonic-reveal check; add/adjust direct flap contour checks for early and later open poses. Keep the F2 measured row spans and Ref07 occlusion caveat from Sections 14/16. Preserve all unrelated regression tests, Ref08 checks, thresholds and tolerances.
7. Inspect the C2 evidence before editing QA. Use a local clone and Playwright when possible. Do not change `src/engine.js` just to suppress the two known gate failures; only make a new geometry correction if the new reference-based checks demonstrate a mismatch.
8. Update this handover at each checkpoint. Commit/push one file at a time, verify the remote branch tip and CI, and save the exact diff plus handover before any account/session quota is exhausted.

## 10. Resume instruction

Fetch branch `b1/scene-static-reconstruction` from `kannaryukkei/amplop-undangan-dina-yovi`, verify its current tip, and read Sections 14, 16 and 17. The failure-status commit `ac212ffff7808092c018b5808b4a1b74b830d4a1` is a GitHub Actions bot commit after the C2 work; it does NOT remove C2. Confirm `src/engine.js` contains `tipRadius:88`, `shoulder:100` and `tipSliver`. Continue with C3, not C2.

## 11. P1 — probe infrastructure and baseline results

### Files and behaviour
New files only: `probes/task1k_probe.py`, `.github/workflows/b1-task1k-probe.yml`. The script lives in `probes/` (not `qa/`) because any `qa/**` change triggers the asset build.
- `run`: renders the real engine (941x1672) for t=1.90..3.00 step 0.02 (56 frames). Per frame: `card_column_bounds` (verbatim QA metric, rows 760-1001) at x=140,200,300,465,600,700,790; flap crest at x=300,465,640; engine state; mean abs luma error vs Ref04/Ref05; pocket onset every 0.10 s.
- Output `qa/evidence/task1k-probe/<run_id>-<attempt>/`: `probe.json`, `compact.json`, panels, `logs/`, and the F2 files (`f2.json`, `f2_compact.json`, `f2*.jpg`).

### Baseline measurements (run 48889913234, engine UNCHANGED, before C1)
1. Engine state: `cardOffset` 238.0 @1.92 -> 237.39 @2.40 -> 231.07 @3.00; `flap` 0.892 @2.40, 0.9845 @2.60, 0.9975 @2.70, 1.0 from 2.82; lip flat 890 from 2.40.
2. V-shaped reveal CONFIRMED in the render (before C1).
3. Ref04: `card_column_bounds` None at all 7 columns. Before C1 the engine at t=2.40 showed a full card band.
4. Ref05 `card_column_bounds` [top, bottom, count] tops 806/806/805/802/801/801/800; bottoms 885/889/889/884/885/883/881.
5. Ref05 timestamp: INCONCLUSIVE; data support roughly 2.60-2.72 (differences of 1-4 px). Decide at C3 with the user.
6. Flap crest (x=465, first burgundy row): Ref04/Ref05 454, engine 480 @2.40, 473-476 afterwards. Superseded by the valid contour metric in section 14.
7. The old x=300/x=640 crest columns are NOT valid.

### Follow-ups
- F1 DONE (`compact.json`).
- F2 hairline findings (run 48896008417 and later): Ref04 strongest cream band at y=852-854, x about 140-799; at x=465 Ref04 luma around y=850-856: 7, 129, 199, 168, 171, 82, 38. In run 48901852129 (C1 v2 engine) the engine at t=2.40 has a cream band y=849/851-854 spanning x about 126-797 with x=465 luma 105/217/230/214/68 at rows 851-855, i.e. the hairline is present and about 0.5-1 row early; at t=2.44 it is thicker (cream down to row 855). The earlier worry that the C1 hairline is "late" does NOT hold for C1 v2.
- The x=140 wedge observation was attributed to card pixels in C1 v2 (section 13).

## 12. C1 — Ref04 card concealment and pocket correction (first version, session of 2026-12-12)

Superseded by C1 v2 (section 13). Kept for history: commit `901e8eb829c51a10c11c876a851718bd04279108`, `src/engine.js` only, +18/-1. Constant `C1={start:1.92,flatEnd:2.40,end:2.70,offset:287,lip:854,lipSettle:1.99}`, `c1CardOffset(t,base)`, `_pocketLip` block active only for 1.92<=t<2.70. Preflight: new == old for every t outside [1.92, 2.70). CI run 48892786742: exactly 2 expected FAIL gates; Ref06/07/08, seal, closed pose and no-page-errors PASS. Panels showed no V and no exposed card band at t=2.40; reveal monotone 2.50-2.80 (top y 844 -> 801); Ref05 comparison at t=2.70 `[802,889,82]` vs `[802,884,58]`.

## 13. C1 v2 — pushed as `0f5985a`, CI reviewed

STATUS: implemented, measured locally, committed, pushed, CI-reviewed. `src/engine.js` only (+10/-6; blob `1e6b142dea77521b0134f865b4b01695565b380e`).

### What changed (all time-local to [1.92, 2.70); zero outside)
- `C1.offset` 287 -> 284, `C1.lip` 854 -> 855.3, new `C1.seam`=1.5.
- New `c1Hold(t)`: 1 on [1.92, 2.40], smoothStep5 to 0 at 2.70, 0 elsewhere. `cardTilt` multiplied by `(1 - c1Hold(t))`.
- `_drawPocket`: for 1.92 <= t < 2.40 the pocket line is `max(lip.left, min(baseAt(x), flapEdge(x)))`, where `flapEdge` is the lower edge of the front flap minus `C1.seam`; vertices every 4 px plus x=465 only in that window.

### Results (local render of the real engine in that session)
- Outside the window: 18/18 sampled times pixel-identical to the C1 baseline. t=6.38, 7.15, 7.20 are 0 px different from `qa/evidence/b1-runs/48828300009-1/engine_t*.png`; t=2.40 differs by 63447 px (intended).
- Ref04 vs engine t=2.40 at x=465, rows 851-855: ref 129/199/168/171/82, engine 100/215/231/214/68. Hairline strip mean abs luma error 41.85 -> 29.0. Wedge removed. Boundary pop at 1.90 -> 1.92: 10.26 -> 2.34. Reveal monotone; t=2.70 `[802,889,82]` vs Ref05 `[802,884,58]`.

### Known residuals (NOT fixed)
1. The top 2 rows of `assets/invitation-card-rect.webp` contain a grey rim; it shoulders the engine hairline top 1-3 px at x=200/300/640/790 (asset change out of scope; decide with the user).
2. Engine cream is brighter than Ref04 (shading).
3. Spike at 2.12 -> 2.14 (mean diff about 9): flap front/back texture switch + draw-order switch (RC3, C2 scope).
4. `card_column_bounds` returns None for the hairline: a Ref04 gate needs a new metric (C3).
5. `run_baseline_checks`, `b1_checks` and video capture are only verified by CI.

### CI result
- Probe `48899863107`: SUCCESS. Asset-build `48899863094`: failed only at `b1_checks`; the two FAIL gates are `card-exposure-centerline-matches-05` and the t2.40 part of `ref05-ref06-ref07-pixel-identical-to-approved-baseline`. All other B1 gates PASS. Do not force these green before C3.

## 14. F2 flap-contour detector repair (session of 2026-12-12) — VALIDATED

STATUS: done, read-only, `probes/` only. The engine, QA, assets and references were not touched. The previous detector (first burgundy run from y=400) was INVALID; the cause was a colour mask that also accepts warm shadowed background, window-pillar lines and the curtain, plus min/max extents that picked up leaks.

### Final detector (`probes/task1k_contour.py`, commit `1ec6a2c`; used by `probes/task1k_f2.py` `2bc5309`)
- Mask: `r>28, r<150, g<95, r>1.35g, r>1.15b` AND luma `(3r+6g+b)/10 < 75` (LUMA_MAX). The flap is much darker than warm shadowed background.
- Window: x 40-900, rows 400-796 (+8 padding rows); closing 5x5, opening 7x7, connected component containing the seed (465,700); dilate 4 iterations and intersect with the mask (restores the tip); fill holes.
- Per row only the contiguous run nearest the axis x=465 (within 25 px, width >= 6) counts. Curtain/pillar leaks that join the component only far below are ignored.
- Outputs: `crest` (first row with width >= 6), `apex40` (first row with width >= 40), rows every 6 px from y=430, and a luma-gradient cross-check `grad_agree`.
- Run 48901852129 is the valid run. Overlays: `f2c_overlay_own_ref04_ref05_e2.40_e2.70.jpg` (own contour in green on Ref04, Ref05, engine 2.40, engine 2.70), `f2c_ref05_green_vs_e2.70_red.jpg` and `f2c_ref04_green_vs_e2.40_red.jpg` (reference green, engine red, drawn on the engine frame). INSPECTED: green/red follow the visible flap edge on both sides; no curtain leak remains; small stray dashes occur only at the flap base (y above about 750).

### Validity evidence
- Ref04 and Ref05 contours agree within 1-3 px per row over rows 454-658 (for example row 502: 381/556 vs 382/556; row 538: 340/599 vs 341/600), so the same flap shape is measured twice.
- Reference crest 453 matches the independent first-burgundy-row-at-x=465 value 454 from the old probe; engine crest 479 at t=2.40 vs 480.
- Gradient cross-check: median |difference| 1.0 px (references) and 0 px (engine); max 9-11 px at isolated rows.
- RELIABLE ROWS: about 454-658 (use 478-650 for metrics). Rows >= 664 are NOT reliable: the reference left edge shows a 15 px kink at y=664 and the base region contains stray pieces. The engine contour does not reach row 478 earlier.

### Measured flap silhouette (rendered; Ref = Ref04 and Ref05 agree)
| Quantity | Ref04/Ref05 | Engine | Gap (engine - ref) |
|---|---|---|---|
| crest row (first width>=6) | 453 (width 10-14) | 479 @2.40, 474 @2.44, 475 @2.70, 476 @3.00 | crest_dy +26 @2.40, +21 @2.44 (vs Ref04), +22 @2.70, +23 @3.00 (vs Ref05) |
| apex40 row | 456 | 486 @2.40, 478 @2.44, 483 @2.70/3.00 | +30, +22, +27, +27 |
| left / right edge at y=490 | 395 / 542 | e2.70: 437 / 493 | engine narrower by 42 / 49 px |
| left / right edge at y=550 | 327.5 / 614 | 371 / 560 | 43.5 / 54 |
| left / right edge at y=640 | 225 / 709 | 271 / 660 | 46 / 49 |
- Side slopes are nearly equal (about 1.12-1.13 px per row for both), so the sides of the engine flap are a vertical translation of the reference by about 41-43 rows, while the TIP differs by only 22-27 rows: the reference tip is much blunter (width 66 at y=460, 89 at y=466, 106 at y=472; the engine is about 30-42 wide at 6 rows below its top). Extrapolated virtual apex: reference about y=425, engine about y=465.
- The reference axis appears about 1.5-4 px to the right of the engine axis (left gap 42-46, right gap 49-54). Unverified; may be a perspective or measurement effect.
- Engine contour is stable for t >= 2.44 (e2.70 and e3.00 differ by at most 1-2 px), consistent with flap=1.0.
- Hypotheses NOT verified: that the open-flap geometry is wrong in `_flapPoint`/`_drawFlap` (versus a different flap outline shape or camera). `FLAP_DEPTH` effect not isolated.

### Ref06/Ref07 follow-up
Resolved by the diagnostic run in Section 16. The flap is visible in both references; the fixed seed is outside their burgundy mask, so the helper uses its column fallback. The fallback output is visually validated by own-contour and paired overlays, but use only the visible/reference-supported row spans recorded in Section 16.

### Remaining uncertainties
- Ref05 timestamp (section 11, item 5) is still open for C3.
- The helper's commit message `a013528` says "validated" before the data existed; the validation happened in runs 48901559789/48901852129.

## 15. Resume checklist for the next session

1. Verify branch `b1/scene-static-reconstruction` and the latest remote SHA; at the last verification before this handover update the tip was `ac212ffff7808092c018b5808b4a1b74b830d4a1`.
2. Confirm `src/engine.js` is C2 v2 (blob `9422c276e883c0abb18f699deae7897338270cb7` at that same checkpoint), not the old C1-only blob.
3. Read Sections 14, 16 and 17. Do not rerun F2/Ref06/Ref07 probes without a reason.
4. Start C3 QA gate migration. Do not weaken/delete checks or alter C2 geometry without new reference evidence.
5. Keep the production repo `undangan-dina-yovi` strictly untouched.

## 16. Ref06/Ref07 open-flap compatibility check (run 48903131165)

Source change: `0f92de7d1080ce8c35d354cb8a9ac2fa6efede92` (`probes/task1k_f2.py`, probe-only). Probe run `48903131165` completed SUCCESS; evidence commit `02a07c686a2c5b213220c9107b8c207f620ce6af`; `probe status: ok`, `f2 status: ok`, `page_errors: []`. No engine, asset, reference or QA source was changed by that diagnostic commit. At the time of this probe the engine was still C1 v2; that historical state was superseded by C2 v2 in Section 17.

### Visual confirmation
- Ref06 is an open-flap frame. `f2c_ref06_own_contour.jpg` tracks the visible maroon flap edge on both sides; `f2c_ref06_green_vs_e6.38_red.jpg` shows the Ref06 contour (green) outside the current engine t=6.38 contour (red).
- Ref07 also has a visible upper flap above the invitation card. `f2c_ref07_own_contour.jpg` tracks the exposed silhouette; `f2c_ref07_green_vs_e7.15_red.jpg` shows the same direction of mismatch. The card occludes the lower part of the flap, so Ref07 comparison has a shorter usable row span.
- The raw panels `f2_ref06_vs_engine_t6.38.jpg` and `f2_ref07_vs_engine_t7.15.jpg` independently show the same qualitative result: references have a higher, broader, rounder open flap; current engine is narrower and more pointed.

### Detector caveat
- For Ref06, Ref07, engine t=6.38 and t=7.15, `seed_in_mask=false`. The helper therefore used its fallback component from the axis column rather than the fixed seed-connected component used on Ref04/05.
- This is NOT accepted on the numeric flag alone. The own-contour and paired overlays were inspected and visibly trace the flap, not the curtain/pillar/card. Treat these as visually validated fallback-component measurements, not seeded-component measurements. If changing the detector, preserve the committed overlays and make the selection mode explicit.

### Measurements (engine minus / versus reference; pixels)
| Quantity | Ref06 | Engine t=6.38 | Ref07 | Engine t=7.15 |
|---|---:|---:|---:|---:|
| crest row | 449 | 476 | 449 | 476 |
| apex40 row | 454 | 483 | 453 | 483 |
| apex width | 43 | 41 | 47 | 41 |
| edge x at y=490 | 392 / 544 | 438 / 492 | 392 / 547 | 438 / 492 |
| edge x at y=550 | 323 / 615 | 371 / 559 | 323 / 621 | 371 / 559 |
| usable contour rows | 478-658 | 478-670 | 478-556 | 478-556 |

- Ref06 vs engine t=6.38: 33 sampled overlapping rows; mean left-edge offset 40.21 px and right-edge offset 53.79 px (reference extends farther on both sides). Use the per-row values in `f2_compact.json`; ignore the summary max_abs at contaminated base rows.
- Ref07 vs engine t=7.15: 14 sampled overlapping rows because the invitation card hides the lower flap; mean offsets 47 px left and 59 px right. Use only visible rows 478-556.
- Both later references therefore support the same qualitative open-flap correction as Ref04/05: current engine is too low/narrow. They do NOT match the old engine shape.

### C2 temporal/design decision
The C2 correction must NOT be blended back to the old narrow shape at t>=5. It should persist across the regular open-flap pose represented by Ref04/05/06/07. Implement as an open-pose-only adjustment, not a global `FLAP_DEPTH`/closed-pose change. Ref08 has a separately protected cached/hero flap contour and must remain unchanged. The old pixel-identical baseline expectations for Ref06/07 are superseded only for the flap pixels intentionally corrected; C3 must add explicit reference-contour acceptance while maintaining all unrelated regression checks.


## 17. C2 v2 implementation and CI outcome (2026-12-12)

### Source and remote state

- C2 v2 commit: `a2d88f5afe5ebffedad17d2eb5cc8eec74b9e81c`; it changes only `src/engine.js`.
- The implementation uses scale 1.125 about the hinge, axis shift +3 px, rounded tip radius 88, and shoulder fillets radius 100 bounded by x=80..852. The same corrected silhouette is used for the shadow. During push, the curved Ref08 cache is clipped with a rounded-tip sliver so the tip does not pop.
- Probe run `48906049835` for source `a2d88f5`: SUCCESS.
- Asset-build run `48906049802` for source `a2d88f5`: FAILURE at `b1_checks`; see the exact gate results below. Asset rebuild, geometry check, frame capture, standalone build and `run_baseline_checks` succeeded.
- GitHub Actions published failure-status commit `ac212ffff7808092c018b5808b4a1b74b830d4a1` after run completion. It is a bot/status/evidence commit; the branch still contains C2 v2. At last verification the branch tip was `ac212ffff7808092c018b5808b4a1b74b830d4a1` and `src/engine.js` blob was `9422c276e883c0abb18f699deae7897338270cb7`.

### Exact CI failure gates

Only these two `FAIL` lines appeared in `b1_checks`:

1. `card-exposure-centerline-matches-05` — reference bounds `[802, 884, 58]`; engine bounds `null`. This is the known Ref05/C1-era mismatch. It is a C3 QA-metric problem, not a C2 flap geometry failure.
2. `ref05-ref06-ref07-pixel-identical-to-approved-baseline` — expected to fail because C2 intentionally changes the open flap. Changed pixels versus the old baseline: t=2.40 `217758`; t=6.38 `70551`; t=7.15 `24345`; t=7.20 `24345`. Do not revert the corrected flap or weaken unrelated regression coverage to satisfy this old gate.

All other logged `b1_checks` entries were PASS, including Ref06/07 card registration, Ref08 flap/seal anchor registration, Ref08 shoulder contour registration (max error 4 px against 5 px tolerance), Ref08 pocket profile (max error 2 px against 4 px tolerance), Ref08 transition monotonicity, and the unchanged endpoint samples. `run_baseline_checks` passed, with full playback, video decode, reduced motion, browser errors and all listed responsive viewport checks passing.

### C3 acceptance work — required next

- Replace the Ref05 centerline detector/gate with a metric that can detect the visible card exposure in the engine and reference consistently. Preserve the intended tolerance; do not just skip the gate.
- Replace the whole-frame pixel-identical gate with reference-based flap-contour checks for Ref04/05/06/07 plus checks protecting non-flap regions. Use the validated F2 detector and its row-span caveats; Ref07 is only reliably visible at rows 478-556.
- Add the Ref04 hairline acceptance and monotonic-reveal checks already specified in Sections 9 and 11.
- Keep Ref08 cache/hero checks and all unrelated baseline gates intact.
- After QA changes, run the appropriate workflows and inspect every failure. Do not claim B1/C2 accepted until the new C3 checks and full regression pass.

No asset build outputs from run `48906049802` were published. Do not interpret its red conclusion as a failure of asset generation or a new engine crash: it was a validation-gate failure.