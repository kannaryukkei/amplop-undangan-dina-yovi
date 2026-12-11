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
| Doc commit before P1 | `f02109146b3690b975c775a30417d51dd47768b2` (docs: QA mappings, CI mechanics, CI-only strategy) | VERIFIED as branch tip at the start of the P1 session (list_commits) |
| P1 stray commit | `a07ae8c272836745b39f10d63ff30a03bd3c109d` added `probes/.write-permission-check` | MISTAKE: a write-permission test that actually committed. Triggered nothing (no probe workflow existed yet). Removed by `26734f70e42408bb956c3b112c9397166bd3b60c` |
| P1 probe script commit | `925467802036af5cf278a3d57c1f9acea85078b0` (`probes/task1k_probe.py`, 11129 bytes) | VERIFIED from the API response (size equals the locally compiled file) |
| Source baseline | `ff6adc731ae84c04ee4a67ade580ad6f12659781` (`src/engine.js` blob `60e28cb8`) | VERIFIED. `src/engine.js` is untouched by P1 |
| Working tree | none: this session has no local clone | LIMITATION |

## 1. Environment capabilities (verified by running them)

| Capability | Result |
|---|---|
| `git clone` | BLOCKED: no DNS for github.com in the sandbox |
| Playwright + Chromium, Python numpy/PIL/cv2/scipy, FFmpeg 6.1.1, Node 22 | present; Chromium launches and has Canvas 2D |
| Rendering the real engine locally | BLOCKED: binary assets/references cannot reach the sandbox disk. Large GitHub results are saved only as a 726-byte pointer to a raw download URL, which needs network |
| Viewing images | WORKS through `get_file_contents` for small images: 160 KB (`reference/08.webp`) displays inline. A 1.25 MB PNG (`engine_t2.40.png`) does NOT. Probe images must be small crops/JPEGs (target <=150 KB each) |
| GitHub Actions | WORKS: renders and commits evidence (section 5). No tool here can trigger or read Actions runs/artifacts directly; only committed files are readable |
| GitHub write access (P1 session) | `create_or_update_file` and `delete_file` WORK (one file per commit). `push_files` (multi-file commit) is REFUSED: "connector requires additional permissions". Use one file per commit |

Consequence: all rendering evidence must come from CI, committed back as small files.

## 2. Objective and reference mapping

Correct Ref04/Ref05: early card appearance, pocket-lip V-shaped reveal, open-flap geometry, Ref05 timeline mapping. Approved reference images are the source of truth.

Target mapping (Ref05 timestamp still to be determined by measurement):
Ref04 t=2.40; Ref05 about t=2.70-2.82 (formerly t=2.40); Ref06 t=6.38; Ref07 t=7.15 (7.20 identical); Ref08 t=10.80.

## 3. Findings

### Reference measurements (carried over, same measurement not yet re-run)
Ref04: card top y~852, pocket edge y~855, flap crest y~452, seal landed. Ref05: card top y~801-806, pocket edge y~889-890, flap crest y~451, seal same position.
Visual check: Ref04 shows an open flap, landed seal, and only a thin cream card sliver above a flat pocket edge. Ref05 shows the card top band clearly exposed above the same flat edge.

### Root causes, re-checked against `src/engine.js` (analytic evaluation of the engine's own formulas in Node, not a render)
- RC1 CONFIRMED. `_drawCard` starts at t>=1.92. `cardOffset` is 238.0 at t=1.92 and 237.4 at t=2.40.
- RC2 CONFIRMED. `_pocketLip`, t<2.4: sides 850->890, center 1158->890 over 1.92-2.40 (t=2.20: sides 878, center 967 = V). At t=2.40 the lip is flat at 890.
- KEY: the engine at t=2.40 already IS the Ref05 state (offset 238, lip 890). This was calibrated deliberately in Task 7 (`docs/B1_T2_40_CARD_DIAGNOSIS.md`). Ref04 was never mapped to any time.
- RC3 CONFIRMED exactly: front/back texture switch t=2.121174; draw-order switch (flap>=.52) t=2.129461.
- RC4 CORRECTED, NOT A DEFECT. `sealFall` reaches 1.0 at t=2.40, so the seal is at exactly (474,1401); `sealFraming.dy` is 0 until t=8.05. The earlier "1400.5" matches the Ref05 Hough circle centre (474.2,1400.6). Existing gate `detached-seal-round-at-ref05` passes (centre error 0.45 px, radius error 0.82 px). Do not change the seal.
- RC5 CONFIRMED. Flap crest y: 468.7 @2.40, minimum about 461.6 @2.50, 465.0 @2.72, 465.19 from 2.82. Reaching 452 at theta=.995pi needs an effective depth about 359 vs `FLAP_DEPTH`=346. `_flapPoint` is also used by `_sealPose` (attached phase, t<=1.90) and by `_buildRef08FlapCache` (theta=.995pi). Any open-pose correction must not change `_flapPoint` for the closed/early phase or the Ref08 cache.
- NEW RISK: the references show the flap fully open already at Ref04, while the engine flap is only at 89% eased opening at t=2.40 (`flapOpen` 1.42-2.82). Part of the RC5 "flap too narrow" may be timing, not only geometry. Decide at C2 with intermediate renders.

