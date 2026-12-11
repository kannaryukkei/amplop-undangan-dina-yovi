# TASK 1K — HANDOVER (Ref04 / Ref05 envelope animation correction)

Repository: `kannaryukkei/amplop-undangan-dina-yovi`
Authorized branch: `b1/scene-static-reconstruction`
Production repo `kannaryukkei/undangan-dina-yovi`: STRICTLY OFF-LIMITS.

GitHub is the source of truth. Chat history and session memory are not.

## 0. Verified repository state

| Item | Value | Status |
|---|---|---|
| C0 commit (this file, first version) | `ac9636107d9b0911ae388ee2ed24b633efc5deda` (40 hex chars) | VERIFIED from the branch reference: it was the branch tip, `get_commit` returned it, the file was fetched at that exact SHA |
| C0 parent | `044f4c6dfe07b0309d596bdbf81d26bf0803f714` (bot evidence commit, Actions run 48873458408) | VERIFIED by first-parent history walk from the C0 SHA; the GitHub tool does not expose a `parents` field |
| Doc commit before P1 | `f02109146b3690b975c775a30417d51dd47768b2` | VERIFIED as branch tip at the start of the P1 session |
| P1 stray commit | `a07ae8c272836745b39f10d63ff30a03bd3c109d` added `probes/.write-permission-check` | MISTAKE: a write-permission test that actually committed. Triggered nothing (no probe workflow existed yet). Removed by `26734f70e42408bb956c3b112c9397166bd3b60c` |
| P1 probe script | `925467802036af5cf278a3d57c1f9acea85078b0` (`probes/task1k_probe.py`, 11129 bytes) | VERIFIED (API response size equals the locally compiled file) |
| P1 handover update | `aa4d970fd3e85ed4830a6a2e95c5200d81bdfaa3` | VERIFIED |
| P1 workflow (trigger) | `4de358431466d2eb5835582a2a2a87032ea96f63` (`.github/workflows/b1-task1k-probe.yml`, 2895 bytes) | VERIFIED. This push started Actions run 48889913234 |
| P1 baseline evidence (bot) | `bb4e6561892f5f03a5628da3e47800e04a73361d` `evidence(task1k): probe run 48889913234 [skip ci]`, files under `qa/evidence/task1k-probe/48889913234-1/` | VERIFIED via `get_commit` (13 files added, nothing else) and by reading `probe.json` and two panels |
| P1 handover (baseline results) | `d2c6c7d74190feef273643e04a071c352e97d30b` | VERIFIED as branch tip at the start of the C1 session (2026-12-12) |
| C1 handover (start status and plan) | `d5f1491ad4075acb6ec76e24fbde07664b9cb85c` | VERIFIED (commit returned by the connector, listed on the branch) |
| C1 source commit | `901e8eb829c51a10c11c876a851718bd04279108` (`src/engine.js`, blob `cb3f00729440fa5f621358e1a0ededd274736bc4`) | VERIFIED via `get_commit`: exactly one file, +18 / -1 lines, nothing else |
| C1 CI: probe evidence (bot) | `840a190d322c6f9e6eca9bf1d1c44f533b09505f` `evidence(task1k): probe run 48892786989 [skip ci]`, files under `qa/evidence/task1k-probe/48892786989-1/` | VERIFIED via `get_commit` (13 files added) |
| C1 CI: B1 failure status (bot) | `3e09e44a2210a96fd9b3845b40e669b9b3ebc011` `ci(b1): failure status for Actions run 48892786742 (no assets committed) [skip ci]` | VERIFIED. Two expected t=2.40 gates red, see section 12 |
| Source baseline (before C1) | `ff6adc731ae84c04ee4a67ade580ad6f12659781` (`src/engine.js` blob `60e28cb8`) | Superseded by the C1 source commit |
| F2 probe script | `96cc565c0dc44a0ada6a9de49070b53a5046bf4e` (`probes/task1k_f2.py`) | VERIFIED on branch; read-only hairline + contour analysis |
| F2 probe hook | `2e532a6b795c07dfbdf3201f44865780abfd9d1a` (`probes/task1k_probe.py`) | VERIFIED; invokes F2 after the existing sweep, isolated from sweep exit status |
| F2 CI evidence | `d4d423bcbbd3bb53f9b90e9bf74c17dc634229a0` (run `48896008417`) | VERIFIED: probe and F2 SUCCESS; evidence under `qa/evidence/task1k-probe/48896008417-1/` |
| Latest remote branch HEAD | `d4d423bcbbd3bb53f9b90e9bf74c17dc634229a0` | VERIFIED by comparing this SHA with `b1/scene-static-reconstruction`; identical |
| Latest remote `src/engine.js` | blob `cb3f00729440fa5f621358e1a0ededd274736bc4` (C1 commit `901e8eb`) | VERIFIED. The subsequent 3-point C1 correction mentioned by the prior Claude session is NOT in this remote file/commit history |
| Session 2026-12-12 (C1 v2): prior local workspace | NOT recoverable (sandbox empty at session start). The 3 earlier edits were re-derived from measurements, NOT recovered. Result pushed as `0f5985a3c801a3b91f07bba0afc99a621f059b94` (`src/engine.js`, +10/-6, one file; blob `1e6b142dea77521b0134f865b4b01695565b380e`, byte-identical to the locally tested file, hash compared) on top of `3bd3487` (section 13). CI NOT yet read | VERIFIED |
| Local working tree after prior Claude's last action | Unknown; prior session reported starting a 3-point edit after cloning at `d4d423b`, but no commit or diff was supplied | UNVERIFIED / POSSIBLY UNCOMMITTED. Recover only if that exact workspace is still accessible; otherwise re-derive from remote evidence. |

