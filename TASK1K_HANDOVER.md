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
| Source baseline | `ff6adc731ae84c04ee4a67ade580ad6f12659781` (`src/engine.js` blob `60e28cb8`) | VERIFIED. `src/engine.js`, assets and `qa/**` are UNTOUCHED by this task so far |
| Working tree | none: this session has no local clone | LIMITATION |

## 1. Environment capabilities (verified by running them)

| Capability | Result |
|---|---|
| `git clone` | BLOCKED: no DNS for github.com in the sandbox (earlier session). C1 session: `gh` has no repository access either (token invalid / repo not enabled) |
| Playwright + Chromium, Python numpy/PIL/cv2/scipy, FFmpeg 6.1.1, Node 22 | present; Chromium launches and has Canvas 2D |
| Rendering the real engine locally | BLOCKED: binary assets/references cannot reach the sandbox disk. Large GitHub results are saved only as a 726-byte pointer to a raw download URL, which needs network |
| Viewing images | WORKS through `get_file_contents` for small images (the 30 KB probe panels display inline). A 1.25 MB PNG does NOT |
| Reading large text | `get_file_contents` returns a 6.7k-line `probe.json` inline and it costs a lot of context. Read compactly next time (see section 11, follow-up F1) |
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
Task 7 measured card top y=844 at offset 278.6 (centerline). Ref04 needs top about 852, so offset about 286.6 (approx 287). UNVERIFIED until a C1 render.

## 4. Existing QA definitions of Ref04/Ref05

| Item | Definition |
|---|---|
| `card-exposure-centerline-matches-05` | Ref05 vs engine t=2.40, tol 6. Must be retargeted to the new Ref05 time. |
| `detached-seal-round-at-ref05` | Ref05 Hough circle vs `_sealPose(2.40)`. Seal pose unchanged, stays valid. |
| `ref05-ref06-ref07-pixel-identical-to-approved-baseline` | engine t2.40, t6.38, t7.15, t7.20 vs `qa/evidence/b1-runs/48828300009-1/engine_*.png`. The directory exists and must NOT be deleted. t2.40 will intentionally change; t6.38/7.15/7.20 must stay pixel-identical. |
| Ref04 | NO gate. `card_column_bounds` CANNOT measure Ref04 (returns None at all 7 columns: the card sliver is under the 10 px count threshold). A Ref04 gate needs a NEW metric; do not lower the existing thresholds. |
| t2.72, t2.82 | rendered (seal ROI crops only), ungated; seal pose identical to t2.40 |
| `run_baseline_checks.py::continuous-card-extraction` | cardOffset(1.92) > cardOffset(4.4) > cardOffset(6.38), strictly. Holding 287 through 2.40 still passes. |
| `card-tail-hidden-below-envelope` | t=2.0,2.2,2.4,2.6 (pale px below envelope < 150, now 29). Re-check after the offset increase. |
| Ref08 gates | built on `_ref08FlapBase` from `_flapPoint(CX,.995pi)`: flap crest +-3, contour +-5, pocket profile +-4. Protect. |

Existing gate state at HEAD: 100% PASS in `qa/b1-results.json` (run 48873458408).

## 5. How GitHub Actions renders and publishes