### Measurement reconciliation (the "73 vs 58,262" inconsistency)
All figures are different metrics, not contradictions:
- `qa/b1_checks.py::card_column_bounds` = 1-D count of cream pixels along column x=465, rows 760-1001. Committed result (run 48873458408): Ref05 `[802, 884, 58]`, engine t=2.40 `[805, 889, 73]` (top error 3, bottom error 5, tol 6, ratio 1.259). The reviewer's "73" is the ENGINE's centerline count.
- Task 7 doc figures (86, 313) used an earlier filter on the same 1-D centerline.
- 58,262 (previous session) is a 2-D total card area. Never compare it to the 1-D counts.
Rule: use `card_column_bounds` for centerline checks and name any 2-D area metric separately.

### Offset target
Task 7 measured card top y=844 at offset 278.6 (centerline). Ref04 needs top 852, so offset about 286.6 (supports the ~287 estimate). My analytic estimate (about 284.5) omitted about 2 px of tilt/pose terms; trust the measured value.

### Ref05 timestamp (hypothesis only)
Under the unmodified offset curve the QA-metric card top is about 805.0 @2.40, 804.1 @2.50, 803.1 @2.60, 801.9 @2.70, 800.1 @2.82 (analytic estimate + 2.3 px empirical bias). Ref05 top 802 therefore falls near t=2.7, consistent with the 2.70-2.82 hypothesis. Decide with a numeric sweep, not by choice.

## 4. Existing QA definitions of Ref04/Ref05

| Item | Definition |
|---|---|
| `card-exposure-centerline-matches-05` | Ref05 vs engine t=2.40, tol 6. Must be retargeted to the new Ref05 time. |
| `detached-seal-round-at-ref05` | Ref05 Hough circle vs `_sealPose(2.40)`. Seal pose unchanged, stays valid. |
| `ref05-ref06-ref07-pixel-identical-to-approved-baseline` | engine t2.40, t6.38, t7.15, t7.20 vs `qa/evidence/b1-runs/48828300009-1/engine_*.png`. The directory exists and must NOT be deleted. t2.40 will intentionally change; t6.38/7.15/7.20 must stay pixel-identical. |
| Ref04 | NO gate. Used only for a seal ROI crop, foliage matte `m04`, body quad `quad04_body`. |
| t2.72, t2.82 | rendered (seal ROI crops only), ungated; seal pose identical to t2.40 |
| `run_baseline_checks.py::continuous-card-extraction` | cardOffset(1.92) > cardOffset(4.4) > cardOffset(6.38), strictly. Holding 287 through 2.40 still passes. |
| `card-tail-hidden-below-envelope` | t=2.0,2.2,2.4,2.6 (pale px below envelope < 150, now 29). Re-check after the offset increase. |
| Ref08 gates | built on `_ref08FlapBase` from `_flapPoint(CX,.995pi)`: flap crest +-3, contour +-5, pocket profile +-4. Protect. |

Existing gate state at HEAD: 100% PASS in `qa/b1-results.json` (run 48873458408).

## 5. How GitHub Actions renders and publishes