## 1. Environment capabilities (verified by running them)

| Capability | Result |
|---|---|
| `git clone` | Earlier sandbox sessions were blocked; the latest Claude session reported a successful clone at `d4d423b` |
| Playwright + Chromium, Python numpy/PIL/cv2/scipy, FFmpeg 6.1.1, Node 22 | present; prior Claude reported local Chromium render in 5.7 s |
| Rendering the real engine locally | Prior Claude reported a 542-frame hash baseline and local output matching CI. This is a session claim, not independently re-verified here. |
| Viewing images | WORKS through `get_file_contents` for small images (the 30 KB probe panels display inline). A 1.25 MB PNG does NOT |
| Reading large text | `get_file_contents` returns a 6k-line `probe.json` inline and it costs a lot of context. In the C1 session a subagent read it in its own context and returned a compact table (works, see section 12). Better: probe follow-up F1 (section 11) |
| GitHub Actions | WORKS: renders and commits evidence. No tool here can trigger or read Actions runs/artifacts directly; only committed files are readable |
| GitHub write access | `create_or_update_file` and `delete_file` WORK (one file per commit, pass the current blob sha when updating). `push_files` (multi-file commit) is REFUSED: "connector requires additional permissions". Use one file per commit |

Consequence: all rendering evidence must come from CI, committed back as small files.

## 2. Objective and reference mapping

Correct Ref04/Ref05: early card appearance, pocket-lip V-shaped reveal, open-flap geometry, Ref05 timeline mapping. Approved reference images are the source of truth.

Target mapping: Ref04 t=2.40; Ref05 candidate t about 2.70 (formerly t=2.40; see section 11 for how weak the evidence is); Ref06 t=6.38; Ref07 t=7.15 (7.20 identical); Ref08 t=10.80.

## 3. Findings

### Root causes, re-checked against `src/engine.js` (analytic evaluation, not a render) and now partly confirmed by the rendered probe (section 11)
- RC1 CONFIRMED. `_drawCard` starts at t>=1.92. `cardOffset` is 238.0 at t=1.92 and 237.4 at t=2.40.
- RC2 CONFIRMED (also by render). `_pocketLip`, t<2.4: sides 850->890, center 1158->890 over 1.92-2.40 (t=2.20: sides 878, center 967 = V). At t=2.40 the lip is flat at 890.
- KEY: the engine at t=2.40 already IS the Ref05 state. This was calibrated deliberately in Task 7 (`docs/B1_T2_40_CARD_DIAGNOSIS.md`). Ref04 was never mapped to any time.
- RC3 CONFIRMED exactly: front/back texture switch t=2.121174; draw-order switch (flap>=.52) t=2.129461.
- RC4 CORRECTED, NOT A DEFECT. Seal at exactly (474,1401) from t=2.40; existing gate `detached-seal-round-at-ref05` passes. Do not change the seal.
- RC5 CONFIRMED BY RENDER (section 11): rendered flap crest at x=465 is about 21-26 px lower than Ref04/Ref05 at every t in 2.40-3.00, including when the flap parameter is already 1.0. So this is GEOMETRY, not only timing. Reaching the reference needs an effective depth about 359 vs `FLAP_DEPTH`=346 (analytic). `_flapPoint` is also used by `_sealPose` (attached phase, t<=1.90) and by `_buildRef08FlapCache` (theta=.995pi). Any open-pose correction must not change `_flapPoint` for the closed/early phase or the Ref08 cache.
- The earlier "NEW RISK" (flap timing vs geometry) is RESOLVED in favour of geometry: timing explains at most about 4 px of the gap (480 at t=2.40 vs 476 once the flap is fully open).

### Measurement reconciliation (the "73 vs 58,262" inconsistency)
All figures are different metrics, not contradictions:
- `qa/b1_checks.py::card_column_bounds` = 1-D count of cream pixels along column x=465, rows 760-1001. Committed result (run 48873458408): Ref05 `[802, 884, 58]`, engine t=2.40 `[805, 889, 73]` (top error 3, bottom error 5, tol 6). The probe reproduces exactly these numbers for Ref05 and the engine at t=2.40, so the probe metric is the QA metric.
- 58,262 (previous session) is a 2-D total card area. Never compare it to the 1-D counts.
Rule: use `card_column_bounds` for centerline checks and name any 2-D area metric separately.

### Offset target
Task 7 measured card top y=844 at offset 278.6 (centerline). Ref04 needs top about 852, so offset about 286.6 (approx 287). C1 used 287; the rendered result is in section 12 (the card is concealed at x=465 from 2.12 to 2.48, so the exact rendered top at t=2.40 is still not measured).

## 4. Existing QA definitions of Ref04/Ref05