- `b1-asset-build.yml` triggers on push to this branch when changed paths match `src/**`, `assets/**`, `qa/**`, `reference/**`, `docs/B1_*.md`, `prepare_assets_b1.py`, `index.html` etc. (generated outputs excluded). Skipped for `github-actions[bot]` pushes and `[skip ci]` messages. A root `TASK1K_HANDOVER.md` change does NOT trigger it. Pushes through the GitHub integration are non-bot pushes and DO trigger it when paths match.
- Pipeline: checkout branch tip, Python 3.12, FFmpeg, `pip install -r requirements-b1.txt`, `playwright install chromium`, `prepare_assets_b1.py`, then `setup_workspace`, `analyze_b1_inputs`, `check_flap_geometry`, `capture_frames`, `build_standalone`, `run_baseline_checks`, `b1_checks` (writes `qa/b1-results.json` before exiting non-zero on any FAIL).
- Success: bot commit "build(b1): regenerated assets + QA evidence from Actions run <id> [skip ci]" with assets, `qa/b1-results.json`, `docs/B1_RESULTS.md`, `CONTINUATION.md`, and the whole `qa/evidence/b1-runs/<run>-1/` directory (engine_tX.png ~1.2 MB each, MP4, ROI crops).
- Failure: bot commit "ci(b1): failure status ... (no assets committed) [skip ci]": text logs, `qa/b1-run-status.json`, `qa/b1-results.json`, banners in `docs/B1_RESULTS.md` and `CONTINUATION.md`. NO images committed.
- Publishing refuses to overwrite `SUCCESS_FILES` that changed on the branch after the run's source commit. Do not edit `CONTINUATION.md`, `docs/B1_RESULTS.md`, `qa/b1-results.json`, `qa/b1-generator-report.json` or `assets/*` by hand while a run is in flight.
- Observed latency: the asset-build about 2-2.5 minutes; the probe run about 70 seconds (workflow commit 22:32:19Z, evidence commit 22:33:31Z).
- `b1-visual-review.yml` only uploads an artifact (not readable here) and compares t=2.4 against BOTH refs 04 and 05.
- NEW: `b1-task1k-probe.yml` (section 11) also triggers on `src/**`, so a C1 engine push starts BOTH the asset-build and a probe run. Their bot commits can race; both publish with retry-from-new-tip. Re-read the tip before every push.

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
| C1 Ref04 card and pocket correction | IN PROGRESS (plan and preflight in section 12; source not yet pushed) |
| C2 open flap geometry | NOT STARTED |
| C3 Ref05 timeline and QA mapping | NOT STARTED |
| C4 full regression | NOT STARTED |
| C5 CI and final verification | NOT STARTED |

No engine, asset or QA code has been modified yet. The asset-build / `b1_checks` gates were not re-run by this task (none was triggered: only `probes/**`, the probe workflow and docs changed). All gate numbers quoted from `qa/b1-results.json` are from committed run 48873458408.

## 9. Exact next action