- `b1-asset-build.yml` triggers on push to this branch when changed paths match `src/**`, `assets/**`, `qa/**`, `reference/**`, `docs/B1_*.md`, `prepare_assets_b1.py`, `index.html` etc. (generated outputs excluded). It is skipped for `github-actions[bot]` pushes and `[skip ci]` messages. A root `TASK1K_HANDOVER.md` change does NOT trigger it. Pushes made through the GitHub integration are non-bot pushes and DO trigger it when paths match.
- Pipeline: checkout branch tip, Python 3.12, FFmpeg, `pip install -r requirements-b1.txt`, `playwright install chromium`, `prepare_assets_b1.py` (regenerates assets), then `setup_workspace`, `analyze_b1_inputs`, `check_flap_geometry`, `capture_frames`, `build_standalone`, `run_baseline_checks` (full playback, deterministic 260-frame MP4, console errors), `b1_checks` (render of 941x1672 canvas at fixed times, writes `qa/b1-results.json` before exiting non-zero on any FAIL).
- Success: bot commit "build(b1): regenerated assets + QA evidence from Actions run <id> [skip ci]" with assets, `qa/b1-results.json`, `docs/B1_RESULTS.md`, `CONTINUATION.md`, and the whole `qa/evidence/b1-runs/<run>-1/` directory (engine_tX.png ~1.2 MB each, MP4, ROI crops).
- Failure: bot commit "ci(b1): failure status ... (no assets committed) [skip ci]": text logs, `qa/b1-run-status.json`, `qa/b1-results.json` (this run's numbers if written), plus banners edited into `docs/B1_RESULTS.md` and `CONTINUATION.md`. NO images are committed; they exist only in the 30-day Actions artifact, which this session cannot read.
- Publishing refuses to overwrite `SUCCESS_FILES` that changed on the branch after the run's source commit. Do not edit `CONTINUATION.md`, `docs/B1_RESULTS.md`, `qa/b1-results.json`, `qa/b1-generator-report.json` or `assets/*` by hand while a run is in flight.
- Observed latency: about 2-2.5 minutes from push to bot commit (commit timestamps).
- `b1-visual-review.yml` only uploads an artifact (not readable here) and compares t=2.4 against BOTH refs 04 and 05.

## 6. Protected checkpoints / constraints

- `FLAP_DEPTH`, closed-pose geometry, Ref01-03, seal anchor: unchanged.
- Ref06 (6.38), Ref07 (7.15 and 7.20 identical), Ref08 (10.80 including flap cache): any difference must be measured and justified.
- Never weaken thresholds. Retargeting a gate to a new timestamp is allowed only with the reason documented, tolerances unchanged.
- No force-push, no reset, no production repo, no PR/merge.
- A change to `_flapPoint` at theta=.995pi changes frames at t6.38/7.15/7.20/10.80. Apply any open-flap correction as a weighted term local to the opening window or to `_drawFlap`, never as a global change, unless measured and justified.

## 7. Implementation strategy (CI-only rendering)

1. Pre-flight in the sandbox (no CI): run engine.js's pure functions (`sample`, `_pocketLip`, `_flapPoint`, `_drawPocket` path with a mocked ctx) in Node. Assert new == old EXACTLY for every t>=t5 (this guarantees Ref06/07/08 frames stay pixel-identical) and check monotonic reveal and continuity for t<t5.
2. Design rule: new = old + correction weighted by `w(t)` that is exactly 0 for t>=t5. Hold card offset about 287 and lip about 854 through t=2.40, then ease to the old curves by t5. The V-to-flat lip morph must be finished before the card is exposed (flap draw-order switch at 2.129).
3. Probe (new files only, NO engine change): see section 11 for what was actually built.
4. Iterate: baseline sweep first (no engine change) to measure Ref04/Ref05 targets and choose t5 numerically; then C1 engine change; read JSON + panels from the branch; repeat.
5. C3 only: retarget the three gates listed in section 4 and add a Ref04 gate at t=2.40 plus a monotonic-reveal gate, with tolerances unchanged.
6. Re-read the branch tip before every push (bot commits land on the same branch). Contents-API commits are made on the tip; never from a stale copy.

## 8. Current implementation status

| Checkpoint | Status |
|---|---|
| C0 handover | DONE, verified |
| Read-only investigation 1 and 2 | DONE (this document) |
| P1 probe infrastructure (new files only) | probe script PUSHED (`9254678`); workflow file is the LAST P1 commit and is what triggers the baseline run; baseline run PENDING (section 11) |
| C1 Ref04 card and pocket correction | NOT STARTED (blocked on baseline probe evidence) |
| C2 open flap geometry | NOT STARTED |
| C3 Ref05 timeline and QA mapping | NOT STARTED |
| C4 full regression | NOT STARTED |
| C5 CI and final verification | NOT STARTED |

No engine, asset or QA code has been modified. No tests were run by this session against the real engine (the probe has only been syntax-checked and smoke-tested on synthetic frames in the sandbox). All QA numbers quoted are from committed run 48873458408.

## 9. Exact next action

Read `qa/evidence/task1k-probe/<run>/probe.json` and the JPEG panels committed by the bot after the P1 workflow push (commit message `evidence(task1k): probe run <id> [skip ci]`). If the commit never appears after about 5 minutes, check whether `.github/workflows/b1-task1k-probe.yml` exists on the branch (it is the trigger) and whether the job failed before the publish step (no tool here can read Actions logs). If `status` is `error`, read `traceback`/`logs/probe.log`, fix the probe only (still no engine change) and push again. If `ok`, establish the Ref04/Ref05 targets and the numeric Ref05 timestamp, record them in section 11, then begin C1 (not before).

## 10. Resume instruction

Fetch `b1/scene-static-reconstruction` of `kannaryukkei/amplop-undangan-dina-yovi`, read `TASK1K_HANDOVER.md`, verify the tip, and continue at the "Exact next action" in section 9.

## 11. P1 — probe infrastructure (built this session)

New files only: `probes/task1k_probe.py`, `.github/workflows/b1-task1k-probe.yml`. Write method: one file per commit (multi-file `push_files` is refused).

- DEVIATION from section 7 item 3: the script lives in `probes/`, not `qa/`. Reason: any `qa/**` change triggers `b1-asset-build.yml`, which would regenerate assets and commit about 35 MB of PNG evidence per run for no benefit. `probes/**` triggers only the probe workflow.
- Workflow `b1-task1k-probe`: triggers on push to this branch for `probes/**`, `src/**` and its own yml (so every later engine change also gets a probe run). Skipped for `github-actions[bot]` and `[skip ci]` messages, so commit messages for probe-triggering pushes must NOT contain `[skip ci]`. Serialised by its own concurrency group. Steps mirror the asset-build job (checkout tip, Python 3.12, `requirements-b1.txt`, Chromium, `prepare_assets_b1.py`, `setup_workspace.py`, both continue-on-error and logged), then the probe, then publish with `if: always()`.
- Probe `run`: renders the real engine (same `PAGE_JS` bootstrap as `qa/b1_checks.py`, 941x1672) for t=1.90..3.00 step 0.02 (56 frames). Per frame: `card_column_bounds` (verbatim copy of the QA metric; rows 760-1001) at x=140,200,300,465,600,700,790; flap crest at x=300,465,640 (first burgundy row by the Ref08 colour rule, plus strongest luma step; DIAGNOSTIC, same rule on refs and engine); numeric engine state (`sample(t)` scalars, `_sealPose`, `_pocketLip(t)` raw, each guarded and error-recorded, because the `_pocketLip` signature was not verified); mean abs luma error vs Ref04 and Ref05 in regions card_band/flap/pocket; every 0.10 s also the first row changed by drawing the pocket (render with vs without `_drawPocket`). Same metrics are computed for Ref04 and Ref05.
- Output `qa/evidence/task1k-probe/<run_id>-<attempt>/`: `probe.json` (status ok|error, rows, refs, summary with best-matching t for each ref), 8 JPEG panels (Ref | engine | 50% blend, 1125x310, each <=150 KB by quality loop): Ref04 vs t=2.40, 2.50; Ref05 vs t=2.40, 2.60, 2.70, 2.76, 2.82; Ref04 vs Ref05. `logs/` holds text logs.
- Publish: clean throwaway worktree of the fetched tip, `git add -f` of the evidence dir only, bot identity, `[skip ci]`, no force, up to 5 attempts with retry from the new tip (same approach as `qa/ci_publish.py`).
- Verified in sandbox: Python compiles, workflow YAML parses, metric/panel helpers run on synthetic frames (panel JPEG 5.7 KB). NOT verified: that the page bootstrap, `_pocketLip(t)` call or CI publish work. The first CI run is that verification.
- Baseline run result: PENDING.