| Item | Definition |
|---|---|
| `card-exposure-centerline-matches-05` | Ref05 vs engine t=2.40, tol 6. Must be retargeted to the new Ref05 time. NOW RED after C1 (engine_bounds None: only a hairline at t=2.40). Retarget is C3, not C1. |
| `detached-seal-round-at-ref05` | Ref05 Hough circle vs `_sealPose(2.40)`. Seal pose unchanged, stays valid. PASS after C1. |
| `ref05-ref06-ref07-pixel-identical-to-approved-baseline` | engine t2.40, t6.38, t7.15, t7.20 vs `qa/evidence/b1-runs/48828300009-1/engine_*.png`. The directory exists and must NOT be deleted. t2.40 intentionally changed (RED after C1: 63447 px changed); t6.38/7.15/7.20 are pixel-identical (VERIFIED in run 48892786742). |
| Ref04 | NO gate. `card_column_bounds` CANNOT measure Ref04 (returns None at all 7 columns: the card sliver is under the 10 px count threshold). A Ref04 gate needs a NEW metric; do not lower the existing thresholds. |
| t2.72, t2.82 | rendered (seal ROI crops only), ungated; seal pose identical to t2.40 |
| `run_baseline_checks.py::continuous-card-extraction` | cardOffset(1.92) > cardOffset(4.4) > cardOffset(6.38), strictly. Run 48892786742: `run_baseline_checks rc=0`. |
| `card-tail-hidden-below-envelope` | t=2.0,2.2,2.4,2.6 (pale px below envelope < 150). Run 48892786742: PASS, 29 px at all four times. |
| Ref08 gates | built on `_ref08FlapBase` from `_flapPoint(CX,.995pi)`: flap crest +-3, contour +-5, pocket profile +-4. Protect. Run 48892786742: all PASS (crest 169 vs 168, contour max 4, pocket profile max 2). |

Last full-green gate state: run 48873458408 (`qa/b1-results.json` then). After C1 (run 48892786742) 2 gates are red by design, see section 12.

## 5. How GitHub Actions renders and publishes

- `b1-asset-build.yml` triggers on push to this branch when changed paths match `src/**`, `assets/**`, `qa/**`, `reference/**`, `docs/B1_*.md`, `prepare_assets_b1.py`, `index.html` etc. (generated outputs excluded). Skipped for `github-actions[bot]` pushes and `[skip ci]` messages. A root `TASK1K_HANDOVER.md` change does NOT trigger it. Pushes through the GitHub integration are non-bot pushes and DO trigger it when paths match.
- Pipeline: checkout branch tip, Python 3.12, FFmpeg, `pip install -r requirements-b1.txt`, `playwright install chromium`, `prepare_assets_b1.py`, then `setup_workspace`, `analyze_b1_inputs`, `check_flap_geometry`, `capture_frames`, `build_standalone`, `run_baseline_checks`, `b1_checks` (writes `qa/b1-results.json` before exiting non-zero on any FAIL).
- Success: bot commit "build(b1): regenerated assets + QA evidence from Actions run <id> [skip ci]" with assets, `qa/b1-results.json`, `docs/B1_RESULTS.md`, `CONTINUATION.md`, and the whole `qa/evidence/b1-runs/<run>-1/` directory (engine_tX.png ~1.2 MB each, MP4, ROI crops).
- Failure: bot commit "ci(b1): failure status ... (no assets committed) [skip ci]": text logs, `qa/b1-run-status.json`, `qa/b1-results.json`, banners in `docs/B1_RESULTS.md` and `CONTINUATION.md`. NO images committed. (Observed in C1: run 48892786742, commit `3e09e44`; logs under `qa/evidence/b1-runs/48892786742-1/logs/`.)
- Publishing refuses to overwrite `SUCCESS_FILES` that changed on the branch after the run's source commit. Do not edit `CONTINUATION.md`, `docs/B1_RESULTS.md`, `qa/b1-results.json`, `qa/b1-generator-report.json` or `assets/*` by hand while a run is in flight.
- Observed latency: the asset-build about 2-2.5 minutes (C1: started 22:51:39Z, failure status 22:53:44Z); the probe run about 60-70 seconds (C1: evidence commit 22:52:19Z).
- `b1-visual-review.yml` only uploads an artifact (not readable here) and compares t=2.4 against BOTH refs 04 and 05.
- `b1-task1k-probe.yml` (section 11) also triggers on `src/**`, so an engine push starts BOTH the asset-build and a probe run. Their bot commits can race; both publish with retry-from-new-tip. Re-read the tip before every push.

## 6. Protected checkpoints / constraints

- `FLAP_DEPTH`, closed-pose geometry, Ref01-03, seal anchor: unchanged.
- Ref06 (6.38), Ref07 (7.15 and 7.20 identical), Ref08 (10.80 including flap cache): any difference must be measured and justified.
- Never weaken thresholds. Retargeting a gate to a new timestamp is allowed only with the reason documented, tolerances unchanged.
- No force-push, no reset, no production repo, no PR/merge.
- A change to `_flapPoint` at theta=.995pi changes frames at t6.38/7.15/7.20/10.80. Apply any open-flap correction as a weighted term local to the opening window or to `_drawFlap`, never as a global change, unless measured and justified.

## 7. Implementation strategy (CI-only rendering)

1. Pre-flight in the sandbox (no CI): run engine.js's pure functions (`sample`, `_pocketLip`, `_flapPoint`, `_drawPocket` path with a mocked ctx) in Node. Assert new == old EXACTLY for every t>=t5 (this guarantees Ref06/07/08 frames stay pixel-identical) and check monotonic reveal and continuity for t<t5.
2. Design rule: new = old + correction weighted by `w(t)` that is exactly 0 for t>=t5. Hold card offset about 287 and lip about 854 through t=2.40, then ease to the old curves by t5. The V-to-flat lip morph must be finished before the card is exposed (flap draw-order switch at 2.129).
3. Probe: DONE, see section 11.
4. Iterate: C1 engine change; read the probe's compact output and panels from the branch; repeat.
5. C3 only: retarget the three gates listed in section 4 and add a Ref04 gate at t=2.40 (new metric) plus a monotonic-reveal gate, with tolerances unchanged.
6. Re-read the branch tip before every push (bot commits land on the same branch). Contents-API commits are made on the tip; never from a stale copy.

## 8. Current implementation status