Start C1 (ONE microtask): read `src/engine.js` (`cardOffset`/extraction curve, `_pocketLip`, `_drawCard`, `_drawPocket`) and run the section 7 pre-flight in Node for a correction weighted by `w(t)` that is exactly 0 for t>=t5. Candidate t5 about 2.70 (see section 11 item 5; get the user's decision on the Ref05 mapping first if it matters for t5). Targets for the t=2.40 frame: Ref04 card top about 852 with a hairline reveal over a flat lip about 854, no V-shaped reveal at t=2.06-2.40. Push the engine change (this triggers the asset-build AND a probe run), then read the NEW probe evidence compactly (section 11 F1) plus panels `ref04_vs_engine_t2.40.jpg` and `ref05_vs_engine_t*.jpg`. Do not touch the flap (C2) in the same task.

Open decisions for the user: (a) Ref05 timestamp (section 11 item 5: evidence is weak, candidate 2.60-2.72); (b) approve a NEW Ref04 gate metric since `card_column_bounds` cannot measure Ref04.

## 10. Resume instruction

Fetch `b1/scene-static-reconstruction` of `kannaryukkei/amplop-undangan-dina-yovi`, read `TASK1K_HANDOVER.md`, verify the tip, and continue at the "Exact next action" in section 9. Do not repeat the forensic diagnosis or the baseline probe.

## 11. P1 — probe infrastructure and baseline results

### Files and behaviour
New files only: `probes/task1k_probe.py`, `.github/workflows/b1-task1k-probe.yml`. Write method: one file per commit.
- DEVIATION from the earlier plan: the script lives in `probes/`, not `qa/`, because any `qa/**` change triggers `b1-asset-build.yml` (regenerates assets, commits about 35 MB of PNGs per run).
- Workflow triggers on push to this branch for `probes/**`, `src/**` and its own yml. Skipped for `github-actions[bot]` and `[skip ci]`, so probe-triggering commit messages must NOT contain `[skip ci]`. Own concurrency group. Steps mirror the asset-build job, publish step runs with `if: always()`.
- `run`: renders the real engine (941x1672) for t=1.90..3.00 step 0.02 (56 frames). Per frame: `card_column_bounds` (verbatim QA metric, rows 760-1001) at x=140,200,300,465,600,700,790; flap crest at x=300,465,640; engine state (`sample(t)` scalars, `_sealPose`, `_pocketLip(t)`); mean abs luma error vs Ref04/Ref05 in card_band/flap/pocket regions; every 0.10 s the first row changed by drawing the pocket. Same metrics on Ref04 and Ref05.
- Output `qa/evidence/task1k-probe/<run_id>-<attempt>/`: `probe.json`, 8 JPEG panels (Ref | engine | 50% blend, 1125x310, 29-33 KB each), `logs/`.

### Verified: probe works
Run 48889913234, source `4de3584`: `status: ok`, `page_errors: []`, 56 rows, 8 panels. `_pocketLip(t)` accepts `t` and returns `{left, center, right}`. Not verified because they did not occur: the retry path of publish (first attempt succeeded).
Note: `qa/evidence/task1k-probe/48889913234-1/logs/prepare_assets_b1.log` etc. were committed; summary.txt lists the rc of the two mirrored steps. Not read in detail.

### Baseline measurements (all from probe.json of run 48889913234, engine UNCHANGED)
1. Engine state: `cardOffset` 238.0 @1.92 -> 237.39 @2.40 -> 231.07 @3.00 (monotone decreasing); `extraction` 0.0050 @2.40 -> 0.0568 @3.00; `flap` 0.892 @2.40, 0.9845 @2.60, 0.9975 @2.70, 1.0 from 2.82; lip flat 890 (left=center=right) from 2.40; seal at (474,1401) from 2.40.
2. V-shaped reveal CONFIRMED in the render: card centerline x=465 is `[815, 1000+]` at t=2.12 and `[807, 964]` at t=2.20 (window cap 1001); `pocket_onset` at x=465 is 965 @2.20, 899 @2.30, 890 @2.40. Sides stay near 890-897.
3. Ref04: `card_column_bounds` is None at all 7 columns (sliver too thin for the 10 px rule). The engine at t=2.40 shows a full card band `[805, 889]` at x=465. Panel `ref04_vs_engine_t2.40.jpg` (inspected): Ref04 shows an open flap and only a hairline of card at the pocket edge; the engine shows a large exposed card band and a lower, narrower flap. Ref04 is NOT matched by any engine time in the sweep (best region error 35.3 at t=1.90, which is only a closed-card frame).
4. Ref05 `card_column_bounds` [top, bottom, count] at x=140/200/300/465/600/700/790: tops 806/806/805/802/801/801/800; bottoms 885/889/889/884/885/883/881. The Ref05 lip is therefore not perfectly flat (881-889); the engine bottom is 889 at all columns from t>=2.36 (flat 890). Bottom error would be 4/0/0/5/4/6/8 (only x=465 is gated, tol 6, error 5).
5. Ref05 timestamp: INCONCLUSIVE, weak. Engine tops at x=465: 805 @2.40, 804 @2.50, 803 @2.60, 802 @2.66-2.72, 801 @2.74-2.80, 800 @2.82. Top error at x=465 is 0 for t=2.66-2.72. But summed |top error| over the 7 columns (computed by hand from the rows): 14 @2.40, 11 @2.50, 10 @2.60, 13 @2.70, 24 @2.82. Card-band luma error vs Ref05: 16.75 @2.40, 15.18 @2.60, 14.31 @2.70 (minimum), 16.30 @2.82. So: the earlier hypothesis "2.70-2.82" is NOT supported at 2.82; the data support roughly 2.60-2.72, with differences of only 1-4 px. The existing gate passes at t=2.40 (error 3 <= 6), so QA does not force a retarget; Ref04 needing t=2.40 is what does. Decide at C3 with the user.
6. Flap crest (rendered, x=465, first burgundy row / strongest step): Ref04 454/452, Ref05 454/452. Engine 480/478 @2.40, 473/471 @2.50-2.56, 476/474 @2.68, 476/475 from 2.78 to 3.00. Gap about 21-26 px at every t, also when the flap parameter is 1.0 -> geometry defect (RC5), not timing. The rendered crest is about 10 px lower than the analytic handover figures (468.7 @2.40, 465.19 from 2.82): the two metrics differ and the cause is unresolved; use the rendered metric for acceptance. Panel `ref05_vs_engine_t2.70.jpg` (inspected): the reference flap apex is visibly higher and the shoulders wider and rounder; the engine flap is a narrower triangle. The Ref05 card band position and ornaments line up closely with the engine at t=2.70 (card width looks similar).
7. Probe limitation: crest columns x=300 and x=640 are NOT valid. The engine values there are constant over time (476/475 and 394), i.e. static scene features, while the references have strong edges at y=572 (x=300, step 35-38) and 577 (x=640, step 18-21) that the engine lacks (steps 9 and 5). This is consistent with a narrower engine flap but is not proof; C2 needs a better flap-contour metric.

### Follow-ups for the probe (optional, small, one commit)
- F1: also write a compact `summary.csv`/`compact.json` (t, card top/bottom/count at x=465, crest, cardOffset, extraction, flap, lip.center, pocket_onset x=465) so the next session need not read the 6.7k-line `probe.json`.
- F2: add a Ref04-capable card-hairline metric (not a threshold change to the existing one) and a valid flap-contour metric for C2.

## 12. C1 — start status, plan and analytic preflight (session of 2026-12-12)

Status at start: remote tip `d2c6c7d74190feef273643e04a071c352e97d30b`, `src/engine.js` blob `60e28cb8ead9d70c36f1aa43d46a908d6b61f136`, no C1 source change on the branch (VERIFIED from the commit list). No local workspace from the previous session exists; this session also has no clone (gh has no access), so the source is changed through the connector, one file per commit.

### Plan (modify `src/engine.js` only; time-local corrections in `sample().cardOffset` and `_pocketLip`)
Constants: window start 1.92 (card begins drawing), flat hold to 2.40, blend end 2.70 (provisional engineering endpoint, NOT a Ref05 retarget), card offset hold 287 (Ref04 top about 852), lip hold 854.
- Card offset: for 1.92 <= t <= 2.40 return 287. For 2.40 < t < 2.70 blend from 287 to the old curve with smoothStep5 (exactly 0 correction at 2.70; first and second derivative of the weight are zero at both ends). For t < 1.92 and t >= 2.70 the old expression is used unchanged.
- Pocket lip, 1.92 <= t < 2.40: sides ease from the old value to 854 with smoothStep5 over 1.92-1.99. The lip centre keeps the old V shape but is clamped to the flap tip (`_flapPoint(CX, flapAngle(t)).y` plus a closing gap `(1158 - tip(1.92)) * (1 - s)`), so the V lies behind the still-closing front flap and is flat (854) before the flap/pocket draw-order switch at t=2.129. The card is therefore never seen through a V.
- 2.40 <= t < 2.70: left=centre=right blend from 854 to the old curve with smoothStep5.
- t < 1.92 and t >= 2.70: old code path, byte-identical expressions.
- Not touched: flap geometry, `FLAP_DEPTH`, seal, closed pose, Ref01-03, Ref06-08 logic, QA thresholds, assets, references, `_drawPocket` (it reads `_pocketLip`) and `_drawCard`.

### Analytic preflight (Node, pure functions copied from engine.js; NOT a render)
- New == old for every t in 0..10.8 step 0.0001 outside [1.92, 2.70): 0 mismatches. Exact equality at t=1.90, 2.70, 3.0, 6.38, 7.15, 7.20, 10.8.
- Largest change per 0.0001 s inside the window: card offset 0.032 px, lip sides 0.023 px, lip centre 0.26 px (no jump).
- Card exposure (left lip minus estimated card top, top estimated as 560+offset+5.4 from the Task 7 calibration) is non-decreasing for t >= 2.12 (0 violations); hairline 1.6 px held over 2.00-2.40; 19.7 px at 2.50, 85.6 px at 2.65, 89.2 px at 2.70.
- Estimated card top 852.4 at t=2.40 (target about 852), lip 854 flat (target about 854).
- UNVERIFIED until a CI render: real card top pixel position, hairline appearance, the 2.40-2.70 reveal look and the flap/lip interaction. The analytic card-top estimate comes from a single Task 7 calibration point.

### Next after the source push
Read the new `qa/evidence/task1k-probe/<run>-1/` panels `ref04_vs_engine_t2.40.jpg` and `ref05_vs_engine_t2.70.jpg` (and neighbours), extract only the compact rows from `probe.json`, read `qa/b1-results.json` and `qa/b1-run-status.json`. Then update this section with the source SHA, run IDs and measurements.