| Checkpoint | Status |
|---|---|
| C0 handover | DONE, verified |
| Read-only investigation 1 and 2 | DONE |
| P1 probe infrastructure (new files only) | DONE and VERIFIED end to end by run 48889913234 (`status: ok`, no page errors) |
| Baseline probe evidence (no engine change) | DONE (section 11) |
| C1 Ref04 card and pocket correction | WIP. Base correction `901e8eb`; C1 v2 (3-point refinement, section 13) pushed as `0f5985a`, locally measured, NOT yet CI-verified (probe + asset-build runs pending). |
| F2 hairline + contour probe | DONE / CI SUCCESS (`48896008417`), but the hairline evidence is diagnostic and the current contour detector is NOT VALID for C2 (see section 11). |
| C2 open flap geometry | NOT STARTED; do not use F2 contour summary without repairing its detector. |
| C3 Ref05 timeline and QA mapping | NOT STARTED |
| C4 full regression | NOT STARTED |
| C5 CI and final verification | NOT STARTED |

C1's only remotely committed engine change remains `901e8eb` (`src/engine.js`, +18/-1). F2 adds probe-only code/evidence. No C1 correction from the latest Claude local session has been verified on the remote branch.

## 9. Exact next action (superseded by section 13 for C1; steps 4-7 below still apply)

See section 13 first: C1 v2 is on the branch (`0f5985a`); read the probe and B1 runs it triggered. Then continue with step 4 (repair F2 contour detector) and C2.

(Original text, handoff of run 48896008417:)

The current remote branch is `d4d423bcbbd3bb53f9b90e9bf74c17dc634229a0`. This is the only guaranteed recoverable state.

1. First inspect whether the prior Claude workspace/local clone is still accessible and has the uncommitted `src/engine.js` diff (the previous agent said it had just started a 3-point C1 correction). If found, inspect the exact diff and run `git diff`; do not push blindly. If the workspace is not accessible, start from the remote `src/engine.js` blob `cb3f00729440fa5f621358e1a0ededd274736bc4`. Do not invent the missing three edits.
2. Continue C1 correction using F2 hairline evidence: Ref04 bright band is y=852-854; x=465 has a strong luma feature near y=852-853, absent in engine t=2.40 but present in engine t=2.44. Inspect `f2_hairline_zoom_ref04_e2.40_e2.44_e2.50.jpg` and make the smallest timing/geometry correction only if the visual comparison supports it. Also inspect `f2_wedge_e1.96_e2.04_e2.12.jpg` to resolve the x=140 observation. Preserve the 542-frame local/CI parity claim by reproducing it before trusting local render iterations.
3. The F2 hairline output is diagnostic, not a pass/fail gate. Do not claim C1 accepted until the actual panels and visual result have been reviewed.
4. Repair the F2 flap-contour detector before C2: it currently reports crest y=400 for every reference and engine frame, which is false. Build a geometrically constrained flap mask/ROI, validate its contour against Ref04/05 and overlays, then use it to guide C2. Never base C2 on the current F2 contour summary.
5. C2 geometry remains unresolved (original verified mismatch about 21-26 px at x=465). Keep any correction localized to the open-flap phase or `_drawFlap`; preserve closed pose, Ref01-03, seal anchor, `FLAP_DEPTH`, Ref08 cache, and exact Ref06/07/08 regression frames.
6. Only after C1 and C2 are reviewed, proceed to C3 QA retarget and new Ref04 hairline/monotonic-reveal gates. Never weaken thresholds.
7. At every checkpoint, update this file, commit/push one file at a time, verify remote SHA and CI. If quota is low, stop engineering and persist the exact state first. Do not repeat C0/P1 or the already completed F1/F2 runs.

## 10. Resume instruction

Fetch `b1/scene-static-reconstruction` of `kannaryukkei/amplop-undangan-dina-yovi`, read `TASK1K_HANDOVER.md`, verify the tip, and continue at the "Exact next action" in section 9. Do not repeat the forensic diagnosis, the baseline probe or the C1 implementation.

## 11. P1 — probe infrastructure and baseline results

### Files and behaviour
New files only: `probes/task1k_probe.py`, `.github/workflows/b1-task1k-probe.yml`. Write method: one file per commit.
- DEVIATION from the earlier plan: the script lives in `probes/`, not `qa/`, because any `qa/**` change triggers `b1-asset-build.yml` (regenerates assets, commits about 35 MB of PNGs per run).
- Workflow triggers on push to this branch for `probes/**`, `src/**` and its own yml. Skipped for `github-actions[bot]` and `[skip ci]`, so probe-triggering commit messages must NOT contain `[skip ci]`. Own concurrency group. Steps mirror the asset-build job, publish step runs with `if: always()`.
- `run`: renders the real engine (941x1672) for t=1.90..3.00 step 0.02 (56 frames). Per frame: `card_column_bounds` (verbatim QA metric, rows 760-1001) at x=140,200,300,465,600,700,790; flap crest at x=300,465,640; engine state (`sample(t)` scalars, `_sealPose`, `_pocketLip(t)`); mean abs luma error vs Ref04/Ref05 in card_band/flap/pocket regions; every 0.10 s the first row changed by drawing the pocket. Same metrics on Ref04 and Ref05.
- Output `qa/evidence/task1k-probe/<run_id>-<attempt>/`: `probe.json`, 8 JPEG panels (Ref | engine | 50% blend, 1125x310, 29-33 KB each), `logs/`.
- JSON keys (verified in C1): `rows[]` (56 entries) with `card_cols{x:[first,last,count]|null}`, `crest{300|465|640:{burgundy_first_y,max_step_y,max_step}}`, `state{cardOffset,pocketLip{left,center,right},flap,...}`, `region_err_vs{04|05:{card_band,flap,pocket}}`, `pocket_onset{x:y|null}` (present only on every 0.10 s row); `refs{04|05:{card_cols,crest}}`; `summary`, `panels[]`, `page_errors`.

### Verified: probe works
Run 48889913234, source `4de3584`: `status: ok`, `page_errors: []`, 56 rows, 8 panels. `_pocketLip(t)` accepts `t` and returns `{left, center, right}`. Not verified because they did not occur: the retry path of publish (first attempt succeeded). The C1 run 48892786989 also published on the first attempt with `page_errors: []`.
Note: `qa/evidence/task1k-probe/48889913234-1/logs/prepare_assets_b1.log` etc. were committed; summary.txt lists the rc of the two mirrored steps. Not read in detail.

### Baseline measurements (all from probe.json of run 48889913234, engine UNCHANGED)
1. Engine state: `cardOffset` 238.0 @1.92 -> 237.39 @2.40 -> 231.07 @3.00 (monotone decreasing); `extraction` 0.0050 @2.40 -> 0.0568 @3.00; `flap` 0.892 @2.40, 0.9845 @2.60, 0.9975 @2.70, 1.0 from 2.82; lip flat 890 (left=center=right) from 2.40; seal at (474,1401) from 2.40.
2. V-shaped reveal CONFIRMED in the render: card centerline x=465 is `[815, 1000+]` at t=2.12 and `[807, 964]` at t=2.20 (window cap 1001); `pocket_onset` at x=465 is 965 @2.20, 899 @2.30, 890 @2.40. Sides stay near 890-897.
3. Ref04: `card_column_bounds` is None at all 7 columns (sliver too thin for the 10 px rule). The engine at t=2.40 shows a full card band `[805, 889]` at x=465. Panel `ref04_vs_engine_t2.40.jpg` (inspected): Ref04 shows an open flap and only a hairline of card at the pocket edge; the engine shows a large exposed card band and a lower, narrower flap. Ref04 is NOT matched by any engine time in the sweep (best region error 35.3 at t=1.90, which is only a closed-card frame).
4. Ref05 `card_column_bounds` [top, bottom, count] at x=140/200/300/465/600/700/790: tops 806/806/805/802/801/801/800; bottoms 885/889/889/884/885/883/881. The Ref05 lip is therefore not perfectly flat (881-889); the engine bottom is 889 at all columns from t>=2.36 (flat 890). Bottom error would be 4/0/0/5/4/6/8 (only x=465 is gated, tol 6, error 5).
5. Ref05 timestamp: INCONCLUSIVE, weak. Engine tops at x=465: 805 @2.40, 804 @2.50, 803 @2.60, 802 @2.66-2.72, 801 @2.74-2.80, 800 @2.82. Top error at x=465 is 0 for t=2.66-2.72. But summed |top error| over the 7 columns (computed by hand from the rows): 14 @2.40, 11 @2.50, 10 @2.60, 13 @2.70, 24 @2.82. Card-band luma error vs Ref05: 16.75 @2.40, 15.18 @2.60, 14.31 @2.70 (minimum), 16.30 @2.82. So: the earlier hypothesis "2.70-2.82" is NOT supported at 2.82; the data support roughly 2.60-2.72, with differences of only 1-4 px. The existing gate passed at t=2.40 in the baseline (error 3 <= 6). Decide at C3 with the user.
6. Flap crest (rendered, x=465, first burgundy row / strongest step): Ref04 454/452, Ref05 454/452. Engine 480/478 @2.40, 473/471 @2.50-2.56, 476/474 @2.68, 476/475 from 2.78 to 3.00. Gap about 21-26 px at every t, also when the flap parameter is 1.0 -> geometry defect (RC5), not timing. The rendered crest is about 10 px lower than the analytic handover figures (468.7 @2.40, 465.19 from 2.82): the two metrics differ and the cause is unresolved; use the rendered metric for acceptance. Panel `ref05_vs_engine_t2.70.jpg` (inspected): the reference flap apex is visibly higher and the shoulders wider and rounder; the engine flap is a narrower triangle. The Ref05 card band position and ornaments line up closely with the engine at t=2.70 (card width looks similar).
7. Probe limitation: crest columns x=300 and x=640 are NOT valid. The engine values there are constant over time (476/475 and 394), i.e. static scene features, while the references have strong edges at y=572 (x=300, step 35-38) and 577 (x=640, step 18-21) that the engine lacks (steps 9 and 5). This is consistent with a narrower engine flap but is not proof; C2 needs a better flap-contour metric.

### Follow-ups for the probe

- F1 DONE and CI-VERIFIED: source commit `32502882efb617535fdb40d674e15824a03e8141` adds `compact.json` generation to `probes/task1k_probe.py`. Run `48894799217` completed SUCCESS; `probe status: ok`, 56 rows, `page_errors: []`, publish succeeded. Evidence: `qa/evidence/task1k-probe/48894799217-1/compact.json` (blob `52371720ba581778a209cb12732b28373c697f11`). It keeps the full `probe.json` and all eight panels. Key measurements: Ref04/Ref05 card bounds at x=465 are respectively `null` / `[802,884,58]`; Ref04 and Ref05 flap crest are `454/452`; engine at t=2.40 crest `480/478`; card is concealed at t=2.40, reveal begins t=2.50 ([844,860,17]), reaches t=2.60 ([814,874,59]) and t=2.70 ([802,889,82]). The x=140 cream observation at t=1.96-2.06 remains unresolved (compact metric is at x=465; full `probe.json` has the other columns).
- F2 IMPLEMENTED AND CI-VERIFIED, but NOT ACCEPTED AS A VALID C2 CONTOUR METRIC. Script `probes/task1k_f2.py` added by `96cc565c0dc44a0ada6a9de49070b53a5046bf4e`; hook added to `probes/task1k_probe.py` by `2e532a6b795c07dfbdf3201f44865780abfd9d1a`; run `48896008417` SUCCESS, evidence commit / current branch HEAD `d4d423bcbbd3bb53f9b90e9bf74c17dc634229a0`. See findings below.

### F2 — hairline and flap-contour diagnostic (run 48896008417)

Source commits: `96cc565c0dc44a0ada6a9de49070b53a5046bf4e` (new `probes/task1k_f2.py`) and `2e532a6b795c07dfbdf3201f44865780abfd9d1a` (hook from `task1k_probe.py`). Run `48896008417` completed SUCCESS: rebuild, probe, F2, and evidence publication all succeeded; `page_errors: []`. Evidence commit is `d4d423bcbbd3bb53f9b90e9bf74c17dc634229a0`.

Hairline findings from `f2_compact.json`:
- Ref04 has its strongest cream band at y=852-854, spanning approximately x=140-799.
- At x=465, Ref04's luma profile has a strong bright feature around y=852-853 (values about 199/168). Engine t=2.40 has no equivalent peak (values remain around 15-30); engine t=2.44 does show a strong peak (about 157/185). This suggests the current C1 hairline may be late relative to Ref04. Treat it as a diagnostic clue, not a final pixel-acceptance metric; compare the committed zoom panel before altering C1.
- The full F2 output does not settle the x=140 wedge observation by itself. Inspect `f2_wedge_e1.96_e2.04_e2.12.jpg` and attribute the pixels before changing card geometry.

Contour findings — CURRENT DETECTOR INVALID:
- F2 `contour()` scans from y=400 for the first burgundy run. It reports the "crest" at y=400 for Ref04, Ref05, Ref06, Ref07 and all engine frames. That is not the known flap crest around y=452 for Ref04/05, so the reported crest is a false detection.
- The contour summary has implausible large errors (max_abs up to 789 px) and cross-reference contamination. Do NOT use these contour metrics to design or accept C2.
- Repair the segmentation/ROI using the known envelope/flap geometry and validate the detected silhouette against Ref04/05 and a clean engine frame. Produce overlays/panels proving the measured contour tracks the actual flap. Only then use the metric for C2.
- The reference F2 compact values `crest: y=400` are a detector failure, not a newly discovered geometry change.

### Remote state at handoff
- Branch HEAD: `d4d423bcbbd3bb53f9b90e9bf74c17dc634229a0` (verified equal to `b1/scene-static-reconstruction`).
- Remote `src/engine.js` is still blob `cb3f00729440fa5f621358e1a0ededd274736bc4`, i.e. the already committed C1 implementation from `901e8eb`.
- The previous Claude session reported: clone at `d4d423b`, clean working tree, local 542-frame hash baseline matched CI, then started a 3-point edit to `src/engine.js`. No resulting commit SHA or diff exists remotely. These local edits may be lost when changing accounts. Do not assume they exist on the new account; recover the diff from the old workspace only if it remains accessible. If not, re-derive the correction from the committed source and F2 evidence rather than guessing what the three edits were.

## 12. C1 — Ref04 card concealment and pocket correction (session of 2026-12-12)

STATUS: WIP. Implemented, pushed, rendered and measured. Not finished: two gates are red by design and the user has not yet accepted the visual result. STOPPED after C1 as instructed; C2 not started.

### What was changed (commit `901e8eb829c51a10c11c876a851718bd04279108`, `src/engine.js` only, +18/-1)
- Constant `C1={start:1.92,flatEnd:2.40,end:2.70,offset:287,lip:854,lipSettle:1.99}` and helper `c1CardOffset(t,base)`; `sample()` wraps the original `cardOffset` expression with it.
- `_pocketLip(t)`: after the original if-chain, a block active only for `C1.start <= t < C1.end`. For t<2.40 sides ease (smoothStep5, 1.92-1.99) to 854 and the centre keeps the old V but is clamped to the closing front flap's tip, so the V stays behind the flap and is flat by t=2.12 (before the draw-order switch at 2.129). For 2.40<=t<2.70 all three values blend from 854 to the old curve with smoothStep5.
- Card offset: 287 for 1.92<=t<=2.40, then smoothStep5 blend to the old curve, exactly the old value from t=2.70.
- Untouched: flap geometry, `FLAP_DEPTH`, seal, closed pose, Ref01-03, Ref06-08 logic, QA, assets, references, `_drawPocket`, `_drawCard`.
- The end time 2.70 is a provisional engineering blend endpoint. It is NOT a decision to retarget the Ref05 gate.

### Preflight (analytic, Node, pure functions copied from engine.js; NOT a render)
New == old for every t in 0..10.8 step 0.0001 outside [1.92, 2.70) (0 mismatches); exact equality at t=1.90, 2.70, 3.0, 6.38, 7.15, 7.20, 10.8. Max change per 0.0001 s inside the window: offset 0.032 px, sides 0.023 px, centre 0.26 px. Exposure monotone for t>=2.12.

### CI runs
- Probe: run 48892786989, source `901e8eb`, evidence commit `840a190` (`qa/evidence/task1k-probe/48892786989-1/`), `page_errors: []`.
- B1 asset-build: run 48892786742, source `901e8eb`, `setup_workspace`, `analyze_b1_inputs`, `check_flap_geometry`, `capture_frames`, `build_standalone` and `run_baseline_checks` all rc=0; `b1_checks` rc=1. Failure-status commit `3e09e44` (no assets committed).

### B1 result: 2 FAIL, everything else PASS (from `qa/evidence/b1-runs/48892786742-1/logs/b1_checks.log`)
1. `card-exposure-centerline-matches-05`: `{ref_bounds: [802,884,58], engine_bounds: None}`. Cause: at t=2.40 the engine now shows only the Ref04 hairline at x=465 (below the 10 px count rule). EXPECTED. Cannot be fixed in C1 (retarget is C3, thresholds untouched).
2. `ref05-ref06-ref07-pixel-identical-to-approved-baseline`: t2.40 changed 63447 px (intended); t6.38, t7.15, t7.20 changed 0 px (PASS per frame). EXPECTED.
Regression checks that PASS: Ref06 (centerline start 2 / end 1, top boundary 0.646 px, left/right 0, pocket edge profile 3.0 of tol 3), Ref07 (centerline 0 / 7, pocket profile 2), Ref08 (camera, card boundary 0.693 px, artwork anchors 2.5, flap crest 169 vs 168, contour 4, pocket profile 2, `unchanged_endpoint_pose_samples` t2.40/t6.38/t7.15/t7.20), card stable between 7.15 and 7.20 (0 px), `detached-seal-round-at-ref05` (center 0.45 px, radius 0.82 px), seal vs Ref01/02/03 (0.21 / 0.5 / 1.58 px), t=0.78 boundary checks, `card-tail-hidden-below-envelope` (29 px at t=2.0-2.6), `engine-no-page-errors`.
Not available: `docs/B1_RESULTS.md` full table was not read; the video was not produced (no assets on failure).

### Measured Ref04 / reveal results (probe run 48892786989; values extracted by a subagent from `probe.json`, spot-checked against the panels)
| t | card@465 [top,bot,n] | cardOffset | lip L/C/R | pocket_onset@465 |
|---|---|---|---|---|
| 1.90 | None | 238 | 850/1158/850 | None |
| 1.96 | None | 287 | 852.6/1112.9/852.6 | absent |
| 2.00 | None | 287 | 854/1060.4/854 | 1057 |
| 2.10 | None | 287 | 854/868.4/854 | 868 |
| 2.12 | None | 287 | 854/854/854 | absent |
| 2.20 | None | 287 | 854/854/854 | 854 |
| 2.30 | None | 287 | 854/854/854 | 854 |
| 2.40 | None | 287 | 854/854/854 | 854 |
| 2.50 | [844,860,17] | 276.49 | 861.6 flat | 861 |
| 2.60 | [814,874,59] | 246.92 | 882.4 flat | 882 |
| 2.70 | [802,889,82] | 235.39 | 890/890.08/890 | 890 |
| 2.80 | [801,889,85] | 234.25 | 890/890.19/890 | 890 |
| 3.00 | [797,888,88] | 231.07 | 890/890.63/890 | 891 |
- Ref04 itself has `card_cols` None at all 7 columns, so "None at x=465 at t=2.40" matches Ref04 under this metric. It does NOT by itself prove a hairline exists.
- Card-band luma error vs Ref04 at t=2.40: 5.95 (baseline engine best was 35.3). Best t by this metric: 2.44 (4.62), then 2.46, 2.42, 2.40.
- Pocket edge at t=2.40: lip 854 flat (analytic and `_pocketLip` state); `pocket_onset@465`=854. Estimated card top 852.4 (analytic, calibrated from one Task 7 point) is NOT confirmed by a render, because the hairline is below the metric's 10 px rule.
- V-shaped reveal: GONE. The lip centre is 854 from t=2.12; `pocket_onset@465` was 965 @2.20 in the baseline and is 854 @2.20 now. Panel `ref04_vs_engine_t2.40.jpg` (inspected): no V, no exposed card band, flat pocket edge.
- Reveal toward Ref05: monotone (verified over all sampled frames 2.12-2.80): top y 844, 832 (2.54), 820, 809, 803, 802 (2.70), 801 (2.74-2.80); count 17, 38, 58, 71, 82, 82, 85, 83 (2.78; a 2-px dip, under the 5 px threshold). No re-occlusion, no jump. The reveal starts only at t=2.50 and finishes at 2.70 (0.2 s), a faster reveal than the old curve; whether this looks natural is for the user to judge.
- Ref05 comparison: at t=2.70 engine `[802,889,82]` vs Ref05 `[802,884,58]` (top error 0, bottom error 5, tol 6). Card-band luma error vs Ref05 at t=2.70: 14.31 (minimum of the sweep, same as the baseline minimum). Panels `ref05_vs_engine_t2.60.jpg` and `t2.70.jpg` (inspected): at 2.60 the card band is partly exposed (the monogram is cut by the lip), at 2.70 it matches the previous full-band state.
- t >= 2.70 is bit-identical to the pre-C1 curves (analytic proof, and the Ref06/07/08 frames are pixel-identical in CI).

### Remaining issues / not verified
1. Ref04 hairline presence/position is NOT verified by a render. In panel `ref04_vs_engine_t2.40.jpg` the reference shows a thin light line at the pocket edge; the engine panel shows no clearly visible light line, only a darker band just above the pocket edge. Needs a Ref04-capable hairline metric (probe follow-up F2) or the user's eye.
2. Unexplained observation: `card_cols` at x=140 shows cream pixels at t=1.96 (y 859-892) and t=2.00/2.06 (858-885 / 858-869), and at x=790 for 2.12-2.20 (top 760 is the window cap, so that may be background). Not yet attributed to card or pocket-texture highlights. The panels for t<2.40 are not in the probe output. Check before accepting C1.
3. Flap is unchanged: Ref04 vs engine flap crest 454 vs 480 @2.40 (RC5, C2 scope).
4. The two red gates above. CI is red for this commit until C3.
5. A Ref04 gate and a monotonic-reveal gate do not exist yet (C3).

### Exact next checkpoint
Wait for the user's decision (section 9). Next engineering step after approval: C2 (open flap geometry), as a separate instruction. Do not start C2 or C3 without it.

## 13. C1 v2 — session 2026-12-12 (pushed as `0f5985a`, CI pending)

STATUS: implemented, measured locally against `3bd3487`, and pushed as `0f5985a3c801a3b91f07bba0afc99a621f059b94` (`src/engine.js` only; blob `1e6b142d...` verified equal to the tested local file, which also carries an updated C1 comment block). NOT yet CI-verified. Environment: the prior workspace was gone; `git clone` worked, Playwright Chromium launched, local render 5.7 s; the GitHub connector was enabled mid-session for the push.

### Local render parity (verified before trusting local iterations)
Local engine vs committed approved frames `qa/evidence/b1-runs/48828300009-1/engine_t*.png`: t=6.38, 7.15, 7.20 are 0 px different; t=2.40 is 63447 px different, exactly the figure CI reported for C1 (`901e8eb`). (t=10.80 differs by 1.55 M px because that old run predates Ref08 work; not a regression.) The earlier "542-frame parity" claim was NOT re-run.

### Measurements that drove the three corrections (rendered, 941x1672)
1. Ref04 x=465 luma rows 850-856: 7.5, 129, 199, 168, 171, 82, 38 -> card top about 851.4, pocket edge about 855.3. Cream band rows 852-854 at every x in 200-790 (level). C1 baseline engine t=2.40: no card visible at x=465 (pocket edge 854.0, card top about 855).
2. Engine card top at t=2.40 (pocket drawn off) tilted: 856 at x=140 to 852 at x=790 (cardTilt). Ref04 is level -> tilt must be held at 0 inside the window.
3. Cream wedge at x=140 (t=1.96-2.06) is CARD pixels (no-card render: none) exposed between the closing front flap edge and the straight pocket V line (visible in panel: V-shaped cream strips at t=1.96, 2.04; gone from 2.12). C1 baseline had not removed it.

### What changed (all time-local to [1.92, 2.70); zero outside)
- `C1.offset` 287 -> 284, `C1.lip` 854 -> 855.3, new `C1.seam`=1.5.
- New `c1Hold(t)`: 1 on [1.92, 2.40], smoothStep5 to 0 at 2.70, 0 elsewhere. `cardTilt` multiplied by `(1 - c1Hold(t))`.
- `_drawPocket`: for 1.92 <= t < 2.40 the pocket line is `max(lip.left, min(baseAt(x), flapEdge(x)))`, where `flapEdge` is the lower edge of the front flap (L(80,812) -> tip -> R(852,812)) minus `C1.seam`; the path gets vertices every 4 px plus x=465 only in that window.

### Results (local render, real engine)
- Outside the window: 18/18 sampled times pixel-identical to C1 baseline (t=0, .45, .78, .9, 1.48, 1.9, 1.9199, 2.70, 2.72, 2.82, 3.0, 4.4, 6.0, 6.38, 7.15, 7.2, 9.0, 10.8).
- Ref04 vs engine t=2.40 at x=465, rows 851-855: ref 129/199/168/171/82, engine 100/215/231/214/68 (engine cream is brighter by about 15-60 levels). Hairline strip (y 845-859, x 140-800) mean abs luma error 41.85 -> 29.0.
- Wedge removed (panel inspected: t=1.96, 2.04, 2.12, 2.40). Boundary pop at 1.90 -> 1.92 (mean abs diff, region y 780-1000): 10.26 -> 2.34.
- Reveal 2.40 -> 2.80 at x=465 (`card_column_bounds`): top monotone non-increasing, identical to baseline from t=2.66; t=2.70 `[802,889,82]`, Ref05 `[802,884,58]` (unchanged). Max backward count step 2 px (threshold 5, same as baseline).

### Known residuals (NOT fixed, not hidden)
1. The top 2 rows of `assets/invitation-card-rect.webp` contain a grey rim (luma 15-150 depending on x). It makes the engine hairline top 1-3 px "shouldered" at x=200/300/640/790 (Ref04 is clean there). Clean columns (400/465/550) align within about 0.3 px. Fixing it needs an asset change, which is out of scope; decide with the user.
2. Engine cream is brighter than Ref04 (shading difference), not addressed.
3. Spike at 2.12 -> 2.14 (mean diff about 9) exists in baseline too: flap front/back texture switch + draw-order switch (RC3, C2 scope).
4. `card_column_bounds` returns None for the hairline (count rule 10 px) at both Ref04 and engine t=2.40: a Ref04 gate needs a new metric (C3).
5. Not run locally: `run_baseline_checks`, `b1_checks`, video capture. CI must confirm; the same two gates stay red by design until C3 (`card-exposure-centerline-matches-05`, t2.40 part of `ref05-ref06-ref07-pixel-identical-to-approved-baseline`).
6. Not started: repair of the F2 contour detector, C2, C3, C4, C5.

### Exact next action
1. Read the Actions runs triggered by `0f5985a` (commit message has no `[skip ci]`, so both the probe and the asset-build start). Verify the tip first; bot commits land there.
2. Read the new probe evidence (`compact.json`, panel `ref04_vs_engine_t2.40.jpg`) and the B1 log; expect only the two by-design failures.
3. Then repair the F2 contour detector (constrain ROI to the envelope flap, validate with overlays), then C2.
